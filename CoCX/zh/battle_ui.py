"""Combat-only presentation in the copied AS tree. Run after source.py's UI pass."""
import json
import re
from pathlib import Path

from index import read
from scenes import TOKENS, read_table


_LANG = Path(__file__).parent / "lang"
_UI = read_table(_LANG / "battleui.json")
_COMBAT = read_table(_LANG / "combat.json")
_QUOTED = r'"(?:[^"\\\n]|\\.)*"'
_WRAPPED = re.compile(r'Han\.tr\((' + _QUOTED + r')(?:,"combat")?\)')


def _translate(literal):
    key = next((t for t, _, _ in read(literal)), "")
    if key in _UI:
        return 'Han.tr(' + literal + ',"battleui")'
    if key in _COMBAT:
        return 'Han.tr(' + literal + ',"combat")'
    return literal


def _specialize(text):
    """Use the UI variant of a fragment already identified as display text."""
    def variant(m):
        localized = _translate(m[1])
        return localized if localized.endswith(',"battleui")') else m[0]
    return _WRAPPED.sub(variant, text)


# Legacy skills compose their hints inline. Only the hint and title are
# display arguments: labels, callbacks and favourite keys must stay verbatim.
_HINT = re.compile(r'\.(?:hint|disable|disableIf|show|showDisabled|add)\(|\bnew ButtonData\(|\.toolTipText\s*\+=')
_HINT_VAR = re.compile(
    r'^\s*(?:var )?(?:challengingShout|blaaaast[12]|(?:fire|stun)Grenade\d?|goonade[124578]|'
    r'stingername|period|liftWhat|liftWha2|word[123])(?::String)?\s*\+?=\s*'
)


_HINT_ARGS = {
    "hint": (0, 1), "disable": (0, 1), "disableIf": (1, 2),
    "show": (2, 3), "showDisabled": (1, 2), "add": (2, 3), "ButtonData": (2, 3),
}


def _tips(line):
    # Only literals in the tooltip arguments count. In particular, .add()
    # may have curry(cheatProperty,player,"HP",...) in the callback slot.
    assignment = _HINT_VAR.search(line) or re.search(r'\.toolTipText\s*\+=', line)
    stack = []
    chunks = []
    cursor = 0
    for match in TOKENS.finditer(line):
        token = match[0]
        before = line[:match.start()].rstrip()
        if token in ('(', '[', '{'):
            fn = re.search(r'(\w+)$', before) if token == '(' else None
            stack.append([fn[1] if fn else '', 0])
        elif token in (')', ']', '}') and stack:
            stack.pop()
        elif token == ',' and stack:
            stack[-1][1] += 1
        elif token.startswith('"'):
            call = next((frame for frame in reversed(stack) if frame[0]), None)
            if call:
                if call[1] not in _HINT_ARGS.get(call[0], ()):
                    continue
            elif not assignment or match.start() < assignment.end():
                continue
            if before.endswith(('==', '!=', '<=', '>=')):
                continue
            value = '""' if token in ('"s"', '"S"') else _translate(token)
            if value != token:
                chunks.extend((line[cursor:match.start()], value))
                cursor = match.end()
    chunks.append(line[cursor:])
    return _sentence_end(_specialize(''.join(chunks)))


def _sentence_end(line):
    # Han.ending sees punctuation sent as a separate call, not punctuation
    # concatenated after a weapon name or the final branch of a condition.
    line = re.sub(r'(\+\s*)Han\.tr\(("[.!?] *(?:\\n)+"),"combat"\)', r'\1\2', line)
    return re.sub(r'(\+\s*")([.!?]) *(?=(?:\\n)*"\))',
                  lambda m: m[1] + {'.': '。', '!': '！', '?': '？'}[m[2]], line)


def _venom(text):
    # Read the threshold from each original button, including the bite
    # submenu. disable() with no argument keeps the effect and mana lines.
    text = re.sub(r' \+ player\.tailVenom \+ "/" \+ player\.maxVenom\(\)(?=\);)', '', text)
    text = re.sub(r'(buttons\.add\("SpiderBite", spiderBiteAttack\)\.hint\()',
                  r'\1player.lowerBody == LowerBody.ATLACH_NACHA ? '
                  '"咬住对手，造成欲望伤害并削减体质。免疫欲望伤害的敌人不受影响。" : ', text)

    def preview(m):
        indent, condition, cost, disabled = m.groups()
        extra = ', true' if '* 10' in cost else ''
        return (indent + 'bd.toolTipText += Han.venomCost(player, ' + cost + extra + ');\n' +
                indent + condition + disabled + 'bd.disable();')

    return re.sub(
        r'(?m)^([ \t]*)(if \(player\.tailVenom < (25|player\.VenomWebCost\(\) \* (?:10|5))[^\n]*\{)'
        r'(\n[ \t]*)bd\.disable\([^\n]*You do not have enough (?:venom|webbing|poison)[^\n]*\);',
        preview, text)


def _gadgets(text):
    # The grenade menus share callbacks. Use the installed upgrades for
    # hints and keep the original buttons and favourite IDs.
    helper = Path(__file__).with_name('GadgetText.asinc').read_text('utf-8')
    actions = [('gadgetGoonade', 'Goonade'), ('gadgetStunGrenade', 'Stun Grenade'),
               ('gadgetFlasherbang', 'Flasherbang'), ('gadgetFireGrenade', 'Fire Grenade'),
               ('optionGoblinBomber', 'Goblin Bomber'), ('mechDynapunchGlove', 'Dynapunch Glove'),
               ('mechTazer', 'Taser')]
    for callback, item in actions:
        text = re.sub(r'(buttons\.add\([^,\n]+, ' + callback + r'\)\.hint\()[^\n]+;',
                      r'\1gadgetHint("' + item + '"));', text)
    text = re.sub(r'(?m)^\s*var (?:goonade[124578]|(?:fire|stun)Grenade\d?):String = [^\n]+;\n', '', text)
    # The English report assumes every opponent is stunned. In v3 the
    # independently applied lightning damage can still hit a resolute foe.
    text = re.sub(r'(outputText\(Han\.tr\("You pull the metal plug and throw the stun grenade [^\n]+?\))\);',
                  r'\1 + gadgetStun(1));', text)
    start = text.index('public function mechDynapunchGlove(')
    end = text.index('private function storedMomentumShared()', start)
    punch = text[start:end].replace('outputText(Han.tr(" stunning [monster his] for the round","combat"));',
                                    'outputText("，使目标眩晕 " + (player.perkv1(IMutationsLib.LivingWeaponIM) >= 4 ? 3 : 2) + " 回合");')
    text = text[:start] + punch.replace('outputText(".");', 'outputText("。");') + text[end:]

    # Use the callback's rates rather than the menu's two partially
    # updated local percentages. WrathChange returns the actual delta.
    anchor = 'public function warriorShout():void {'
    start = text.index('var wsr:Number', text.index(anchor))
    end = text.index('if (!player.hasStatusEffect(StatusEffects.CooldownWarriorShout))', start)
    helper = helper.replace('@SHOUT_GAIN@', text[start:end].rstrip())
    start = text.index('var cooldown:Number', end)
    end = text.index('player.createStatusEffect(StatusEffects.CooldownWarriorShout', start)
    helper = helper.replace('@SHOUT_COOLDOWN@', text[start:end].rstrip())
    text = text.replace(anchor, helper + '\n    ' + anchor)
    text = re.sub(r'var challengingShout:String =[^\n]+;\n'
                  r'(?:[ \t]*(?:if \(player\.has(?:Perk|StatusEffect)|var no[12]:Number|challengingShout |})[^\n]*\n)+'
                  r'[ \t]*bd = buttons\.add\("Warrior Shout", warriorShout\)\.hint\([^\n]+;',
                  'bd = buttons.add("Warrior Shout", warriorShout).hint(shoutHint());', text)
    return text.replace('pc.WrathChange(wsr);', r'''var delta:Number = pc.WrathChange(wsr);
        outputText("怒气" + (delta >= 0 ? "增加 " : "减少 ") +
            (Math.round(Math.abs(delta) * 100) / 100) + " 点。\n");''')


def _slime(text):
    text = re.sub(r'(, spreadSlime\)\.hint\()[^\n;]+;',
                  r'''\1"扩散一层黏液，不占行动。消耗生命上限的 10%（" +
                    Math.round(player.maxHP() * 10) / 100 + " 点）。" +
                    (player.HP < player.minHP() + player.maxHP() * 0.15 ? "当前生命不足。" : ""));''', text)
    text = re.sub(r'(, formSlimeArmy\)\.hint\()[^\n;]+;',
                  r'''\1"消耗已铺开的全部黏液，每层生成 " +
                    (player.hasPerk(PerkLib.DarkSlimeEmpressCore) ? 4 : 2) + " 只软泥怪。本次共 " +
                    (monster.getStatusValue(StatusEffects.SlimeSurround, 1) * (player.hasPerk(PerkLib.DarkSlimeEmpressCore) ? 4 : 2)) + " 只。");''', text)
    text = text.replace('var locText:String = "the ground.";', 'var locText:String = Han.tr("the ground.","combat");')
    return text.replace('Han.tr("(<b>","combat")+monster.getStatusValue(StatusEffects.SlimeSurround,1)+Han.tr("</b>)","combat")',
                        '"　<b>黏液层数：" + monster.getStatusValue(StatusEffects.SlimeSurround,1) + "</b>"')


def _mech_weapons(text):
    # v3 checks whether either source can cover the whole attack. The
    # flamer's payment path, unlike the laser, switches to armor at 100.
    entry = 'public function mechScatterLaser():void {'
    text = text.replace(entry, r'''private function hbWeaponHint(cost:int, flamer:Boolean):String {
        var stored:Number = flags[kFLAGS.SOULFORCE_STORED_IN_AYO_ARMOR];
        var text:String = flamer ? "喷射龙息，造成 " + Math.min(3, cost / 100) + " 段火焰伤害。"
                                : "发射 " + (cost / 100) + " 束激光，造成雷电伤害。";
        if (flamer && cost == 300) text += monster.plural ? "每段威力 ×1.3 ×2.5。" : "每段威力 ×1.3。";
        if (flamer && cost == 400) text += monster.plural ? "每段威力 ×1.75 ×6。" : "每段威力 ×1.75。";
        if (flamer && cost == 500) text += "Ⅴ型没有Ⅳ型的伤害倍率。";
        text += "\n消耗 " + cost + " 点魂力。护甲储量 " + Math.floor(stored) + "，自身 " + Math.floor(player.soulforce) + "。";
        if (stored < cost && player.soulforce < cost) return text + "两处不能合用，魂力不足。";
        if (flamer && stored >= 100 && stored < cost)
            return text + "储量已有 100 点，仍会从护甲扣除全部费用，储量将变为 " + (stored-cost) + "。";
        return text + (stored >= cost ? "本次从护甲扣除。" : "本次从自身扣除。");
    }

    ''' + entry)
    for label, callback, cost, flamer in [('DB Flamer', 'mechWhitefireBeamCannon', 'HBDBFC', 'true'),
                                          ('Scatter Laser', 'mechScatterLaser', 'LazorC', 'false')]:
        button = 'buttons.add("' + label + '", ' + callback + ')'
        text = re.sub(re.escape(button) + r'\.hint\([^\n;]+\);',
                      f'{button}.hint(hbWeaponHint({cost}, {flamer}));', text)
        text = re.sub(r'(< ' + cost + r' && player\.soulforce < ' + cost + r'\) bd\.disable\()[^\n;]+\);',
                      r'\1);', text)
    return text


def _tactics(text):
    # Use the same level checks and upkeep schedule as the v3 combat loop.
    # Keep the existing selection, cooldown and favourite handlers intact.
    start = text.index('public function soul1Drill():void')
    end = text.index('public function soul1Drill00():void', start)
    menu = text[start:end]
    levels = {int(rank): int(level) for level, rank in re.findall(
        r'if \(player\.level < (\d+)\) addButtonDisabled\(\d+, "(\d)"', menu)}
    costs = {int(rank): int(cost) for rank, cost in re.findall(
        r'if \(player\.statusEffectv1\(StatusEffects\.SoulDrill1\) == (\d)\) player\.soulforce -= (\d+);', text)}
    helper = Path(__file__).with_name('TacticText.asinc').read_text('utf-8')
    helper = helper.replace('@DRAIN@', json.dumps([0] + [costs[r] for r in range(1, 6)]))
    helper = helper.replace('@LEVELS@', json.dumps([0, 0] + [levels[r] for r in range(2, 6)]))
    for r in range(6):
        label = f'"{r} 档"' if r else '"停转"'
        menu = re.sub(rf'(addButton\(\d+, )"{r}"(, soul1Drill0{r}\))(?:\.hint\([^\n]*\))?;',
                      rf'\1{label}\2.hint(drillHint({r}));', menu)
        menu = re.sub(rf'(addButtonDisabled\(\d+, )"{r}", [^\n]*?;', rf'\1{label}, drillHint({r}));', menu)
    text = text[:start] + helper + '\n    ' + menu + text[end:]
    for callback, hint in [
        ('soul1Drill', 'drillHint()'), ('defendpose', 'defendHint()'), ('refreshbash', 'bashHint(true)'),
        ('seconwindGo', 'Han.tr("Enter your second wind, recovering from your wounds and fatigue once per battle.","combat")'
                        ' + "\\n" + fatigueNotice(player.fatigueLeft()/2)'),
    ]:
        text = re.sub(r'(buttons\.add\("[^"]+", ' + callback + r'\)\.hint\()[^\n]+?\);',
                      lambda m: m[1] + hint + ');', text)
    for method, label, mode in [('Wings', '自行起飞', 1), ('GoblinMech', '喷气背包', 2),
                                ('ByFlyingSword', '御剑飞行', 5), ('NoWings', '魂力飞行', 6),
                                ('FoxflamePelt', '狐火飞行', 7)]:
        text = re.sub(r'buttons\.add\("[^"]+", takeFlight' + method + r'\)\s*\.hint\([^\n]+\)',
                      f'buttons.add("{label}", takeFlight{method}).hint(flightHint({mode}, false))', text)
    return text


def _impacts(text):
    # Read the initial stun lengths from the attacks, not their old hints.
    # Ink spray's initial duration varies with the character.
    helper = Path(__file__).with_name('ImpactText.asinc').read_text('utf-8')
    header = 'public function tailSmackAttack():void'
    durations = {}
    for block in re.split(r'\bfunction\s+', text):
        duration = re.search(r'var stunDura:Number = (\d+);', block)
        if duration:
            durations[block.split('(', 1)[0]] = duration[1]

    def explain(m):
        line, callback = m.groups()
        if callback not in durations:
            return line
        return line + '\n            bd.toolTipText += impactHint("' + callback + '", ' + durations[callback] + ');'

    text = re.sub(r'(bd = buttons\.add\("[^"]+", (\w+)\)\.hint\([^\n]*?\);[ \t]*$)', explain, text, flags=re.M)
    ink = text.index('bd = buttons.add("Ink Spray", inkSpray);')
    end = text.index('if (monster.hasStatusEffect(StatusEffects.Blind)', ink)
    text = text[:end] + 'bd.toolTipText += impactHint("inkSpray", 0);\n            ' + text[end:]
    # Leap shares some disability messages with two unrelated attacks.
    def leap(m):
        block = m[0]
        for old, new in [('You\'re too low on wrath to use Power Shot (below 1%)', '跳跃需要至少 1% 的怒气。'),
                         ('<b>You need more time before you can perform Kick again.</b>', '跳跃仍在冷却中。'),
                         ("You can't use it indoor.", '原版在判定为户外的场地会禁用跳跃。')]:
            block = block.replace(old, new)
        return block
    text = re.sub(r'bd = buttons\.add\("Leap", makeLeap\).*?favbd\(bd, "Leap"\);', leap, text, flags=re.S)
    return text.replace(header, helper + '\n    ' + header)


def _channeling(text):
    # Keep the exact callbacks. Several different skills share the same
    # "Continue gathering energy" key, but only two pay on the second turn.
    start = text.index('btnStop.show("Stop", combat.stopChanneledSpecial,')
    end = text.index('break;/*', start)
    menu = text[start:end]
    menu = re.sub(r'btnStop.show\("Stop", combat.stopChanneledSpecial, [^\n]+;',
                  r'''var stopHint:String = "结束本回合，放弃引导。已消耗的资源不会返还。";
        if (chtype && (chtype.value1 == 5 || chtype.value1 == 6))
            stopHint = "结束本回合，放弃施法。尚未扣除施法消耗，也不会进入冷却。";
        if (isPlayerSilenced()) stopHint = "你已被沉默，无法继续引导。" + stopHint;
        btnStop.show("Stop", combat.stopChanneledSpecial, stopHint, "停止引导");''', menu)
    for method, label, prompt in [
        ('singCompellingAria', '咏叹调', '继续歌唱。'),
        ('startOniRampage', '鬼族暴走', '完成蓄力，进入暴走状态。'),
        ('OrgasmicLightningStrike', '高潮雷击', '继续积蓄电能。'),
        ('quadElementDragonBreath', '四象龙息', '释放凝聚的四种元素之力。'),
        ('PolarMidnight', '极夜', '本回合完成施法。'),
        ('MeteorShower', '流星雨', '本回合完成施法。'),
        ('buzzingTone', '嗡鸣曲', '继续哼唱。'),
        ('arigeanChargedShot', '蓄力射击', '用额外的巨口射出蓄好的能量。'),
        ('CeroHollow', '虚闪', '从双角之间射出凝聚的灵能。'),
        ('makeLeap', '跳跃', '从空中落下，发动强力一击。'),
    ]:
        tip = '"' + prompt + '"'
        if method in ('singCompellingAria', 'OrgasmicLightningStrike', 'buzzingTone'):
            tip += ' + (chatk.value1 == 1 ? "本回合继续准备，下回合可完成。" : "本回合完成。")'
        if method in ('PolarMidnight', 'MeteorShower'):
            spell = 'CombatAbilities.' + method
            tip += (' + "消耗法力 " + ' + spell + '.manaCost() + "，冷却 " + ' +
                    spell + '.calcCooldown() + " 回合。"')
        menu = re.sub(r'(btnContinue\.show\("Continue", [\w.]+\.' + method + r'(?:\.buttonCallback)?, )[^\n]+;',
                      lambda m: m[1] + tip + ', "继续引导·' + label + '");', menu)
    return text[:start] + menu + text[end:]


def _fury(name, text):
    # Use the invoked callback, not the printed grade: combination moves
    # advance by two relative to the current status, not to a fixed tier.
    for effect in ('berzerk', 'lustzerk'):
        for move in ('1and2', '2', '2and3', '3', '3and4', '4'):
            fn = effect + 'G' + move
            launch = move == '1and2'
            steps = 2 if 'and' in move and not launch else 1
            args = ', '.join((str(effect == 'lustzerk').lower(), str(steps), str(launch).lower()))
            owner = 'combat.' if name == 'MagicSpecials' else ''
            text = re.sub(r'(buttons\.add\("[^"]+", (?:mspecials\.)?' + fn + r'\));',
                          r'\1.hint(' + owner + 'furyText(' + args + '));', text)
            if name != 'MagicSpecials':
                continue
            start = text.index('public function ' + fn + '():void')
            end = text.index('player.HP -= Math.round(player.maxOverHP()', start)
            before = text[start:end]
            message = before.rindex('outputText(')
            text = text[:start+message] + 'outputText(combat.furyText(' + args + ', true));\n\t\t' + text[end:]
    return text


def _form_values(combat, magic):
    # Use the arithmetic before the first stat or status update in each
    # callback. The manual action and the automatic opener stay independent.
    def block(source, method, start, stop):
        a = source.index(start, source.index('function ' + method + '():void'))
        return source[a:source.index(stop, a)].rstrip()

    warrior = block(magic, 'warriorsrage007', 'var temp:Number;', "showStatUp('str')")
    warrior = warrior.replace('var oldHPratio:Number = player.hp100/100;', '')
    warrior += '\n' + block(magic, 'warriorsrage007', 'if (player.hasPerk(PerkLib.BerserkerArmor)',
                            'if (player.hasPerk(PerkLib.JobWarrior)')
    crinos = block(magic, 'assumeCrinosShape007', 'var temp1:Number', 'var oldHPratio:')
    asura = block(combat, 'assumeAsuraForm007', 'var temp1:Number', 'var oldHPratio:')
    oni = block(magic, 'startOniRampage', 'var onirampageDuration:', 'player.createStatusEffect(')
    helper = Path(__file__).with_name('CombatFormText.asinc').read_text('utf-8')
    for tag, body in [('WARRIOR', warrior), ('CRINOS', crinos), ('ASURA', asura), ('ONI', oni)]:
        helper = helper.replace('@' + tag + '@', body)
    return helper


def _form_menu(name, text):
    # Both menus open the same attacks. The howl, however, has different
    # requirements in the two menus and a single cost in its callback.
    magic = name == 'MagicSpecials'
    owner = 'combat.' if magic else ''
    hints = {
        'assumeCrinosShape': 'crinosHint()', 'assumeAsuraForm': 'asuraHint()',
        'assumeAtavismState': 'atavismHint()', 'startOniRampage': 'oniHint()',
        'asurasHowl': 'asuraHowlHint(50)' if magic else 'asuraHowlHint(100)',
        'activateTyrantState': 'tyrantHint()',
    }
    for count in (6, 8, 10, 12):
        hints[f'asuras{count}FingersOfDestruction'] = f'destructionHint({count})'
    for callback, hint in hints.items():
        pattern = r'(buttons\.add\("[^"]+", (?:(?:mspecials|combat)\.)?' + callback + r'\)\.hint\()[^\n]*\);'
        text = re.sub(pattern, lambda m: m[1] + owner + hint + ');', text)
    # ButtonData.requireWrath also appends a generic "cost". Apply hint
    # last so Tempest Trance can distinguish a minimum from a deduction.
    for move, hint in [('warriorsrage', 'warriorRageHint()'), ('berzerk', 'furyStartText(false)'),
                       ('lustzerk', 'furyStartText(true)')]:
        fn = re.escape(('' if magic else 'mspecials.') + move)
        button = r'(buttons\.add\("[^"]+", ' + fn + r'\))'
        old_hint = (r'\.hint\([^\n]+\);' if move == 'warriorsrage' else
                    r';\s*if \(player.hasPerk\([^\n]+\) \{\s*bd\.hint\([^\n]+\);'
                    r'\s*\} else if \(player.hasPerk\([^\n]+\) \{\s*bd\.hint\([^\n]+\);'
                    r'\s*\} else \{\s*bd\.hint\([^\n]+\);?\s*\}')
        title = ', "战士之怒"' if move == 'warriorsrage' else ''
        text = re.sub(button + old_hint + r'\s*bd\.requireWrath\(50\);',
                      r'\1.requireWrath(50).hint(' + owner + hint + title + ');', text)
    if magic:
        text = re.sub(r'(, (?:berzerk|lustzerk)G1and2\))(\.hint\(combat\.furyText\([^\n]+?\)\));\s*bd\.requireWrath\(50\);',
                      r'\1.requireWrath(50)\2;', text)
        # The legacy menu doubles a percentage bonus. The damage function
        # doubles the entire multiplier instead, including its base of 1.
        start = text.index('var boost:Number = 50;', text.index('if (player.hasStatusEffect(StatusEffects.KnowsTyrantState))'))
        end = text.index('if (player.hasStatusEffect(StatusEffects.TyrantState))', start)
        text = text[:start] + text[end:]
        text = re.sub(r'(, activaterFalseWeapon\)\.hint\()[^\n]*\);',
                      r'''\1"消耗 " + Math.round(player.maxLust() * 0.1) +
                " 点欲望。主手和副手近战攻击时，虚假武器各追加相应伤害的 20%；阳具矛改为 200%。");''', text)
    # In the original, the variable count was concatenated with "a pair".
    # Do not touch the callbacks or the English identifiers they compare.
    first = text.index('As you start to unleash your inner wrath, two additional faces emerge')
    start = text.rindex('outputText(', 0, first)
    end = text.index('\n', text.index('Finished assuming your Asura form', first))
    text = text[:start] + 'outputText(' + owner + 'asuraAwakening(' + str(magic).lower() + '));' + text[end:]
    if not magic:
        text = text.replace('+fingercount+Han.tr(" finger-shaped constructs',
                            '+({Six:"六", Eight:"八", Ten:"十", Twelve:"十二"})[fingercount]+Han.tr(" finger-shaped constructs')
    return text


def _herbal_medicine(text):
    # The original log prints the two raw numbers "power duration", even
    # when the status manager ignored the new dose because one was active.
    helper = Path(__file__).with_name('HerbalText.asinc').read_text('utf-8')
    start = text.index('public function calcHerbalismPower()')
    end = text.index('\n    }', text.index('public function Perfume()', start))
    s = text[start:end]
    s = s.replace('var power:Number = calcHerbalismPower();',
                  '''var woundsBefore:Number = player.statusEffectv1(StatusEffects.CombatWounds);
        var power:Number = calcHerbalismPower();''')
    s = s.replace('pc.HPChange(power,false, false);',
                  'var restored:Number = pc.HPChange(power,false, false);')
    s = s.replace('CommasForDigits(power *-1);', r'''outputText(" " + Math.round(restored * 100) / 100 + " 点生命。");
        var healed:Number = woundsBefore - player.statusEffectv1(StatusEffects.CombatWounds);
        if (healed > 0) outputText("\n战伤造成的生命上限损失减少了 " + Math.round(healed * 10000) / 100 + " 个百分点。");''')
    marker = 'else player.createStatusEffect(StatusEffects.PlayerRegenerate, 3, 0, 0, 1);'
    s = s.replace(marker, marker + r'''
            outputText("\n持续恢复：再生效果延长 3 回合，现剩 " + player.statusEffectv1(StatusEffects.PlayerRegenerate) + " 回合。");''')
    s = s.replace('var power:Number = calcHerbalismPower()*5;',
                  '''var fatigueBefore:Number = player.fatigue;
        var manaBefore:Number = player.mana;
        var soulBefore:Number = player.soulforce;
        var power:Number = calcHerbalismPower()*5;''')
    s = s.replace('+power+Han.tr(" resources.","combat")',
                  r''' + "\n消除疲劳 " + Math.round((fatigueBefore - player.fatigue) * 100) / 100 +
            " 点，恢复法力 " + Math.round((player.mana - manaBefore) * 100) / 100 +
            " 点、魂力 " + Math.round((player.soulforce - soulBefore) * 100) / 100 + " 点。"''')
    s = s.replace('for each (var buff:String in CombatAbilities.Cure.CurableBuffs)',
                  '''var targets:Array = cureTargets();
        var cursed:Boolean = player.statStore.hasBuff("Weakened") || player.statStore.hasBuff("Drained");
        for each (var buff:String in CombatAbilities.Cure.CurableBuffs)''')
    message = s.index('outputText(', s.index('public function Cure()'))
    after = s.index(';', message) + 1
    s = s[:after] + r'''
        if (targets.length) outputText("\n已解除：" + targets.join("、") + "。");
        if (cursed) outputText("\n已用解药减轻属性诅咒。");
        else if (!targets.length) outputText("\n没有可解除的异常状态。");''' + s[after:]
    for action, kind in [('Ginseng', 'TeasePotion'), ('Painkiller', 'ArmorPotion'),
                         ('Stimulant', 'AttackPotion'), ('Perfume', 'ArousalPotion')]:
        effect = 'StatusEffects.' + kind
        at = s.index('var power:', s.index('public function ' + action + '()'))
        s = s[:at] + 'var active:Boolean = player.hasStatusEffect(' + effect + ');\n        ' + s[at:]
        # Perfume prints the flavour text before creating the effect.
        msg = s.index('outputText(', at)
        result = s.index(';', msg) + 1
        line = re.sub(r'\s*\+\s*power\s*\+\s*" "\s*\+\s*duration\s*\+\s*""', '', s[msg:result])
        s = s[:msg] + line + s[result:]
        at = max(msg, s.index('player.createStatusEffect(' + effect, at))
        after = s.index(';', at) + 1
        s = (s[:after] + r'''
            outputText("\n" + (active ? "同类药效没有叠加或延长。原有效果：" : "") + activeHerb(''' +
             effect + '));' + s[after:])
    s = s.replace('if (player.hasPerk(PerkLib.ChemicalRage)) pc.WrathChange(Math.round(player.maxWrath() * 0.2));',
                  r'''if (player.hasPerk(PerkLib.ChemicalRage)) {
            var gained:Number = pc.WrathChange(Math.round(player.maxWrath() * 0.2));
            outputText("\n化学狂暴：怒气 +" + Math.round(gained * 100) / 100 + "。");
        }''')
    return text[:start] + helper + '\n    ' + s + text[end:]


def _grapple_ui(text):
    # The same labels open different actions according to the current hold.
    # The callback and the favourite ID must remain the original ones.
    for original, callback, label in [
        ('Coil', 'combat.HypnosisCoil', '催眠盘尾'),
        ('Maintain', 'combat.HypnosisMaintain', '维持催眠'),
        ('Hug', 'combat.bearHug', '熊抱挤压'),
        ('Squeeze', 'SceneLib.desert.nagaScene.nagaSqueeze', '蛇尾绞紧'),
        ('Squeeze', 'combat.ScyllaSqueeze', '触手绞紧'),
        ('Constrict', 'combat.TongueSqueeze', '长舌绞紧'),
        ('Constrict', 'combat.mummyConstrict', '绷带绞紧'),
        ('Strangulate', 'combat.WhipStrangulate', '长鞭绞勒'),
        ('Grab', 'SceneLib.desert.nagaScene.nagaPlayerConstrict', '蛇尾缠绕'),
    ]:
        text = text.replace(f'"{original}", {callback}', f'"{label}", {callback}')
    # The v3 tongue and bandage menus reuse a tooltip about wrapping.
    text = re.sub(r'(combat\.TongueSqueeze\)\.hint\()Han\.tr\("[^"]+","combat"\)',
                  r'\1"用长舌勒紧敌人。基础伤害取决于敌人的生命上限。疲劳消耗："', text)
    for callback, hint in [
        ('HypnosisCoil', '用尾巴缠住对手。25% 的几率解除催眠；否则保留催眠，并以剩余催眠计数作为缠绕计数。'),
        ('HypnosisMaintain', '继续催眠舞蹈，造成欲望伤害。不会重置催眠时间。'),
        ('HypnosisHeal', '施放一次「治疗」，随后解除催眠。'),
        ('HypnosisDarknessShard', '连续施放两次「暗影碎片」，随后解除催眠。'),
        ('HypnosisDuskWave', '连续施放两次「暮色波」，随后解除催眠。'),
        ('ScyllaLeggoMyEggo', '收回触手，解除触手擒抱，轮到对手行动。'),
        ('CrabLeggoMyEggo', '松开蟹钳，解除蟹钳擒抱，轮到对手行动。'),
        ('WhipLeggoMyEggo', '放开对手，解除长鞭擒抱，轮到对手行动。'),
        ('TelekineticGrabLeggoMyEggo', '收回念力，解除念力抓取，轮到对手行动。'),
        ('TongueLeggoMyEggo', '结束本次行动。此选项解除的是触手擒抱，长舌仍会缠着对手。'),
    ]:
        call = f', combat.{callback})'
        text = text.replace(call + ';', f'{call}.hint("{hint}");')
    text = text.replace(', combat.BearLeggoMyEggo);',
                        """, combat.BearLeggoMyEggo).hint(monster.hasStatusEffect(StatusEffects.MummyBandage) ?
                            "结束本次行动。此选项只解除熊抱，不能解开木乃伊绷带。" : "松开双臂，解除熊抱，轮到对手行动。");""")
    text = text.replace(', combat.BreakOutWeb);',
                        """, combat.BreakOutWeb).hint(monster.hasStatusEffect(StatusEffects.BloodWeb) ?
                            "结束本次行动。此选项只解除秘法蛛网，不能解开血网。" : "解除秘法蛛网，轮到对手行动。");""")
    text = text.replace(', combat.WhipStrangulate);',
                        ', combat.WhipStrangulate).hint("勒紧武器。基础伤害为对手生命上限的 10%～24%。疲劳消耗：" + physicalCost(20));')
    # The pincer checks the group cost first but debits the single cost.
    text = re.sub(r'(combat\.Guillotine\)\.hint\()',
                  r'\1(monster.plural ? "对付群体须预留 " + physicalCost(50) + " 点疲劳额度。" : "") + ', text)
    return text


def _grapple_specials(text):
    for original, callback, label in [
        ('Constrict', 'SceneLib.desert.nagaScene.nagaPlayerConstrict', '蛇尾缠绕'),
        ('Grab', 'combat.CancerGrab', '蟹钳擒抱'),
        ('Grab', 'bearGrab', '熊抱'),
        ('Grapple', 'scyllaGrapple', '触手擒抱'),
        ('Entangle', 'netEntangle', '战网投掷'),
        ('Entangle', 'AlrauneEntangle', '魔花纠缠'),
        ('Strangulate', 'AlrauneStrangulate', '魔花绞勒'),
    ]:
        text = text.replace(f'buttons.add("{original}", {callback})', f'buttons.add("{label}", {callback})')
    # Show the actual strength and speed penalty where its multiplier is
    # available. This move does not create the green spell's vine status.
    begin = text.index('outputText(', text.index('public function AlrauneEntangle()'))
    end = text.index('var EntangleNerf:Number;', begin)
    text = text[:begin] + text[end:]
    marker = 'player.createStatusEffect(StatusEffects.AlrauneEntangle,EntangleNerf,EntangleNerf,0,0);'
    text = text.replace(marker, r"""outputText("你使出「魔花纠缠」，藤蔓攀上[themonster]的身体。力量和速度倍率各降低 " +
            Math.round(EntangleNerf * 100) + " 个百分点。\n\n");
        """ + marker)
    return text


def _release_messages(text):
    # In v3 these three buttons clear a different hold or only one of two
    # webs. Keep the actions untouched and avoid announcing a false release.
    for callback, condition, message in [
        ('TongueLeggoMyEggo', 'ConstrictedTongue', '你试着收回长舌，却没能松开对手。'),
        ('BearLeggoMyEggo', 'MummyBandage', '你松开双臂，但绷带仍紧紧缠着对手。'),
        ('BreakOutWeb', 'BloodWeb', '你试着放开对手，但血网还在。'),
    ]:
        start = text.index('public function ' + callback + '()')
        opening = text.index('outputText(', start)
        text = (text[:opening] + f'if (monster.hasStatusEffect(StatusEffects.{condition})) '
                + f'outputText("{message}\\n\\n");\n    else ' + text[opening:])
    return text


def _combat_ui(text):
    # The skillId is also the save key. Localize only the preview of the slot.
    text = text.replace('+favSkills[i]+', '+favouriteName(favSkills[i])+')
    marker = 'private function favManualMenu('
    text = text.replace(marker, """private function favouriteName(key:String):String {
        if (key == "Grab" || key == "Constrict") return Han.tr(key, "battleui");
        return Han.tr(Han.tr(key, "combat"), "battleui");
    }

    """ + marker)
    text = text.replace('button(13).show("Manual Mode", function():void {',
                        'button(13).show(manualMode ? "关闭手动编辑" : "开启手动编辑", function():void {')
    text = text.replace('"Claws", combat.clawsRend', '"撕裂爪击", combat.clawsRend')
    text = text.replace('"Arouse", combat.SingArouse', '"催情曲", combat.SingArouse')
    text = text.replace('"Poison", combat.baseelementalattacks', '"毒素", combat.baseelementalattacks')
    text = text.replace('"Corruption", combat.baseelementalattacks', '"腐化", combat.baseelementalattacks')
    text = text.replace(' + monster.a + " [monster name]."', ' + Han.enemy(monster,monster.short) + "。"')
    text = text.replace('permanentgolemsendcost()*5));', 'permanentgolemsendcost()*5) + "</b>");')
    lines = []
    for line in text.splitlines(keepends=True):
        if 'outputText(' in line:
            line = _specialize(line)
        lines.append(line)
    text = ''.join(lines)
    # Only in manual mode does an ordinary click open the editing menu.
    # The shortcuts are not available then, even if Shift is held down.
    begin = text.index('outputText(', text.index('private function favManualMenu('))
    end = text.index('menu();', begin)
    text = text[:begin] + r'''outputText("<b>编辑常用栏</b>　" + favouriteName(skillId) + "\n\n");
        if (i >= 0) outputText("已放在第 " + (i + 1) + " 格。移除只会腾出栏位，不会遗忘技能。");
        else if (favCount == 0) outputText("没有常用栏位。请到「其他 → 快捷栏」分配栏位。");
        else if (favSkills.indexOf(null) < 0) outputText("常用栏已满。请先移除一项，或到「其他 → 快捷栏」增加栏位。");
        else outputText("选择「加入」会将此项放入常用栏第 " + (favSkills.indexOf(null) + 1) + " 格。");
        outputText("\n\n「使用」会施放技能或打开对应菜单。\n第一行操作后可继续编辑；第二行操作后会关闭手动编辑，恢复点击即使用。");
        ''' + text[end:]
    for action in ('add to', 'remove from'):
        message = f'Shift+click to {action} favourites'
        src = rf'Han.tr("\n\n{message}","battleui")'
        note = r'"\n\n手动编辑已开启，点击选择操作。"'
        if action == 'add to':
            note += r' : favSkills.indexOf(null) < 0 ? "\n\n常用栏没有空位。可在「其他 → 快捷栏」调整栏位。"'
        text = re.sub(r'bd\.toolTipText \+= [^\n]*' + re.escape(message) + r'[^\n]*;',
                      lambda m: f'bd.toolTipText += (manualMode ? {note} : {src});', text)
    return text


def _breaths(text):
    # The button caption and the saved favourite ID differ for most
    # breaths. Replace only the tooltip text and keep the actual gate:
    # e.g. the sap button checks DragonFaerieBreathCooldown.
    start = text.index('bd = buttons.add("Dragon(Acid)",')
    end = text.index('favbd(bd, "True Dragon Breath");', start)
    menu = text[start:end]
    menu = re.sub(
        r'(buttons\.add\("[^"]+", (?:dragon(\w+)Breath|quadElementDragonBreath)\)(?:;\s*bd)?\.hint\()'
        r'Han\.tr\(' + _QUOTED + r',"combat"\)',
        lambda m: m[1] + 'breathHint("' + (m[2] or 'QuadElement') + '")', menu)
    menu = re.sub(r'(if\(player\.hasStatusEffect\((StatusEffects\.Dragon\w+BreathCooldown)\)\) \{\s*bd\.disable\()'
                  r'Han\.tr\(' + _QUOTED + r',"combat"\)',
                  r'\1bd.toolTipText + breathWait(player.statusEffectv1(\2))', menu)
    text = text[:start] + menu + text[end:]
    # Keep the callbacks, resource checks, and favourite IDs. The
    # original advisory cooldowns (2, 5, 8, 10) are not the timers set.
    for fn, kind, label in (
        ('fenrirFreezingBreath', 'Fenrir', '芬里尔冰息'),
        ('yetiFreezingBreath', 'Yeti', '雪怪冰息'),
        ('hydraAcidBreath', 'Hydra', '九头蛇酸息'),
        ('ushiOnnaToxicBreath', 'Toxic', '牛女毒息'),
        ('phoenixfireBreath', 'Phoenix', '凤凰火息'),
        ('azureflameBreath', 'Azureflame', '苍炎吐息'),
        ('AcidSpitHollow', 'Hollow', '虚化喷酸'),
        ('acidSpitCaveWyrm', 'Wyrm', '亚龙喷酸'),
    ):
        title = '九头蛇酸液吐息' if kind == 'Hydra' else label
        text = re.sub(r'bd = buttons\.add\("[^"]+", ' + fn + r'(?=[,)])[^\n;]*\);',
                      f'bd = buttons.add("{label}", {fn}).hint(otherBreathHint("{kind}"), "{title}");', text)
    text = re.sub(
        r'(?m)^([ \t]*if \(player\.hasStatusEffect\((StatusEffects\.Cooldown(?:FreezingBreath(?:Yeti)?|'
        r'HydraAcidBreath|ToxicBreathUshiOnna|PhoenixFireBreath|AzureflameBreath|AcidSpit))\)\) \{\s*bd\.disable\()'
        r'Han\.tr\(' + _QUOTED + r',"combat"\)',
        r'\1bd.toolTipText + breathWait(player.statusEffectv1(\2), false)', text)
    helper = Path(__file__).with_name('BreathText.asinc').read_text('utf-8')
    anchor = 'private function dragonBreathsCooldownManagement(type:Number):void {'
    return text.replace(anchor, helper + '\n    ' + anchor)


def _foxflame(text):
    # The first upkeep is paid after the enemy's response on the same
    # turn. It takes HP at every ectoplasm tier, unlike the initial cast.
    anchor = 'public function lightupFoxflamePelt():void {'
    text = text.replace(anchor, r'''private function foxPeltHint(active:Boolean):String {
        var nine:Boolean = player.tailCount >= 9;
        var tier:int = player.perkv1(IMutationsLib.EctoplasmicEssenceIM);
        var speed:Number = player.speStat.core.value * 0.1 * (player.tailCount - 5);
        if (nine) speed *= 2;
        if (tier >= 2) speed *= combat.ectoplasmEsseBon();
        var soul:int = (nine ? 25 : 50) * soulskillCost() * soulskillcostmulti();
        var mana:Number = spellCost((nine ? 50 : 100) * kitsuneskill2Cost());
        var cost:String = soul + " 点魂力、" + mana + " 点法力";
        var blood:String = "、" + soul + " 点生命值";
        var text:String = active ? "熄灭狐火，结束加速和攻击附带的火焰效果。消耗一回合。" :
            "速度 +" + Math.round(speed) + "，部分攻击附带火焰伤害。" + (nine ? "还能借狐火飞行。" : "") +
            "\n开启消耗：" + cost + (tier >= 4 ? blood : "") + "。";
        return text + "\n每次敌方行动后维持消耗：" + cost + (tier >= 1 ? blood : "") + "。" +
            (active ? "熄灭后不再扣除。" : "开启当回合也会扣除。");
    }

    ''' + anchor)
    text = re.sub(r'(, lightupFoxflamePelt, )[^\n;]+?\);', r'\1foxPeltHint(false));', text)
    return re.sub(r'(, extinguishFoxflamePelt\)\.hint\()[^\n;]+?\);', r'\1foxPeltHint(true));', text)


def _mech_stealth(text):
    # PhysicalSpecials takes one payment from either pool on activation.
    # Monster's InvisibleOrStealth tick ends if either pool is short;
    # otherwise it can only reach the branch that spends mech reserves.
    text = re.sub(r'buttons\.add\("(?:Invisibility|Camouflage)", StealthModeActivate\)\.hint\([^\n;]+;',
                  'buttons.add("机甲隐形", StealthModeActivate).hint(mechStealthHint());', text)
    text = text.replace('buttons.add("Visibility", StealthModeDeactivate)',
                        'buttons.add("机甲显形", StealthModeDeactivate)')
    anchor = 'public function StealthModeActivate():void {'
    return text.replace(anchor, r'''private function mechStealthHint():String {
        var cost:int = combat.StealthModeMechCost();
        var stored:Number = flags[kFLAGS.SOULFORCE_STORED_IN_AYO_ARMOR];
        var text:String = "启动消耗 " + cost + " 点魂力，" +
            (stored >= cost ? "从机甲储备中扣除。" : "机甲储备不足，全部从自身扣除。");
        if (player.keyItemvX("HB Stealth System", 1) < 1) return text + "隐形 1 回合。";
        return text + "\n维持隐形时，机甲储备和自身魂力都须至少有 " + cost +
            " 点。每回合只扣机甲储备，任一不足就会显形。隐形时，机甲偷袭的伤害倍率翻倍。";
    }

    ''' + anchor)


def _physical_cost_hints(text):
    # The button checks the unmodified threshold. Most callbacks then pass
    # that value through USEFATG_PHYSICAL, which applies a second discount.
    # Orca Play checks 30 but charges for 10. Neither egg throw spends
    # fatigue; Multi Slash applies both discounts after the menu check.
    def gate(m):
        label, cost = m['action'], m['gate']
        if label == 'orcaPlay':
            charge = 'physicalCost(physicalSpecialsCost(10))'
        elif label in ('EggthrowAttack', 'OmniEggthrowAttack'):
            charge = '0'
        else:  # terrifyingHowl
            charge = 'monster is EncapsulationPod || monster.inte == 0 || monster is LivingStatue ? 10 : physicalCost(' + cost + ')'
        return m['button'] + f'physicalGate(bd, {cost}, {charge});'

    text = re.sub(r'(?P<button>bd = buttons\.add\("[^"]+", (?P<action>orcaPlay|(?:Omni)?EggthrowAttack|terrifyingHowl)\)'
                  r'\.hint\([^\n]+;\s*)bd\.requireFatigue\((?P<gate>physicalSpecialsCost\(\d+\))\);', gate, text)
    # Ink Spray replaces its description after calling requireFatigue.
    # Display the cost only after both versions of the hint are in place.
    text = re.sub(r'(bd = buttons\.add\("Ink Spray", inkSpray\);)\s*bd\.requireFatigue\(physicalSpecialsCost\(30\)\);'
                  r'([\s\S]+?bd\.toolTipText \+= impactHint\("inkSpray", 0\);)',
                  r'\1\2\n            bd.requireFatigue(physicalSpecialsCost(30));', text)
    text = re.sub(r'bd\.requireFatigue\((physicalSpecialsCost\([^;\n]+\))\);',
                  r'physicalGate(bd, \1);', text)
    text = re.sub(r'bd\.requireFatigue\((mMSC(?:\*3)?)\);',
                  r'physicalGate(bd, \1, physicalCost(physicalSpecialsCost(\1)));', text)
    # The two mech callbacks use a single reserve, never a mixture of the
    # two. On foot both checks happen after the player clicks the skill.
    for method, style in [('sneakAttack', '近战'), ('sneakAttackRange', '远程')]:
        text = re.sub(r'(, ' + method + r'Mech\)\.hint\()[^\n;]+;',
                      r'\1"驾驶机甲发动' + style + '偷袭，隐形时伤害倍率翻倍。消耗 100 点魂力，" + '
                      '(flags[kFLAGS.SOULFORCE_STORED_IN_AYO_ARMOR] >= 100 ? '
                      '"从机甲储备中扣除。" : "机甲储备不足，全部从自身扣除。"));', text)
        cost = 'player.hasPerk(PerkLib.PhantomStrike) ? 40 : 20' if method == 'sneakAttack' else '20'
        text = re.sub(r'(, ' + method + r'\)\.hint\([^\n;]+)\);',
                      r'\1 + sneakCost(physicalSpecialsCost(' + cost + ')));', text)
    text = re.sub(r'(, archerBarrage\)\.hint\()[^\n;]+;',
                  r'\1"每轮齐射 6 支箭，造成范围伤害，疲劳 +" + bowCost(200) + "。剩余耐力不足时停止齐射。");', text)
    anchor = 'private function physicalSpecialsCost(mod:Number):Number {'
    return text.replace(anchor, r'''private function sneakCost(gate:Number):String {
        return "\n需有 " + gate + " 点剩余耐力，疲劳 +" + Math.round(physicalCost(gate) * 100) / 100 +
            "。" + (player.fatigueLeft() < gate ? "当前耐力不足。" : "");
    }

    private function physicalGate(bd:ButtonData, gate:Number, charge:Number = NaN):void {
        var hint:String = bd.toolTipText;
        bd.requireFatigue(gate);
        if (isNaN(charge)) charge = physicalCost(gate);
        if (charge == gate) return;
        bd.toolTipText = hint + "\n需有 " + Math.round(gate * 100) / 100 + " 点剩余耐力，" +
            (charge ? "通常增加 " + Math.round(charge * 100) / 100 + " 点疲劳。" : "使用时不增加疲劳。") +
            (player.fatigueLeft() < gate ? "当前耐力不足。" : "");
    }

    ''' + anchor)


def _phasing_hints(text):
    # Natural Instincts tries to create the active effect again, not its
    # cooldown. StatusEffectManager ignores a second instance of the same
    # status, so recasting does not refresh the timer.
    for method in ('EverywhereAndNowhere', 'ShadowTeleport'):
        text = re.sub(r'(, ' + method + r'\)\.hint\()[^\n;]+;',
                      r'\1phaseHint(StatusEffects.' + method + '));', text)
    anchor = 'public function EverywhereAndNowhere():void {'
    return text.replace(anchor, '''private function phaseHint(effect:StatusEffectType):String {
        var turns:int = 6;
        var rank:int = player.perkv1(IMutationsLib.DiagonalMindIM);
        if (effect == StatusEffects.EverywhereAndNowhere && rank >= 2) turns += 2 * (rank - 1);
        var text:String = "种族闪避权重从 30 提高到 80，持续 " + turns + " 回合。" +
            "使用合适的武器即可发动近战或远程偷袭，无须先让敌人眩晕、失明或分心。";
        if (player.hasPerk(PerkLib.NaturalInstincts))
            return text + "「自然本能」使此技能没有冷却，但效果持续期间重用不会刷新时间。";
        return text + "初始冷却 10 回合。";
    }

    ''' + anchor)


def _special_gates(text):
    # These casts only test the resource on the button. Keep the original
    # require* check but replace its generic "cost" line after the check.
    for method, resource, threshold, hint in (
            ('CursedRiddle', 'Fatigue', 'spellCost(50)', 'riddleHint'),
            ('greenCovenant', 'Mana', 'spellCostWhite(1250)', 'covenantHint'),
            ('winterFlash', 'Fatigue', 'spellCost(200)', 'winterFlashHint'),
            ('Fascinate', 'Fatigue', 'spellCost(30)', 'fascinateHint')):
        text = re.sub(r'(bd = buttons\.add\("[^"]+",\s*' + method + r')(?:, |\)\.hint\()'
                      r'(Han\.tr\("[^\n]+?","combat"\))\);(\s*bd\.require' +
                      resource + r'\(' + re.escape(threshold) + r'(?:, true)?\));',
                      r'\1);\3.hint(\2 + ' + hint + '(' + threshold + '));', text)
    text = re.sub(r'(, paralyzingTouch\)\.hint\([^\n]+?\));',
                  r'\1;\n            if (player.hasStatusEffect(StatusEffects.DarkRitual)) bd.toolTipText += '
                  r'"\\n黑暗仪式额外消耗 " + Math.round(player.maxHP() * 0.1) + " 点生命值。";', text)
    text = re.sub(r'(,fireballuuuuu\)\.hint\([^\n]+?\));',
                  r'\1;\n            bd.toolTipText += "\\n反噬几率 " + (player.hasStatusEffect(StatusEffects.WebSilence) ? 100 : 20) + '
                  r'"%。反噬时额外增加 10 点疲劳，并承受 10～29 点基础火焰伤害。";', text)
    anchor = 'public function CursedRiddle():void {'
    return text.replace(anchor, r'''private function riddleHint(gate:Number):String {
        var turns:int = Math.max(0, 8 - combat.breathSpecialsCooldown(0) -
            (player.hasPerk(PerkLib.NaturalInstincts) ? 1 : 0));
        return "\n需有 " + gate + " 点剩余耐力，施放不增加疲劳。" +
            (player.fatigueLeft() < gate ? "当前耐力不足。" : "") + "初始冷却 " + turns + " 回合。";
    }

    private function specialThreshold(gate:Number):String {
        if (player.hasPerk(PerkLib.BloodMage)) return "\n血法师不受剩余耐力限制。";
        return "\n需有 " + gate + " 点剩余耐力。" + (player.fatigueLeft() < gate ? "当前耐力不足。" : "");
    }

    private function winterFlashHint(gate:Number):String {
        return (monster.cor > 0 ? "当前会攻击对手。" : "注意：当前会治疗对手！") +
            specialThreshold(gate) + "施放不增加疲劳，扣除 " + Math.min(player.mana, gate) + " 点法力。" +
            (player.hasStatusEffect(StatusEffects.DarkRitual) ?
                "黑暗仪式额外消耗 " + Math.round(player.maxHP() * 0.1) + " 点生命值。" : "");
    }

    private function fascinateHint(gate:Number):String {
        var text:String = specialThreshold(gate);
        if (monster.hasStatusEffect(StatusEffects.Shell)) return text + "对手躲在壳中，无法生效。";
        if (monster is EncapsulationPod || monster.inte == 0) return text + "对手不受影响，疲劳 +1。";
        var rank:int = player.perkv1(IMutationsLib.BlackHeartIM);
        var turns:int = 4 - (rank >= 2 ? 1 : 0) - (rank >= 4 ? 1 : 0) -
            (player.hasPerk(PerkLib.NaturalInstincts) ? 1 : 0);
        return text + "疲劳 +" + physicalCost(30) + "，初始冷却 " + turns + " 回合。" +
            (monster.lustVuln == 0 ? "对手免疫欲望伤害，无法生效。" :
            monster.hasStatusEffect(StatusEffects.Stunned) ? "不会刷新已有的眩晕。" :
            "使对手眩晕 " + (rank >= 3 ? 2 : 1) + " 回合。");
    }

    private function covenantHint(gate:Number):String {
        var rank:int = player.perkv1(IMutationsLib.ElvenSharpEyesIM);
        var rate:Number = rank >= 4 ? 17.5 : rank >= 3 ? 18.75 : 25;
        var lust:Number = Math.round(player.maxLust() * 0.05 * (1 + 0.25 * Math.max(0, rank - 2)));
        return "所受伤害降至 " + rate + "%，每回合承受 " + lust + " 点基础欲望伤害。" +
            "\n需有 " + gate + " 点法力，施放不扣法力。" + (player.mana < gate ? "当前法力不足。" : "") +
            "初始冷却 " + (rank >= 4 ? 11 : 12) + " 回合。可在法术菜单解除。";
    }

    ''' + anchor)


def _cooldown_hints(name, text, timers):
    # Only describe the uniform v3 tick path, not hourly timers, separate
    # spell systems, or combat statuses for which v3 never decrements v1.
    owner = '' if name == 'Combat' else 'combat.'

    def wait(m):
        condition, key = m.groups()
        if key not in timers:
            return m[0]
        return condition + owner + 'remainingCooldown(StatusEffects.' + key + ', bd.text));'

    text = re.sub(r'(if\s*\(player\.hasStatusEffect\(StatusEffects\.(Cooldown\w+)\)'
                  r'(?: && !player\.hasPerk\(PerkLib\.ChallengingShout\w+\))*\)\s*(?:\{\s*)?bd\.disable\()'
                  r'Han\.tr\([^\n;]+\);', wait, text)
    if name == 'PhysicalSpecials':
        text = _physical_cost_hints(text)
        text = _mech_stealth(text)
        text = re.sub(r'buttons\.add\("Tazer", automataTazer\)\.hint\([^\n;]+;',
                      '''buttons.add("尾缆电击", automataTazer).hint("用尾部电缆释放电流，造成雷电伤害。" +
                (monster.monsterIsStunned() ? "不会延长已有的眩晕。" :
                "使对手眩晕 " + (player.perkv1(IMutationsLib.LivingWeaponIM) >= 4 ? 2 : 1) + " 回合。"));''', text)
        # Both Sonido buttons reuse Pacisci's English barrier tooltip.
        # Their cooldowns tick down, but the combat statuses which also
        # block reuse stay until combat ends. Only EVASION_EVADE counters.
        for method, attack in [('sonidoPelea', '近战'), ('sonidoPistola', '远程')]:
            text = re.sub(r'(buttons\.add\("[^"]+", ' + method + r', )[^\n]+;',
                          r'\1"每场限用一次。普通闪避权重 +45，持续至战斗结束。以普通闪避躲过敌人的攻击时，发动' +
                          attack + '反击。飞行闪避不触发反击。疲劳 +" + spellCost(40) + "。");', text)
            old = 'combat.remainingCooldown(StatusEffects.Cooldown' + method[0].upper() + method[1:] + ', bd.text)'
            text = text.replace(old, 'Han.button(bd.text) + "已生效，本场不能再次使用。"')
        text = re.sub(r'(, archerSidewinder\)\.hint\()[^\n;]+;',
                      r'\1sidewinderHint());', text)
        anchor = 'public function archerSidewinder():void {'
        text = text.replace(anchor, r'''private function sidewinderHint():String {
        var shots:int = Math.min(6, player.calculateMultiAttacks(false));
        var cost:Number = bowCost(200 * shots);
        return "每场限用一次。射出一支必中箭，对野兽或兽化人的基础伤害变为 " + (10 * shots) +
            " 倍。\n需有 " + cost + " 点剩余耐力。" + (player.fatigueLeft() < cost ? "当前耐力不足。" : "");
    }

    ''' + anchor)
    elif name == 'MagicSpecials':
        text = _special_gates(_phasing_hints(text))
        text = re.sub(r'(, Displacement\)\.hint\()[^\n;]+;',
                      r'\1"高速瞬移，闪避额外 +50，持续 6 回合。每场战斗限用一次。");', text)
        text = re.sub(r'(, arigeanFinalityBarrage\)\.hint\()[^\n;]+;',
                      r'''\1"每场限用一次。献祭自身生命上限的 " +
                Math.round(amount * 100) + "%（" + Math.round(player.maxHP() * amount) + " 点）。敌人失去生命上限的 " +
                ((player.hasStatusEffect(StatusEffects.DarkRitual) ? 90 : 30) * (player.armor == armors.P_REGAL ? 1.5 : 1)) + "%。");''', text)
    return text


def _mindbreaker_hints(text):
    # All three skills check fatigue but call useMana, not fatigue, on use.
    # Keep the exact threshold. Resolve the display after requireFatigue
    # has applied its availability check and generic tooltip.
    for method in ('mindThrust', 'mindBlast', 'mirrorImage'):
        pattern = (r'(buttons\.add\("[^"]+", ' + method + r'\))\.hint\([^\n]+;\s*'
                   r'bd\.requireFatigue\((combat\.psionicAttacksCostChange\(100\))\);')
        text = re.sub(pattern, r'\1.requireFatigue(\2).hint(mindSkillHint("' + method + r'", \2));', text)
    anchor = 'public function mindThrust():void {'
    text = text.replace(anchor, r'''private function mindSkillHint(move:String, gate:Number):String {
        var info:String = "所需剩余耐力：" + gate + " 点。";
        if (player.fatigueLeft() < gate) info += "当前耐力不足。";
        var charge:Number = combat.finalSpellCost(gate, USEFATG_MAGIC_NOBM);
        info += "施放时不增加疲劳，扣除法力 " + Math.min(charge, player.mana) + " 点。";
        var hasBrain:Boolean = player.hasPerk(PerkLib.MindbreakerBrain1toX);
        var rank:int = hasBrain ? player.perkv1(PerkLib.MindbreakerBrain1toX) : 0;
        if (move == "mindThrust") {
            if (player.hasStatusEffect(StatusEffects.DarkRitual))
                info += "黑暗仪式还会消耗 " + Math.round(player.maxHP() * 0.1) + " 点生命。";
            return "以念力刺穿对手的心智，造成精神伤害。" +
                (hasBrain ? "「摧心魔之脑」使伤害提高 " + (rank + 1) * 50 + "%。" : "") + "\n" + info;
        }
        var bonus:int = (rank + 1) / 2;
        if (move == "mindBlast") {
            var turns:int = 2 + (player.hasPerk(PerkLib.PsionicEmpowerment) ? Math.min(5, bonus) : 0);
            return "每场限用一次。造成欲望伤害，使对手眩晕 " + turns + " 回合。\n" + info;
        }
        var images:int = 2 + Math.round(player.inte / 100) + Math.min(10, bonus) + rank;
        return "幻象数量：" + player.statusEffectv1(StatusEffects.MirrorImage) + " → " + images + "。" +
            (monster.hasPerk(PerkLib.TrueSeeing) ? "目标有「真实视野」，能识破幻象。" :
                "幻象有机会替你挡下攻击，每挡一次消失一个。") + "\n" + info;
    }

    ''' + anchor)
    # Recasting sets the total to current capacity. We can lose images
    # when intelligence is lower than on the previous cast.
    return re.sub(r'outputText\(Han\.tr\("You weave back the spell, resplenishing [^\n]+;',
                  lambda _: r'''outputText("你重新编织幻象。施法后共有 " +
            (player.statusEffectv1(StatusEffects.MirrorImage) + numberOfImage) + " 个幻象。\n\n");''', text)


def _psionic_healing(name, text):
    # The first skill checks 0.6 but passes 6 to the effect. Later tiers
    # have their own, sometimes undiscounted, stamina requirements.
    if name == 'MagicSpecials':
        text = re.sub(r'(buttons\.add\("Vitakinesis", combat\.activateVitakinesis, )[^\n]+;',
                      r'\1"选择灵能治疗的强度。将鼠标移到各档上，可查看所需耐力和基础治疗量。");', text)
        return re.sub(
            r'(bd = buttons\.add\("Psionic Curing", curry\(combat\.activatePsionicCuring, ([\d.]+, [\d.]+)\))'
            r', [^\n]+;\s*bd\.requireFatigue\(([^\n]+)\);',
            r'\1).requireFatigue(\3).hint(combat.psionicCureInfo(\2, \3));', text)
    start = text.index('public function activateVitakinesis():void')
    end = text.index('public function activatePsionicCuring(', start)

    def option(m):
        button, rates, condition, minimum = m.groups()
        return (button + ', "剩余耐力不足，至少需要 " + ' + minimum + ' + " 点。", ' +
                condition + ', psionicCureInfo(' + rates + ', ' + minimum + '));')

    menu = re.sub(r'(addButtonIfTrue\(\d+, "[^"]+", curry\(activatePsionicCuring, ([\d.]+, [\d.]+)\))'
                  r', "[^"]+", (\(player\.fatigue <= player\.maxOverFatigue\(\) - (Math\.round\([^\n]+?\))\)), "[^"]+"\);',
                  option, text[start:end])
    helper = r'''public function psionicCureInfo(rate:Number, scale:Number, minimum:Number):String {
        var cost:Number = spellCost(Math.round(player.maxFatigue() * rate * psionicAttacksCostDecrease()));
        var info:String = "所需剩余耐力：" + minimum + " 点。";
        if (player.fatigueLeft() < minimum) return info + "当前耐力不足。";
        if (rate == 6) info += "\n发动门槛为耐力上限的 60%，结算疲劳时的基础值为上限的 600%。";
        info += "\n" + fatigueNotice(Math.min(cost, player.fatigueLeft()));
        info += "\n基础治疗量为生命上限的 " + Math.round(rate * scale * 100) +
            "%（约 " + Math.round(player.maxHP() * rate * scale) + " 点）。";
        if (player.hasPerk(PerkLib.VitakinesisEx)) {
            info += "\n生命操控（Ex）：治疗可暴击。" + (flags[kFLAGS.IN_COMBAT_VITAKINESIS_USED]
                ? "本回合已用过，再用会结束行动。" : "本回合首次使用不占行动。");
        }
        return info;
    }

    '''
    return text[:start] + helper + menu + text[end:]


def _focus_hints(name, text):
    # The old and new combat menus check different resources for the same
    # action. Keep those checks intact and distinguish them from the payment.
    if name == 'Combat':
        anchor = 'public function activateSwordIntentAura():void {'
        text = text.replace(anchor, r'''public function focusUpkeep(sword:Boolean):String {
        var charge:Number = physicalCost(sword ? 10 : costOfPsychoBarrier());
        if (player.hasStatusEffect(StatusEffects.AlterBindScroll3) ||
            player.hasStatusEffect(StatusEffects.AlterBindScroll5) || player.hasPerk(PerkLib.Undeath))
            charge = 0;
        var info:String;
        var cost:String = "疲劳 +" + charge;
        if (sword) {
            var first:Boolean = player.hasPerk(PerkLib.SwordImmortalFirstForm);
            info = "速度 +" + Math.round(player.speStat.core.value * (first ? 0.2 : 0.05)) +
                "，附加伤害为原伤害的 " + (first ? 125 : 110) + "%。";
            cost = "魂力 −" + int(10 * soulskillCost() * soulskillcostmulti()) + "、" + cost;
        } else {
            var superior:Boolean = player.hasPerk(PerkLib.SuperiorPsychicBarrier);
            info = "护甲物防和魔防 +" + (superior ? 30 : 10) + "%，体质 +" +
                Math.round(player.touStat.core.value * (superior ? 0.03 : 0.01)) + "。";
            if (player.hasPerk(PerkLib.PsychicShield))
                info += "精神抗性 +" + (player.hasPerk(PerkLib.SuperiorPsychicShield) ? 120 : 40) + " 个百分点。";
        }
        return "\n" + info + "\n开启时及每次敌人行动后：" + cost + "。开启当回合也要维持。";
    }

    ''' + anchor)
    owner = '' if name == 'Combat' else 'combat.'

    def label(match):
        block, skill, checks = match.group(0), match[1], match[2]
        for resource in re.findall(r'bd\.require(\w+)\(', checks):
            caption = {'Fatigue': '所需剩余耐力', 'Mana': '法力门槛（不扣除）', 'Soulforce': '魂力门槛'}[resource]
            block += f'\n            bd.toolTipText = bd.toolTipText.replace(Han.tr("\\n{resource} cost: "), "\\n{caption}：");'
        if skill in ('SwordIntentAA', 'Psycho-Barrier/On'):
            return block + '\n            bd.toolTipText += ' + owner + 'focusUpkeep(' + (
                'true' if skill == 'SwordIntentAA' else 'false') + ');'
        # Telekinetic Grab (including the vampire variant) and Stop Hitting
        # Yourself call fatigue with USEFATG_MAGIC_NOBM, not useMana.
        base = '200' if 'requireFatigue(200)' in checks else owner + 'psionicAttacksCostChange(100)'
        return block + r'''
            bd.toolTipText += "\n本次疲劳 +" + (player.hasPerk(PerkLib.Undeath) ||
                player.hasStatusEffect(StatusEffects.AlterBindScroll3) ||
                player.hasStatusEffect(StatusEffects.AlterBindScroll5) ? 0 : spellCost(''' + base + ')) + "。";'

    text = re.sub(r'bd = buttons\.add\("(SwordIntentAA|Psycho-Barrier/On|Telekinetic Grab|Stop Hitting Yourself)",[^\n]+'
                  r'((?:\s*bd\.require(?:Fatigue|Soulforce|Mana)\([^\n]+;)+)', label, text)
    return text.replace('addButton(4, "Release", combat.TelekineticGrabLeggoMyEggo);',
                        'addButton(4, "Release", combat.TelekineticGrabLeggoMyEggo).hint("解除念力抓取，轮到对手行动。");')


def _vampire_hints(text):
    # Each menu entry passes its actual stack count to the same callback.
    # Quote the base recovery, before caps and any healing modifiers.
    def recovery(m):
        call, kind, stacks = m.groups()
        stat, unit = ('maxHP', '生命值') if kind == 'Health' else ('maxMana', '法力')
        return (call + ' + "消耗 ' + stacks + ' 层（当前 " + player.statusEffectv1(StatusEffects.VampireThirst) + '
                '" 层），基础回复量为' + unit + '上限的 ' + str(5 * int(stacks)) + '%（" + '
                'Math.round(player.' + stat + '() * 0.05 * ' + stacks + ') + " 点）。"')

    text = re.sub(r'(curry\(VampireThirstStacksTo(Health|Mana), (\d+)\), Han\.tr\("[^\n"]+","combat"\))',
                  recovery, text)
    for name, cooldown in [('EclipsingShadow', '20'), ('SonicScream', '12 - combat.breathSpecialsCooldown(0)')]:
        text = re.sub(r'(, ' + name + r', Han\.tr\("[^\n"]+","combat"\))',
                      r'\1 + "初始冷却 " + Math.max(0, ' + cooldown +
                      ' - (player.hasPerk(PerkLib.NaturalInstincts) ? 1 : 0)) + " 回合。"', text)
    return text


def _power_strikes(text):
    # In v3 both callbacks cap the payment with PowerAttackSu. PowerShotSu
    # affects the ranged multiplier but does not change what the shot costs.
    header = 'public function powerAttack(yataganSlash:Boolean = false):void {'
    text = text.replace(header, r'''private function powerStrikeCostHint():String {
        var cap:Number = player.maxWrath();
        if (player.hasPerk(PerkLib.PowerAttackSu)) cap *= 0.5;
        if (player.hasPerk(PerkLib.TempestTrance)) cap *= 0.5;
        var cost:Number = Math.min(player.wrath, Math.round(cap));
        if (player.wrath100 < 1) return "\n需要至少 1% 怒气。";
        return "\n预计消耗 " + cost + " 点怒气（单次上限 " + Math.round(cap) + " 点）。" +
            (player.checkVitalStrike() ? "要害打击可回复 " + (cost * 4) + " 点生命值。" : "");
    }

    ''' + header)
    return re.sub(r'(\.hint\(Han\.tr\("Do a single way more powerful wrath-enhanced (?:melee|range) strike\.","combat"\))',
                  r'\1 + powerStrikeCostHint()', text)


def _release_form(text):
    # "Return" in these callbacks ends an active form, not a submenu.
    # The favourite ID is the same in both states and must stay in English.
    for fn, label in [
        ('extinguishFoxflamePelt', '熄灭狐火'),
        ('returnToNormalStateA', '解除返祖'),
        ('mspecials.returnToNormalStateA', '解除返祖'),
        ('mspecials.returnToNormalShape', '解除战狼'),
        ('combat.returnToNormalShape', '解除修罗'),
    ]:
        text = text.replace('buttons.add("Return", ' + fn + ')', 'buttons.add("' + label + '", ' + fn + ')')
    for form, label in [('Asura form', '解除修罗'), ('Crinos Shape', '解除战狼')]:
        text = re.sub(r'buttons\.add\("Return", returnToNormalShape\)(?=[^\n]+Return to normal from ' + form + ')',
                      'buttons.add("' + label + '", returnToNormalShape)', text)
    return text


def _report(text):
    # The monster-specific method returns an array (possibly empty), not a
    # single status. Translate after collection so no empty final item is shown.
    text = text.replace('statusTypes.push(monster.displaySpecialStatuses());',
                        'statusTypes = statusTypes.concat(monster.displaySpecialStatuses());')
    for name in ("generalTypes", "elementalTypes", "statusTypes"):
        text = text.replace(name + '.join(", ")', 'battleTypeList(' + name + ')')
    # Monster.monsterIsStunned() covers several reasons for losing an
    # action, including searching for a hidden player. Keep the hunter gate.
    text = text.replace('if (monster.monsterIsStunned()) statusTypes.push("Stunned");',
                        '''if (monster.monsterIsStunned()) {
                    if (monster.hasStatusEffect(StatusEffects.Stunned)) statusTypes.push("眩晕");
                    if (monster.hasStatusEffect(StatusEffects.FrozenSolid)) statusTypes.push("冰封");
                    if (monster.hasStatusEffect(StatusEffects.StunnedTornado)) statusTypes.push("困在龙卷风中");
                    if (monster.hasStatusEffect(StatusEffects.Polymorphed)) statusTypes.push("遭到变形");
                    if (monster.hasStatusEffect(StatusEffects.HypnosisNaga)) statusTypes.push("被催眠");
                    if (monster.hasStatusEffect(StatusEffects.Sleep)) statusTypes.push("沉睡");
                    if (monster.hasStatusEffect(StatusEffects.Fascinated)) statusTypes.push("着迷");
                    if (monster.hasStatusEffect(StatusEffects.InvisibleOrStealth) ||
                        monster.hasStatusEffect(StatusEffects.Camouflage)) statusTypes.push("正在搜寻你");
                }''')
    # Several unrelated statuses share each of the old umbrella labels.
    # Keep this inside the existing Eyes of the Hunter / sensitivity gate.
    # The counters in v1 are not generally a number of remaining turns.
    families = {
        'Constricted': {
            'Constricted': '蛇尾缠绕', 'ConstrictedScylla': '触手擒抱', 'ConstrictedWhip': '长鞭擒抱',
            'GrabBear': '熊抱', 'CancerGrab': '蟹钳擒抱', 'TelekineticGrab': '念力抓取',
            'EmbraceVampire': '吸血鬼之拥', 'MysticWeb': '秘法蛛网', 'BloodWeb': '血网',
            'GooEngulf': '黏液吞没', 'Pounce': '扑击压制', 'PouncedByCompanion': '被同伴扑倒',
            'Swallowed': '被吞下', 'Straddle': '被跨坐压制', 'ManticorePlug': '蝎尾狮束缚',
            'SlimeInsert': '黏液束缚', 'Entangled': '被藤蔓困住',
        },
        'Bleeding': {
            'KamaitachiBleed': '镰鼬流血', 'Hemorrhage': '大出血', 'Hemorrhage2': '同伴支援·大出血',
            'SharkBiteBleed': '鲨咬流血', 'IzmaBleed': '撕裂流血', 'GoreBleed': '角撞流血',
            'CouatlHurricane': '飓风流血', 'Briarthorn': '荆棘刺·流血',
        },
        'Burned': {'BurnDoT': '灼烧', 'FirePunchBurnDoT': '火拳灼烧', 'ImmolationDoT': '献祭之焰·灼烧'},
        'AcidBurned': {'AcidDoT': '酸蚀', 'AntAcid': '蚁酸灼伤', 'SandWormAcid': '沙虫酸液'},
        'Poisoned': {'PoisonDoT': '中毒', 'PoisonDoTH': '同伴支援·中毒'},
        'LustPoisoned': {'LustDoT': '催情毒', 'LustDoTH': '同伴支援·催情毒', 'LustStick': '催情唇膏'},
    }
    for check, labels in families.items():
        field = rf'if \(monster\.monsterIs{check}\(\)\) statusTypes\.push\("[^"]+"\);'
        lines = [f'if (monster.hasStatusEffect(StatusEffects.{effect})) statusTypes.push("{label}");'
                 for effect, label in labels.items()]
        if check == 'Constricted':
            # Bind menus and the spell prerequisite use these directly,
            # even when monsterIsConstricted() itself is false.
            lines.extend([
                'if (monster.hasStatusEffect(StatusEffects.ConstrictedTongue)) statusTypes.push("长舌擒抱");',
                'if (monster.hasStatusEffect(StatusEffects.MummyBandage)) statusTypes.push("木乃伊绷带");',
                'if (monster.hasStatusEffect(StatusEffects.EntangledByNet)) statusTypes.push("被战网缠住");',
                'if (monster.hasStatusEffect(StatusEffects.EntangledBySpell)) statusTypes.push("纠缠·藤蔓法术");',
                'if (monster.statStore.hasBuff("EntangleNerf")) statusTypes.push("魔花纠缠·力量与速度削弱");',
            ])
        text = re.sub(field, '\n                '.join(lines), text)
    # Flying alone stays set when a net, nail or grounding effect forces
    # the opponent down. The attack range check uses isFlying().
    text = text.replace('if (monster.hasStatusEffect(StatusEffects.Flying)) statusTypes.push("Flying");',
                        """if (monster.isFlying()) statusTypes.push("Flying");
                if (monster.hasStatusEffect(StatusEffects.Nailed)) statusTypes.push("钉住");
                if (monster.hasStatusEffect(StatusEffects.Grounded)) statusTypes.push("强制着地");""")
    # Below the sensitivity threshold an empty array doesn't mean no
    # status. Show the same requirement that guards the collection above.
    for group, minimum in (('generalTypes', 25), ('elementalTypes', 25), ('statusTypes', 75)):
        text = text.replace('battleTypeList(' + group + ')',
                            f'(player.sens < {minimum} ? "敏感度需达到 {minimum}" : battleTypeList({group}))')
    text = text.replace('public function display():void {', '''
    private function battleTypeList(values:Array):String {
        var result:Array = [];
        for each (var key:String in values) {
            if (!key) continue;
            var label:String = Han.tr(key,"combat");
            if (label == key) label = Han.tr(key,"battleui");
            if (result.indexOf(label) < 0) result.push(label);
        }
        return result.length ? result.join("、") : "—";
    }

    public function display():void {''')
    # Shield absorption is a raw prefix provided by Player.takeDamage.
    text = text.replace('+ text + dmgText +', '+ Han.tr(text,"battleui") + dmgText +')
    # Only the second occurrence is text. The first is the [font-...] key.
    text = text.replace('dmgText + " " + elementTag +', 'dmgText + " " + Han.tr(elementTag,"battleui") +')
    text = text.replace('out += "<b> x" + dmgRunCounts', 'out += "<b> ×" + dmgRunCounts')
    text = text.replace('var oText:String = "You slash at your opponent with your scythes";',
                        'var oText:String = Han.tr("You slash at your opponent with your scythes","combat");')
    text = text.replace('ItemType.lookupItem(flags[kFLAGS.BONUS_ITEM_AFTER_COMBAT_ID]).longName +',
                        'Han.tr(ItemType.lookupItem(flags[kFLAGS.BONUS_ITEM_AFTER_COMBAT_ID]).longName,"item") +')
    a = text.index('public function display():void {')
    b = text.index('public function showMonsterLust()', a)
    return text[:a] + _specialize(text[a:b]) + text[b:]


# Keep costDescription() in English until the blood skills have filtered
# "Soulforce Cost:" out of the array. Resistance math likewise needs the
# English damage words; Han.preview is only called AFTER adjustment.
_ABILITY_HELPERS = r'''
    private function battleUnavailable(raw:String):String {
        var current:String = "（当前欲望 " + (Math.floor(player.lust * 100) / 100) + "）。";
        if (raw == "You can't use any grey magics.")
            return "灰魔法要求欲望在 50 至 " + (player.maxLust() - 50) + " 之间" + current;
        if (raw == "You aren't turned on enough to use any black magics." ||
            raw == "You aren't turned on enough to use any hex magics.")
            return (category == CAT_SPELL_HEX ? "咒术" : "黑魔法") + "要求欲望至少为 " + combat.magic.getBlackMagicMinLust() + current;
        if (raw == "You are far too aroused to focus on white magic." ||
            raw == "You are far too aroused to focus on divine magic.")
            return (category == CAT_SPELL_DIVINE ? "神圣魔法" : "白魔法") + "要求欲望低于 " + combat.magic.getWhiteMagicLustCap() + current;
        return Han.tr(raw,"battleui");
    }

    private function battleCost(raw:String, index:int, list:Array):String {
        var colon:int = raw.indexOf(":");
        if (colon < 0) return Han.tr(raw,"battleui");
        var value:String = raw.substring(colon + 1);
        if (!/^\s*[\d,.]+\s*$/.test(value)) return Han.tr(raw,"battleui");
        return resourceLabel(raw.substr(0, colon + 1), Number(value.split(",").join("")));
    }

    protected function resourceLabel(key:String, amount:Number):String {
        if (key == "Wrath Cost:") {
            // All three ability families still check the minimum wrath.
            if (player.checkTempestTrance())
                return "需要怒气 " + amount + "（风暴冥想：不扣除）";
            if (player.checkVitalStrike())
                return "怒气：" + amount + "（要害打击：可回复 " + (amount * 4) + " 点生命值）";
        }
        return Han.tr(key,"battleui") + amount + (key == "Cooldown:" ? " 回合" : "");
    }

    private function battlePreview(raw:String):String {
        // These four v3 previews say "restores" for a resource the caster
        // actually spends. Keep the adjusted damage, including its separators.
        var transfer:Array = /^~([\d,.]+) (fire|ice|lightning|darkness) damage, restores ~?([\d,.]+) (lust|wrath)$/.exec(raw);
        if (transfer) {
            var hit:String = "约 " + transfer[1] + " 点" + Han.tr(transfer[2],"battleui") + "伤害";
            if (transfer[4] == "lust") return hit + "，自身欲望降低 " + transfer[3] + " 点";
            if (player.checkTempestTrance()) return hit + "，「风暴冥想」免除怒气消耗";
            return hit + "，消耗 " + transfer[3] + " 点怒气" +
                (player.checkVitalStrike() ? "，同时恢复相当于怒气消耗量 4 倍的生命值" : "");
        }
        // Flying swords use the lower-case element tag, including "blackice".
        var volley:Array = /^Deals ~([\d,.]+) (fire|ice|lightning|darkness|poison|wind|water|earth|acid|plasma|blackice|physical) damage\.$/.exec(raw);
        if (volley) return "造成约 " + volley[1] + " 点" + Han.tr(volley[2],"battleui") + "伤害。";
        // Blood Missiles and Meteor Shower quote one hit.
        var chain:Array = /^~([\d,.]+)\(x(\d+)\) (magical|fire) damage\.?$/.exec(raw);
        if (chain) return chain[2] + " 段，每段约 " + chain[1] +
            (chain[3] == "fire" ? " 点火焰伤害。" : " 点魔法伤害。");
        raw = raw.replace(/\bno rounds\b/g,"0 rounds").replace(/\bone round\b/g,"1 round");
        raw = raw.replace(/^-(\d+)% lust vuln., /, "目标的欲望易感倍率 +$1%，")
            .replace(/; \+([\d.]+) own lust/, "；自身基础欲望增加 $1 点")
            .replace(/; ([\d.]+)% backfire/, "；反噬几率 $1%");
        // Might shares one percentage between TOU and STR, except with
        // Fortress of Intellect. Only convert after resistance adjustment.
        raw = raw.replace(/([+-][\d.]+%) tou&str\b/g, "体质和力量 $1")
            .replace(/([+-][\d.]+%) tou\b/g, "体质 $1")
            .replace(/([+-][\d.]+%) int\b/g, "智力 $1")
            .replace(/([+-][\d.]+%) spe\b/g, "速度 $1")
            .replace(/([+-][\d.]+%) str\b/g, "力量 $1");
        var value:String = Han.preview(raw);
        value = value.replace(/\b(air|fire|ice|darkness|water|earth|lightning|poison|wind|acid)(?=\s*[\u3400-\u9fff])/gi,
            function(...m):String { return Han.tr(String(m[1]).toLowerCase(),"battleui"); });
        return value.replace(/\s+HP\b/g," 点生命值").replace(/~(?=\d)/g,"约 ")
            .replace(/\(x(\d+)\)/g,"（×$1）").replace(/;\s*/g,"；").replace(/,\s+/g,"，")
            .replace(/\s*([，。；])\s*/g,"$1").replace(/([\u3400-\u9fff])\.$/,"$1。");
    }
'''


def _resource_labels(patch):
    # Mirror the resource selected by useResources without calling it.
    # Blood soulskills bypass both alternatives in AbstractSoulSkill.
    bodies = {
        'AbstractSpell': '''if (key == "Mana Cost:") {
            if (isBloodMagicApplicable && (player.hasStatusEffect(StatusEffects.BloodMage) ||
                    player.hasPerk(PerkLib.BloodMage)))
                return "血法师：消耗 " + amount + " 点生命值，不耗法力";
            if (isLastResortApplicable && player.hasPerk(PerkLib.LastResort) && player.mana < amount)
                return "法力：" + player.mana + "，生命值：" +
                    (Math.round((amount - player.mana) * 100) / 100) + "（最后手段）";
        }''',
        'AbstractSoulSkill': '''if (key == "Soulforce Cost:" && !(this is AbstractBloodSoulSkill)) {
            var cost:String = canUseBlood && player.hasStatusEffect(StatusEffects.BloodCultivator)
                ? "血修：以承受 " + amount + " 点基础物理伤害代替消耗魂力"
                : super.resourceLabel(key, amount);
            if (player.perkv1(IMutationsLib.EctoplasmicEssenceIM) >= 4)
                cost += "，灵质精华额外消耗 " + amount + " 点生命值";
            return cost;
        }''',
        'AbstractBloodSoulSkill': '''if (key == "Soulforce Cost:") {
            // Infusion tests the blood price but deducts super.sfCost().
            var price:String = "注魂消耗：" + amount + " 点魂力";
            if (canUseBlood && player.hasStatusEffect(StatusEffects.BloodCultivator))
                return price + "（血修可在魂力不足时施放，仍扣除全部魂力）";
            return price + (sfCost() == amount ? "" : "（施放门槛：" + sfCost() + " 点魂力）");
        }''',
        'AbstractNecroSpell': '''if (key == "Bones Cost:") {
            var held:int = demonBonesAvailable();
            var result:String = "恶魔骨骼：";
            if (held >= amount) result += "消耗 " + amount;
            else if (player.hasPerk(PerkLib.BoneSoul) || player.hasPerk(PerkLib.Equilibrium))
                result += "不足 " + amount + " 也可施放，仅消耗 " + held;
            else result += "需要 " + amount;
            result += "（现有 " + held + "）";
            var multiplier:Number = boneSoulBonus(int(amount));
            if (multiplier > 1) result += "，骨魂倍率 ×" + multiplier + "（已计入预估）";
            return result;
        }''',
        'AbstractSpecial': '''if (key == "Soulforce Cost:" && player.perkv1(IMutationsLib.EctoplasmicEssenceIM) >= 4)
            return super.resourceLabel(key, amount) + "，灵质精华额外消耗 " + amount + " 点生命值";''',
    }
    for name, body in bodies.items():
        anchor = ('override public function costDescription():Array {' if name == 'AbstractNecroSpell'
                  else 'override public function useResources():void {')
        patch(f'classes/Scenes/Combat/{name}.as',
              (anchor, '''override protected function resourceLabel(key:String, amount:Number):String {
        ''' + body + '''
        return super.resourceLabel(key, amount);
    }

    ''' + anchor))


def _ability(text):
    text = re.sub(r'costs\.push\(Han\.tr\(("[^"\n]*"),"combat"\)', r'costs.push(\1', text)
    text = text.replace('import classes.StatusEffectType;', 'import classes.StatusEffectType;\nimport classes.StatusEffects;')
    # -1 is the once-per-battle cooldown used by elemental aspects.
    # After use the disabled state already explains the limit.
    text = text.replace('var cd:int = calcCooldown();', '''var cd:int = calcCooldown();
        if (cd == -1 && currentCooldown != -1) costs.push("每场战斗限用一次");''')
    # Every AbstractSpell pays for Dark Ritual in useResources. The two
    # soulskills do so only in doEffect. Toggling off calls neither method
    # even though createButton still checks the activation requirements.
    text = text.replace('var costs:/*String*/Array = costDescription();',
                        r'''var costs:/*String*/Array = costDescription();
        if (timingType == TIMING_TOGGLE && isActive()) {
            fullDesc += "\n停用也须满足启用条件，但不会再次消耗资源。";
        } else if (player.hasStatusEffect(StatusEffects.DarkRitual) &&
                (this is AbstractSpell || this == CombatAbilities.FingerOfDeath || this == CombatAbilities.SoulDrain)) {
            costs.push("黑暗仪式额外消耗 " + Math.round(player.maxHP() * 0.1) + " 点生命值");
        }''')
    text = text.replace('public function fullDescription(target:Monster):String {',
                        _ABILITY_HELPERS + '\n\tpublic function fullDescription(target:Monster):String {')
    text = text.replace('costs.join(", ")', 'costs.map(battleCost).join("，")')
    text = text.replace('}).join(", ");', '}).join("、");')
    text = text.replace('Han.preview(effectDesc)', 'battlePreview(effectDesc)')
    text = text.replace('bd.hint(fullDesc,deactivating ?', 'bd.hint(fullDesc,timingType == TIMING_TOGGLE && isActive() ?')
    text = text.replace('Han.tr(ucheck,"combat")', 'battleUnavailable(ucheck)')
    text = text.replace('return "You need to wait "+numberOfThings(ccd, "more round")+" before you can use this ability again."',
                        'return Han.tr("You need to wait ","battleui")+ccd+Han.tr(" before you can use this ability again.","battleui");')
    for value in ('description', 'name'):
        original = 'Han.tr(' + value + ',"combat")'
        text = text.replace(original, 'Han.tr(' + original + ',"battleui")')
    return _specialize(text)


_SHOWN_VALUE = re.compile(
    r'(\+\s*)(player\.weapon(?:Range|FlyingSwords)?Name|perkObj\.type|weapon|ammoWord|'
    r'kitshoo[12]?|s|locText|skillName|name)(?=\s*\+)'
)


def _insert(m):
    value = m[2]
    if value in ('s', 'kitshoo', 'kitshoo1'):
        return m[1] + '""'
    scope = 'item' if value.startswith('player.') else 'combat'
    if value == 'skillName':
        scope = 'battleui'
    return m[1] + 'Han.tr(' + value + ',"' + scope + '")'


def _message(line):
    if 'outputText(' not in line:
        return line
    prefix, output = line.split('outputText(', 1)
    output = output.replace('monster.capitalA + monster.short', 'Han.enemy(monster,monster.short)')
    output = output.replace('monster.a + monster.pronoun1', 'Han.tr(monster.pronoun1,"combat")')
    output = re.sub(r'monster\.mf\(("[^"]*"),\s*("[^"]*")\)',
                    r'Han.tr(monster.mf(\1,\2),"combat")', output)
    if 'ammoWord' in output:
        output = output.replace('Han.tr("The ","combat") + ammoWord', '"" + ammoWord')
        output = output.replace('"The " + ammoWord', '"" + ammoWord')
    output = output.replace('"(+" + transfered', '"（+" + transfered')
    output = output.replace('[/font])</b></b>', '[/font]）</b></b>')
    output = output.replace('"<b>([font-"', '"<b>（[font-"')
    output = output.replace('" <b>([font-heal]+"', '" <b>（[font-heal]+"')
    output = re.sub(r'(\?\s*|:\s*)"s"(?=\s*[:)])', r'\1""', output)
    return prefix + 'outputText(' + _sentence_end(_SHOWN_VALUE.sub(_insert, output))


def _status_messages(text):
    # The Chinese status predicate already conveys the tense. Both the
    # individual and the group use the same ending after the enemy name.
    for plural, single in (('are', 'is'), ('have', 'has')):
        text = text.replace(f' + (plural ? Han.tr(" {plural}") : Han.tr(" {single}"))', '')
    start = text.index('outputText(Han.tr("The "));', text.index('if(statusEffectv1(StatusEffects.GoreBleed) <= 0)'))
    end = text.index('removeStatusEffect(StatusEffects.GoreBleed);', start)
    return text[:start] + r'''outputText("你用角在[themonster]身上刺出的伤口不再大量流血了。\n\n");
                    ''' + text[end:]


def _inflections(name, text):
    # The generic UI pass has already wrapped the stand-alone pieces.
    # Remove English word endings only where the preceding noun is complete.
    if name in ('MagicSpecials', 'IceFistSkill', 'SoulBlastSkill'):
        text = re.sub(r'if\(!monster\.plural\) outputText\(Han\.tr\("is ","combat"\)\);\s*'
                      r'else outputText\(Han\.tr\("are ?","combat"\)\);\s*', '', text)
    elif name in ('BloodDewdropsSkill', 'BloodFieldSpell', 'CombatFollowersActions'):
        text = re.sub(r'\s*\+\s*\(monster\.plural\s*\?\s*Han\.tr\("i?es ?","combat"\)\s*:\s*Han\.tr\("y","combat"\)\)', '', text)
    elif name == 'Combat':
        # The referent of “their” changes between damaged constructs and
        # the player's skeletons. The giant swings fists, not blades.
        text = text.replace('Han.tr(" function ravaging ","combat")+(monster.plural ? Han.tr("their","combat") : Han.tr("its","combat"))',
                            'Han.tr(" function ravaging ","combat")+(monster.plural ? "它们的" : "它的")')
        text = text.replace('Han.tr(" charge into battle swinging ","combat")+(player.perkv2(PerkLib.JobHaruspex) > 1 ? Han.tr("their","combat"):Han.tr("his","combat"))',
                            'Han.tr(" charge into battle swinging ","combat")')
        text = text.replace('Han.tr(" fist","combat")+(player.perkv2(PerkLib.JobHaruspex) > 1 ? "":"")+Han.tr(" around. ","combat")',
                            'Han.tr(" fist","combat")+"四下猛砸。"')
        for join in ('(monster.plural ? Han.tr("s were","combat") : Han.tr(" was","combat"))',
                     '(monster.plural?Han.tr("s are","combat"):Han.tr(" is","combat"))',
                     '(monster.hasVagina()?Han.tr("er","combat"):Han.tr("is","combat"))'):
            text = text.replace('+' + join + '+', '+')
    elif name == 'PhysicalSpecials':
        # "fire" is a verb here, not the damage element. The web miss
        # prints its predicate only in the singular branch in v3.
        text = text.replace('?Han.tr("throw","combat"):Han.tr("fire","combat")',
                            '?Han.tr("throw","combat"):"射出"')
        text = text.replace('if(monster.plural) outputText(Han.tr("they","combat"));',
                            r'if(monster.plural) outputText("对手全都闪开了！\n\n");')
        text = text.replace('Han.tr("both your horns","combat"):Han.tr("your horn","combat")',
                            'Han.tr("both your horns","combat"):"头上的角"')
        text = re.sub(r'(Han\.tr\("The adhesive strands cover [^"]+","combat"\) \+ monster\.mf\([^\n;]+?\) \+ )"\. "',
                      r'\1"的行动。"', text)
        text = text.replace('outputText(Han.tr("a ","combat"));', 'outputText("一道");')
        text = text.replace('if (monster.hasPerk(PerkLib.EnemyGroupType) || monster.hasPerk(PerkLib.EnemyLargeGroupType)) outputText("");', '')
    elif name == 'CombatTeases':
        text = text.replace('else outputText(Han.tr("a","combat"));', 'else outputText("一条");')
        text = text.replace(' + ((player.tailCount > 1) ? "" : "" )', '')
        text = text.replace(' + ((player.tailCount > 1) ? "" : Han.tr("es","combat"))', '')
    if name == 'MagicSpecials':
        text = text.replace('Han.tr("their","combat") : Han.tr("[monster his]","combat")',
                            '"敌人的" : Han.tr("[monster his]","combat")')
    return text


def _awards(text, combat):
    text = text.replace('num2Text(player.totalNipples())', 'String(player.totalNipples())')
    a = text.index('public function handleAwardItemText(')
    b = text.index('public function prepareForCombat()', a)
    block = text[a:b].replace(' + itype.longName +', ' + Han.itemLabel(itype) +')

    # The receipt is printed before Combat.awardPlayer credits the loot.
    # Apply the same caps to local display amounts, not to the enemy's stats.
    award = combat[combat.index('public function awardPlayer('):]
    gem_cap = re.search(r'player\.gems = (\d+);\s*else player\.gems \+= monster\.gems;', award)[1]
    xp_cap = re.search(r'if \(player\.XP < \((player\.requiredXP\(\)\*\d+)\)\)', award)[1]
    start = block.index('if (this.gems == 1)')
    end = block.index('\n', block.index('else if (this.gems == 0)', start))
    receipt = block[start:end].replace('this.gems', 'wonGems').replace('this.XP', 'wonXP')
    block = block[:start] + f'''var gemLimit:Number = {gem_cap};
            var wonGems:Number = Math.max(0, Math.min(this.gems, gemLimit - player.gems));
            var wonXP:Number = Math.max(0, this.XP);
            var xpLimit:Number = {xp_cap};
            if (flags[kFLAGS.EXP_BANKING] != 0) wonXP = Math.max(0, Math.min(wonXP, xpLimit - player.XP));
            {receipt}
            if (wonGems < this.gems) outputText("宝石已达持有上限。");
            if (flags[kFLAGS.EXP_BANKING] != 0) {{
                if (player.XP > xpLimit) outputText("当前经验超过战斗积累上限，结算后将降至 " + xpLimit + " 点。");
                else if (wonXP < this.XP) outputText("战斗经验已达积累上限。");
            }}''' + block[end:]

    # A protected purse can still contain one gem. Only the actual loss
    # justifies either of the two dungeon messages.
    block = block.replace('if (player.gems > 1)', 'if (gemsLost > 0 && player.gems > 1)')
    block = block.replace('if (player.gems == 1)', 'if (gemsLost > 0 && player.gems == 1)')
    block = block.replace('else outputText(".");', 'else outputText("。");')
    # Combat overrides the usual six hours after this callback returns.
    short_rest = re.search(r'if \((player\.hasStatusEffect\(StatusEffects\.SoulArena\) \|\| \(monster is HellfireSnail .*)\) timePasses = 1;', combat)[1]
    short_rest = short_rest.replace('monster is HellfireSnail',
                                    'getQualifiedClassName(this) == "classes.Scenes.Dungeons.EbonLabyrinth::HellfireSnail"')
    block = block.replace('if (!inDungeon) {', 'if (!inDungeon) {\n'
                          f'                if ({short_rest}) outputText("\\n\\n你大约 1 小时后就能清醒");\n'
                          '                else')
    return text[:a] + _specialize(block) + text[b:]


def _effect_body(text, body):
    """Set the display-only method; some v3 support spells inherit an empty one."""
    header = 'override public function describeEffectVs(target:Monster):String {'
    method = header + '\n\t\t' + body.strip() + '\n\t}'
    if header in text:
        start = text.index(header)
        end = re.search(r'\n[ \t]*}', text[start:]).end()
        return text[:start] + method + text[start + end:]
    if 'import classes.Monster;' not in text:
        text = text.replace('import classes.StatusEffects;', 'import classes.StatusEffects;\nimport classes.Monster;')
    anchor = 'override protected function doSpellEffect('
    return text.replace(anchor, method + '\n\n\t' + anchor)


def _thrust_messages(text):
    # The names describe the base count. Flurry of Blows triples it for
    # fists and gauntlets. Copy the two count statements for the tooltip;
    # the battle report can read the actual counter before the hit loop.
    start = text.index('var thrustCount:Number =')
    count = text[start:text.index('if (monster.hasStatusEffect(StatusEffects.FrozenSolid))', start)].strip()
    text = text.replace(
        'return "~" + numberFormat(Math.round(multiThrustDSingle(target, false) * ((thrustSelection + 1) * 3))) + " damage ";',
        count + '''
        return thrustCount + " 段合计约 " + numberFormat(Math.round(multiThrustDSingle(target, false) * thrustCount))
            + " physical damage" + (thrustCount > (thrustSelection + 1) * 3 ? "（疾风连击）" : "");''')
    text = text.replace(' + thrustArray[thrustSelection][4] +', ' + thrustCount + ')
    return text.replace('frozen adversary!","combat"));',
                        'frozen adversary!","combat") + "连续命中 " + thrustCount + " 次，造成");')


def _charge_hint(name, text):
    # Copy the local calculations only. In particular, don't run the cast or
    # its auto-renewal. An existing charge uses the stored roll and counter.
    base = name.removesuffix('Spell')
    status = 'ChargeRWeapon' if base == 'ChargeRangeWeapon' else base
    start = text.index(f'var {base}BoostCap:')
    end = text.index('perkRelatedDurationBoosting();', start) + len('perkRelatedDurationBoosting();')
    formula = re.sub(r'(?m)^[ \t]*//[^\n]*\n', '', text[start:end])
    if base == 'ChargeWeapon':
        label = '''if (player.weaponName == "fists" && !player.hasPerk(PerkLib.ImprovingNaturesBlueprintsNaturalWeapons))
            return "";
        var bonus:String = "主手攻击 +" + (ChargeWeaponBoost * (player.meleeMainWeaponSize() + 1));
        if (!player.weaponOff.isNothing)
            bonus += "，副手攻击 +" + (ChargeWeaponBoost * (player.meleeOffWeaponSize() + 1));'''
    elif base == 'ChargeRangeWeapon':
        label = '''if (player.weaponRangeName == "nothing") return "";
        if (player.isUsingTome()) return "当前远程栏不享受充能的攻击加成。";
        var bonus:String = "远程攻击 +" + ChargeRangeWeaponBoost;'''
    else:
        label = '''if (player.isNaked() && !(player.haveNaturalArmor() && player.hasPerk(PerkLib.ImprovingNaturesBlueprintsNaturalArmor)))
            return player.haveNaturalArmor() ? "当前天生护甲不享受充能的物防加成。" : "";
        var bonus:String = "物防 +" + ChargeArmorBoost;'''
    return _effect_body(text, formula + f'''
        if (isActive()) {{
            {base}Boost = Math.round(player.statusEffectv1(StatusEffects.{status}));
            {base}Duration = player.statusEffectv2(StatusEffects.{status});
        }}
        {label}
        return bonus + (isActive() ? "，剩余 " : "，持续 ") + {base}Duration + " 回合。";''')


def _healing_hint(name, text):
    if name == 'HealSpell':
        # Use the same non-random stat projections as the spell previews.
        start = text.index('var heal:Number = 0;')
        end = text.index('//Determine if critical heal!', start)
        formula = re.sub(r'(scalingBonus\w+)\(\)', r'\1(false)', text[start:end]).rstrip()
        return _effect_body(text, formula + '''
        return "预计恢复 " + numberFormat(Math.round(heal)) + " 点生命值，暴击治疗约 " +
            numberFormat(Math.round(heal * 1.75)) + " 点。战伤惩罚最多减轻 3 个百分点。";''')
    if name == 'CureSpell':
        # No player.buff() here: asking for a missing buff can create it.
        return _effect_body(text, '''var clearable:Array = [];
        for each (var buff:String in CurableBuffs) {
            if (player.statStore.hasBuff(buff)) clearable.push(Han.tr(buff,"status") + "（属性减益）");
        }
        for each (var effect:StatusEffectType in CurableEffects) {
            if (player.hasStatusEffect(effect)) clearable.push(Han.tr(effect.id,"status"));
        }
        var result:String = clearable.length ? "可清除：" + clearable.join("、") + "。" : "";
        if (player.statStore.hasBuff("Weakened")) result += "虚弱：各属性最多恢复 6 点，倍率最多恢复 6 个百分点。";
        if (player.statStore.hasBuff("Drained")) result += "耗竭：各属性最多恢复 3 点，倍率最多恢复 3 个百分点。";
        return result ? result : "当前没有可以净化的异常状态。";''')
    if name == 'BalanceOfLifeSpell':
        text = text.replace('import classes.PerkLib;', 'import classes.PerkLib;\nimport classes.IMutations.IMutationsLib;')
        return _effect_body(text, '''var tier:Number = player.perkv1(IMutationsLib.StillHeartIM);
        var rate:Number = 5 + Math.max(0, tier - 2);
        var remaining:Number = player.statusEffectv1(StatusEffects.BalanceOfLife);
        return "每次触发恢复生命上限的 " + rate + "%。" +
            (remaining > 0 ? "剩余 " + remaining + " 回合，可再延长 " : "持续 ") + calcDuration() + " 回合。";''')
    # Restore, Regenerate and the poultice share a timer. Extending it does
    # not change which healing flags were set by the original application.
    restore = name == 'RestoreSpell'
    if not restore:
        text = text.replace('outputText(Han.tr(" This should hold up for about three ","combat"));',
                            'outputText(isActive() ? "原有效果再延长 3" : "这股力量能维持 3");')
        text = text.replace('outputText(Han.tr("more ","combat"));', '')
    prefix = 'CombatAbilities.Heal.describeEffectVs(target) + "随后："' if restore else '""'
    amount = 'CombatAbilities.Regenerate.calcHeal()' if restore else 'calcHeal()'
    first = 'false' if restore else 'true'
    suffix = '' if restore else ' + "反噬几率 " + calcBackfirePercent() + "%。"'
    return _effect_body(text, f'''var active:Boolean = isActive();
        var regular:Boolean = active ? player.statusEffectv2(StatusEffects.PlayerRegenerate) == 1 : {first};
        var lingering:Boolean = active && player.statusEffectv4(StatusEffects.PlayerRegenerate) == 1;
        var result:String = {prefix};
        if (active) result += "原有效果剩余 " + player.statusEffectv1(StatusEffects.PlayerRegenerate) + " 回合，再延长 ";
        else result += "持续 ";
        result += calcDuration() + " 回合。";
        if (regular) result += "每回合预计恢复 " + numberFormat({amount}) + " 点生命值。";
        else {{
            result += "每回合战伤惩罚最多减轻 1 个百分点。";
            result += lingering ? "药膏余效每回合预计恢复 " + numberFormat(Math.round({amount} * 0.25)) + " 点生命值。"
                                : "期间不会逐回合回复生命值。";
        }}
        return result{suffix};''')


def _sustained_hint(name, text):
    if name == 'SoulFistSkill':
        return _effect_body(text, '''var upkeep:Number = Math.round(Math.sqrt(player.maxSoulforce() * 0.01));
        return "每回合消耗 " + upkeep + " 点魂力，不按攻击次数扣除。剩余魂力不高于 " + upkeep + " 点时解除。";''')
    if name == 'FusionSpecialFieryRageSkill':
        return _effect_body(text, '''return (player.hasPerk(PerkLib.ElementalMajesty) ? "近战伤害 ×3，欲望增量降低 20%" : "近战伤害 ×2，欲望增量降低 10%") +
            "。每回合消耗魂力上限的 5%（" + Math.round(player.maxSoulforce() * 0.05) +
            " 点），不足时解除。生命再生率降低 10 个百分点，与「超越极限」的再生惩罚不叠加。";''')
    if name == 'CrimsonOverflowSkill':
        return _effect_body(text, '''if (!player.hasPerk(PerkLib.WayOfTheBlood))
            return "超额生命上限倍率提高 10 个百分点，持续到战斗结束。";
        var hours:Number = player.statusEffectv1(StatusEffects.CrimsonOverflow);
        var limit:Number = 6 * calcDuration() * player.progressBloodDemon();
        return "每剩余 1 小时，超额生命上限倍率提高 5 个百分点。当前 " + hours + " 小时，" +
            (hours < limit ? "本次延长 " + calcDuration() + " 小时。" : "已达延长上限。");''')
    if name == 'TranceSkill':
        start = text.index('var TranceBoost:Number')
        end = text.index('tempStrTou = TranceBoost;', start)
        label = '''return "力量、体质各提高 " + TranceBoost + " 点。每回合消耗 50 点魂力，魂力不足时解除。";'''
    else:
        start = text.index('var ScarletSpiritChargeBoost:Number')
        end = text.index('tempStrTouSpe = ScarletSpiritChargeBoost;', start)
        label = '''return "力量、体质、速度倍率各 +" + (ScarletSpiritChargeBoost * 2) +
            "%，智力、智慧倍率各 +" + ScarletSpiritChargeBoost + "%。每回合损失生命上限的 5%（" +
            Math.round(player.maxHP() * 0.05) + " 点）。";'''
    return _effect_body(text, re.sub(r'(?m)^[ \t]*//[^\n]*\n', '', text[start:end]) + label)


def _blood_hint(name, text):
    # Preserve the English damage token until adjustPreviewForTarget has
    # applied resistance. The generic "blood" token falls through to magic,
    # even though these attacks call doPlayerPhysDamage/doMinionPhysDamage.
    if name == 'BloodReqiuemSkill':
        return _effect_body(text, '''var reduction:String = "构装体、元素、血肉构装体和幽灵降低 20%，植物降低 50%，其他目标降低 80%";
        if (target) {
            var resistant:Boolean = target.hasPerk(PerkLib.EnemyConstructType) || target.hasPerk(PerkLib.EnemyElementalType) ||
                target.hasPerk(PerkLib.EnemyFleshConstructType) || target.hasPerk(PerkLib.EnemyGhostType);
            reduction = "当前目标降低 " + (resistant ? 20 : target.hasPerk(PerkLib.EnemyPlantType) ? 50 : 80) + "%";
        }
        return "~" + numberFormat(calcDamage(target)) + " physical damage。抑制基础生命再生，" + reduction +
            "，持续 4 回合。重复使用可延长时间。";''')
    hits = re.search(r'calcDamage\(target\) \* (\d+)', text)[1]
    kind = 'true' if name == 'HeartSeekerPuppiesSkill' else 'physical'
    return text.replace('return "~" + numberFormat(', f'return "{hits} 段合计约 " + numberFormat(').replace(
        '" blood damage"', f'" {kind} damage"')


def _ranked_soulskill(name, text):
    # The four skills use the same promotion schedule. Their "uses"
    # counter stops at the requirement until the cultivation check passes.
    lust = name in ('FlamesOfLoveSkill', 'IciclesOfLoveSkill')
    stat, label, need = ('lust', '欲望', 50) if lust else ('wrath', '怒气', 250)
    text = text.replace('import classes.PerkLib;', 'import classes.PerkLib;\nimport classes.PerkType;')
    text = text.replace('name + " Mastery",', 'Han.tr(name,"combat") + "·熟练度",')
    text = text.replace(f'return "Your current {stat} is too low.";',
                        f'return "需要至少 {need} 点{label}，当前 " + Math.floor(player.{stat}) + " 点。";')
    text = text.replace('return desc;', r'''if (currentLevel >= 1 && currentLevel <= 3) {
            var required:int = currentLevel == 1 ? 5 : 10;
            var stage:PerkType = currentLevel == 1 ? PerkLib.SoulApprentice :
                currentLevel == 2 ? PerkLib.SoulWarrior : PerkLib.SoulScholar;
            desc += "\n升阶：使用 " + uses + " / " + required + " 次，需「" +
                Han.tr(stage.name(),"perk") + "」" + (player.hasPerk(stage) ? "（已达到）" : "（尚未达到）");
        }
        return desc;''')
    return text


def apply(c, patch, addhan, *, extras=True):
    _resource_labels(patch)
    patch("coc/view/MonsterStatsView.as", *(
        ('= "' + label + ': " + Utils.formatNumber(',
         '= Han.tr("' + label + ': ","battleui") + Utils.formatNumber(')
        for label in ('HP', 'Lust', 'Wrath')
    ))
    monster = c / 'classes/Monster.as'
    combat = (c / 'classes/Scenes/Combat/Combat.as').read_text('utf-8-sig')
    addhan(monster, _status_messages(_awards(monster.read_text(encoding='utf-8-sig'), combat)))
    patch('classes/Monster.as',
          (' + (!player.armor.isNothing ? player.armor.name : player.armorName) + "."',
           ' + Han.armor(!player.armor.isNothing ? player.armor.name : player.armorName) + "。"'))

    folder = c / "classes/Scenes/Combat"
    timers = set(re.findall(
        r'if\s*\(player\.statusEffectv1\(StatusEffects\.(Cooldown\w+)\)\s*<=\s*0\)\s*\{\s*'
        r'player\.removeStatusEffect\(StatusEffects\.\1\);\s*}\s*else\s*\{?\s*'
        r'player\.addStatusValue\(StatusEffects\.\1,\s*1,\s*-1\);',
        combat))
    for path in folder.rglob("*.as"):
        if 'MonsterSummons' in path.parts:
            continue
        name = path.stem
        old = text = path.read_text(encoding='utf-8-sig')
        if name == 'CombatAbility':
            text = _ability(text)
        elif name == 'CombatUI':
            text = _combat_ui(text)
        elif name == 'Combat':
            # The single improved golem shares its caption with the ordinary
            # one in this layout. Use the same key as the other combat menu.
            text = text.replace('addButton(10, "Send S.Gol/1", combat.pspecials.sendPermanentImprovedSteelGolem',
                                'addButton(10, "Send I.S.Gol/1", combat.pspecials.sendPermanentImprovedSteelGolem')
            # One caller pluralizes "attack" before the shared dodge line
            # is printed. Resolve the full sentence, not its English suffix.
            text = text.replace('outputText(replacetext);', 'outputText(Han.tr(replacetext,"combat"));')
            text = text.replace('oText+=".";', 'oText+="。";')
            text = text.replace('buttons.add("A.Conduit", AncientConduitMenu);',
                                'buttons.add("A.Conduit", AncientConduitMenu).hint("远古导体：这个版本的两页石板菜单都没有可用的召唤选项。");')
            if extras:
                text = text.replace('public function AncientConduitMenu(page:int = 1):void {',
                                    r'''public function AncientConduitMenu(page:int = 1):void {
        clearOutput();
        outputText("<b>远古导体</b>　" + page + " / 2\n\n当前版本尚未开放石板召唤。选择「返回」回到战斗。");''')
            text = text.replace('addButton(9, "-2-", AncientConduitMenu', 'addButton(9, "下一页", AncientConduitMenu')
            text = text.replace('addButton(9, "-1-", AncientConduitMenu', 'addButton(9, "上一页", AncientConduitMenu')
            text = text.replace('num2Text(player.totalNipples())', 'String(player.totalNipples())')
            text = text.replace(r'monster.checkError + "</u></b>\n"', r'Han.monsterIssues(monster.checkError) + "\n"')
            text = text.replace(' + player.bodyColor + Han.phrase(buttDescript)',
                                ' + Han.color(player.bodyColor,false) + Han.phrase(buttDescript)')
            text = text.replace(' + SceneLib.emberScene.emberMF("he", "she") + ',
                                ' + SceneLib.emberScene.emberMF("他", "她") + ')
            text = _report(text)
        elif name == 'PhysicalSpecials':
            text = re.sub(r'num2Text\((sAtks\[\d\]), 100\)', r'String(\1)', text)
            text = text.replace('buttons.add("Charge", charging)', 'buttons.add("冲锋", charging)')
        elif name in ('ChargeArmorSpell', 'ChargeWeaponSpell', 'ChargeRangeWeaponSpell'):
            text = _charge_hint(name, text)
        elif name in ('HealSpell', 'CureSpell', 'RestoreSpell', 'RegenerateSpell', 'BalanceOfLifeSpell'):
            text = _healing_hint(name, text)
        elif name in ('SoulFistSkill', 'CrimsonOverflowSkill', 'ScarletSpiritChargeSkill', 'FusionSpecialFieryRageSkill'):
            text = _sustained_hint(name, text)
        elif name in ('BloodSwipeSkill', 'BloodSwipePuppiesSkill', 'BloodDewdropsSkill',
                      'BloodDewdropsPuppiesSkill', 'HeartSeekerPuppiesSkill', 'BloodReqiuemSkill'):
            text = _blood_hint(name, text)
        elif name == 'PunishingKickSkill':
            text = text.replace('+ calcCooldown() + " rounds"', '+ calcDuration() + " rounds"')
        elif name == 'ManaShieldSpell':
            text = text.replace('import classes.StatusEffects;', 'import classes.StatusEffects;\nimport classes.PerkLib;')
            text = text.replace('"Mana Cost: 1 mana point per 1 point of damage blocked"', 'shieldRate()')
            anchor = 'override public function costDescription():Array {'
            text = text.replace(anchor, '''private function shieldRate():String {
        var perMana:int = player.hasPerk(PerkLib.ImprovedManaShield) ? 4 : 1;
        if (player.hasPerk(PerkLib.DefensiveStaffChanneling) &&
            (player.weapon.isStaffType() || player.weaponOff.isStaffType() || player.weapon.isWandType() ||
             player.weaponOff.isWandType() || player.isPartiallyStaffTypeWeapon())) perMana *= 2;
        var result:String = "每点法力吸收 " + perMana + " 点伤害";
        if (player.hasPerk(PerkLib.ArcaneShielding)) result += "，对魔法伤害可吸收 " + (5 * perMana) + " 点";
        if (player.hasPerk(PerkLib.GreySageIntelligence)) result += "。防御时即使法力耗尽也能挡下余伤";
        return result + "。";
    }

    ''' + anchor)
        elif name == 'BloodShieldSpell':
            text = _effect_body(text, '''var capacity:Number = isActive() ? player.statusEffectv1(StatusEffects.BloodShield) : calcPower();
        var result:String = (isActive() ? "血盾剩余容量：" : "血盾容量：") + numberFormat(capacity) + " 点。";
        if (player.hasStatusEffect(StatusEffects.ManaShield)) return result + "法力护盾生效时不会动用血盾。";
        if (player.hasPerk(PerkLib.BloodAffinity)) result += "先将伤害减半。";
        if (player.hasPerk(PerkLib.WayOfTheBlood)) result += "「鲜血之道」减伤 " + (5 * player.progressBloodDemon()) + "%。";
        return result;''')
        elif name == 'BlizzardSpell':
            start = text.index('var blizzardmagnitude:Number')
            end = text.index('player.createStatusEffect(StatusEffects.Blizzard', start)
            text = _effect_body(text, text[start:end] +
                                '''return isActive() ? "冰雪屏障剩余 " + player.statusEffectv1(StatusEffects.Blizzard) + " 回合。"
                        : "冰雪屏障持续 " + Math.round(blizzardmagnitude) + " 回合。";''')
        elif name == 'BlindSpell':
            text = _effect_body(text, '''if (target is LivingStatue) return "雕像不受失明影响。";
        var threshold:int = 60 - player.inte * 0.4;
        var chance:int = Math.min(100, 99 - Math.min(20, threshold));
        if (target is Lethice && (target as Lethice).fightPhase == 2)
            return "有 " + chance + "% 几率让恶魔群陷入骚乱，不会附加失明状态。";
        return "失明几率 " + chance + "%，基础持续 " + Math.ceil(Math.min(2 + player.inte / 20, 10)) + " 回合。";''')
        elif name == 'BoneArmorSpell':
            text = _effect_body(text, '''return "护盾吸收后，剩余伤害减半。" +
            (isActive() ? "剩余 " + player.statusEffectv1(StatusEffects.BoneArmor) : "持续 " + calcDuration()) + " 回合。";''')
        elif name == 'BoneshatterSpell':
            text = _effect_body(text, '''var loss:Number = calcDebuffPower(target, false);
        var current:Number = target ? target.statusEffectv1(StatusEffects.Boneshatter) : 0;
        var note:String = current >= 0.9 ? "削弱已达上限，本次不再降低力量。" :
            "削减当前力量的 " + Math.round(loss * 100) + "%" +
            (target ? "（" + Math.round(loss * target.str) + " 点）" : "") + "。";
        return "~" + calcDamage(target, false, false) + " true damage。" + note;''')
        elif name == 'NecroticRotSpell':
            text = _effect_body(text, '''var layers:Number = target ? target.statusEffectv1(StatusEffects.NecroticRot) : 0;
        return "~" + calcDamage(target, false, false) + " true damage。当前 " + layers +
            " 层，施放后增伤 " + ((layers + 1) * 25) + "%。";''')
        elif name == 'FusionSpecialAdamantineShellSkill':
            text = _effect_body(text, '''return "护盾吸收后，剩余伤害降低 " +
            (player.hasPerk(PerkLib.ElementalMajesty) ? "50%（元素威仪）" : "75%") +
            "，持续 " + calcDuration() + " 回合。";''')
        elif name == 'FusionSpecialMomentofClaritySkill':
            text = _effect_body(text, '''var rate:int = player.hasPerk(PerkLib.ElementalMajesty) ? 10 : 5;
        return "免疫欲望伤害，每回合降低欲望上限的 " + rate + "%（" +
            Math.round(player.maxLust() * rate / 100) + " 点），持续 " + calcDuration() + " 回合。";''')
        elif name == 'DivineShieldSpell':
            text = _effect_body(text, '''return "魔法承伤倍率降低 " + calcMagnitude() + " 个百分点，持续 " + calcDuration() + " 回合。";''')
        elif name == 'TranceSkill':
            text = _sustained_hint(name, text)
            # The upstream caption is copied from Violet Pupil Transformation.
            text = text.replace('return "Deactiv VPT";', 'return "解除入定";')
            text = text.replace('return "V P Trans";', 'return "入定";')
        elif name == 'LightningBoltSpell':
            text = text.replace('return ex ? "Lightning(Ex)" : "Lightning"',
                                'return ex ? "闪电箭（Ex）" : "闪电箭"')
        elif name == 'LifetapSpell':
            # Life and mana use separate maxima. Necromancy only changes
            # the second amount, so this is not a one-for-one transfer.
            text = text.replace('return "" + numberFormat(hpCost()) + " HP to mana; " + calcBackfirePercent() + "% backfire"',
                                '''var bonus:Boolean = player.hasPerk(PerkLib.Necromancy);
        var restore:Number = Math.round(player.maxMana() * (bonus ? 0.375 : 0.25));
        return "施法成功时最多恢复 " + numberFormat(restore) +
            (bonus ? " 点法力（死灵术：法力上限的 37.5%）" : " 点法力（法力上限的 25%）") +
            "；反噬几率 " + calcBackfirePercent() + "%。";''')
        elif name == 'NosferatuSpell':
            # Damage and healing are rolled independently. Retain the damage
            # token for adjustPreviewForTarget; resistance never scales healing.
            # Respect the existing estimate flag on all three healing bonuses.
            text = re.sub(r'amountToHeal \+= (scalingBonus(?:Wisdom|Toughness))\(\);',
                          r'amountToHeal += \1(randomize);', text)
            text = _effect_body(text, '''return "~" + calcDamage(target, false, false) +
            " darkness damage，预计恢复 " + numberFormat(Math.round(calcHeal(target, false))) +
            " 点生命值；反噬几率 " + calcBackfirePercent() + "%。";''')
        elif name == 'LifeSiphonSpell':
            # This spell deducts HP directly on cast and again on each
            # advance. Its leech bypasses the usual magic resistance roll.
            text = re.sub(r'return "" \+ numberFormat\(calcDamage\(target, false, false\)\) \+ " HP leech for "\+\s*'
                          r'numberOfThings\(calcDuration\(\),"round"\) \+\s*"; " \+ calcBackfirePercent\(\) \+ "% backfire"',
                          '''return "立即汲取 " + numberFormat(calcDamage(target, false, false)) +
            " 点生命值，随后每回合再汲取一次，持续 " + calcDuration() +
            " 回合；反噬几率 " + calcBackfirePercent() + "%。";''', text)
        elif name in ('EAspectEarthSkill', 'EAspectWoodSkill', 'EAspectMetalSkill'):
            # These are flat additions to armorDef/armorMDef or unarmed,
            # not a relative change in the damage reduction percentage.
            stat = '徒手攻击' if name == 'EAspectMetalSkill' else '物防和魔防各'
            heal = (' + "同时恢复 " + numberFormat(Math.round(calcDamage(monster))) + " 点生命值。"'
                    if name == 'EAspectWoodSkill' else '')
            text = re.sub(r'return "Increases [^\n]+numberFormat\(getBonus\(\)\)[^\n]+;',
                          'return "' + stat + '提高 " + numberFormat(getBonus()) + " 点，持续 " + '
                          'calcDuration() + " 回合。"' + heal + ';', text)
        elif name == 'SeedsOfDemiseSpell':
            # advance uses the accumulated damage itself. The half-damage
            # calcDamage() preview is not called by that resolution path.
            text = text.replace('return "~"+calcDamage(target, false, false)+" darkness damage after 3 rounds of planting the curse";',
                                '''if (!target || !target.hasStatusEffect(StatusEffects.SeedsOfDemise))
                return "种下后开始累积伤害，倒计时 3 回合。";
            return "已记录 " + numberFormat(target.statusEffectv2(StatusEffects.SeedsOfDemise)) +
                " 点伤害，剩余计数：" + target.statusEffectv1(StatusEffects.SeedsOfDemise) + "。";''')
        elif name == 'BloodChainsSpell':
            text = text.replace('return "Stun for "+numberOfThings(calcDuration(),"round");',
                                '''return target && target.hasPerk(PerkLib.Resolute) ? "对方拥有「坚毅」，无法锁住。" :
                "眩晕 " + (calcDuration() - 1) + " 回合。";''')
        elif name == 'SoulBlastSkill':
            text = text.replace('" magical damage, Stuns for 3 rounds"',
                                '''(target && target.hasPerk(PerkLib.Resolute)
                ? " magical damage。对方有「坚毅」，不会眩晕。"
                : target && target.hasStatusEffect(StatusEffects.Stunned)
                    ? " magical damage。不会延长已有的眩晕。" : " magical damage, Stuns for 3 rounds")''')
        elif name == 'AbstractBloodSoulSkill':
            text = text.replace('return baseName() + (sfInfusion? " (SF)" : "");',
                                'return Han.tr(baseName(),"combat") + (sfInfusion? Han.tr(" (SF)","battleui") : "");')
        elif name in ('FlamesOfLoveSkill', 'IciclesOfLoveSkill', 'NightOfBrotherhoodSkill', 'StormOfSisterhoodSkill'):
            text = _ranked_soulskill(name, text)
        elif name == 'DevourerSkill':
            # V3 displays the amounts returned to the caster, not the amount
            # drained. doEffect switches lust and wrath during the transfer.
            text = text.replace('return "Drains ~" + numberFormat(calcLustDrain(target, false)) + "lust and ~" + numberFormat(calcWrathDrain(target, false)) + " wrath";',
                                '''if (!target) return "每项最多吸取 400 点，转化后各可获得至多 200 点。";
        return "自身怒气 +" + numberFormat(calcLustDrain(target, false)) +
            "，自身欲望 +" + numberFormat(calcWrathDrain(target, false)) + "。";''')
        elif name == 'BloodFieldSpell':
            text = text.replace('return ""+calcPower()+" hp leech for "+numberOfThings(calcDuration(),"round");',
                                '''return "持续 " + calcDuration() + " 回合，" +
            (target && target.isFlying() ? "飞行目标不受减速影响。" : "地面目标速度 −20。") +
            "血域强度 " + calcPower() + "；原版从敌方读取汲取强度，敌方没有血域时，基础汲取量为 0。";''')
        elif name == 'CreateElementSkill':
            text = text.replace('return "Create E. (" + element + ")";',
                                'return Han.tr("Create E. (","battleui") + Han.tr(element,"combat") + "）";')
            text = text.replace('+ element.toLowerCase() +Han.tr(". You motion,',
                                '+ Han.tr(element,"combat") + Han.tr(". You motion,')
        elif name == 'FlyingSwordSkill':
            text = text.replace('Han.tr("minor wounds","combat")', 'hitCounter + " 道浅伤"')
            text = text.replace('hitCounter + " 道浅伤") + ". "', 'hitCounter + " 道浅伤") + "。"')
        elif name == 'ExorciseSpell':
            text = text.replace('+(monster.plural ? "s":"")+', '+')
        elif name == 'BladeHailSkill':
            text = text.replace(' + hailArray[hailSelection][1] +', ' + Han.tr(hailArray[hailSelection][1],"combat") +')
        elif name == 'MultiThrustSkill':
            text = _thrust_messages(text)
        elif name == 'SoulDrainSkill':
            # Outside combat there is no enemy drain to supply the HP unit.
            text = text.replace('monsterDrain = "";', 'monsterDrain = " health";')
        elif name == 'MagicSpecials':
            text = text.replace('outputText(chosen', 'outputText(Han.tr(chosen,"combat")')
        if 'additionalSFLine' in text:
            text = re.sub(r'(?<!var )\badditionalSFLine\b(?!\s*:)', 'Han.tr(additionalSFLine,"combat")', text)
        text = text.replace('var desc:String = super.description;', 'var desc:String = Han.tr(super.description,"combat");')
        text = text.replace('return "Protects against lust effects for "+calcDuration()+" rounds, halving the damage.  "',
                            'return Han.tr("Protects against lust effects for ","battleui")+calcDuration()+Han.tr(" rounds, halving the damage.  ","battleui");')
        if name in {'CombatUI', 'Combat', 'PhysicalSpecials', 'MagicSpecials'}:
            lines = []
            for line in text.splitlines(keepends=True):
                if _HINT.search(line) or _HINT_VAR.search(line):
                    line = _tips(line)
                    if '.show(' in line or '.hint(' in line:
                        line = _SHOWN_VALUE.sub(_insert, line)
                lines.append(line)
            text = ''.join(lines)
        if name in {'PhysicalSpecials', 'MagicSpecials'}:
            text = _venom(text)
        if name in {'Combat', 'CombatUI', 'MagicSpecials'}:
            text = _focus_hints(name, text)
        if name == 'MagicSpecials':
            text = _breaths(text)
            text = _foxflame(text)
            text = _vampire_hints(text)
            text = re.sub(r'buttons\.add\("Cero", CeroHollow, [^\n]+?;',
                          '''buttons.add("Cero", CeroHollow,
                "从双角之间射出凝聚的灵能。" +
                (player.hasPerk(PerkLib.ExanimationIV) ? "可立即发射。" : "先蓄力 1 回合，再选择「继续」发射。") +
                "初始冷却 " + ((player.hasPerk(PerkLib.ExanimationIV) ? 3 : 4) -
                    (player.hasPerk(PerkLib.NaturalInstincts) ? 1 : 0)) + " 回合。");''', text)
        if name in {'Combat', 'MagicSpecials'}:
            text = _fury(name, text)
            text = _release_form(text)
        if name == 'Combat':
            text = _tactics(text)
            text = text.replace('buttons.add("No Limiter", returnToNormalState)',
                                'buttons.add("恢复限制", returnToNormalState)')
            text = re.sub(r'(, noLimiterState\)\.hint\([^\n;]+)\);',
                          r'\1 + "\\n当前可增加 " + Math.round(player.str * 100) / 100 + " 点力量。"'
                          r' + "徒手命中时，性欲受到 " + Math.max(1, Math.round(player.lib * 0.005))'
                          r' + " 点基础虚弱。");', text)
        if name == 'PhysicalSpecials':
            text = _impacts(text)
            text = _power_strikes(text)
            text = _mech_weapons(text)
            text = re.sub(r'(buttons\.add\("Shield Bash", shieldBash\)\.hint\()[^\n]*\);',
                          r'\1combat.bashHint());', text)
        if name == 'CombatUI':
            text = _channeling(text)
            text = re.sub(r'(?m)(btnMelee\.show\("Attack", combat\.basemechmeleeattacks, [^\n]+?)(\)\.icon\("A_Melee"\))',
                          r'\1 + (player.vehicles == vehicles.HB_MECH ? Han.hbAttackHint() : "")\2', text)
            text = re.sub(r'(if \(player\.isUsingHowlingBansheeMechFriendlyRangeWeapons\(\)\) btnRanged\.show\([^\n]+?)(\)\.icon\("A_Ranged"\))',
                          r'\1 + Han.hbAttackHint()\2', text)
        if 'outputText(' in text:
            text = _inflections(name, text)
            text = ''.join(_message(line) for line in text.splitlines(keepends=True))
        if name == 'CombatUI':
            text = _grapple_ui(text)
        elif name == 'PhysicalSpecials':
            text = _grapple_specials(text)
            text = _gadgets(text)
            text = _slime(text)
        elif name == 'Combat':
            text = _release_messages(text)
            text = _herbal_medicine(text)
        if name in {'Combat', 'MagicSpecials'}:
            text = _form_menu(name, text)
            text = _psionic_healing(name, text)
        if name == 'MagicSpecials':
            text = _mindbreaker_hints(text)
            # All breath callbacks pass a raw English noun to Vala's
            # reflection text; the damage handler is a separate argument.
            start = text.index('private function valaReflect(')
            end = text.index('public function phoenixfireBreath(', start)
            text = text[:start] + text[start:end].replace(' + attack + ', ' + Han.tr(attack,"combat") + ') + text[end:]
        if name in {'Combat', 'MagicSpecials', 'PhysicalSpecials'}:
            text = _cooldown_hints(name, text, timers)
        if name == 'Combat':
            forms = _form_values(text, (folder / 'MagicSpecials.as').read_text('utf-8-sig'))
            anchor = 'public function asuraformCost():Number {'
            text = text.replace(anchor, forms + '\n    ' + anchor)
        if text != old:
            addhan(path, text)

