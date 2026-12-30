"""Localize v3 ordinary melee settings, hints and attack reports."""
import re
from pathlib import Path


def _plan(text):
    anchor = 'public function basemeleeattacks():void {'
    start = text.index('var dualWeapon:Boolean', text.index(anchor))
    main = text.index('if (flags[kFLAGS.MULTIATTACK_STYLE_MAIN]', start)
    off = text.index('if (flags[kFLAGS.MULTIATTACK_STYLE_OFF]', main)
    # Stop before attack1/attack2. The preceding statements only count
    # swings; use the proposed setting instead of changing either hand.
    template = Path(__file__).with_name('MeleeText.asinc').read_text('utf-8')
    template = template.replace('// DUAL_WIELD', text[start:main].strip())
    for hand, pos, call in [('MAIN', main, 'attack1();'), ('OFF', off, 'attack2();')]:
        count = text[pos:text.index(call, pos)].strip()
        count = count.replace(f'flags[kFLAGS.MULTIATTACK_STYLE_{hand}]', 'mode')
        count = count.replace(f'flags[kFLAGS.MULTIPLE_ATTACKS_STYLE_{hand}_HAND]', 'swings')
        count = count.replace('if (monster.hasStatusEffect(', 'if (inCombat && monster.hasStatusEffect(')
        template = template.replace('// ' + hand + '_HAND', count)
    # Each eligible hand checks the spell again on every hit. Swift
    # Casting and Fiendish Concentration are separate checks, not aliases.
    rules = re.findall(r'var bool(?:SwiftCast|FiendishConcentration[12][ab]?):Boolean\s*=[^;]+;', text)
    casting = '\n        '.join(rules).replace('flags[kFLAGS.ELEMENTAL_MELEE]', 'choice')
    return _reports(text).replace(anchor, template.replace('// CASTING_RULES', casting) + '\n    ' + anchor)


def _reports(text):
    # Weapon.verb includes noun phrases ("keen cut") and third-person forms
    # ("slashes"). Translate the complete utterance, never the item verb.
    for number, off, verb in [(1, 'false', 'player.weaponVerb'), (2, 'true', 'player.weaponOff.verb')]:
        dodge = text.index('monster.midDodge();', text.index(f'public function attack{number}('))
        text = text[:dodge] + f'showMeleeSwing({off});\n                            ' + text[dodge:]

        start = text.index(f'public function meleeDamageAcc{number}(')
        end = text.index('monster.preMeleeMissed();', start)
        block = text[start:end]
        hit = 'damage = monster.preMeleeDmg(damage);'
        label = f'showMeleeSwing({off}, i);'
        block = block.replace(hit, hit + '\n                ' + label)
        old = f'Han.tr("You ","combat")+Han.tr({verb},"combat")+Han.tr(" [themonster]! ","combat")'
        if old not in block:
            raise ValueError(f'找不到普通攻击战报：{verb}')
        block = block.replace(old, f'Han.tr("You " + {verb} + " [themonster]!","combat")')
        if number == 2:
            block = block.replace('You do not have enough venom to apply on [weapon]!',
                                  'You do not have enough venom to apply on [weaponoff]!')
        # Keep the random choice but drop the English plural suffix fragments.
        shiver = r'Han.tr("\n[Themonster] shiver","combat") + "" + '
        block = block.replace(shiver + 'Han.tr(" and get","combat") + "" + Han.tr(" turned on from the whipping.","combat")',
                              r'Han.tr("\n[Themonster] shivers and gets turned on from the whipping.","combat")')
        block = block.replace(shiver + 'Han.tr(" and moan","combat") + "" + Han.tr(" involuntarily from the whip\'s touches.","combat")',
                              r'''Han.tr("\n[Themonster] shivers and moans involuntarily from the whip's touches.","combat")''')
        text = text[:start] + block + label + '\n                ' + text[end:]
    return text


def _miss(text):
    # Both hands share this default hook. [weapon] always means the main
    # hand, so keep the miss neutral. Displacer beasts override this hook.
    start = text.index('outputText(Han.tr("You swing your [weapon] ferociously,', text.index('function preMeleeMissed()'))
    end = text.index(';', start)
    return text[:start] + r'outputText("你只顾发力，没看准方向。对手几乎没动，你这一击就落空了。\n")' + text[end:]


def _options(text):
    start = text.index('outputText(', text.index('public function meleeOptions():void'))
    end = text.index('if (player.hasPerk(PerkLib.JobBeastWarrior)', start)
    text = text[:start] + r'''outputText("<b>近战设置</b>\n" + combat.meleePlan(false, multiAttackStyleMain) +
            "\n" + combat.meleePlan(true, multiAttackStyleOff) + "\n追击另计。资源不足时连击可能提前结束。");
        bd.add("主手连击", pickMultiattackMain).hint("选择主手的基础攻击次数，悬停可预览当前装备下的出手次数。");
        bd.add("副手连击", pickMultiattackOff).hint("单独设置副手武器的基础攻击次数。空手时保留设置。");
        if (player.hasPerk(PerkLib.SwiftCasting) || player.hasPerk(PerkLib.FiendishConcentration)) {
            var follow:int = flags[kFLAGS.ELEMENTAL_MELEE];
            var casting:String = combat.meleeCastingHint(follow, Han.tr(elementalArr[follow][1],"combat"));
            outputText("\n\n" + casting);
            bd.add("追施法术", curry(selectElemental, meleeOptions, kFLAGS.ELEMENTAL_MELEE))
                .hint("选择「迅捷施法」和「魔性专注」共用的法术。野性战斗或过载充能时不触发。");
        }
        ''' + text[end:]
    start = text.index('outputText(', text.index('if (player.hasPerk(PerkLib.JobBeastWarrior)', start))
    end = text.index('\n\t\t}', start)
    text = text[:start] + r'''var feral:Boolean = flags[kFLAGS.FERAL_COMBAT_MODE] == 1;
            var weaponReady:Boolean = player.hasAllRizzForFeral();
            outputText("\n\n战斗方式：<b>" + (feral ? "野性" : "普通") + "</b>");
            if (player.statStore.hasBuff("Atavism")) outputText("　返祖生效中，按野性战斗判定。");
            else if (feral && !weaponReady) outputText("　当前没有可用的天生武器或带爪拳套。");
            bd.add("普通／野性", curry(toggleFlagMelee, kFLAGS.FERAL_COMBAT_MODE))
                .hint("野性模式会追加天生武器攻击，例如撕咬、翼击或尾击。")
                .disableIf(!weaponReady, "需要天生武器（如尖牙、翅膀或尾巴）或带爪拳套。");''' + text[end:]
    start = text.index('if (player.hasPerk(PerkLib.Poisoning))', start)
    end = text.index('submenu(bd,', start)
    text = text[:start] + r'''if (player.hasPerk(PerkLib.Poisoning)) {
            var poison:String = combat.meleePoisonHint();
            outputText("\n\n近战淬毒：<b>" + (flags[kFLAGS.ENVENOMED_MELEE_ATTACK] ? "开启" : "关闭") + "</b>　" + poison);
            bd.add("近战淬毒", curry(toggleFlagMelee, kFLAGS.ENVENOMED_MELEE_ATTACK))
                .hint("主手限小型武器或可淬毒的武器，副手限小型武器。\n" + poison)
                .disableIf(!canVenomAttacks(), "需要蜂腹、蝎尾、蝎尾狮花苞尾、蛇牙、蛛牙、蛛化人獠牙或天毒珠。");
        }
        if (player.hasPerk(PerkLib.StaffChanneling)) {
            var bolt:String = player.hasPerk(PerkLib.ElementalBolt) ? "元素箭" : "魔法箭";
            var channel:String = "使用适用的法杖或魔杖时，普通攻击改为发射「" + bolt + "」，可攻击空中目标。";
            outputText("\n\n法杖引导：<b>" + (flags[kFLAGS.STAFF_CHANNELING_MODE] ? "开启" : "关闭") + "</b>　" + channel);
            bd.add("法杖引导", curry(toggleFlagMelee, kFLAGS.STAFF_CHANNELING_MODE)).hint(channel);
        }
        ''' + text[end:]
    for hand, side, is_off in [('Main', '主手', 'false'), ('Off', '副手', 'true')]:
        start = text.index('outputText(', text.index('private function pickMultiattack' + hand + '()'))
        end = text.index('menu();', start)
        text = text[:start] + fr'''outputText("{side}无法选择连击。魔杖限 1 次基础攻击，法杖需有「橡棍术」才能连击。");
            doNext(meleeOptions);
            return;
        }}
        outputText("<b>{side}连击</b>\n" + combat.meleePlan({is_off}, currentAttacks{hand}));
        var nba:int = player.nextBonusAttack(true, {is_off});
        if (nba > 0) outputText("\n武器精通达到 " + nba + " 级时，基础攻击上限再增加 1 次。");
        else outputText("\n当前武器没有下一档精通次数奖励。");
        outputText("\n\n选择基础次数。已计入当前装备和状态的加成，额外追击另计。");
        ''' + text[end:]
        var = 'atk' + hand[0]
        line = f'addButton({var}, String({var} + 1), multiAttackStyle{hand}, {var})'
        text = text.replace(line, f'''var preview:String = combat.meleePlan({is_off}, {var});
            addButton({var}, ({var} + 1) + " 次", multiAttackStyle{hand}, {var}).hint(preview)''')
        text = text.replace(f'.disableIf(currentAttacks{hand} == {var}, "Already selected")',
                            fr'.disableIf(currentAttacks{hand} == {var}, "已选中。\n" + preview)')
    return text


def _stats(text):
    # Normal attacks clear the old penalty counters, then reuse the same
    # threshold for every rand(100) roll. Dodge is a separate earlier roll.
    start = text.index('combatStats += Han.tr("<b>Accuracy of main hand')
    end = text.index('combatStats += Han.tr("<b>Range Physical Attacks Multiplier', start)
    text = text[:start] + r'''var mainRoll:int = player.weapon == weapons.TRSTSWO ? 100 : Math.min(100, Math.max(0, Math.ceil(mAccMH / 2)));
        combatStats += "<b>主手普通攻击命中判定：</b>" + mainRoll + "%\n";
        combatStats += combat.meleePlan(false, flags[kFLAGS.MULTIATTACK_STYLE_MAIN]) + "\n";
        if (!player.weaponOff.isNothing) {
            var offRoll:int = player.weaponOff == weapons.TRSTSWO ? 100 : Math.min(100, Math.max(0, Math.ceil(mAccOH / 2)));
            combatStats += "<b>副手普通攻击命中判定：</b>" + offRoll + "%\n";
            combatStats += combat.meleePlan(true, flags[kFLAGS.MULTIATTACK_STYLE_OFF]) + "\n";
        }
        combatStats += "<i>已计入武器精通和双持修正。每击单独判定，不随连击次数递减。敌人闪避等另算。</i>\n\n";
        ''' + text[end:]
    return re.sub(r'(?m)^[ \t]*var mAccPen:Number\s*=\s*combat\.meleeAccuracyPenalty\(\);\s*\n', '', text)


def apply(c, addhan):
    for name, project in [('Scenes/Combat/Combat', _plan), ('Monster', _miss),
                          ('display/PerkMenu', _options), ('PlayerInfo', _stats)]:
        path = c / 'classes' / (name + '.as')
        addhan(path, project(path.read_text('utf-8-sig')))
    path = c / 'classes/Scenes/Combat/CombatUI.as'
    text = re.sub(r'(btnMelee\.show\("Attack", combat\.basemeleeattacks, )[^\n]+?(\)(?:\.icon\("A_Melee"\))?;)',
                  r'\1combat.meleeAttackHint()\2', path.read_text('utf-8-sig'))
    addhan(path, text)
