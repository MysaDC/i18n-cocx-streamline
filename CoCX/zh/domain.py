"""Display notes for the partially implemented Domain in Streamline v3."""
import re


def _body_button(match):
    """Some copied captions name an entirely different body part."""
    label, call = match[1], match[2]
    if label in ('RearBody', 'Skin') and 'BeeHairColors' in call:
        return '"蜜蜂发色"'
    if label in ('Furcolor', 'Skincolor', 'SkinColor', 'NoAntenna') and 'player.hairColor' in call:
        return '"发色"'
    if label in ('Haircolor', 'FurColor', 'ScaleColor', 'Eyes') and 'player.skinColor' in call:
        return '"肤色"'
    if label == 'Fur' and 'SkinScales' in call:
        return '"鳞片与毛色"' if 'player.furColor' in call else '"鳞片"'
    if label == 'NoTail' and '.TailNone' not in call:
        for tail, name in (('Horse', '马尾'), ('Orca', '虎鲸尾'), ('Squirrel', '松鼠尾'),
                           ('Salamander', '火蜥蜴尾'), ('Cat', '猫尾')):
            if '.Tail' + tail + '.' in call:
                return '"' + name + '"'
    for old, effect, caption in (
        ('Eyes', 'FaceDog', '犬脸'),
        ('LargeWings', 'WingsDemonicTiny', '小型魔翼'),
        ('Pattern', 'TailFox(6)', '六尾'),
        ('L.Fur', 'SkinFur(2)', '半身覆毛'),
        ('Chitin', 'SkinPatternBeeStripes', '蜂纹'),
    ):
        if label == old and effect in call:
            return '"' + caption + '"'
    return match[0]


_UNFINISHED = 'outputText("本版尚未开放这段内容。");'

# These handlers in v3 end with no destination. Provide a way back to
# their existing menus, without awarding items or advancing story flags.
_CONTINUE = {
    'MeilaTurnOnCeraph': 'MeilaTalk',
    'DDullahanStatus': 'MeilaBusiness',
    'GiveMeilaGoblin': 'MeilaBusiness',
    'MeilaBJLowMedProductionAfterScenes': 'FoodHall',
    'DronifyMove': 'Jabbasplace', 'DronifyDance': 'Jabbasplace', 'DronifyWhore': 'Jabbasplace',
    'GoblinGameHourly': 'Backroom', 'GamerGirlGoblinSmex': 'Backroom',
    'BendanAdmonish': 'FoodHall', 'BendGemOver': 'FoodHall',
}
_BLANK = {
    'SitonYourThrone': 'StripClub',
    'MeilaTellsOnCeraph': 'DaintyDullahan',
    'CeraphPussChoke': 'StripClub', 'CeraphCumDumpster': 'StripClub',
    'TakeFreeshit': 'Backroom', 'TakeYummyDemonCrystals': 'Backroom',
    'TakeYourGemsScrooge': 'Backroom', 'GamerGobBlahBlah': 'AkaassaTalk',
    'AkaassaGoblinInvite': 'AkaassaTalk', 'AkaassaHerself': 'AkaassaTalk',
}


def _page(m, extras):
    name, body = m[2], m[3]
    # Only the quest warning and hints leave the original controls intact.
    if not extras and name != 'NolanQuestMenu':
        return m[0]
    if name in _BLANK and not re.search(r'outputText\(|addButton|doNext',body):
        body = '\n        clearOutput();\n        ' + _UNFINISHED + '\n        doNext(' + _BLANK[name] + ');'
    elif name in _CONTINUE and 'doNext(' not in body:
        body += '\n        doNext(' + _CONTINUE[name] + ');'
    elif name in ('GiveMeilaTF', 'JabbaShop', 'BrothelEnter', 'GemOnTable', 'ShoveGemUpThere',
                  'RooHeadlick', 'RooHeadHead', 'DElfLick', 'DElfHead', 'ElfLick', 'ElfHead',
                  'CumtoiletGuraTail', 'CumtoiletRooTail', 'CumtoiletDElfTail', 'CumtoiletElfTail'):
        if 'outputText(' not in body:
            body = '\n        clearOutput();\n        ' + _UNFINISHED + body.replace('clearOutput();', '')
    elif name == 'MeilaTalk':
        body = body.replace('addButton(14,"Back", DaintyDullahan);', '')
        body += '\n        addButton(14, "Back", DaintyDullahan);'
    elif name == 'MeilaTalkCeraph':
        body = body.replace('doNext(MeilaTalk);', '') + '\n        doNext(MeilaTalk);'
    elif name in ('MeilaBusiness', 'DemonExtraMenu1', 'BeNiceToMeila1stMeeting'):
        target = {'MeilaBusiness': 'DaintyDullahan', 'DemonExtraMenu1': 'MeilaTFDemonMenu',
                  'BeNiceToMeila1stMeeting': 'EnterTheDomain'}[name]
        body += '\n        addButton(14, "Back", ' + target + ');'
    elif name == 'MeilaDPHeadAss':
        body = body.replace('player.sexReward("vaginalFluids","Dick");',
                            'player.sexReward("vaginalFluids","Dick"); doNext(FoodHall);')
    elif name == 'MeilaForcedBJ':
        body += '\n        if (player.cumQ() == 300) doNext(FoodHall);'
    elif name == 'NolanQuestMenu':
        body = body.replace('menu();', r'''menu();
        outputText("<b>本版委托尚未做完。选第 1 至 4 项会直接接下委托，之后可能无法交付或改接其他委托。建议先另存一档。</b>\n\n");''')
        body = re.sub(r'(addButton\(\d+, "Task [5-7]", Nolan\dQuest\));',
                      r'\1.hint("本版尚无委托内容。");', body)
    elif name in ('Nolan5Quest', 'Nolan6Quest', 'Nolan7Quest'):
        body = re.sub(r'(else if \(NolanQuest[567]State == 0\) \{)\s*}',
                      r'\1 clearOutput(); ' + _UNFINISHED + ' doNext(NolanQuestMenu); }', body)
    return m[1] + body.rstrip() + '\n    }'


def domain_text(s, *, extras=True):
    # The source includes runs of empty paragraphs for unwritten scenes.
    s = re.sub(r'(?m)^[ \t]*outputText\("(?: |\\n)*"\);\s*?$', '', s)
    s = s.replace('"TF_ME"', '"身体变异"').replace('"No_Rearbody"', '"去除背饰"')
    s = s.replace('"DP_StrpOn"', '"双人双插"')
    s = s.replace('addButton(3, "Ceraph", MeilaTalkNolan)', 'addButton(3, "Nolan", MeilaTalkNolan)')
    # Both routes open a fixed two-part description, even on a character
    # with fewer parts. Warn at the choice without gating the original route.
    s = s.replace('addButton(2, "HeadnAss", MeilaDPHeadAss);',
                  'addButton(2, "HeadnAss", MeilaDPHeadAss).hint(player.cockTotal() < 2 ? '
                  '"这段剧情预设角色有两根阴茎。当前形态不符，部分描述会缺失。" : "");')
    if extras:
        s = s.replace('addButton(14, "NextPage", DDullahanTFMenu2);',
                      'addButton(13, "Back", MeilaBusiness);\n            addButton(14, "NextPage", DDullahanTFMenu2);')
        s = s.replace('NolanQuest1State = 2;', 'NolanQuest1State = 2; doNext(NolanTalk);')
        s = s.replace('} else if (NolanQuest1State == 1 && AkbalSamples > 9) {',
                      '    doNext(NolanTalk);\n        } else if (NolanQuest1State == 1 && AkbalSamples > 9) {')
    s = s.replace('addButton(0, "Pig", MeilaTFPigMenu);',
                  'addButton(0, "Pig", MeilaTFPigMenu).hint("本版还没有可选部位。");')
    s = s.replace('addButton (0, "Template", GiveMeilaGoblin);',
                  'addButton (0, "Template", GiveMeilaGoblin).hint("交出样本可得 500 颗宝石。本版不会检查你是否带了样本。");')
    s = s.replace('doNext(GoblinGameHourly)', r'outputText("\n\n<b>继续会让游戏内时间前进 20 小时。</b>"); doNext(GoblinGameHourly)')
    s = re.sub(r'"([^"\n]+)"(?=,\s*function\s*\(\):void\s*\{([^{}]+)\})', _body_button, s)
    # Do not display both a working club and an empty stage, or both a
    # staffed and an empty throne. The time ranges are specified in v3.
    s = s.replace('outputText("Music pulses through several devices',
                  'if (isTimeBetween(6,18)) { outputText("Music pulses through several devices')
    s = s.replace('outputText("The stage lies empty,', '} else outputText("The stage lies empty,')
    s = s.replace('outputText("The throne lies empty, waiting for you.',
                  'if (isTimeBetween(6,18)) outputText("The throne lies empty, waiting for you.')
    s = s.replace('outputText("Meila looks down from the throne that had once been Ceraph’s.',
                  'else { outputText("Meila looks down from the throne that had once been Ceraph’s.')
    s = s.replace(r'more of them are sporting body modifications. \n\n");',
                  r'more of them are sporting body modifications. \n\n"); }')
    s = re.sub(r'outputText\("\(If you are a wood elf\) \\n\\n"\s*\+\s*'
               r'("To your surprise, you see one of your sisters in the devices,[^"]+")\s*\+\s*'
               r'"\\n"\s*\+\s*("\(If you aren’t\) One of the blonde bitches[^"]+")\);',
               r'if (player.isRace(Races.WOODELF)) outputText(\1);\n        else outputText(\2);', s)
    for note, test in (
        ('//10 or less TFs', 'if (MeilaTFChoices <= 10)'),
        ('//11-15 choices', 'else if (MeilaTFChoices <= 15)'),
        ('//16-20 choices', 'else if (MeilaTFChoices <= 20)'),
        ('//20+ choices', 'else'),
        ('//if player doesn\'t\n', 'if (templatenum <= 0)\n'),
        ('//if silly mode is active', 'if (silly()) {'),
        ('//if silly mode is disabled', '}'),
        ('//if player has met Akbal', 'if (flags[kFLAGS.AKBAL_SUBMISSION_STATE] != 0) {'),
        ("//if somehow you haven't met Akbal yet", '} else {'),
        ('outputText("You ask Nolan how many samples', '}\n            outputText("You ask Nolan how many samples'),
        ('//if player doesn\'t have pierced token', 'if (flags[kFLAGS.CERAPH_FOLLOWER_PIERCING] != 1) {'),
        ('//if you do have it pierced', '} else {'),
        ('outputText("To your surprise, Ceraph also steps off the stage.', '}\n        outputText("To your surprise, Ceraph also steps off the stage.'),
        ('outputText("(If you don’t have a dick) Akaassaa', 'if (!player.hasCock()) outputText("(If you don’t have a dick) Akaassaa'),
        ('outputText("(If you have a dick) She gives', 'else outputText("(If you have a dick) She gives'),
        ('//if high tone', 'if (player.tone >= 60)'),
        ('//Low tone', 'else'),
    ):
        s = s.replace(note, test)
    s = s.replace('outputText("“What is it you want, boss? I’m on the clock',
                  'if (isTimeBetween(6,18)) outputText("“What is it you want, boss? I’m on the clock')
    s = s.replace('outputText("Zetaz looks up from a beer, waving at you.',
                  'else outputText("Zetaz looks up from a beer, waving at you.')
    return re.sub(r'^(    (?:private|public) function (\w+)\(\):void \{)(.*?)^[ \t]+}'
                  r'(?=\s*(?://[^\n]*\n\s*)*(?:(?:private|public) function|^}))',
                  lambda m: _page(m, extras), s, flags=re.M | re.S)
