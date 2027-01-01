"""Finish equipment tooltips after the general item and player UI passes."""
import re
from pathlib import Path

from index import lexer
from scenes import interpolate


def _flying_swords(source, combat):
    # Use the combat formulas for the item being examined, without
    # equipping it. The attack is charged per set, even when one blade
    # is serving as a mount. sfCost() returns an int; flight uses Number.
    methods = []
    for kind in ('Attack', 'Use'):
        start = combat.index('public function flyingSword' + kind + 'Cost():Number')
        end = combat.index('\n}', start) + 2
        body = combat[start:end].replace('public function flyingSword', 'private function preview')
        body = body.replace('player.weaponFlyingSwordsPerk', 'perk').replace('player.weaponFlyingSwordsCount', 'count')
        body = body.replace('player.weaponFlyingSwords', 'this').replace('weaponsflyingswords.', 'game.weaponsflyingswords.')
        methods.append(body.replace('player.', 'game.player.'))
    anchor = 'override public function effectDescriptionParts():Array {'
    source = source.replace(anchor, '\n\n    '.join(methods) + '\n\n    ' + anchor)
    # The size, the number of swords and the damage element are independent.
    start = source.index('var desc:String =', source.index('function effectDescriptionParts():Array'))
    end = source.index('//Attack', start)
    return source[:start] + '''list.push([10, Han.tr("Type: Flying Sword","item")]);
            if (perk) list.push([15, Han.tr("Sword size:","item") + Han.tr(perk,"item")]);
            if (count > 1) list.push([16, Han.tr("Swords in set:","item") + count]);
            if (!isNothing) {
                var swords:FlyingSwordsLib = game.weaponsflyingswords;
                var bleed:int = this == swords.ASAUCHI ? 5 :
                    (this == swords.MOONLGT || this == swords.MOONLGT2 || this == swords.MOONLGT3 ? 25 : 10);
                if (!game.player.hasPerk(PerkLib.FlyingSwordPath))
                    list.push([30, "装备需要「飞剑之道」。可到河心岛找 Qi 学习。"]);
                list.push([31, "按当前特质，攻击消耗 " + int(previewAttackCost()) +
                    " 点魂力，开战自动御剑需要 " + (Math.round(previewUseCost()*100)/100) + " 点魂力。"]);
                list.push([32, count > 1 ? "御剑时可用 " + (count-1) + " 把攻击，仍按整套消耗魂力。" :
                    "仅有一把，御剑飞行时不能用它攻击。"]);
                list.push([33, "每次出击判定一次出血，几率 " + bleed + "%。构装体、植物、胶质和亡灵免疫。"]);
            }
            ''' + source[end:]


def _weapon_base(source):
    # These are optional descriptions. Leave each weapon's original choice
    # of description getter, corruption thresholds and scaling hooks intact.
    start = source.index('function get descBase()')
    end = source.index('}', start)
    block = source[start:end].replace('return _description', 'return Han.tr(_description,"item")')

    def phrase(match):
        token = match[0]
        if token.startswith(r'"\n\nYour '):
            return 'Han.tr(' + token + ',"item")'
        return token

    return source[:start] + lexer.sub(phrase, block) + source[end:]


# Attribute necklaces (including the bell collar) have live buffs. Most of
# the other necklaces already have the type and price inside a single string.
# The printed prices on the bone and silver cross necklaces predate the values
# passed to the constructor; render the actual price, never the stale number.
_NECKLACE = r'''if (isNothing) return desc;
            if (this is IDynamicItem || hasAnyBuffs()) {
                return desc + "\n\n" + Han.tr("Type: Jewelry (Necklace)","item") + "\n" + effectDescription();
            }
            var priceLabel:String = Han.tr("Base value:","item");
            var rows:Array = desc.split("\n");
            for (var n:int = 0; n < rows.length; n++) {
                if (String(rows[n]).indexOf(priceLabel) == 0) {
                    rows[n] = priceLabel + Utils.formatNumber(value);
                    break;
                }
            }
            var setText:String = equipmentSetText();
            if (setText) rows.push(setText);
            return rows.join("\n");'''


def _ring_effects(c, addhan):
    # Player.jewelryAttackModifier / jewelryRangeModifier, CombatMagic and
    # CombatSoulskills read each slot's effect ID but always use ring 1's
    # magnitude. Do not change that calculation or equip a preview ring.
    path = c / 'classes/Items/Jewelry.as'
    text = path.read_text('utf-8-sig')
    start = text.index('if (effectId) {', text.index('function effectDescriptionParts('))
    end = text.index('if (_extraEffectDesc)', start)
    report = text[start:end]
    # Fixed crimstone/icestone rings already print their minlust stat buff.
    # Random rings only carry the retired effect ID, not that stat buff.
    a = report.index('case RINGEFF_MINLUST:')
    b = report.index('case RINGEFF_SF:', a)
    report = report[:a] + """case RINGEFF_MINLUST:
                        if (this is IDynamicItem)
                            desc += "这枚随机生成的戒指本身不改变欲望下限。";
                        else desc = "";
                        break;
                    case RINGEFF_FERTILITY:
                        desc += "仅第 1 格生效。精液产量和储量上限均 +" + effectMagnitude +
                            "%，受孕能力 +" + effectMagnitude + "，使对方受孕的能力提高 " + effectMagnitude + " 个百分点（上限 100%）。";
                        break;
                    """ + report[b:]
    report = report.replace('list.push([50, desc]);', 'if (desc) list.push([50, desc]);')
    report = report.replace('case RINGEFF_PURITY:', '''case RINGEFF_PURITY:
                        desc += "仅第 1 格生效。受到的欲望增量降低 " + effectMagnitude + "%。";''')
    for effect, label in [('ATTACK_POWER', '近战伤害'), ('R_ATTACK_POWER', '远程伤害'),
                          ('SPELL_POWER', '法术威力'), ('SOUL_POWER', '魂技威力')]:
        pos = report.index('case RINGEFF_' + effect + ':')
        a = report.index('desc +=', pos)
        b = report.index(';', a)
        report = report[:a] + f'desc += ringPowerText("{label}")' + report[b:]
    helper = """private function ringPowerText(stat:String):String {
            var magnitude:Number = game.player.jewelryEffectMagnitude;
            var current:String = magnitude > 0 ? "+" + magnitude : String(magnitude);
            return stat + "：放在第 1 格时 +" + effectMagnitude + "%。放在第 2～4 格时按第 1 格戒指的数值计算（当前 " + current + "%）。";
        }

        """
    anchor = 'override public function effectDescriptionParts():Array {'
    addhan(path, (text[:start] + report + text[end:]).replace(anchor, helper + anchor))


# Player.itemEffectPower sums only each item's first matching effect. The
# maximum-femininity enchantments supply a negative power, but Player.maxFem
# subtracts it from 100 before taking the lower of the two caps.
# Weapon.attack uses the shifted corruption scale. Combat's off-hand hit
# instead uses raw corruption, so the two lust procs can differ by 100*rate.
_EFFECT_VALUES = '''private function modifierText(ie:ItemEffect):String {
        switch (ie.type) {
            case IELib.MinFem:
                if (ie != findEffect(ie.type)) return "同一件装备上，只有第一条女性化下限附魔生效。";
                break;
            case IELib.SelfCorr:
            case IELib.SelfLust:
                return "腐化值低于 90 时，普攻命中使自身" +
                    (ie.type == IELib.SelfCorr ? "腐化值" : "欲望") + "增加 " + ie.power + " 点（基础值）。";
            case IELib.LustDamage:
                var main:Number = ie.power + game.player.playerCorruption() * ie.value1;
                var off:Number = ie.power + game.player.cor * ie.value1;
                return "按当前腐化值，普攻命中时的基础欲望伤害：主手 " + Math.round(main * 100) / 100 +
                    "，副手 " + Math.round(off * 100) / 100 + "。";
            case IELib.AttackBonus_Cor:
            case IELib.AttackBonus_Purity:
                if (id == "Failnau")
                    return "攻击力为 41 −（腐化值 + 100）÷ 12，舍去小数，最低为 1。";
                var purity:Boolean = ie.type == IELib.AttackBonus_Purity;
                var points:Number = game.player.playerCorruption();
                if (purity) points = game.player.playerCorruption2() - points;
                var basis:String = purity ? "100 − 腐化值" : "100 + 腐化值";
                if (game.player.hasPerk(PerkLib.MentalBastion)) {
                    points = 200;
                    basis = "心灵堡垒：按 200 点计算";
                }
                return ie.description(this) + "（" + basis + "，当前基础攻击加成 " +
                    Math.round(ie.power * points * 100) / 100 + "）。";
        }
        return gearEffectText(ie);
    }

    '''


def _weapon_fit(c, patch):
    # Build the breakpoints from Weapon.attack, independently of the size
    # shown on the item: some massive weapons use the regular scale.
    weapon = (c / 'classes/Items/Weapon.as').read_text('utf-8-sig')

    def steps(kind):
        start = weapon.index('case IELib.ScaleAttack_' + kind + ':')
        end = weapon.index('case IELib.', start + 1)
        rows = re.findall(r'if \(stat < (\d+)\) \{\s*scale \*= ([\d.]+);', weapon[start:end])
        return '[' + ', '.join(f'[{threshold}, {round(float(rate) * 100)}]' for threshold, rate in rows) + ']'

    hints = Path(__file__).with_name('WeaponFitText.asinc').read_text('utf-8')
    for token, kind in [('MASSIVE_STEPS', 'StrXL'), ('NORMAL_STEPS', 'Str'), ('SPEED_STEPS', 'Spe')]:
        hints = hints.replace(token, steps(kind))
    racial = Path(__file__).with_name('GearRaceText.asinc').read_text('utf-8')
    patch('classes/Items/Equipable.as',
          ('import classes.ItemType;', 'import classes.ItemType;\nimport classes.Race;'),
          ('var ipdesc:String = ie.description(this);', 'var ipdesc:String = modifierText(ie);'),
          ('public function effectDescription():String {',
           _EFFECT_VALUES + racial + '\n    public function effectDescription():String {'))
    patch('classes/Items/Weapon.as',
          ('override public function effectDescriptionParts():Array {',
           hints + '\n    override public function effectDescriptionParts():Array {'),
          ('var attack:Number = this.attack;',
           '''var attack:Number = this.attack;
            var grip:String = gripHint();
            if (grip) list.push([54, grip]);
            if (hasEffect(IELib.ScaleAttack_Spe) && hasEffect(IELib.ScaleAttack_Str) &&
                !game.player.hasPerk(PerkLib.HiddenJobSwordImmortal))
                list.push([55, "力量和速度的攻击系数相乘。"]);'''),
          ('attack != baseAttack ?', 'id != "ReaperCheep" && attack != baseAttack ?'),
          ('case "dualmassive_fail":',
           '''case "dualmassive_fail":
                    if (isLarge()) return "装备这对大型武器需要「四持」。";'''))


def _clothing(patch):
    # Only read the same fit predicates as the equip checks. Calling
    # canEquip here could print a message even with doOutput=false.
    patch('classes/Items/Armor.as',
          ('override public function effectDescriptionParts():Array {',
           '''private function underlayerHint():String {
            var remove:Array = [];
            if (!game.player.upperGarment.isNothing) remove.push(Han.itemLabel(game.player.upperGarment));
            if (!game.player.lowerGarment.isNothing) remove.push(Han.itemLabel(game.player.lowerGarment));
            return remove.length ? "请先脱下" + remove.join("和") + "。" : "不能与内衣裤同时穿戴。";
        }

        override public function effectDescriptionParts():Array {'''),
          ('var list:Array = super.effectDescriptionParts();',
           '''var list:Array = super.effectDescriptionParts();
            if (id == "UrtaLta")
                list.push([54, "卸下 Urta 皮甲后，只会收回普通皮甲（物防 " + game.armors.LEATHRA.def +
                    "，魔防 " + game.armors.LEATHRA.mdef + "）。"]);
            if (!isNothing && !supportsUndergarment) list.push([54, underlayerHint()]);
            if (!isNothing && game.player.hasPerk(PerkLib.Ethereal) &&
                (perk == "Medium" || perk == "Heavy" || perk == "Light Ayo" || perk == "Heavy Ayo" || perk == "Ultra Heavy Ayo"))
                list.push([55, "「以太之躯」无法穿戴中型、重型或 Ayo 护甲。"]);'''))
    patch('classes/Items/Undergarment.as',
          ('var desc:String = Han.tr(_description,"item");',
           r'''var desc:String = Han.tr(_description,"item");
            if (!isNothing && !game.player.armor.supportsUndergarment)
                desc += "\n请先脱下" + Han.itemLabel(game.player.armor) + "，再穿这件内衣。";
            if (!isNothing && type == UT_BOTTOM && LowerBody.lowerGarmentDisabled(game.player, perk))
                desc += "\n你目前的下半身形态穿不了这件下装。";'''))


def _ammunition(c, patch):
    # v3 multiplies the magazine first, then sets the separate throwing
    # stock. Derive both lists from the entry point used at combat start.
    combat = (c / 'classes/Scenes/Combat/Combat.as').read_text('utf-8-sig')
    start = combat.index('private function settingPCforFight()')
    split = combat.index('if (player.hasPerk(PerkLib.TaintedMagazine) && player.ammo > 0)', start)
    end = combat.index('weaponsrange.LEVHARP) player.ammo = 1;', split)
    cases = []
    for source, throwing in [(combat[start:split], False), (combat[split:end], True)]:
        loads = {}
        for key, size in re.findall(r'if \(player\.weaponRange == weaponsrange\.(\w+)\) player\.ammo = (\d+);', source):
            loads.setdefault(size, []).append(key)
        for size, weapons in loads.items():
            cases.extend('case wr.' + weapon + ':' for weapon in weapons)
            cases.append('    capacity = ' + size + ';')
            if throwing:
                cases.append('    thrown = true;')
            cases.append('    break;')
    text = Path(__file__).with_name('AmmoText.asinc').read_text('utf-8')
    text = text.replace('// FIXED_LOADS', '\n            '.join(cases))
    # Read the same equipment list as the Shoot button. The player method
    # itself only works for the weapon already equipped.
    player = (c / 'classes/Player.as').read_text('utf-8-sig')
    start = player.index('function isUsingGoblinMechFriendlyFirearms()')
    guns = re.findall(r'weaponRange == game\.weaponsrange\.(\w+)', player[start:player.index('}', start)])
    text = text.replace('// MECH_GUNS', '\n            '.join('case wr.' + gun + ':' for gun in guns))
    patch('classes/Items/WeaponRange.as',
          ('import classes.Scenes.SceneLib;', 'import classes.Scenes.SceneLib;\nimport classes.Scenes.Camp.CampStatsAndResources;'),
          ('override public function effectDescriptionParts():Array {', text + '\n    override public function effectDescriptionParts():Array {'),
          ('list.push([20,Han.tr("Attack:","item")+attack]);',
           '''list.push([20,Han.tr("Attack:","item")+attack]);
        var ammoNote:String = ammunitionHint();
        if (ammoNote) list.push([35, ammoNote]);
        var mount:String = mechWeaponHint();
        if (mount) list.push([36, mount]);
        if (this == game.weaponsrange.RB_TOME || this == game.weaponsrange.RW_TOME || this == game.weaponsrange.RG_TOME) {
            var bonus:int = Math.max(0, 4 - Math.floor(game.player.level / 6));
            list.push([35, bonus ? "按当前等级装备：本系法术倍率 +" + bonus + "，指定法术冷却最多缩短 " + bonus + " 回合。"
                                  : "已到 24 级，不再提供倍率或冷却加成。"]);
        }'''))
    patch('classes/Scenes/Combat/CombatUI.as',
          *((f'Han.tr("{line}","battleui")).icon("A_Ranged");',
             f'Han.tr("{line}","battleui") + "\\n" + player.weaponRange.ammunitionHint(true)).icon("A_Ranged");')
            for line in (" at enemy.  Damage done is determined by your strength and weapon.",
                         " is out of ammo.  You'll have to reload it before attack.")),
          ('Han.tr("Pick up some of the thrown weapons.","combat")',
           '"花一回合收回 5 件投掷武器。剩余次数：" + player.ammo + " → " + (player.ammo + 5) + "。"'))


def _shield(c, patch):
    # In v3 a positive block stat doesn't by itself allow a block or bash.
    # Use Player's fixed list for shop previews; equipped Aether forms need
    # the live predicate. Never equip a preview item to compute its stats.
    player = (c / 'classes/Player.as').read_text('utf-8-sig')
    start = player.index('function isShieldsForShieldBash():Boolean')
    fixed = player[start:player.index('|| shieldPerk', start)]
    shields = re.findall(r'shield == game\.shields\.(\w+)', fixed)
    eligible = ' || '.join('this == game.shields.' + key for key in shields)
    note = r'''protected function blockHint():String {
            if (isNothing) return "";
            var p:Player = game.player;
            var equipped:Boolean = p.shield == this;
            if (!equipped && this == game.shields.AETHERS) return "格挡与盾击取决于装备后的双子形态。";
            var heavy:Boolean = perk == "Large" || perk == "Massive";
            var allowsBash:Boolean = equipped ? p.isShieldsForShieldBash() : (heavy || FIXED_SHIELDS);
            var hint:String = equipped && p.shieldBlock != block
                ? "当前格挡值（含加成）：" + p.shieldBlock + "。\n" : "";
            if (this == game.shields.BSHIELD || this == game.shields.PRIDWEN) {
                hint += "装备后，腐化值达到 " + (33 + p.corruptionTolerance) + " 时自动卸下。\n";
            }
            if (!allowsBash) return hint + "这件盾牌栏装备不能用于常规格挡或盾击。";
            var need:int = heavy ? 10 : 6;
            var gain:int = p.hasPerk(PerkLib.ShieldGrandmastery) && p.tou >= 100 ? need / 2 : need;
            hint += "至少有 " + need + " 点怒气才能格挡。格挡成功时获得 " + gain + " 点基础怒气。";
            hint += "主动盾击消耗 " + (heavy ? 30 : 15) + " 点怒气。";
            if (heavy) hint += "盾击伤害 ×" + (perk == "Massive" ? 5 : 2) + "。";
            if (this == game.shields.SANCTYL || this == game.shields.SANCTYD) {
                var scale:Number = this == game.shields.SANCTYL
                    ? p.corruptionTolerance - p.playerCorruption() : p.playerCorruption();
                var regen:Number = Math.round(400 * scale / (p.playerCorruption2() + p.corruptionTolerance)) / 100;
                hint += "\n依当前腐化值，除「庇护所」的 1% 外，每回合生命回复另计上限的 " +
                    (regen > 0 ? "+" : "") + regen + "%。";
            }
            return hint;
        }

        '''.replace('FIXED_SHIELDS', eligible)
    patch('classes/Items/Shield.as',
          ('override public function effectDescriptionParts():Array {',
           note + 'override public function effectDescriptionParts():Array {'),
          ('list.push([20, Han.tr("Block:","item") + block ]);',
           '''list.push([20, "装备格挡值：" + block]);
            if (!isNothing) list.push([35, blockHint()]);'''))
    patch('classes/Items/Shields/AetherS.as',
          (r'desc += Han.tr("\nBlock: ","item") + String(block);',
           r'desc += "\n装备格挡值：" + block + "\n" + blockHint();'))


def _aether(c, addhan):
    path = c / 'classes/Scenes/NPCs/AetherTwinsFollowers.as'
    s = path.read_text('utf-8-sig')
    anchor = 'public function aethertwinsFollowersEvolutionsMain():void {'
    start = s.index(anchor)
    end = s.index('private function aethertwinsFollowersEvolutionsTo', start)
    menu = s[start:end]
    # Resolve every counter via the two feeding switches. Their comments
    # use "Amethyst" for a necklace and "Spear" for the Deadly Spear.
    items = {flag: item for item, flag in re.findall(
        r'case (\w+\.\w+):\s+(AetherTwinsFoodMenu\w+)\s*(?:\+= 1|= true)', s)}
    cases = []
    options = re.finditer(r'if \((AetherTwinsFoodMenu[A-Za-z][^;]+?)\) (addButton\((\d+), [^\n]+?, aethertwinsFollowersEvolutionsTo\w+\));', menu)
    for stage, (condition, button, pos) in enumerate((m.groups() for m in options), 1):
        rows = []
        for flag, qty in re.findall(r'(AetherTwinsFoodMenu[A-Za-z]\w*)(?: == (\d+))?', condition):
            rows.append(f'[{items[flag]}, {flag}' + (', ' + qty if qty else '') + ']')
        cases.append('case ' + str(stage) + ': needs = [' + ', '.join(rows) + ']; break;')
        menu = menu.replace(button + ';', button + f'.hint(evolutionHint({stage}));')
        menu = re.sub(rf'(addButtonDisabled\({pos}, [^\n]+?, )Han\.scene\("They haven[^\n]+?\);',
                      rf'\1evolutionHint({stage}));', menu)
    parts = Path(__file__).with_name('AetherText.asinc').read_text('utf-8')
    s = s[:start] + parts.replace('// EVOLUTION_REQUIREMENTS', '\n            '.join(cases)) + '\n' + menu + s[end:]
    # Attacks are not constants: in v3 a switch from 45 attack to a
    # heavy form leaves it at 45 instead of setting it to 151.
    def morph(m):
        callback = m[2]
        body = s[s.index('function ' + callback + '('):]
        values = []
        for slot in (1, 2):
            field = f'player.statusEffectv{slot}(StatusEffects.AetherTwins1)'
            check, amount = re.search(re.escape(field) + r' != (\d+)\) player\.changeStatusValue\(StatusEffects\.AetherTwins1, \d, (\d+)\);', body).groups()
            values.append(amount if check == amount else f'({field} == {check} ? {check} : {amount})')
        values.extend([str('LargeWeaponAndShield' in callback).lower(), str('Dual' in callback).lower()])
        return m[1] + '.hint(formHint(' + ', '.join(values) + '));'

    s = re.sub(r'(addButton\(\d+, [^\n;]+?, (aethertwinsFollowersMorphMain\w+)(?:, "[^"]+", \d+)?\));', morph, s)
    anchor = 'public function aethertwinsFollowersMorphMain(page:Number):void {'
    split = s.index('menu();', s.index(anchor))
    s = s[:split] + r'''outputText("\n当前形态：" + formName() + "　攻击 " + weapons.AETHERD.attack +
        "　格挡 " + shields.AETHERS.block + "　　第 " + page + " / 3 页\n");
    ''' + s[split:]
    # Next wraps back to page 1 in each of these three menus. Elsewhere
    # the same button continues the story and should still read “继续”.
    s = re.sub(r'"Next", (?=aethertwinsFollowers(?:MorphMain|FeedMaterials|FeedEquipments), page )',
               '"下一页", ', s)
    for tab, title, count in (('Materials', '材料', 2), ('Equipments', '装备', 3)):
        start = s.index('public function aethertwinsFollowersFeed' + tab + '(')
        pos = s.index('aethertwinsFollowersFeedSharedPart();', start)
        s = s[:pos] + f'outputText("<b>喂食·{title}　　第 " + page + " / {count} 页</b>\\n");\n\t' + s[pos:]
    s = re.sub(r'(AetherTwinsFoodMenu\w+Cap\+)"\)"', r'\1"）"', s)
    s = re.sub(r'(addButton\(\d+, [^\n;]+?, aethertwinsFollowersFeed(?:Material|Equipment), (\w+\.\w+), \d+\));',
               r'\1.hint(feedHint(\2), Han.tr(Han.itemLabel(\2, true), "item"));', s)
    s = re.sub(r'(addButton(?:Disabled)?\(\d+, )((?:weapons|shields|useables)\.\w+)\.shortName,',
               r'\1Han.tr(Han.itemLabel(\2, true), "item"),', s)
    s = s.replace(', aethertwinsFollowersEvolutionsMain);',
                  ', aethertwinsFollowersEvolutionsMain).hint("查看五次进化所需的装备和材料。悬停在灰色选项上，可查看还缺什么。");')
    addhan(path, s)


def apply(c, patch, addhan):
    _aether(c, addhan)
    _ammunition(c, patch)
    _shield(c, patch)
    _ring_effects(c, addhan)
    _weapon_fit(c, patch)
    _clothing(patch)
    patch('classes/Items/Vehicles.as',
          ('var desc:String = Han.tr(_description,"item");',
           '''var desc:String = Han.tr(_description,"item");
            if (this == game.vehicles.HB_MECH) desc += Han.hbAttackHint();'''))
    folder = c / 'classes/Items'
    # Most equipment shares the effect list. Fixed necklaces render their
    # own price/description block instead, so append the same note there.
    sets = Path(__file__).with_name('GearSetText.asinc').read_text('utf-8')
    patch('classes/Items/Equipable.as',
          # Two crossbows share the entire English description, but only
          # AVELYNN gets the volley multiplier and reduced accuracy penalty.
          ('var s:String = Han.tr(_description,"item");',
           '''var s:String = id == "Evelyn" ?
                "这把 Evelyn 弩出自哥布林工匠之手。普通射击按常规弩计算，没有 Avelynn 弩的三倍连射和连射命中加成。" :
                Han.tr(_description,"item");'''),
          ('import classes.PerkLib;', '''import classes.PerkLib;
import classes.GlobalFlags.kFLAGS;
import classes.Scenes.SceneLib;
import classes.StatusEffects;'''),
          ('public function effectDescriptionParts():Array {', sets + '\n    public function effectDescriptionParts():Array {'),
          ('var list:Array = [];', '''var list:Array = [];
        var setText:String = equipmentSetText();
        if (setText) list.push([95, setText]);'''))
    path = folder / 'FlyingSwords.as'
    combat = (c / 'classes/Scenes/Combat/Combat.as').read_text('utf-8-sig')
    addhan(path, _flying_swords(path.read_text(encoding='utf-8-sig'), combat))

    # Armor equip scenes use game.player and CoC.instance.player, not just
    # player. The undergarment itself would stringify as an internal ID.
    for path in (folder / 'Armors').glob('*.as'):
        raw = path.read_text('utf-8-sig')
        text = interpolate(raw, None)
        text = text.replace(' + game.player.bodyColor + " " +', ' + Han.color(game.player.bodyColor,false) +')
        text = text.replace(' + game.player.skinDesc +', ' + Han.tr(game.player.skinDesc,"item") +')
        text = text.replace(' + game.player.lowerGarment +', ' + Han.tr(game.player.lowerGarment.name,"item") +')
        if text != raw:
            addhan(path, text)

    patch('classes/Items/Weapon.as',
          ('Han.tr(type == WT_SPEAR ? "spear" : type,"item")',
           '(type == WT_SWORD ? "剑" : type == WT_WHIP ? "鞭" : Han.tr(type == WT_SPEAR ? "spear" : '
           'type == WT_DUELING ? "Dueling weapon" : type == WT_EXOTIC ? "Exotic weapon" : type,"item"))'))
    for path in (folder / 'Weapon.as', *(folder / 'Weapons').glob('*.as')):
        source = path.read_text(encoding='utf-8-sig')
        if 'function get descBase()' in source:
            addhan(path, _weapon_base(source))

    for item in ('Weapons/AetherD', 'Shields/AetherS'):
        patch('classes/Items/' + item + '.as',
              ('desc += ")";', r'desc += "）\n双子形态：" + AetherTwinsFollowers.formName();'))

    # The two guns use the same vague failure text for different checks.
    # The blaster requires strictly more than D; include D in the message.
    assets = '''outputText(Han.tr("You lack the 'assets' to use this weapon. ","item"));'''
    patch('classes/Items/WeaponsRange/LactoBlasters.as',
          ('if (game.player.biggestTitSize() < 4) ' + assets,
           'if (game.player.biggestTitSize() <= 4) outputText("喷乳枪要求最大一排乳房的尺寸值大于 4（D 杯）。");'))
    patch('classes/Items/WeaponsRange/MinoBomber.as',
          (assets, 'outputText("需要有睾丸，且直径至少为 " + Han.dimension(4) + "。");'))

    patch('classes/Items/HeadJewelry.as',
          ('case HJT_CROWN:', '''case HJT_TIARA:
                    list.push([10, Han.tr("Type: Jewelry (Tiara)","item")]);
                    break;
                case HJT_CROWN:'''),
          # As with the matching necklaces, Player subtracts these eight
          # resistance values from a multiplier measured in points.
          ('+ effectMagnitude + "%。"', '+ effectMagnitude + " 个百分点。"'),
          ('list.push([70,_effectDescription]);',
           'list.push([70,Han.tr(_effectDescription,"item").replace(/^\\s+/,"")]);'))
    patch('classes/Items/HeadJewelries/GoldenHornOrnament.as',
          ('outputText("!");', 'outputText("！");'))
    patch('classes/Items/Jewelry.as',
          ('list.push([60, _extraEffectDesc]);',
           'list.push([60, Han.tr(_extraEffectDesc,"item").replace(/^\\s+/,"")]);'))

    patch('classes/Items/Necklace.as',
          ('import coc.Han;', 'import coc.Han;\nimport classes.internals.Utils;'),
          ('return desc;', _NECKLACE))
    # The tail ornament already includes its +5 INT in its prose.
    patch('classes/Items/MiscJewelry.as',
          ('return desc;', r'''if (isNothing) return desc;
            return desc + "\n\n" + Han.tr("Type: Jewelry (Accessory)","item")
                + "\n" + Han.tr("Base value:","item") + value;'''))
    patch('classes/Items/Undergarment.as',
          (r'desc += Han.tr("\nBase value: ","item") + String(value);',
           r'''if (hasAnyBuffs() || givesAnyPerk()) return desc + "\n" + effectDescription();
            desc += Han.tr("\nBase value: ","item") + String(value);'''))

    # Armor already prints the live value from def. Explain how to maintain
    # it without duplicating the equipment calculation or consuming fluids.
    patch('classes/Items/Armors/GooArmor.as',
          ('override public function get def():Number {',
           '''override public function effectDescriptionParts():Array {
            var list:Array = super.effectDescriptionParts();
            if (SceneLib.valeria.valeriaFluidsEnabled()) {
                list.push([35, "Valeria 的体液：" + game.flags[kFLAGS.VALERIA_FLUIDS] +
                    "%（每小时消耗 1 个百分点）。物防从 15 起，每 5% 体液增加 1 点，最多 25 点。体液耗尽后穿戴会增加欲望。"]);
            } else {
                list.push([35, "多周目、硬核模式或开启饥饿时，结伴后要给 Valeria 补充体液，物防会随余量变化。"]);
            }
            return list;
        }

        override public function get def():Number {'''))

    # These equip messages refer to the raw long name; lookup keys and
    # inventory slots are kept in their original language.
    for name in ('Vehicles', 'Armors/BlizzardKimono', 'Armors/LeatherArmorSegments', 'Shields/DragonShellShield'):
        path = folder / (name + '.as')
        source = path.read_text(encoding='utf-8-sig')
        source = re.sub(r'\+ ((?:this\.|game\.armors\.LEATHRA\.)?longName) \+',
                        r'+ Han.tr(\1,"item") +', source)
        source = source.replace('longName,"item") + ".  ");', 'longName,"item") + "。");')
        addhan(path, source)

