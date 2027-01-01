"""Display-only hooks for inventory, character stats, skill XP and perk menus.

Called after source.py has localized ordinary text and the item/perk libraries.
Never change the raw slot type, event argument, perk ID or flag comparison.
"""
import re
from pathlib import Path

from index import lexer


def _inventory(s):
    # Labels of storage headers are concatenated before they reach the grid.
    s = s.replace('bd.add(storageName+":")', 'bd.add(Han.tr(storageName,"playerui")+"：")')
    s = s.replace('formatStringArray(chestArray)', 'chestArray.join("、")')
    s = re.sub(r'chestArray\.push\(("[^"]+")\)', r'chestArray.push(Han.tr(\1,"item"))', s)
    s = s.replace('mainView.toolTipView.header = item.longName;', 'mainView.toolTipView.header = Han.tr(item.longName,"item");')
    s = s.replace('player.itemSlots[slotNum].itype.longName',
                  'Han.tr(player.itemSlots[slotNum].itype.longName,"item")')
    s = s.replace('Han.tr("You grab ","item")', 'Han.tr("You grab ","playerui")')
    s = s.replace('FlyingSwordsLib.NOTHING, "You don\'t have shield equipped."',
                  'FlyingSwordsLib.NOTHING, "你没有装备飞剑。"')
    s = s.replace('Han.tr("(x","item")', '"（×"').replace('"(x"', '"（×"')
    s = re.sub(r'(\+ (?:player\.(?:weaponAttack|weaponOffhandAttack|shieldBlock|weaponRangeAttack|armorMDef)) \+ ")\)',
               r'\1）', s)
    s = s.replace(r'player.armorMDef + Han.tr(")\n","item")', r'player.armorMDef + "）\n"')
    s = s.replace(r'Han.tr("!\n\n","item")', r'"！\n\n"')
    s = s.replace('Han.tr(itype.longName,"item") + "."', 'Han.tr(itype.longName,"item") + "。"')
    # Delete always affects the entire stack. Neither English agreement nor
    # the multiplier "x" is a separate label in these two sentences.
    s = re.sub(r'outputText\([^\n]*"Are you sure you want to destroy [^\n]*;',
               'outputText("确定要销毁"+Han.tr(item.shortName,"item")+" ×"+player.itemSlots[slotNum].quantity+" 吗？销毁后无法找回！");', s)
    s = re.sub(r'outputText\(player\.itemSlots\[slotNum\]\.quantity[^\n]* been destroyed\.[^\n]*;',
               'outputText("已销毁"+Han.tr(item.shortName,"item")+" ×"+player.itemSlots[slotNum].quantity+"。");', s)
    s = re.sub(r'outputText\([^\n]*"There is no room for [^\n]*;',
               'outputText("背包已满，放不下"+mkLink(itype.longName, itype.id)+"。可以替换背包中的一组物品，或放弃新物品。");', s)
    return s


def _equipment(s):
    # These functions return whole messages to the caller. Translate only
    # strings used in messages, not the textid discriminator or weapon tags.
    first = s.index("function getItemText(")
    last = s.index("\n", s.index("return super.getItemText", first)) if "return super.getItemText" in s[first:] else s.index("return \"Error getEquipText(", first)
    block = s[first:last]
    def message(m):
        token = m[0]
        if token.startswith('"') and re.search(r'[a-zA-Z]', token) and ' ' in token:
            return 'Han.tr('+token+',"item")'
        return token
    block = lexer.sub(message, block)
    block = block.replace('+longName+". "', '+Han.tr(longName,"item")+"。"')
    block = block.replace(' + name + ', ' + Han.tr(name,"item") + ')
    block = re.sub(r'\b(weaponType|itemType)\.toLowerCase\(\)', r'Han.tr(\1,"playerui")', block)
    return s[:first] + block + s[last:]


def _dynamic_items(s):
    s = s.replace('import classes.Items.Dynamic.DynamicArmor;',
                  'import classes.Items.Dynamic.DynamicArmor;\nimport classes.Items.Dynamic.Effects.SimpleRaceEnchantment;')
    # Build the display names while the individual enchantment pieces are
    # still available. The English names also serve as lookup keys and are
    # returned intact to the constructors. This runs on save loads as well.
    first = s.index("public static function loadCommonDynamicItemParams(")
    last = s.index("public static function postConstruct(", first)
    block = s[first:last]
    block = block.replace('var longName:String;', '''var longName:String;
        var zhShort:String = Han.tr(shortName, "playerui");
        var zhBase:String = Han.tr(name, "playerui");
        var zhDivine:String = "";
        var zhMarks:String = "";
        var zhAffix:Function = function(raw:String):String {
            if (!raw) return "";
            // The rendered prefix may also be a body part or an animal.
            // Use the actual race, not a capitalized fragment of its name.
            for each (var effect:Enchantment in effects) {
                var racial:SimpleRaceEnchantment = effect as SimpleRaceEnchantment;
                if (!racial || !racial.race || (raw != effect.prefix && raw != effect.suffix)) continue;
                var title:String = Han.tr(racial.race.name, "raceui");
                if (effect.type == EnchantmentLib.RaceTf) title += "天性";
                return raw == effect.prefix ? title + "·" : "·" + title;
            }
            return Han.tr(raw.replace(/^ +| +$/g, ""), "item");
        };''')
    block = block.replace('shortName += e.shortSuffix;', '''shortName += e.shortSuffix;
                if (e.shortSuffix) zhMarks += e.type == EnchantmentLib.RaceSpellPowerDoubled
                        ? "法倍" : e.type == EnchantmentLib.RaceTeasePowerDoubled
                        ? "诱倍" : Han.tr(e.shortSuffix,"playerui");''')
    block = block.replace('divinePrefix += e.prefix;', '''divinePrefix += e.prefix;
                    zhDivine += zhAffix(e.prefix);''')
    block = block.replace('name = divinePrefix + prefix + name + suffix;', '''name = divinePrefix + prefix + name + suffix;
            zhBase = zhDivine + zhAffix(prefix) + zhBase + zhAffix(suffix);
            if (zhMarks) zhShort += "·" + zhMarks;''')
    block = block.replace('shortName += " ??";', '''shortName += " ??";
                zhBase = "未鉴定的" + (rarity != RARITY_COMMON ? Han.tr(rname,"item") : "") + zhBase;
                zhShort += " ??";''')
    block = block.replace('var buffs:Object = null;', '''var buffs:Object = null;
        if (curseKnown && cursed) {
            zhBase = "受诅咒的" + zhBase;
            zhShort = "!" + zhShort;
        }
        var zhLong:String = zhBase + (quality != 0 ? " " + qname : "");
        if (!curseKnown) {
            zhShort = "?" + zhShort;
            zhLong = "(?) " + zhLong;
        }
        Han.craftedItem(shortName, longName, zhShort, zhLong);
        if (name != longName) Han.craftedItem(shortName, name, zhShort, zhBase);''')
    s = s[:first] + block + s[last:]
    return re.sub(r'(\+ )((?:identifiedCopy\(item\)|item)\.longName) \+ "\. +"',
                  r'\1Han.tr(\2,"item") + "。"', s)


def _perk_names(s):
    # PerkClass.perkName remains the source of truth for filters, lookups
    # and saves. Only the two menus display a rank-aware version.
    return re.sub(r'(?m)^(?!\s*trace\()([^\n]*?)Han\.tr\((p(?:\.perk)?|temp|pc|selected|perk)\.perkName,"perk"\)',
                  r'\1\2.displayPerkName', s)


_TRAINING = {'Survival': '', 'Mystical': '魂力', 'Magical': '法力'}


def _super_perks(s):
    start = s.index('public function superPerkBuyMenu(')
    end = s.index('private function superPerkReverseConvertMenu()', start)
    page = s[start:end]
    page = page.replace('clearOutput();', r'''clearOutput();
        var sections:Array = ["", "训练与兑换", "血魔", "阿修罗", "灰贤者", "剑仙", "强度党"];
        outputText("<b>超级特质 · " + sections[page] + "</b>　" + page + " / 6\n");
        if (page >= 2 && page <= 5)
            outputText("隐藏职业槽位：" + player.currentHiddenJobs() + " / " + player.maxHiddenJobs() + " 已用。\n");
        outputText(page == 5 ? "剑仙的三项特质均不消耗超级特质点。" : "每项消耗 1 点超级特质点。");''', 1)
    page = page.replace('"Next", superPerkBuyMenu,', '"下一页", superPerkBuyMenu,')
    # "Convert" is shared by unrelated items and spells. Only these two
    # callbacks exchange points, immediately and at the same 3:1 ratio.
    for name, label, action, hint in [
        ('Re: Convert', '换特质点', 'superPerkReverseConvertMenu', '用 1 点超级特质点换取 3 点普通特质点。'),
        ('Convert', '换超级点', 'superPerkConvertMenu', '用 3 点普通特质点换取 1 点超级特质点。'),
    ]:
        page = page.replace(f'"{name}",', f'"{label}",')
        page = page.replace(f', {action});', f', {action}).hint("{hint}");')
    # Show only missing requirements in the disabled button. The original
    # condition and the job counters still decide whether it is enabled.
    gate = re.search(r'if \((player\.str >= 150 [^\n]+)\) \{\s*addButton\(0, "DJ:M",', page)[1]
    labels = {'str': '力量', 'tou': '体质', 'spe': '速度', 'inte': '智力', 'wis': '智慧',
              'lib': '性欲', 'sens': '敏感度', 'currentBasicJobs()': '基础职业',
              'currentAdvancedJobs()': '高级职业', 'currentPrestigeJobs()': '进阶职业',
              'currentHiddenJobs()': '隐藏职业'}
    lines = ['private function missingDeityRequirements():String {', 'var need:Array = [];']
    for test in gate.split(' && '):
        field, target = test.split(' >= ')
        label = labels[field.removeprefix('player.')]
        lines.append(f'if ({field} < {target}) need.push("{label} " + Math.floor({field}) + " / {target}");')
    lines += [r'return "尚未满足：\n" + need.join("、") + "。";', '}', '']
    page = re.sub(r'(addButtonDisabled\(0, "DJ:M", )"You do not meet the requirements:[^"]+"',
                  r'\1missingDeityRequirements()', page)

    def preview(match):
        hint, family, rank = match.groups()
        return ('.hint(Han.tr(' + hint + r') + "\n" + Han.trainingBonus(player.level, ' +
                rank + ', "' + _TRAINING[family] + '"))')

    page = re.sub(r'''\.hint\(("Choose the '(Survival|Magical|Mystical) Training \(Rank: (\d+)\)[^"\n]+")\)''',
                  preview, page)
    return s[:start] + '\n    '.join(lines) + page + s[end:]


def _recovery_panel(s):
    # EventParser advances minutes and whole hours via separate callbacks.
    # In v3 regeneration(minutes) ignores its argument, and fatigueImpl
    # applies the recovery multiplier again after the first rounding step.
    start = s.index('combatStats += Han.tr("<b>HP Regeneration (%):')
    end = s.index('combatStats += Han.tr("<b>Minimum HP', start)
    return s[:start] + r'''combatStats += "<b>基础自然恢复</b>（每回合 ／ 战外推进 5 分钟 ／ 战外推进 1 小时）\n";
        var hpCap:Number = combat.maximumRegeneration();
        var hpRate:Number = Math.min(hpCap, combat.PercentBasedRegeneration());
        var hpByRate:Number = player.maxHP() * hpRate / 100;
        var hpFlat:Number = combat.nonPercentBasedRegeneration();
        var hpBase:Number = hpByRate + hpFlat;
        combatStats += "<b>生命：</b>" + Math.round(hpBase) + " ／ " + Math.round(hpBase * 0.02) +
            " ／ " + Math.round((2 * hpByRate + hpFlat) * 2) +
            "\n　每回合按生命上限的 " + (Math.round(hpRate * 100) / 100) + "% 恢复（上限 " + hpCap +
            "%），另加固定值 " + hpFlat + "。受疗加成另计。\n";
        var recoveryBase:Number = combat.fatigueRecovery2();
        var recoveryFactor:Number = combat.fatigueRecoveryMultiplier();
        combatStats += (CoC.instance.mainView.statsView.useNewStatsView ? "<b>耐力恢复：</b>" : "<b>消除疲劳：</b>") +
            Math.round(recoveryBase * recoveryFactor * 100) / 100 + " ／ " +
            Math.round(Math.round(recoveryBase * 0.1) * recoveryFactor * 100) / 100 + " ／ " +
            Math.round(recoveryBase * 2 * recoveryFactor * 100) / 100 + "\n";
        var wrathBase:Number = combat.wrathregeneration2();
        var keepWrath:Boolean = player.hasPerk(PerkLib.AbsoluteStrength);
        var wrathShort:Number = -player.maxWrath() * 0.05;
        if (keepWrath) wrathShort = wrathBase * 0.1;
        else if (player.perkv1(IMutationsLib.OrcAdrenalGlandsIM) >= 4 && player.wrath < Math.round(player.maxWrath()*0.1))
            wrathShort = Math.round(player.maxWrath() * 0.02) * 0.1;
        combatStats += "<b>怒气变化：</b>" + (2 * wrathBase) + " ／ " + Math.round(wrathShort) +
            " ／ " + (wrathBase + (keepWrath ? 0 : Math.round(-player.maxWrath() * 0.6))) + "\n";
        var manaRate:Number = combat.manaregeneration2() * combat.manaRecoveryMultiplier() * combat.recoveryMultiplierFromSoulCohesionDemon();
        var soulRate:Number = combat.soulforceregeneration2() * combat.soulforceRecoveryMultiplier() * combat.recoveryMultiplierFromSoulCohesionAngel();
        combatStats += "<b>法力：</b>" + Math.round(manaRate) +
            (player.hasPerk(PerkLib.JobSorcerer) || player.hasPerk(PerkLib.JobElementalConjurer)
                ? " ／ " + Math.round(manaRate * 0.1) + " ／ " + Math.round(manaRate * 2)
                : "　战外自然恢复需要术士或元素召唤师职业。") + "\n";
        combatStats += "<b>魂力：</b>" + Math.round(soulRate) +
            (player.hasPerk(PerkLib.JobSoulCultivator)
                ? " ／ " + (player.hasPerk(PerkLib.EnergyDependent) ? 0 : Math.round(soulRate * 0.1)) + " ／ " + Math.round(soulRate * 2)
                : "　战外自然恢复需要魂修职业。") + "\n";
        combatStats += "<i>按当前属性估算。整小时单独结算，休息、睡眠和战斗中的额外效果另计。</i>\n\n";
        ''' + s[end:]


def _body_panel(s):
    # Display the threshold in the same units as the player's remaining
    # cohesion. Camp and combat compare the *lost* portion with >=.
    s = s.replace('(101 - player.demonificationCorruptionThreshold())',
                  '(100 - player.demonificationCorruptionThreshold())')
    s = s.replace('Math.round(player.virilityQ() * 100)', 'StatUtils.percentText(player.virilityQ())')
    start = s.index('if (flags[kFLAGS.HUNGER_ENABLED] >= 1) bodyStats +=')
    end = s.index('if (player.lactationQ() > 0)', start)
    s = s[:start] + r'''if (player.hasCock()) {
            var volume:Number = player.cumQ();
            var capacity:Number = player.cumCapacity();
            bodyStats += Han.tr("<b>Cum Production:</b> ") + formatNumber(Math.round(volume));
            if (flags[kFLAGS.HUNGER_ENABLED] >= 1 && capacity > 0)
                bodyStats += " / " + formatNumber(capacity) + Han.tr("mL (") + StatUtils.percentText(volume / capacity) + "）\n";
            else bodyStats += Han.tr("mL\n");
        }
        ''' + s[end:]

    # PlayerEvents updates this counter hourly; the penalty is checked at
    # 14:00, except when equipped with the LactoBlaster.
    start = s.index('if (player.statusEffectv2(StatusEffects.Feeder) >= 72)')
    end = s.index('bodyStats += Han.tr("<b>Pregnancy Speed Multiplier:', start)
    s = s[:start] + r'''bodyStats += " 小时";
            if (player.cor <= 20 - player.corruptionTolerance)
                bodyStats += "（腐化已降低，下个整点失去「喂食者」）";
            else if (player.statusEffectv2(StatusEffects.Feeder) >= 72)
                bodyStats += player.weaponRange == weaponsrange.LBLASTR ? "（已装备喷乳枪，免受敏感度惩罚）" :
                    Han.tr(" (Too long! Sensitivity increasing!)");
            bodyStats += "\n";
        }
        ''' + s[end:]
    # EventParser.pregnancyProgress: after spending one unit of nutrition,
    # Diapause adds two advances to the usual base and perk advances.
    start = s.index('if (player.hasPerk(PerkLib.Diapause))', start)
    end = s.index('if (player.cocks.length > 0)', start)
    bonuses = s[s.index('if (player.hasPerk(PerkLib.MaraesGiftFertility))', start):
                s.index('bodyStats += preg +', start)]
    s = s[:start] + re.sub(r'\n\s*', '\n        ', bonuses) + r'''if (player.hasPerk(PerkLib.Diapause)) {
            var supply:Number = flags[kFLAGS.DIAPAUSE_FLUID_STORE];
            if (!player.isPregnant() && !player.isButtPregnant())
                bodyStats += "未受孕（有营养储备时 ×" + (preg + 2) + "）";
            else if (supply <= 0)
                bodyStats += Han.tr("? (Variable due to Diapause)");
            else bodyStats += "×" + (preg + 2);
            bodyStats += "　营养储备：" + supply + "（孕期每小时消耗 1 点）";
        } else bodyStats += "×" + preg;
        if (sceneHunter.shortPreg) bodyStats += "　「缩短孕期」已开启，单独缩短孕期，不计入倍率。";
        bodyStats += "\n";
        ''' + s[end:]

    # Slime Craving has a longer threshold with metabolic perks, not a
    # slower counter. A slime gains only half a point on each hour change.
    s = s.replace('import classes.BodyParts.Tail;', '''import classes.BodyParts.Tail;
import classes.BodyParts.Arms;
import classes.BodyParts.LowerBody;
import classes.BodyParts.RearBody;''')
    start = s.index('if (player.statusEffectv1(StatusEffects.SlimeCraving) >= 18)')
    end = s.index('if (bodyStats != "")', start)
    s = s[:start] + r'''var remaining:Number = delay * 18 - player.statusEffectv1(StatusEffects.SlimeCraving);
            if (player.rearBody.type != RearBody.METAMORPHIC_GOO || player.arms.type != Arms.GOO || !LowerBody.isGoo(player))
                bodyStats += "<b>黏液渴求：</b>形态已改变，下个整点解除。\n";
            else if (remaining <= 0)
                bodyStats += Han.tr("<b>Slime Craving:</b> Active! You are currently losing strength and speed.  You should find fluids.\n");
            else {
                var ticks:int = Math.ceil(remaining * (player.isSlime() ? 2 : 1));
                var minutesLeft:int = ticks * 60 - time.minutes;
                bodyStats += Han.tr("<b>Slime Stored:</b> ");
                if (minutesLeft >= 60) bodyStats += int(minutesLeft / 60) + " 小时";
                if (minutesLeft % 60) bodyStats += (minutesLeft % 60) + " 分钟";
                bodyStats += Han.tr(" hours until you start losing strength.\n");
            }
        }
        ''' + s[end:]
    return s.replace(r'RuinedTownRebuilt.MousetownPopulation + " (" + RuinedTownRebuilt.MouseTownPopCap + Han.tr(")\n")',
                     r'RuinedTownRebuilt.MousetownPopulation + " / " + RuinedTownRebuilt.MouseTownPopCap + "\n"')


def _stats(s):
    s = _perk_names(s)
    s = _super_perks(s)
    s = _recovery_panel(s)
    s = _body_panel(s)
    # The cave counts recruitment and completed transformations separately.
    # Only the latter contributes to Psionic Empowerment.
    target = r'Mindbreaker.MindBreakerConvertGoal + Han.tr("\n");'
    s = s.replace(target, target + r'''
                if (player.hasPerk(PerkLib.PsionicEmpowerment))
                    campStats += "<b>完成转化：</b>" + Mindbreaker.MindBreakerFullConvert +
                        " 名（灵能强化：智力倍率 +" + (5 * Mindbreaker.MindBreakerFullConvert) + "%）\n";''')
    # The two "General" buttons open different views. "Clear" also names a
    # lotion; here it reselects every filter instead of turning filtering off.
    s = s.replace('addButton(5, "General", displayStats);', 'addButton(5, "属性总览", displayStats);')
    s = s.replace('addButton(7, "NPC\'s", displayStatsNpcs);', 'addButton(7, "人物关系", displayStatsNpcs);')
    s = s.replace('addButtonIfTrue(11, "General", curry(displayStatsAbilities,',
                  'addButtonIfTrue(11, "通用能力", curry(displayStatsAbilities,')
    s = s.replace('addButtonIfTrue(14, "Specials", curry(displayStatsAbilities,',
                  'addButtonIfTrue(14, "特技", curry(displayStatsAbilities,')
    s = s.replace('addButton(4,"Filter",changeFilter, 0)',
                  'addButton(4, filterChoices[0] ? "关闭筛选" : "开启筛选", changeFilter, 0)')
    s = s.replace('addButton(14,"Clear",clearFilter);',
                  'addButton(14, "全部选中", clearFilter).hint("重新选中全部属性和「无属性要求」，保留筛选模式。");')
    s = s.replace('if (filterChoices[0] == 1) perks = perks.filter(filterPerks);',
                  r'''if (filterChoices[0] == 1) {
            perks = perks.filter(filterPerks);
            if (!perks.length) outputText("没有符合筛选条件的特质。请更换筛选项，或选择「全部选中」。\n");
        }''')
    # Match PrimaryStat.value before rounding the result for the sidebar.
    # The core cap does not cap training; a curse can make the last term negative.
    first = s.index('var primaryStats:Array', s.index('private function attributeMenu()'))
    s = s[:first] + r'''outputText("基础值 × 属性倍率 ＋ 训练值 × 训练倍率 ＋ 额外加成。粗体为本次分配的点数。\n\n");
        ''' + s[first:]
    first = s.index('if (stat.core.value < stat.core.max)', first)
    last = s.index('menu();', first)
    s = s[:first] + r'''var core:Number = Math.min(stat.core.max, stat.core.value + tempStats[i]);
            var base:String = String(stat.core.value);
            if (tempStats[i] > 0) base = "(" + base + " + <b>" + tempStats[i] + "</b> → " + core + ")";
            var bonus:Number = stat.bonus.value;
            var value:Number = core * stat.mult.value + stat.train.value * stat.trainMultValue + bonus;
            var total:Number = Math.round(Math.max(stat.min, value));
            var note:String = "";
            if (stat == player.touStat && (player.hasPerk(PerkLib.IcyFlesh) || player.hasPerk(PerkLib.HaltedVitals)))
                note = "（不死状态下体质固定为 1）";
            if (stat == player.intStat && player.statStore.hasBuff("Atavism"))
                note = "（返祖期间智力固定为 1）";
            outputText(base + " × " + StatUtils.percentText(stat.mult.value) + " + " + stat.train.value +
                " × " + StatUtils.percentText(stat.trainMultValue) + (bonus < 0 ? " − " : " + ") + Math.abs(bonus) +
                " → " + (note ? "账面值 " : "") + total + note + (core >= stat.core.max ? "（基础值已满）" : "") + "\n");
        }
        ''' + s[last:]
    s = s.replace('addButton(13, "Reset", resetAttributes);',
                  'addButton(13, "重置", resetAttributes).hint("撤销本次分配，退回尚未确认的全部属性点。");')
    s = s.replace('addButton(14, "Done", finishAttributes);',
                  'addButton(14, "完成", finishAttributes).hint("确认本次加点。尚未使用的属性点会保留。");')
    # The basic job counter includes All-Rounder but not Soul Cultivator.
    s = s.replace(r'player.currentBasicJobs() + Han.tr(" / 13 (11 Jobs + All-Rounder Job and Soul Cultivator)\n")',
                  r'''player.currentBasicJobs() + " / 12（含全才）　魂修：" +
            (player.hasPerk(PerkLib.JobSoulCultivator) ? "已就职" : "未就职") + "\n"''')
    # The fourth slot holds the most recently recorded excess resistance,
    # not another percentage to add to the capped value.
    s = re.sub(r'" \(" \+ (player\.statusEffectv4\(StatusEffects\.DaoOf\w+\)) \+ "%\)"',
               r'"（记录的溢出抗性：" + \1 + "%）"', s)
    s = s.replace('"(+" + vthirst.currentBoost + Han.tr(" to str / spe / int / lib)")',
                  '"（力量、速度、智力、性欲各 +" + vthirst.currentBoost + "）"')
    s = s.replace('String(player.level) + Han.tr("！</b>")', 'String(player.level) + " 级！</b>"')
    # Fast leveling can spend just one XP bar on a stack of negative
    # levels. Report the actual loss removed, not a full recovery up front.
    start = s.index('if (player.negativeLevel > 0', s.index('public function lUFSMM('))
    end = s.index('if (incmax == CoC.instance.levelCap)', start)
    s = s[:start] + 'var beforeDebt:int = player.negativeLevel;\n        ' + s[end:]
    anchor = 'if (settings.lvlUpFast == 1 && !noxpcost) levelUpFastMenu(true);'
    s = s.replace(anchor, anchor + r'''
        if (player.negativeLevel < beforeDebt)
            outputText("\n<b>本次消除了 " + (beforeDebt - player.negativeLevel) + " 级负等级。" +
                (player.negativeLevel > 0 ? "" : "实力已完全恢复！") + "</b>");''')
    # Both recruitment checks compare against WerewolfPackMember. The
    # hellhound threshold is not a cap on the number of hellhounds.
    s = s.replace(r'Han.tr("<b>Female Werewolfs:</b> ") + LunaFollower.WerewolfPackMember + Han.tr("\n")',
                  r'''"<b>女狼人：</b>" + LunaFollower.WerewolfPackMember + " / " +
                    (5 * player.perkv1(IMutationsLib.AlphaHowlIM)) + "\n"''')
    s = s.replace(r'campStats += Han.tr("<b>Hellhounds:</b> ") + LunaFollower.HellhoundPackMember + Han.tr("\n");',
                  r'''{
                var wolfLimit:int = Math.ceil(player.perkv1(IMutationsLib.AlphaHowlIM) *
                    (player.perkv1(IMutationsLib.HellhoundFireBallsIM) >= 4 ? 5 : 2.5));
                campStats += "<b>地狱犬：</b>" + LunaFollower.HellhoundPackMember + "　";
                if (LunaFollower.WerewolfPackMember >= wolfLimit)
                    campStats += "招募暂停：女狼人须少于 " + wolfLimit + " 名。\n";
                else campStats += "战后选择「支配它」：" +
                    (flags[kFLAGS.CERBERUS_PACK_PITY_SYSTEM] > 0 ? "下次必定加入" : "有 50% 的机会加入") + "。\n";
            }''')
    # The parenthesized second value counts feeds, not soul points
    # above cap. After Vacant only feeding on a Hollow advances it.
    begin = s.index('bodyStats += Han.tr("<b>Soul Points:')
    end = s.index('}', begin)
    s = s[:begin] + r'''var hollowTier:int = player.perkv1(PerkLib.ExanimationIII);
            var souls:Number = player.perkv1(PerkLib.ExanimationII);
            var feeds:Number = player.perkv2(PerkLib.ExanimationII);
            var goal:Number = player.hollowFeedSoulPointsCap();
            bodyStats += "<b>灵魂点数：</b>" + souls + " / " + goal + "\n";
            if (player.hasPerk(PerkLib.ExanimationVI)) bodyStats += "<b>虚化阶段：</b>莫里\n";
            else if (player.hasStatusEffect(StatusEffects.DarkSign)) {
                var nextForm:String = ["空虚者", "阿塔克西斯", "冥主", "莫里"][hollowTier];
                var needed:int = [1, 2, 6, 12][hollowTier];
                bodyStats += "<b>进阶至" + nextForm + "：</b>灵魂点数需达到 " + goal + "，" +
                    (hollowTier == 0 ? "战后「噬魂」" : "对虚使用「噬魂」") + feeds + " / " + needed + " 次。\n";
                bodyStats += "吞食面具碎片只补充灵魂点数。进阶后两项进度重新计算。\n";
            } else bodyStats += "<b>本阶段噬魂：</b>" + feeds + " 次\n";
        ''' + s[end:]
    # These checks are made at automatic takeoff. Regular positive-duration
    # flight never reaches v3's upkeep branch; only the attack has an int cost.
    begin = s.index('combatStats += Han.tr("<b>Cost of flying on Flying Sword')
    end = s.index('combatStats += Han.tr("<b>Soulskill Effect Multiplier:', begin)
    s = s[:begin] + r'''if (player.weaponFlyingSwordsName == "nothing") combatStats += "<b>御剑飞行：</b>尚未装备飞剑。\n";
            else {
                combatStats += "<b>自动御剑：</b>开战时至少需要 " + (Math.round(combat.flyingSwordUseCost()*100)/100) + " 点魂力。\n";
                combatStats += "<b>飞剑攻击：</b>每次出击消耗 " + int(combat.flyingSwordAttackCost()) + " 点魂力。\n";
            }
        }
        if (player.hasPerk(PerkLib.GclassHeavenTribulationSurvivor))
            combatStats += "<b>自动魂力飞行：</b>开战时至少需要 " + combat.flyingWithSoulforceCost() + " 点魂力。\n";
        ''' + s[end:]
    # The timed recovery also has hourly contributions. The five-minute
    # line shows only the ordinary short-interval recovery.
    begin = s.index('combatStats += Han.tr("<b>Venom/Web Recharge:')
    end = s.index('\n', begin)
    s = s[:begin] + r'''if (player.canUseVenom()) {
            var venomRate:Number = combat.venomCombatRecharge2();
            combatStats += "<b>基础恢复：</b>战斗中每回合 +" + venomRate +
                "，平时每 5 分钟约 +" + Math.round(venomRate * 0.1) + "。\n" + Han.venomUsage(player) + "\n";
        }''' + s[end:]
    # Perfume ticks hourly; the other medicines use combat counters. Eating
    # ironweed creates the same status as a painkiller.
    begin = s.index('if (player.statusEffectv2(StatusEffects.ArousalPotion) > 0)')
    end = s.index('if (player.hasStatusEffect(StatusEffects.CombatWounds))', begin)
    s = s[:begin] + r'''if (player.hasStatusEffect(StatusEffects.ArousalPotion))
            statEffects += combat.activeHerb(StatusEffects.ArousalPotion) + "\n";
        if (player.hasStatusEffect(StatusEffects.ArmorPotion))
            statEffects += "止痛药／铁草：" + combat.activeHerb(StatusEffects.ArmorPotion) + "\n";
        if (player.hasStatusEffect(StatusEffects.AttackPotion))
            statEffects += "兴奋剂：" + combat.activeHerb(StatusEffects.AttackPotion) + "\n";
        if (player.hasStatusEffect(StatusEffects.TeasePotion))
            statEffects += "人参：" + combat.activeHerb(StatusEffects.TeasePotion) + "\n";
        ''' + s[end:]
    # Hide floating-point residue from stacking temple upgrades and healing
    # wounds. Only the latter can have fractional percentage points.
    s = s.replace('player.statusEffectv2(StatusEffects.BlessingOfDivineMarae)*100',
                  'Math.round(player.statusEffectv2(StatusEffects.BlessingOfDivineMarae) * 100)')
    s = s.replace('player.statusEffectv1(StatusEffects.CombatWounds)*100',
                  'Math.round(player.statusEffectv1(StatusEffects.CombatWounds) * 10000) / 100')
    # The v3 metal timers are keyed by the compact buff tags used by
    # isPresent(), not the spaced English titles shown on the sheet.
    for title in ('Soft Iron Ignot Physical Defense Buff',
                  'Light Bronze Bar Magic Defense And Poison Resistance Buff',
                  'Ebonbloom Alloy Ingot Physical And Magic Defense Buff'):
        s = s.replace("player.buff('" + title + "').getRemainingTicks()",
                      "player.buff('" + title.replace(' ', '') + "').getRemainingTicks()")
    s = s.replace(' + (player.statPoints == 1 ? "" : Han.tr("s"))', '')
    s = s.replace("+rank+\")'.\"", '+rank+" 阶。"')
    s = s.replace(' + Han.tr(" attribute point")', ' + " 点属性点"')
    s = s.replace(r'" [font-green]Lover+[/font]\n";', r'Han.tr(" [font-green]Lover+[/font]\n","playerui");')
    s = s.replace('+ bowSkillGrade +', '+ Han.tr(bowSkillGrade,"playerui") +')
    s = s.replace('"+npcName+" lvl:</b> "', '"+npcName+" 等级：</b> "')
    s = s.replace('curLevel == maxLevel ? " (MAX)', 'curLevel == maxLevel ? "（已满）')
    s = s.replace('desc + ":  " + level', 'desc + "：" + level')
    s = s.replace(r'rval += " (Exp: "', 'rval += "（经验："')
    s = s.replace(r'CombatExpToLevelUp(level, subtype) + ")\n" : "MAX)\n"',
                  r'CombatExpToLevelUp(level, subtype) + "）\n" : "已满）\n"')
    s = s.replace(r'rval += "\t<i>(Effects: +" + level + "% damage"',
                  r'rval += "\t<i>（伤害 +" + level + "%"')
    s = s.replace('rval += ", +"', 'rval += "，命中率 +"').replace('"% accuracy"', '"%"')
    s = s.replace(r'rval += ")</i>\n"', r'rval += "）</i>\n"')
    # The tease multiplier already includes 1.00. The tooltips describe
    # only the bonus. Three gathering skills compare XP with >, not >=.
    s = s.replace(r'Han.tr("\t<i>(Effects: +") + combat.teases.masteryBonusDamageTease() * 100 + Han.tr("% damage)</i>\n")',
                  r'''"<i>挑逗伤害 +" + Math.round((combat.teases.masteryBonusDamageTease() - 1) * 100) +
            "%（每级 +" + (player.hasPerk(PerkLib.JobSeducer) ? 3 : 2) + "%）</i>\n"''')
    s = s.replace('if (player.miningLevel < player.maxMiningLevel())',
                  r'''masteryStats += "<b>生活技能</b>\n采矿、农耕和草药学的经验需超过所列数值才会升级，炼金术则达到即可。\n";
        if (player.miningLevel < player.maxMiningLevel())''')
    s = s.replace('var masteryStats:String = "";',
                  r'''var masteryStats:String = "<b>战斗精通</b>\n基础上限为角色等级 +10，最高 100 级。习得对应的精通特质（Su）后，该类上限再提高 50 级。\n\n";''')
    s = re.sub(r'(masteryStats \+= [^\n]+) \+ Han\.tr\("\)\\n"\);', r'\1 + "）\\n";', s)
    s = s.replace('StatUtils.nameOfStat(stat.statName)+": "', 'StatUtils.nameOfStat(stat.statName)+"："')
    s = s.replace(
        r'Han.tr("</b> left to spend.\n\n")', r'"</b> 点属性点可分配。\n\n"')
    s = s.replace('"You already have this super perk."', 'Han.tr("You already have this super perk.","playerui")')
    # These two sections build a single string outside outputText.
    s = re.sub(r'(\b(?:pregnancies|possible(?:Butt)?Pregs) \+= )("(?!Marble\\n)[^"\n]*[a-zA-Z][^"\n]*")',
               r'\1Han.tr(\2,"playerui")', s)
    s = re.sub(r'(\+ player\.)((?:pregnancy2?|buttPregnancy)TypeText)(?=\s*\+)',
               r'+ (player.\2=="Marble" ? "Marble" : Han.tr(player.\2,"playerui"))', s)
    first = s.index('var possiblePCPregs:String')
    last = s.index('statsMenu(8);', first)
    block = s[first:last]
    block = re.sub(r'(?m)^(\s*(?:var possiblePC(?:Butt)?Pregs:String = )?)("[^\n"]+")',
                   r'\1Han.tr(\2,"playerui")', block)
    return s[:first] + block + s[last:]


def _magic_options(s):
    anchor = 'public function spellOptions():void {'
    helper = Path(__file__).with_name('SpellOptionsText.asinc').read_text('utf-8')
    s = s.replace(anchor, helper + '\n    ' + anchor)
    begin = s.index('outputText(', s.index(anchor))
    end = s.index('addButton(14, "Back", magicOption);', begin)
    # Keep the original array, order, flag values and callbacks. Only
    # known spells have buttons, even if they cannot be cast right now.
    s = s[:begin] + r'''outputText(automaticSpellIntro());
            for each (var autoItem:Array in autocasts) {
                if (player.hasStatusEffect(autoItem[2]))
                    automaticSpellLine(autoItem[1], Han.tr(autoItem[0],"playerui"), btn++, toggleFlagMagic);
            }
            if (btn == 0) outputText("\n\n还没学会可自动施放的增益法术。");
            outputText("\n\n");
        }
        if (player.hasPerk(PerkLib.FortressOfIntellect)) {
            var focus:Boolean = player.hasStatusEffect(StatusEffects.FortressOfIntellect);
            outputText("<b>智识堡垒</b>　" + (focus ? "开启。神力提高智力和体质。" : "关闭。神力提高力量和体质。"));
            addButton(btn++, "智识堡垒", toggleFortressOfIntelect).hint(focus ?
                "关闭后，「神力」重新强化力量和体质。" :
                "开启后，「神力」改为强化智力和体质。智力加成是原力量加成的 1.25 倍。");
        }
        ''' + s[end:]
    s = s.replace('addButton(2, "Spells Opt",spellOptions);',
                  '''addButton(2, player.hasPerk(PerkLib.Autocast) ? "自动施法" : "智识堡垒", spellOptions)
                .hint(player.hasPerk(PerkLib.Autocast) ? "逐项设置开战时自动施放的法术，查看欲望要求和启动费用。" :
                    "切换「神力」强化的属性。");''')
    s = s.replace(r'outputText(Han.tr("<b>You can adjust your spell autocast settings.</b>\n","perk"));',
                  r'''outputText(player.hasPerk(PerkLib.Autocast) ? "<b>设置开战时自动施放的法术。</b>\n" :
                    "<b>设置智识堡垒，切换「神力」强化的属性。</b>\n");''')
    s = s.replace(r'outputText(Han.tr("Set if you will be sacrificing blood to empower your magic or not.\n\n","perk"));',
                  r'''outputText("开启后基础施法倍率 ×3，每次施法额外扣除生命上限的 10%（目前约 " +
                    Math.round(player.maxHP() * 0.1) + " 点）。开战自动施法和战斗中自动续放也按次数扣除。\n");''')
    s = s.replace(r'outputText(Han.tr("Set if you will be using blood instead of mana to fuel your magic.\n\n","perk"));',
                  r'''outputText("允许以生命值代替法力。黑暗仪式的额外消耗另计。\n");
                if (player.hasPerk(PerkLib.BloodMage))
                    outputText("你还有常驻的「血法师」特质，关闭此开关后，支持血魔法的法术仍会消耗生命。\n");''')
    s = s.replace(r'outputText(Han.tr("Set if you will be using blood instead of soulforce to fuel your soulskills.\n\n","perk"));',
                  r'''outputText("能用鲜血驱动的魂技改为承受物理伤害，其他魂技仍消耗魂力。\n");
                if (player.perkv1(IMutationsLib.EctoplasmicEssenceIM) >= 4)
                    outputText("灵质精华达到四阶，部分魂技还会额外扣除与魂力消耗等量的生命。\n");''')
    s = s.replace(r'outputText(Han.tr("Set if you will be using soulforce to empower your magic or not.\n\n","perk"));',
                  r'''var undeadTier:int = player.perkv1(IMutationsLib.UndeadMetabolismIM);
        var upkeep:int = Math.round(player.maxSoulforce() * 0.05);
        var boost:int = undeadTier >= 2 ? (1 + undeadTier) * 2 : 2;
        outputText("<b>燃魂</b>\n血、灰、白、黑、绿五系法术的威力倍率 ×" + boost + "。");
        if (undeadTier >= 2) outputText("已计入「亡灵代谢」第 " + undeadTier + " 阶的强化。");
        outputText("\n战斗中每回合消耗魂力上限的 5%（目前 " + upkeep + " 点），不施法也会消耗。" +
            "结算时魂力不足则自动关闭。\n当前魂力：" + Math.floor(player.soulforce) + "。\n\n");''')
    for name, action in (('仪式', 'darkRitual'), ('血法', 'bloodMage'), ('血修', 'bloodCultivator'),
                         ('燃魂', 'soulburn'), ('毒术', 'venomancy')):
        for state, verb in (('On', '开启'), ('Off', '关闭')):
            s = s.replace(f'"{state}", {action}Option{state})', f'"{verb}{name}", {action}Option{state})')
    return s


def _wisp_options(s):
    start = s.index('outputText(', s.index('public function wotwBehaviourOptions()'))
    end = s.index('addButton(14, "Back", minionOptions);', start)
    # Simplified pre-turn honours command mode, but skips the manual
    # prompt in attack mode. Keep the saved mode visible in both cases.
    return s[:start] + r'''var mode:int = flags[kFLAGS.WILL_O_THE_WISP];
        var simple:Boolean = player.hasStatusEffect(StatusEffects.SimplifiedNonPCTurn);
        var aura:Number = Math.round(combat.wispAmplification() * 10000) / 100;
        var attack:String = "在你行动前发动魔法攻击，威力受智力、智慧和法术威力影响。";
        if (player.hasPerk(PerkLib.BurningSpirits)) attack += "「燃烧之灵」会追加火焰攻击，受智力和魂技威力影响。";
        var command:String = "鬼火精灵不亲自攻击，为元素、魔像、骷髅等仆从提供指挥光环。" +
            "按当前特质，受益招式的伤害倍率增加 " + aura + " 个百分点。";
        var prompt:String = simple ? "回合前简化已开启，手动攻击也会自动执行。若要逐次确认，请在「特质与选项」关闭简化。" :
            "每回合询问是否攻击，可跳过当次行动。";
        outputText("<b>鬼火精灵　" + (mode == 2 ? "指挥" : mode == 1 ? "手动攻击" : "自动攻击") + "</b>\n");
        if (mode == 1) outputText(prompt + "\n");
        outputText(mode == 2 ? command : attack);
        if (mode != 0) addButton(10, "自动攻击", WOTWAttacking, 0).hint("每回合直接出击，无需确认。\n" + attack);
        if (mode != 1) addButton(11, "手动攻击", WOTWAttacking, 1).hint(prompt + "\n" + attack);
        if (mode != 2) addButton(12, "指挥", WOTWAttacking, 2).hint(command);
        ''' + s[end:]


def _perks(s):
    s = _perk_names(s)
    s = s.replace('addButton(0,"Prev",perkDatabase,', 'addButton(0,"上一页",perkDatabase,')
    s = s.replace('addButton(1,"Next",perkDatabase,', 'addButton(1,"下一页",perkDatabase,')
    s = s.replace('addButtonDisabled(0,"Prev");', 'addButtonDisabled(0,"上一页");')
    s = s.replace('addButtonDisabled(1,"Next");', 'addButtonDisabled(1,"下一页");')
    # The last page can lead to an empty slice. Give it an end-of-list
    # caption rather than a backwards range (e.g. 151–150 / 150).
    s = s.replace('displayHeader(Han.tr("All Perks (","perk")',
                  'displayHeader(!perks.length ? "特质列表已结束（共 " + allPerks.length + " 项）" : Han.tr("All Perks (","perk")')
    s = s.replace(r'perkName+Han.tr(": \n","perk")+desc+reqs', r'perkName+"：\n"+desc+reqs')
    s = s.replace('Han.tr(ptype.name(),"perk")+Han.tr("</b>[/font]: ","perk")',
                  '(pclass ? pclass.displayPerkName : Han.tr(ptype.name(),"perk"))+"</b>[/font]："')
    # Condensed view previously discarded the rank but kept its effect.
    title = 'outputText(Han.tr("<b>","perk") + Han.tr(pPerk.name(),"perk") + Han.tr(":</b> ","perk"));'
    selected = 'var pclass:PerkClass = player.getPerk(pPerk);'
    s = re.sub(re.escape(title) + r'(\s*try\s*\{\s*)' + re.escape(selected),
               lambda m: selected + '\n                outputText("<b>" + '
               '(pclass ? pclass.displayPerkName : Han.tr(pPerk.name(),"perk")) + "：</b>");' + m[1], s)
    s = s.replace('addButton(4, "Soul Fist", toggleSoulFist);',
                  '''addButton(4, "Soul Fist", toggleSoulFist)
                .hint("开启后，战斗中每回合消耗 " + Math.round(Math.sqrt(player.maxSoulforce() * 0.01)) +
                    " 点魂力。连击不会额外扣除魂力。");''')
    # applyAutocast2 checks the two techniques separately, in this order.
    start = s.index('outputText(', s.index('player.perkv1(IMutationsLib.SalamanderAdrenalGlandsIM) >= 3', s.index('public function meleeOptions()')))
    end = s.index('if (player.hasPerk(PerkLib.Berzerker))', start)
    s = s[:start] + r'''var autoFury:int = flags[kFLAGS.ZERKER_COMBAT_MODE];
            outputText("\n\n<b>开战时自动施放</b>");
            if (player.hasPerk(PerkLib.Berzerker)) outputText("\n狂暴：" + (getBit(autoFury,0) ? "自动" : "手动"));
            if (player.hasPerk(PerkLib.Lustzerker)) outputText("\n欲狂：" + (getBit(autoFury,1) ? "自动" : "手动"));
            if (!player.hasPerk(PerkLib.EndlessRage)) {
                outputText("\n先判定狂暴，再判定欲狂。每项都要至少 50 点怒气。通常每发动一项就消耗 50 点。");
                if (player.checkTempestTrance()) outputText("「风暴冥想」会免除消耗，但仍检查怒气。");
            } else if (player.hasPerk(PerkLib.SubzeroLustfulFury)) {
                var hpEach:Number = Math.round(player.maxOverHP() * combat.mspecials.berzerkerandlustzerkerHPdrain());
                outputText("\n「无尽狂怒」与「极寒欲怒」让每项直接从二阶开始。自动发动不扣起手怒气，" +
                    "但每项扣除超额生命上限的 25%（按当前上限为 " + hpEach + " 点）。");
                if (autoFury == 3) outputText("两项都开时共扣 " + (2*hpEach) + " 点生命。");
            } else outputText("\n「无尽狂怒」免除自动发动时的怒气消耗。");
            if (player.hasPerk(PerkLib.EndlessRage))
                outputText("\n每回合按阶位扣除怒气。怒气不足时不扣，状态保留；「风暴冥想」生效时会解除状态。");
            ''' + s[end:]
    for key, label, hint in [('CRINOS_SHAPE', '战狼形态', 'crinosHint(true)'),
                            ('ASURA_FORM', '阿修罗形态', 'asuraHint(true)'),
                            ('WARRIORS_RAGE', '战士之怒', 'warriorRageHint(true)'),
                            ('TYRANT_STATE', '霸主状态', 'tyrantHint()')]:
        flag = f'flags[kFLAGS.{key}_COMBAT_MODE]'
        automatic = '"开战时自动发动"'
        if key == 'ASURA_FORM':
            automatic = '(flags[kFLAGS.CRINOS_SHAPE_COMBAT_MODE] ? "自动（已被战狼形态覆盖）" : "开战时自动发动")'
        pattern = (r'outputText\(Han\.tr\("\\n\\nYou can choose between starting fight with [^\n]+;\s*'
                   r'outputText\([^\n]+' + re.escape(flag) + r'[^\n]+;')
        line = f'outputText("\\n\\n{label}：<b>" + ({flag} ? {automatic} : "手动发动") + "</b>");'
        s = re.sub(pattern, lambda _: line, s)
        button = 'curry(toggleFlagMelee, kFLAGS.' + key + '_COMBAT_MODE))'
        s = s.replace(button + ';', button + '.hint(combat.' + hint + ');')
    s = s.replace('bd.add("Arouse", curry(toggleFlagRanged,', 'bd.add("催情箭", curry(toggleFlagRanged,')
    # The original prints an empty label before choosing Active/Inactive.
    start = s.index('var poison:String = "";', s.index('function golemsskeletonsbehaviourOptions('))
    end = s.index('if (player.statusEffectv4(StatusEffects.GolemUpgrades1) == 2) addButton', start)
    s = s[:start] + r'''outputText("<b>淬毒武装：</b>" +
                (player.statusEffectv4(StatusEffects.GolemUpgrades1) == 2 ? "已启用" : "未启用") + "\n\n");
            ''' + s[end:]
    s = s.replace('"Inactivate", golemsElementaryWeaponMode, 1);',
                  '"停用元素", golemsElementaryWeaponMode, 1).hint("改回物理攻击，不再为元素武装额外消耗法力。");')
    s = s.replace('"Inactivate", golemsPoisonedWeaponMode, 1);',
                  '"停用淬毒", golemsPoisonedWeaponMode, 1).hint("取消淬毒武装的额外法力消耗。");')
    s = s.replace('"Activate", golemsPoisonedWeaponMode, 2);',
                  '"启用淬毒", golemsPoisonedWeaponMode, 2).hint("启用后派遣魔像会额外消耗法力，当前版本的攻击不会附加毒伤。");')
    for element in ('Fire', 'Ice', 'Lightning', 'Darkness'):
        s = re.sub(r'(addButton\(\d+, "' + element + r'", golemsElementaryWeaponMode, \d\));',
                   r'\1.hint("切换魔像的攻击属性。派遣时额外消耗法力。");', s)
    for element in ('Poison', 'Corruption'):
        s = s.replace('"' + element + '", attackingElementalType,',
                      'Han.tr("' + element + '","combat"), attackingElementalType,')
        s = s.replace('outputText(Han.tr("' + element + '","perk"));',
                      'outputText(Han.tr("' + element + '","combat"));')
    # autoFlyFlagSetup reads an uninitialized local in the header. Use the
    # actual flag to display the selected method; the callback still owns it.
    s = s.replace('switch(autoFlyingFlag) {', 'switch(flags[kFLAGS.AUTO_FLIGHT]) {')
    s = re.sub(r'(addButton\(\d+, "[^"]+", autoFlyingType,(\d)\));',
               r'\1.hint(combat.flightHint(\2, true));', s)
    s = s.replace('addButton(0, "Lift Off", autoFlyFlagSetup);',
                  'addButton(0, "Lift Off", autoFlyFlagSetup).hint(combat.flightHint(autoFlyingFlag, true));')
    start = s.index('private function autoFlyFlagSetup():void')
    end = s.index('addButton(14, "Back", MiscOption);', start)
    s = s[:end] + r'''if (autoGallopingFlag > 0) outputText("\n请先返回「其他设置」，关闭「疾驰」，再选择飞行方式。");
        else outputText("\n" + combat.flightHint(autoFlyingFlag, true));
        ''' + s[end:]
    s = s.replace('player.perksCountForMergedOnes() + ")"', 'player.perksCountForMergedOnes() + "）"')
    s = s.replace('allPerks.length+")"', 'allPerks.length+"）"')
    s = s.replace('player.corruptionTolerance + ")"', 'player.corruptionTolerance + "）"')
    s = s.replace('? "Yes" : "No"', '? "是" : "否"')
    s = s.replace('continued ? " (continued)"', 'continued ? "（续）"')
    s = s.replace('button(1).show("Menu", newPerkMenu)', 'button(1).show(Han.tr("Menu","playerui"), newPerkMenu)')
    s = re.sub(r'outputText\((pclass\?p(?:type|Perk)\.desc\(pclass\):p(?:type|Perk)\.longDesc)\)',
               r'outputText(Han.tr(\1,"perk"))', s)
    s = s.replace('outputText(temp.perkName +', 'outputText(temp.displayPerkName +')
    s = s.replace('IMutationPerkType.Slots[slot].name', 'Han.tr(IMutationPerkType.Slots[slot].name,"perk")')
    # Multi-attack options use an English number array both in text and
    # in labels; keep the existing zero-based argument to setFlag.
    s = re.sub(r'NUMBER_WORDS_(?:CAPITAL|NORMAL)\[(\w+ \+ 1)\]', r'String(\1)', s)
    s = s.replace('? "twice" :', '? "两次" :').replace('+ " times"', '+ " 次"')
    # AUTO_FLIGHT 2 means jetpack, 5 means riding a sword. Once in
    # combat only the current Flying status determines the hit count.
    start = s.index('outputText(', s.index('public function flyingSwordBehaviourOptions()'))
    end = s.index('addButton(10, "Disable", toggleFlag, flyingSwordBehaviourOptions', start)
    s = s[:start] + r'''outputText("<b>先攻·飞剑：" + (flags[kFLAGS.FLYING_SWORD] == 1 ? "开启" : "关闭") + "</b>");
        outputText("\n每回合轮到你时，若飞剑可以出击，就先自动攻击一次，再由你行动。关闭后仍能手动出剑。");
        if (player.weaponFlyingSwordsName == "nothing") outputText("\n\n还没装备飞剑。");
        else {
            var blades:int = player.weaponFlyingSwordsCount;
            var riding:Boolean = CoC.instance.inCombat
                ? player.hasStatusEffect(StatusEffects.Flying) && player.statusEffectv2(StatusEffects.Flying) == 1
                : flags[kFLAGS.AUTO_FLIGHT] == 5 && player.soulforce >= combat.flyingSwordUseCost();
            outputText("\n\n" + Han.tr(player.weaponFlyingSwordsName,"item") + "　共 " + blades +
                " 把。每次出击消耗 " + int(combat.flyingSwordAttackCost()) + " 点魂力。");
            if (riding) outputText("\n" + (CoC.instance.inCombat ? "正在御剑飞行。" : "按当前设置与魂力，开战后会御剑飞行。") +
                (blades > 1 ? "剩下 " + (blades-1) + " 把可以出击，消耗不减。" : "只有一把飞剑，落地后才能用它攻击。"));
        }
        ''' + s[end:]
    s = _magic_options(s)
    s = _wisp_options(s)
    s = re.sub(r'elementalArr\[flags\[kFLAGS\.ELEMENTAL_(?:MELEE|ARROWS)\]\]\[\d\]|scItem\[1\]',
               r'Han.tr(\g<0>,"playerui")', s)
    s = s.replace('"You don\'t possess the knowledge of the required spell ("', '"你还没学会所需法术（"')
    s = s.replace('Han.tr(scItem[1],"playerui") + ")."', 'Han.tr(scItem[1],"playerui") + "）。"')
    # joined_output has already covered the continued flag conditionals.
    # Re-wrapping those literals would also translate the "perk" scope key.
    s = re.sub(r'("Sort by [^"]+")', r'Han.tr(\1,"playerui")', s)
    return s


def _descriptions(c, addhan):
    # Subclasses compute descriptions piece by piece. PerkType's getters
    # can't translate a completed description once the numbers are inserted.
    # Restrict this pass to desc/mDesc, never name(), pReqs() or constructor IDs.
    method = re.compile(
        r'^\s*override public function (?:mDesc|desc)\b[\s\S]*?'
        r'(?=^[ \t]*(?:(?:override )?(?:private|protected|public|internal) |\}\s*\Z))', re.M)
    punctuation = {'"."': '"。"', '"%."': '"%。"', '"%. "': '"%。"',
                   '"0."': '"0。"', '", "': '"，"'}

    def part(m):
        token = m[0]
        if token[0] == '/' or not re.search('[a-zA-Z]', token):
            return punctuation.get(token, token)
        if token == '"s"':
            return '""'
        if m.string[:m.start()].endswith('Han.tr('):
            return token
        return 'Han.tr('+token+',"perk")'

    for folder in ('Perks', 'IMutations'):
        for path in (c / 'classes' / folder).glob('*.as'):
            source = path.read_text('utf-8-sig')
            projected = method.sub(lambda m: lexer.sub(part, m[0]), source)
            if path.stem == 'StarSphereMasteryPerk':
                a = projected.index('if (!player || !params)')
                b = projected.index('\n', projected.index('return Han.tr("Regenerate ', a))
                projected = projected[:a] + '''if (!player || !params) return Han.tr(_desc,"perk");
            var n:int = params.value1;
            var advanced:Boolean = player.perkv1(IMutationsLib.KitsuneParathyroidGlandsIM) >= 3;
            return "当前 " + n + " / " + (advanced ? 20 : 10) + " 阶。狐火伤害倍率 +" + (n*5/100) +
                "。战斗中每回合基础耐力恢复 +" + n +
                (advanced ? "，魂力恢复 +" + (n*4) + "，法力恢复 +" + (n*3) : "") +
                "。可在妖狐神社供奉宝石升阶。";''' + projected[b:]
            if projected != source:
                addhan(path, projected)


def _ranked_descriptions(patch):
    # These four classes share the same English placeholder when a menu
    # requests the description before it has a PerkClass. Keep the actual
    # IDs and names intact, including those used to load older saves.
    for name, summary in (
        ('ELFElvenSpearDancingFlurry', '精灵持矛时能发动额外攻击，习得「精灵战法」还可提高伤害。'),
        ('SoulDrinkerPerk', '以「吸血之咬」吸血，目标未被咬倒时，六项主要属性的倍率各增加 1 个百分点。'),
        ('MindBreakerBrain', '强化「心灵穿刺」和「镜像」，提高「熔解心智」可积累的智力加成上限。'),
        ('OneWithTheForest', '木精灵的集体灵魂越强，你的六项主要属性和绿魔法也就越强。'),
    ):
        patch('classes/Perks/' + name + '.as', ('"NOT RELEVANT TEXT"', '"' + summary + '"'))
    # ElfSistersBonus updates the six buffs in five-point steps. Green
    # magic uses the separately stored second value, not half of (rank-5).
    patch('classes/Perks/OneWithTheForest.as',
          ('import classes.PerkLib;', 'import classes.PerkLib;\nimport classes.Scenes.Places.WoodElves;'),
          ('+(params.value1 >= 10?', ''' + Math.round(100 * player.buff("Elf Sisters").getValueOfStatBuff("int.mult")) + "%。" +
                (params.value2 > 0 ? '''),
          ('Math.round((params.value1-5)*0.5)', '(5 * params.value2)'),
          ('+params.value1+"";', '+ (WoodElves.ConvertedSisters + WoodElves.ConvertedHerms) + " 名。";'))
    # MagicSpecials.mindThrust applies a base half-step as well as rank.
    patch('classes/Perks/MindBreakerBrain.as',
          (' + params.value1 * 50 + ', ' + (params.value1 + 1) * 50 + '))


def _jojo_descriptions(patch):
    # v3 uses one "disabled" message for three different checks. Camp recovery
    # is unconditional; combat checks playerCorruption(), which adds 100 to cor.
    checks = {
        'ControlledBreath': (30, r'''return text + (player.playerCorruption() < 60 + player.corruptionTolerance
                ? " 当前两项加成都已生效。" : " 当前仅基础疲劳恢复加成生效。");'''),
        'CleansingPalm': (10, r'''return text + (player.cor < 10 + player.corruptionTolerance
                ? "" : " 暂时无法使用，腐化值须低于 " + (10 + player.corruptionTolerance) + "。");'''),
        'Enlightened': (10, r'''var meditation:String = player.cor <= 10 + player.corruptionTolerance
                ? " 当前可凭「悟道」冥想。" : " 当前不能凭「悟道」冥想，今生或前世的信徒出身另算。";
            return text + meditation + (player.cor < player.corruptionTolerance - 80
                ? " 白魔法的欲望限制已放宽。" : " 腐化值低于（腐化耐受 − 80）时，白魔法的欲望限制会放宽。");'''),
    }
    for name, (threshold, detail) in checks.items():
        old = ('if (!player || !params) return _desc;\n\t\t\t'
               f'if (CoC.instance.player.cor >= ({threshold} + CoC.instance.player.corruptionTolerance)) '
               'return Han.tr("<b>DISABLED</b> - Corruption too high!","perk");\n\t\t\telse return super.desc(params);')
        patch('classes/Perks/' + name + 'Perk.as',
              (old, 'var text:String = super.desc(params);\n'
                    '            if (!player || !params) return text;\n            ' + detail))


def _item_tooltips(c, addhan):
    # Useable and Consumable append type, quality and value to a base
    # description. A few special items replace the base in the getter.
    getter = re.compile(
        r'^\s*override public function get description\(\):String\s*\{[\s\S]*?'
        r'(?=^[ \t]*(?:(?:override )?(?:private|protected|public|internal) |\}\s*\Z))', re.M)

    def description(m):
        body = m[0].replace('var desc:String = _description;', 'var desc:String = Han.tr(_description,"item");')
        body = body.replace('Han.tr("Spear","item")', 'Han.tr("Spear","playerui")')
        body = body.replace('game.player.buttDescript()', 'Han.tr(game.player.buttDescript())')
        body = body.replace('SceneLib.emberScene.emberMF("his", "her")', 'SceneLib.emberScene.emberMF("他", "她")')
        def part(token):
            value = token[0]
            # "Human-tier ..." Aether shapes and item category tests are
            # strings too. Never wrap a comparison or an indexOf argument.
            if not value.startswith('"') or ' ' not in value:
                return value
            before = body[max(0, token.start()-16):token.start()]
            if re.search(r'(?:[=!]=|\w+\(|\[)\s*$', before):
                return value
            return 'Han.tr('+value+',"item")'
        return lexer.sub(part, body)

    for path in (c / 'classes/Items').rglob('*.as'):
        source = path.read_text('utf-8-sig')
        if 'get description()' not in source:
            continue
        projected = getter.sub(description, source)
        if projected != source:
            addhan(path, projected)


def _sidebar(c, addhan):
    # Stat IDs are also used by mouse listeners; only change the text fields.
    views = c / "coc/view"
    # The modern panel uses the same compact format for the narrow attribute
    # row and resource caps as the original two-column view. Truncate rather
    # than rounding up across a threshold, and keep the sign below 10,000.
    p = views / "StatBar.as"
    s = p.read_text("utf-8-sig")
    start = s.index('public static function shortHandNumber(')
    end = s.index('public function get rawValue()', start)
    s = s[:start] + '''private static const NUMBER_UNITS:Array = ["", "万", "亿", "万亿", "京"];
    public static function shortHandNumber(num:Number):String {
        if (isNaN(num)) return "—";
        if (Math.abs(num) >= Number.MAX_VALUE) return num < 0 ? "−∞" : "∞";
        num = Math.round(num);
        var amount:Number = Math.abs(num);
        if (amount < 10000) return String(num);
        if (amount >= 1e20) return num.toExponential(2);
        var digits:String = String(amount);
        var group:int = int((digits.length - 1) / 4);
        var point:int = digits.length - group * 4;
        var fraction:String = digits.substring(point, Math.max(point, 3)).replace(/0+$/, "");
        return (num < 0 ? "-" : "") + digits.substr(0, point) +
            (fraction ? "." + fraction : "") + NUMBER_UNITS[group];
    }
    ''' + s[end:]
    addhan(p, s)

    p = views / "ResourceStatsView.as"
    s = re.sub(r"(text:)('(?:Str|Tou|Spe|Int|Wis|Lib|Sen|Cor)')",
               r'\1Han.tr(\2,"playerui")', p.read_text("utf-8-sig"))
    addhan(p, s)

    p = views / "NewStatsView.as"
    s = p.read_text("utf-8-sig")
    s = re.sub(r'subtitleLabel\.htmlText = .*?\+levelText\+" "\+',
               'subtitleLabel.htmlText = levelText+" 级　"+', s)
    addhan(p, s)

    p = views / "StatsView.as"
    s = p.read_text("utf-8-sig")
    s = s.replace("corner.xpBar.valueText = Han.tr('MAX');", "corner.xpBar.valueText = '已满';")
    s = s.replace('ampm = hours < 12 ? "am" : "pm";', 'ampm = hours < 12 ? "上午" : "下午";')
    s = s.replace('+ hrs + ":" + minutesDisplay + ampm;', '+ ampm + hrs + ":" + minutesDisplay;')
    s = s.replace('", NG: "+ CoC.instance.flags', '"，周目："+ CoC.instance.flags')
    # The character getters can override the stored stat during Atavism or
    # undeath. Show the same effective value as the bar, without abbreviating.
    s = s.replace('var s:String = "Core: "+',
                  r'''var current:Number = statname == "int" ? player.inte : statname == "tou" ? player.tou : primStat.value;
                    var s:String = "当前：" + Utils.formatNumber(Math.round(current)) + "\n基础：" + ''')
    s = s.replace('s += "Training: "+', 's += "训练："+')
    s = s.replace('if (statname == "tou" && (player.hasPerk(PerkLib.IcyFlesh)',
                  r'''if (statname == "int" && player.statStore.hasBuff("Atavism")) {
                        s += "\n返祖期间智力固定为 1。";
                    } else if (statname == "tou" && (player.hasPerk(PerkLib.IcyFlesh)''')
    s = s.replace('primStat.core.max+". ";', r'primStat.core.max+"\n";')
    s = s.replace('primStat.train.max+". ";', 'primStat.train.max;')
    s = s.replace('? "Lust: " +', '? "欲望：" +')
    # The two layouts put opposite quantities on the same bar. Match the
    # visible number first; the allowance beyond maxFatigue is separate.
    first = s.index('text = Han.tr("Fatigue: ")')
    last = s.index('\n', first)
    s = s[:first] + r'''var modern:Boolean = CoC.instance.mainView.statsView.useNewStatsView;
                    var limit:Number = player.maxFatigue();
                    var stamina:String = "耐力：" + Utils.formatNumber(Math.round(limit-player.fatigue)) + " / " + Utils.formatNumber(limit);
                    var spent:String = "疲劳：" + Utils.formatNumber(Math.round(player.fatigue)) + " / " + Utils.formatNumber(limit);
                    text = modern ? stamina+"\n"+spent : spent+"\n"+stamina;
                    var overLimit:Number = player.maxOverFatigue();
                    if (overLimit > limit) text += "\n计入额外上限，还能承受 " +
                        Utils.formatNumber(Math.max(0, Math.floor(overLimit-player.fatigue))) + " 点疲劳。";''' + s[last:]
    s = s.replace('showForElement(bar,"Fatigue",text);', 'showForElement(bar,modern ? "耐力" : "疲劳",text);')
    s = s.replace("Utils.formatNumber(Math.floor(player.cor)) + '/100';",
                  r'Utils.formatNumber(Math.floor(player.cor)) + "\n腐化耐受：" + player.corruptionTolerance;')
    s = s.replace('} else if (statname == "hunger") {', r'''} else if (statname == "venom") {
                    if (!bar) return;
                    text = "共用储量：" + Utils.formatNumber(Math.floor(player.tailVenom)) + " / " +
                        Utils.formatNumber(player.maxVenom()) + "\n" + Han.venomUsage(player);
                    CoC.instance.mainView.toolTipView.showForElement(bar,"毒液／蛛丝",text);
                } else if (statname == "hunger") {''')
    s = re.sub(r'(\bs \+= )("\\nYou are currently in a state of undeath[^"]+")',
               r'\1Han.tr(\2,"playerui")', s)
    addhan(p, s)


def _event_messages(s):
    # These gains concatenate different fragments according to the body.
    # Resolve the individual clauses before gainOrLosePerk sees the result.
    for key in ('AquaticAffinity', 'BullStrength'):
        start = s.index('player.gainOrLosePerk(PerkLib.' + key + ',')
        end = s.index(' || needNext;', start)
        block = lexer.sub(lambda m: 'Han.tr(' + m[0] + ')' if m[0].startswith('"') and len(m[0]) > 2 else m[0],
                          s[start:end])
        s = s[:start] + block + s[end:]
    # The awarder already prints the perk description after the message.
    s = s.replace('forest. "+PerkLib.QueenOfTheFairies.desc()', 'forest. "')
    placeholder = '"Information Noona informs: Go yell for Lia on missing text here."'
    for key, gained, lost in (
        ('Icerunner', '哪怕脚下积雪没膝，你也能稳稳踏过去。', '积雪又会拖慢你的脚步了。'),
        ('Skywalk', '你试着向前一跃，蹄下的空气竟像实地一样托住了你。', '你再也无法踏着空气奔跑了。'),
    ):
        start = s.index('player.gainOrLosePerk(PerkLib.' + key + ',')
        end = s.index(' || needNext;', start)
        s = s[:start] + s[start:end].replace(placeholder + ', ' + placeholder,
                                             f'"{gained}", "{lost}"') + s[end:]
    # The dream dialogue composes pronouns before outputText runs. Only
    # local display variables are involved, not the player's gender or race.
    s = s.replace(' + textA + Han.tr(" seeds")', ' + Han.tr(textA) + "的精液"')
    s = re.sub(r'\b((?:gender|nunCleric|sheHe|SheHe|herhis|herhim|daughterSon)\s*=\s*)'
               r'("(?:sister|brother|nun|cleric|[Hh]e|[Ss]he|her|his|him|daughter|son)")',
               r'\1Han.tr(\2)', s)
    # The perk awarder receives a complete string. Translate its equipment
    # clauses before they are joined, without touching the weapon type tests.
    s = s.replace('+player.armorName+Han.tr(" and thus you put', '+Han.armor(player.armorName)+Han.tr(" and thus you put')
    s = s.replace(' + player.skinColor + Han.tr(" skin is now', ' + Han.color(player.skinColor) + Han.tr(" skin is now')
    s = s.replace('+CurentColor+"."', '+Han.color(CurentColor,false)+"。"')
    a = s.index('player.gainOrLosePerk(PerkLib.PhantomShooting,')
    b = s.index(' || needNext;', a)
    def phantom_text(m):
        v = m[0]
        if v in ('"Throwing"', '"Pistol"', '"Rifle"') or not v.startswith('"'):
            return v
        return 'Han.tr(' + v + ')'
    message = lexer.sub(phantom_text, s[a:b]).replace(' + player.weaponRangeName + ', ' + Han.tr(player.weaponRangeName,"item") + ')
    s = s[:a] + message + s[b:]
    # These continued lines start with the string rather than the + sign.
    return re.sub(r'(?m)^([ \t]*)("(?:inside to fill the void|This pose, natural|as if you were taking some form| This is proof of your hard work| You are no longer a mere harpy| <b>Like a frog)[^"\n]*")',
                  r'\1Han.tr(\2)', s)


def apply(c, patch, addhan):
    # These menus share the English "must have a soul" fallback, but
    # their exclusions aren't the same as HollowNotWrongEnemyType.
    patch("classes/Scenes/UniqueSexScenes.as",
          ('if (!SuccubusIncubusFeastNotWrongEnemyType()) btnSet.push(false, Han.scene("Req. enemy to have soul. (No constructs/elementals)","UniqueSexScenes"));',
           'if (!SuccubusIncubusFeastNotWrongEnemyType()) btnSet.push(false, "无法对大型敌群、构装体、元素或幽魂使用。");'))
    _sidebar(c, addhan)
    _descriptions(c, addhan)
    _ranked_descriptions(patch)
    _jojo_descriptions(patch)
    _item_tooltips(c, addhan)
    for family, pool in _TRAINING.items():
        patch('classes/Perks/' + family + 'TrainingXPerk.as',
              ('+ params.value1 * 10 + "%)";',
               f'+ params.value1 * 10 + " 次。" + Han.trainingBonus(player.level, params.value1, "{pool}");'))
    # v3's Magical Training name reads the Mystical Training rank. Display
    # the rank carried by this PerkClass; do not change the name used in saves.
    label = "public function get perkDesc():String"
    patch("classes/PerkClass.as", (label, r'''public function get displayPerkName():String {
            var original:String = perkName;
            var title:String = Han.tr(original, "perk");
            if (title != original || !original) return title;
            var rank:Array = /^(.+ Training) \(Rank: (\d+)\)$/.exec(original);
            if (rank) return Han.tr(rank[1], "playerui") + "（第 " + value1 + " 阶）";
            rank = /^(Ascension: .+|Elven Spear Dancing Flurry) (\d+)$/.exec(original);
            if (rank) return Han.tr(rank[1], "perk") + " " + rank[2];
            rank = /^Mindbreaker Brain (\w+)$/.exec(original);
            if (rank) return Han.tr("Mindbreaker Brain", "perk") + "·" + Han.tr(rank[1], "perk");
            return title;
        }

        ''' + label))
    for file, translate in [
        ("Scenes/Inventory", _inventory),
        ("Items/DynamicItems", _dynamic_items),
        ("PlayerInfo", _stats),
        ("PlayerEvents", _event_messages),
        ("display/PerkMenu", _perks),
        *[("Items/"+name, _equipment) for name in ("Equipable", "Weapon", "WeaponRange", "Armor", "Shield")],
    ]:
        p = c / ("classes/"+file+".as")
        addhan(p, translate(p.read_text("utf-8-sig")))
    # Resolve descriptions on demand so the current unit setting applies
    # even to perks initialized before the player loads their preferences.
    # Keep both English descriptions intact for keepOnAscension().
    patch("classes/PerkType.as",
          ('protected var _longDesc:String;', '''protected var _longDesc:String;
        private var displayedBuffs:Array;

        private function perkText(raw:String):String {
            var text:String = Han.tr(raw, "perk");
            if (!displayedBuffs) return text;
            if (!text || text == ".") text = "";
            var extra:Array = [];
            for each (var stat:String in displayedBuffs) {
                // Avoid counting the same numerical effect twice. A value
                // such as +5 must not match the beginning of +50.
                if (text.indexOf(stat+"。") < 0 && text.indexOf(stat+"，") < 0) extra.push(stat);
            }
            return extra.length ? text + (text ? " " : "") + extra.join("，") + "。" : text;
        }'''),
          ('return _desc;', 'return perkText(_desc);'),
          ('return _longDesc;', 'return perkText(_longDesc);'),
          ('var tempText:String = "";\n\t\t\tif(showText) {',
           'if(showText) {\n\t\t\t\tdisplayedBuffs = [];'),
          ('tempText += " " + StatUtils.explainBuff(key, buffs[key]) + ",";',
           'displayedBuffs.push(StatUtils.explainBuff(key, buffs[key]));'),
          ('\n\t\t\t\ttempText = tempText.slice(0, tempText.length - 1) + "."\n'
           '\t\t\t\t_desc += tempText;\n\t\t\t\t_longDesc += tempText;', ''),
          # Retain original labels and expose the alternative Dao layer.
          ('+Han.tr(" race","perk")', '+" race"'),
          ('mapOneProp(races,"name"),Han.tr(", or ","perk")', 'mapOneProp(races,"name"),", or "'),
          ('text: perk1.name(),', 'text: perk1.name(), alternative: perk2, layer: v1,'))
    patch("classes/Items/Armor.as",
          (' + longName + ', ' + Han.tr(longName,"item") + '),
          *[('output += game.player.'+v+'.longName;', 'output += Han.tr(game.player.'+v+'.longName,"item");')
            for v in ('upperGarment','lowerGarment')])
    patch("classes/Stats/StatUtils.as",
          # Fractional bonuses such as Manticore's 0.75% must survive both
          # the score sheet and the temporary buff list. Round for display
          # only; never alter the values being applied to a stat.
          ('public static function explainBuff(stat:String,value:Number):String {',
           '''public static function percentText(value:Number):String {
            return Utils.round(value * 100, 4) + "%";
        }
        public static function explainBuff(stat:String,value:Number):String {'''),
          ("if (value > 0) value += 0.001;\n\t\tvar percent:String = signum + Math.floor(value * 100) + '%';",
           "var percent:String = signum + percentText(value);"),
          ('if (value >= 0.0 && value < 0.01) continue;', 'if (value == 0) continue;'),
          *((f"Utils.floor({name} * 100) + '%'", f"percentText({name})") for name in ('value', 'PerkBuff')),
          *((f"Utils.floor({name}, 1)", f"Utils.round({name}, 4)") for name in ('value', 'PerkBuff')),
          ("return Han.tr(PlainNumberStats[stat])+' '+x;",
           '''if (stat == "def") return "物防 "+x;
            if (stat == "mdef") return "魔防 "+x;
            return Han.tr(PlainNumberStats[stat])+' '+x;'''),
          ("return Han.tr(PercentageStats[stat])+' '+percent;",
           '''return Han.tr(PercentageStats[stat]) + (stat.indexOf(".mult") >= 0 ? "倍率 " : " ") + percent;'''),
          # BuffBuilder.combatPermanent uses a non-decrementing sentinel.
          ('if (buff.rate != Buff.RATE_PERMANENT) {',
           '''if (buff.rate == Buff.RATE_ROUNDS && buff.tick == 9999) {
                    text += "（本场战斗）";
                } else if (buff.rate != Buff.RATE_PERMANENT && buff.tick > 0) {'''),
          ("text += ' ('+Utils.numberOfThings(buff.tick, rates[buff.rate])+')'",
           'text += "（剩余 " + buff.tick + " " + Han.tr(rates[buff.rate], "playerui") + "）";'))
