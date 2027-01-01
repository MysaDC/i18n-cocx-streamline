"""Apply the character-creation changes to the disposable v3 source tree."""
import re
from pathlib import Path


def fragment(name):
    return Path(__file__).with_name(name + '.asinc').read_text('utf-8').rstrip() + '\n\n'


def replace_region(source, start, end, body):
    first = source.index('\t\t' + start)
    last = source.index('\t\t' + end, first + 1)
    return source[:first] + body + source[last:]


def opening_choices(source):
    """Carry the original confirmation prose over to the multi-select list."""
    gifts = source[source.index('private function confirmEndowmentStrength('):
                   source.index('private function setEndowmentStrength(')]
    histories = source[source.index('private function confirmHistory1('):
                       source.index('private function setHistory(')]
    stories = {setter: text for text, setter in re.findall(
        r'outputText\((.+)\);\s*menu\(\);\s*addButton\(0, "Yes", (setEndowment\w+)\);', gifts)}
    stories.update(re.findall(r'case (PerkLib\.History\w+):\s*outputText\((.+)\);', histories))

    def insert(match):
        # Keep the scholar's runtime choice of Savin/Sellet between its two
        # translated clauses. Use the same p0 entries as the single-pick UI.
        expression = stories.pop(match[1])
        localized = re.sub(r'"(?:\\.|[^"\\])*"', lambda m: m[0] if m[0] in ('"Savin"', '"Sellet"')
                           else 'Han.tr(' + m[0] + ',"p0")', expression)
        return match[0] + ' story:' + localized + ','

    menu, count = re.subn(r'(?:gain|perk):(setEndowment\w+|PerkLib\.History\w+),',
                          insert, fragment('OpeningChoices'))
    if stories or count != 29:
        raise ValueError('请核对 14 项天赋和 15 项出身的原始描述。')
    return menu


def heritage_text(source):
    """Show the actual next transfer, in the order used by the original callbacks."""
    view = fragment('HeritageText')
    jobs = re.findall(r'player\.hasPerk\((PerkLib\.PastLife\w+)\) && player\.hasKeyItem\("PerksOverJobs"\) < 0\)\) '
                      r'player\.createPerk\((PerkLib\.Job\w+),', source)
    if len(jobs) != 8:
        raise ValueError('请核对可换成特质点的前世职业。')
    view = view.replace('/*jobs*/', ', '.join(f'[{past},{job}]' for past, job in jobs))
    for fn, marker, label, price, result in (
            ('historyTopastlife', 'history', 'Past Life', 5, 'Your History perk became your Past Life perk.'),
            ('bloodlineACQ', 'blood', 'Bloodline', 10, 'Your have gained new Bloodline.')):
        first = source.index('private function '+fn+'():void')
        last = source.index('private function '+fn+'2():void', first)
        block = source[first:last]
        pairs = re.findall(r'if \(player\.hasPerk\((PerkLib\.\w+)\)\) \{\s*player\.removePerk\(\1\);\s*'
                           r'player\.createPerk\((PerkLib\.\w+),\s*0,\s*0,\s*0,\s*1\);', block)
        if not pairs or len(pairs) != block.count(fn+'2();'):
            raise ValueError('请核对飞升转换顺序：'+fn)
        view = view.replace('/*'+marker+'*/', ', '.join(f'[{old},{new}]' for old, new in pairs))
        # Carry the name actually granted to the confirmation, not the next
        # candidate after this one has been removed.
        targets = iter(new for _, new in pairs)
        block = re.sub(fn+r'2\(\);', lambda m: fn+'2('+next(targets)+');', block)
        source = source[:first] + block + source[last:]
        source = source.replace('function '+fn+'2():void', 'function '+fn+'2(target:PerkType):void')
        source = source.replace('outputText("'+result+'");', f'heritageResult(target, {price});')
        arg = 'true' if marker == 'blood' else 'false'
        source = re.sub(r'('+fn+r'\)\.hint\()"Spend Ascension Points [^"]+", "Perk Selection"',
                        r'\1heritageHint('+arg+'), "飞升转换"', source)
        source = re.sub(r'(addButtonDisabled\(\d+, "'+label+r'", )"You don.t have enough Ascension Perk Points to use this option\."',
                        r'\1heritageHint('+arg+')', source)
    return replace_region(source, 'private function chooseToPlayHalf(', 'private function choosePerks(', view)


def opening_text(source):
    # The two gender menus call the same setters, but one lists "Herm" twice.
    source = source.replace('"Herm", isAHerm)', '"双性·无睾丸", isAHerm)')
    source = source.replace('"Herm", isAHerm, false)', '"双性·有睾丸", isAHerm, false)')
    source = source.replace('"Futa", isAHerm, false)', '"双性·有睾丸", isAHerm, false)')
    eyes = r'outputText("Eye color: [eyecolor]\n");'
    source = source.replace(eyes, eyes + '\n\t\t\t' + r'outputText("初始腐化值：" + player.cor + "\n");')
    source = source.replace('"None", noBloodlineAtAll', '"不选后裔", noBloodlineAtAll')
    source = source.replace('"None", noHistoryAtAll', '"不选出身", noHistoryAtAll')
    # Cancelling a confirmation on pages 2–5 otherwise leaves the previous
    # ancestor's question above the selection buttons.
    intro = source.index('clearOutput();', source.index('public function chooseBloodline1():void'))
    header = source[intro:source.index('menu();', intro)]
    source = re.sub(r'(public function chooseBloodline[2-5]\(\):void \{\s*)menu\(\);',
                    lambda m: m[1] + header + 'menu();', source)
    for slot, direction in ((4, '下一页'), (9, '上一页')):
        source = re.sub(fr'addButton\({slot}, "-(\d)-", chooseBloodline\1\);',
                        fr'addButton({slot}, "{direction}·\1", chooseBloodline\1);', source)
    # On the soulless route there is no option to play the Ingnam prologue.
    source = source.replace('outputText("Would you like to play through the "',
                            'if (player.hasPerk(PerkLib.Soulless)) outputText("你将穿越时空，跳过英格纳姆的序章。");\n'
                            '\t\t\telse outputText("Would you like to play through the "')
    return source


def ascension_text(source):
    # This menu copied the permanent-spells introduction verbatim.
    source = re.sub(r'outputText\("For the price of ten points, you can make certain spells [^"]+"\);',
                    'outputText("可以花费飞升特质点，提升无魂者专属的黑暗飞升特质。");', source, count=1)
    start = source.index('private function timeTravelPrompt(')
    end = source.index('private function reincarnate001(', start)
    source = source[:start] + source[start:end].replace('.hint("Reincarnate")', '.hint("Time Travel")') + source[end:]
    source = source.replace('"Fortune", ascensionPerkSelection,', '"幸运", ascensionPerkSelection,')

    # Match the rank limit in the detail view. Only The Dark Soul uses the
    # two-level step. The callback's hard cap and disableIf stay unchanged.
    def rank_hint(match):
        prefix, limit = match.groups()
        ceiling = 'maxRankValue1()' if limit == 'MAX_THE_DARK_SOUL' else 'maxRankValue()'
        return prefix + f'Math.min({ceiling}, {limit}))'

    source = re.sub(r'(, (MAX_\w+), null, PerkLib\.\w+\.longDesc [^\n]+? \+ " / " \+ )(?:MAX_\w+|maxRank)\)',
                    rank_hint, source)
    source = source.replace(r'"\n\nCurrent level: " + player.perkv1(',
                            r'"\n\n当前等级 / 本次上限：" + player.perkv1(')

    # Some rare-perk buttons only disabled an empty slot. For all one-off
    # purchases, report ownership before a shortfall, even after spending down.
    def shortfall(match):
        prefix, price, perk, label = match.groups()
        return (prefix + f'addButtonDisabled(btn, "{label}", player.hasPerk({perk}) ? "已获得此特质。" : '
                f'"需要 {price} 点飞升特质点，还差 " + ({price} - player.ascensionPerkPoints) + " 点。");')

    source = re.sub(r'(if \(player\.ascensionPerkPoints >= (\d+) && !player\.hasPerk\((PerkLib\.\w+)\)\) '
                    r'addButton\(btn, "((?!SPPearlMst)[^"]+)", [^\n]+\n\s*else if \(player\.ascensionPerkPoints < \2[^\n]*?\) )'
                    r'(?:button\(btn\)\.disable\(|addButtonDisabled\(btn, "\4", )"You do not have enough ascension perk points!"\);',
                    shortfall, source)
    # The fixed upgrades check the existing NG+ level. The tiered ones use
    # the level after this choice, which may be unchanged.
    for rank, labels in ((1, ("C Chimera's T", 'HeroLineage', 'U.Potent2nd', 'T.G.M.Ex')),
                         (2, ('HeroLegacy', 'U.Potent3rd')), (3, ('BloodHeritage', 'U.Potent4th'))):
        for name in labels:
            source = source.replace(f'"{name}", "You need ascend more times to buy this perk."',
                                    f'"{name}", "需要 NG+{rank} 或以上。此处按飞升前的周目计算。"')
    source = source.replace('"You need to ascend a few more times."',
                            '"本次飞升后的周目须达到 NG+" + NGPL[tier - 1] + "，当前选择为 NG+" + whichNewGameAreYouOn() + "。"')
    source = source.replace('"You need to ascend once more."',
                            '"本次飞升后的周目须达到 NG+" + tier + "，当前选择为 NG+" + whichNewGameAreYouOn() + "。"')
    # This check tests the balance and NG+ before checking the ceiling.
    # A player at tier 12 should not be prompted to save up for tier 13.
    memory = '"You do not have enough point to acquire Genetic Memory."'
    maximum = 'tier > 12 ? "超凡基因记忆已达最高阶。" : '
    source = source.replace(memory, '"超凡基因记忆一阶需要 " + pCost + " 点飞升特质点。"', 1)
    source = source.replace(memory, maximum + '"升到第 " + tier + " 阶需要 " + (pCost * tier) + '
                            '" 点飞升特质点，还差 " + (pCost * tier - player.ascensionPerkPoints) + " 点。"')
    source = source.replace('"You have not ascended enough times yet."',
                            maximum + '"本次飞升后的周目须达到 NG+" + tier + "，当前选择为 NG+" + whichNewGameAreYouOn() + "。"')
    return permanence_text(source)


def permanence_text(source):
    # Permanence callbacks silently return on a shortfall. Keep the buttons
    # and their original callbacks; quote each callback's actual deduction.
    costs = dict(re.findall(r'private function (permanentize\w+)\([^)]*\):void \{[^}]*?'
                            r'player\.ascensionPerkPoints -= (\d+);', source))
    source = re.sub(r'addButton\(\d+, "[^"]+", (permanentize(?:Spell|Perk\w+))[^;]*?\)(?=;)',
                    lambda m: m[0] + '.hint(permanentHint(' + costs[m[1]] + '))', source)
    anchor = 'private function permanentizeSpell('
    source = source.replace(anchor, '''private function permanentHint(cost:int):String {
			if (player.ascensionPerkPoints < cost)
				return "永久保留需要 " + cost + " 点飞升特质点，还差 " + (cost - player.ascensionPerkPoints) + " 点。";
			return "点击即永久保留，消耗 " + cost + " 点飞升特质点，剩余 " + (player.ascensionPerkPoints - cost) + " 点。";
		}

		''' + anchor)
    return source


def apply_creation(classes, patch, *, extras=True):
    # Khovel prints a second copy of Etis's nine-tail biography in v3.
    # Use the selected preset's own summary and starting traits here.
    path = classes / 'classes/CharSpecial.as'
    s = path.read_text('utf-8-sig')
    start = s.index('outputText("You are young (by kitsune measure)', s.index('private function customKhovel('))
    end = s.index('\n', start)
    s = s[:start] + r'''outputText("你是由狼群养大的哥布林，天生就有炼金的本事。\n\n你有一身翡翠绿的皮肤，银金色的长发从没剪过，身后还拖着一条狼尾。与狼群一同生活的日子让你练出了力气、耐力和速度。除了战斗和炼金，你还懂得行医，能用治疗术为人疗伤。\n\n你以野性战斗模式开始冒险。");''' + s[end:]
    # These two presets have neither a note nor a confirmation. Describe
    # the actual starting loadout and traits, not the unused design comments.
    for name, summary in (
        ('Leah', '你身穿皮甲，手握巫师法杖，背包里装着一本黑皮书和两本白皮书。你身手敏捷，智力与智慧也略胜常人。'),
        ('Lukaz', '你有一头蓝色短发，长着犬耳和犬吻，身后却拖着一条龙尾。你力气过人，体格也很结实，天生就有「精量充沛」的特质。'),
    ):
        s = s.replace(f'custom{name}, true, "No Notes Available."', f'custom{name}, true, "{summary}"')
        header = f'private function custom{name}():void {{'
        s = s.replace(header, header + f'\n\t\t\toutputText("{summary}");')
    path.write_text(s, encoding='utf-8')
    path = classes / 'classes/CharCreation.as'
    s = heritage_text(path.read_text('utf-8-sig'))
    path.write_text(ascension_text(opening_text(s)), encoding='utf-8')
    if extras:
        _custom_opening(classes, patch)
    else:
        _original_opening(path, patch)
    _height_text(classes, patch)


def _original_opening(path, patch):
    # An occupation, not an action such as "Healing" or "Fighting". Use the
    # same perk names on enabled buttons and those locked by a past life.
    s = path.read_text('utf-8')
    for label, perk in re.findall(r'"([^"\n]+)", confirmHistory[12], (PerkLib\.History\w+)\);', s):
        name = f'Han.tr({perk}.name(), "perk").replace(/^出身·/, "")'
        s = s.replace(f'"{label}", confirmHistory', name + ', confirmHistory')
        s = s.replace(f'"{label}", "You already have this History', name + ', "You already have this History')
    path.write_text(s, encoding='utf-8')
    # These fields always take inches, even with metric descriptions enabled.
    # Keep the input prompt out of the dictionary's automatic unit conversion.
    patch('classes/CharCreation.as',
          ('"Wise", confirmEndowmentWise', '"智慧", confirmEndowmentWise'),
          ('"Set your height in inches."', '"请输入身高，单位为英寸。"'),
          (r'"\nYou can choose any height between 4 feet (48 inches) and 8 feet (96 inches)."',
           r'"\n请输入 48 至 96 之间的整数（4 至 8 英尺）。"'),
          (r'''outputText("Height: " + Math.floor(player.tallness / 12) + "'" + player.tallness % 12 + "\"\n");''',
           r'outputText("身高：" + Math.floor(player.tallness / 12) + " 英尺 " + player.tallness % 12 + " 英寸\n");'),
          (r'outputText("Cock size: " + player.cocks[0].cockLength + "\" long, " + player.cocks[0].cockThickness + "\" thick\n");',
           r'outputText("阴茎尺寸：长 " + player.cocks[0].cockLength + " 英寸，粗 " + player.cocks[0].cockThickness + " 英寸\n");'),
          (r'"You can choose a cock length between 4 and 8 inches. Your starting cock length will also affect starting cock thickness. \n\nCock type and size can be altered later in the game through certain items."',
           r'"请选择初始长度（4 至 8 英寸）。长度也会影响初始粗细。\n\n之后可以用物品改变阴茎的类型和尺寸。"'),
          ('"-1-", chooseGameModes1', '"主难度", chooseGameModes1'),
          ('"-2-", chooseGameModes2', '"次要属性", chooseGameModes2'),
          ('"-3-", chooseGameModes3', '"特殊敌人", chooseGameModes3'),
          ('"-2-", chooseHistory1', '"下一页", chooseHistory1'),
          ('"-1-", chooseHistory', '"上一页", chooseHistory'),
          ('outputText(".)");', 'outputText("）");'))


def _custom_opening(classes, patch):
    # The original setters already contain all body changes and perk values.
    # Keep them, but advance to bloodline selection only after the entire draft.
    path = classes / 'classes/CharCreation.as'
    s = path.read_text('utf-8-sig')
    choices = opening_choices(s)
    s = replace_region(s, 'private function setHeight():', 'private function chooseCockLength(',
                       fragment('OpeningSize'))
    # Remove the old entry point before inserting the replacement with the same name.
    s = replace_region(s, 'public function chooseHistory():', 'private function setHistory(', '')
    s = replace_region(s, 'private function chooseEndowment(', 'private function setEndowmentStrength(',
                       choices)
    first = s.index('private function setEndowmentStrength(')
    last = s.index('public function chooseBloodlineorNot(', first)
    setters = s[first:last]
    advance = '\t\t\tchooseBloodlineorNot();\n'
    if setters.count(advance) != 14 or setters.count('private function setEndowment') != 14:
        raise ValueError('天赋流程已变更，请核对全部初始天赋的效果和跳转。')
    s = s[:first] + setters.replace(advance, '') + s[last:]
    rewards = s.index('private function setHistory(')
    finish = s.index('\t\t\tif (flags[kFLAGS.HISTORY_PERK_SELECTED] == 0)', rewards)
    spells = s.index('\t\tprivate function chooseWhiteBlackSpell()', finish)
    s = s[:finish] + '\t\t}\n\n' + s[spells:]
    s = replace_region(s, 'private function toggleForPrimaryDiffultyModifier(',
                       'private function setTheFuckingDifficultyForFuckingGood(', '')
    s = replace_region(s, 'private function chooseGameModesDesc(',
                       'private function chooseTimescale(', fragment('OpeningRules'))
    path.write_text(s, encoding='utf-8')
    patch('classes/CharCreation.as',
          ('public function newGameGo():void {', '''public function newGameGo():void {
			hungerBeforeRealism = 0;
			hungerBeforeOff = 0.5;'''),
          ('addButton(9, "Done", chooseEndowment, true);', 'addButton(9, "Done", chooseEndowment);'),
          ('private function setHistory(choice:', 'private function grantHistory(choice:'),
          (r'''outputText("Height: " + Math.floor(player.tallness / 12) + "'" + player.tallness % 12 + "\"\n");''',
           r'outputText("身高：" + Measurements.footInchOrMetres(player.tallness) + "\n");'),
          (r'outputText("Cock size: " + player.cocks[0].cockLength + "\" long, " + player.cocks[0].cockThickness + "\" thick\n");',
           r'outputText("阴茎尺寸：长 " + openingLength(player.cocks[0].cockLength) + "，粗 " + openingLength(player.cocks[0].cockThickness) + "\n");'),
          ('flags[kFLAGS.EXP_BANKING] = expbankingSetting;', '''flags[kFLAGS.EXP_BANKING] = expbankingSetting;
			setTheFuckingDifficultyForFuckingGood();'''))

    # SharedObject stores three scaling options globally as well as in each slot.
    # Loading preferences after the slot must not overwrite that character's rules.
    patch('classes/Saves.as',
          ('loadGameObject(saveFile, slot);\n\t\tloadPermObject();',
           'loadGameObject(saveFile, slot);\n\t\tloadPermObject(true);'),
          ('public function loadPermObject():void {',
           'public function loadPermObject(keepSlotRules:Boolean = false):void {'),
          ('if (saveFile.data.flags[globalFlag] != undefined) flags[globalFlag] = saveFile.data.flags[globalFlag];',
           '''if (saveFile.data.flags[globalFlag] != undefined) {
					if (keepSlotRules && (globalFlag == kFLAGS.PRIMARY_DIFFICULTY
						|| globalFlag == kFLAGS.SECONDARY_STATS_SCALING
						|| globalFlag == kFLAGS.BOSS_CHAMPION_ELITE_SCALING)) continue;
					flags[globalFlag] = saveFile.data.flags[globalFlag];
				}'''))


def _height_text(classes, patch):
    # The same formatter backs the summary, sheet, body checks and story tags.
    # Round *before* splitting into feet so fractional-inch metric saves don't
    # produce a long decimal tail, or "5 feet 12 inches", in imperial mode.
    path = classes / 'classes/Measurements.as'
    s = path.read_text('utf-8-sig')
    s = replace_region(s, 'public static function footInchOrMetres(',
                       'public static function numInchesOrCentimetres(', r'''		public static function footInchOrMetres(inches:Number, precision:int = 2):String {
			var system:int = CoC.instance.settings.useMetrics;
			if (system == 1) return (inches * 2.54 / 100).toFixed(precision) + " 米";
			var total:int = Math.round(inches * 100);
			var feet:int = Math.floor(total / 1200);
			var rest:Number = total % 1200 / 100;
			if (system == 2) return feet + "'" + (rest ? " " + rest + "\"" : "");
			return feet + " 英尺" + (rest ? " " + rest + " 英寸" : "");
		}
''')
    path.write_text(s, encoding='utf-8')
    patch('classes/BodyData.as',
          ('Measurements.footInchOrMetres(value)+" tall or more"', '"身高至少 " + Measurements.footInchOrMetres(value)'),
          ('"taller than "+Measurements.footInchOrMetres(value)', '"身高超过 " + Measurements.footInchOrMetres(value)'),
          ('Measurements.footInchOrMetres(value)+" tall or less"', '"身高不超过 " + Measurements.footInchOrMetres(value)'),
          ('"shorter than "+Measurements.footInchOrMetres(value)', '"身高低于 " + Measurements.footInchOrMetres(value)'),
          ('return defaultPhrase(operator, value, Measurements.footInchOrMetres, "height");',
           'return "身高" + defaultPhrase(operator, value, Measurements.footInchOrMetres, "");'))
