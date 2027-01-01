"""Localize display strings on the v3 settings and key-binding screens."""
import re
from pathlib import Path


# The general UI pass has already wrapped outputText literals. Only override
# their scope in settings; keep the original callback and all arguments intact.
_TRANSLATED = re.compile(r'Han\.tr\(("(?:[^"\\\n]|\\.)*")(?:,"p0")?\)')
_BUTTON = re.compile(r'(\baddButton(?:Disabled|IfTrue)?\(\d+,\s*)("(?!Back")[^"]+")')


def _scope(text):
    text = _TRANSLATED.sub(r'Han.tr(\1,"settings")', text)
    return _BUTTON.sub(r'\1Han.tr(\2,"settings")', text)


def _switch_labels(s):
    # Match display arguments only. The flag and callback after the label
    # stay untouched; scaling switches use "old/new", just like the body.
    def label(m):
        flag = m[2]
        states = '"·新版" : "·旧版"' if flag.endswith('_SCALING') else '"·开" : "·关"'
        return m[1] + ' + (flags[kFLAGS.' + flag + '] ? ' + states + ')'
    return re.sub(r'(Han\.tr\("[^"]+","settings"\))(?=, toggle(?:Flag)?, kFLAGS\.(\w+))', label, s)


def _interface_help(s):
    # These settings share the same ON/OFF literals. Scope each explanation
    # to its own row; icon/animation switches use 1 for Off, not On.
    notes = {
        'buttonIconsDisabled': ('隐藏按钮上的图标。', '按钮有对应图标时，会在文字旁显示。'),
        'statbarAnimations': ('属性条直接跳到新数值。', '属性条随数值变化平滑增减。'),
        'hpStatbarPercentage': ('直接显示生命值。', '显示当前生命值占上限的百分比。悬停可查看数值。'),
        'lustStatbarPercentage': ('直接显示欲望值。', '显示当前欲望值占上限的百分比，不扣除欲望下限。悬停可查看数值。'),
        'wrathStatbarPercentage': ('直接显示怒气值。', '显示当前怒气值占上限的百分比。查看敌人的怒气仍需「感知怒气」。'),
    }
    for key, (off, on) in notes.items():
        start = s.index(f'settings, "{key}"')
        end = s.index('\n\n', start)
        row = s[start:end].replace('<b>OFF</b>', '<b>关</b>　' + off)
        row = row.replace('<b>ON</b>', '<b>开</b>　' + on)
        s = s[:start] + row + s[end:]
    return s


def _gameplay(s, *, extras):
    # Pure keeps the original input field. Only extras accepts centimetres
    # at creation time; both editions convert measurements during play.
    if not extras:
        s = s.replace(r'"<b>Metric</b>\n Height and cock size will be measured in metres and centimetres."',
                      '"<b>公制</b>　身高以米显示，其他长度也换算为公制。建角时仍按英寸输入身高（48～96）。"')
    # The original reloads the three global difficulty flags after a slot.
    # Extras preserves the slot's values on that path.
    rules = ("读取栏位时，主难度、次要属性和强敌生命以该存档为准。" if extras else
             "读取栏位时，主难度、次要属性和强敌生命会套用全局设置。")
    s = s.replace('player.displayFinalGameDifficulty();',
                  'player.displayFinalGameDifficulty();\n\t\t\toutputText("\\n' + rules + '");')
    # Show thresholds including perks and equipment only under the actual
    # setting, not in the hover preview of a different difficulty.
    anchor = 'if (flags[kFLAGS.HUNGER_ENABLED] < 0.5) {'
    s = s.replace(anchor,
                  r'''outputText("本角色的安全怒气上限：施法 " + player.maxSafeWrathSpellcasting() +
                "，魔法魂技 " + player.maxSafeWrathMagicalAbilities() +
                "。超过对应上限时，该类技能暂时不可用。\n\n");
            ''' + anchor)
    # Holidays bypasses date checks in perpetual mode. Nieve still checks
    # the month directly; a shortened year does not remove every day test.
    date_check = r'outputText(Han.tr("\nDay of the month event requirements'
    s = s.replace(date_check,
                  r'if (flags[kFLAGS.ITS_EVERY_DAY]) outputText("\n已开启永久节日，复活节和感恩节等活动不受日期限制。");'
                  + '\n\t\t\telse ' + date_check)
    for days in (60, 120, 180, 240):
        action = f', timescaleCycle2, {days})'
        s = s.replace(action + ';', action + f'.hint("每月 {days // 12} 个游戏日。情人节活动覆盖整个 2 月，感恩节活动覆盖整个 11 月。");')
    s = s.replace(', timescaleCycle2, 365);',
                  ', timescaleCycle2, 365).hint("按游戏内经过的天数推算日期，区分大小月和闰年。");')
    s = s.replace(', timescaleCycle2, 0);',
                  ', timescaleCycle2, 0).hint("用设备的当前日期判断节日。状态栏只显示已过天数和游戏时间，不再列出日期。");')

    # The first two selectors describe the current setting, the third lists
    # every option. Give each button its own existing description.
    for tier, count in [(1, 6), (2, 7), (3, 5)]:
        start = s.index(f'public function difficultySelectionMenu{tier}(')
        end = s.index(f'public function chooseDifficulty{tier}(', start)
        page = s[start:end]
        effects = re.findall(r'outputText\((Han\.tr\("[^\n]+?,"settings"\))\);', page)[1:]
        for index in range(count):
            if tier == 1:
                # Han.tr skips punctuation and numbers. Both button states
                # need a scoped lookup key containing a letter.
                page = page.replace(f'Han.tr("-{index}-","settings")',
                                    f'Han.tr("Primary:{index}","settings")')
            action = f', chooseDifficulty{tier}, {index})'
            page = page.replace(action + ';', action + '.hint(' + effects[index] + '.replace(/^\\s+/, ""));')
        # Disabled options still receive hover events. Keep the active
        # bracket comparable with the other choices without enabling it.
        page = re.sub(r'(addButtonDisabled\((\d+), [^\n]+?, )"Currently choosen option\."\);',
                      lambda m: m[1] + r'"当前选项。\n" + ' + effects[int(m[2])] + r'.replace(/^\s+/, ""));', page)
        s = s[:start] + page + s[end:]
    s = s.replace('toggleXPBankingOn : toggleXPBankingOff);',
                  '''toggleXPBankingOn : toggleXPBankingOff).hint(flags[kFLAGS.EXP_BANKING] > 0 ?
                "开启后，战斗经验可以继续累积，综合难度降低一级。" :
                "关闭后，综合难度提高一级。每次战斗结算时，累计经验最多保留升到下一级所需经验的 3 倍，原有经验超出的部分也会扣除。");''')
    s = s.replace('addButton(7, Han.tr("Hunger (On)","settings"), enableHungerModifierForReal);',
                  '''addButton(7, flags[kFLAGS.HUNGER_ENABLED] == 1 ? "仅保留饥饿" :
                Han.tr("Hunger (On)","settings"), enableHungerModifierForReal)
                .hint("需要定期进食，不启用写实限制。饥饿和写实合计只使综合难度提高 1 级。");''')
    s = s.replace(', enableRealisticModifierForReal);',
                  ', enableRealisticModifierForReal).hint("同时开启饥饿和写实限制。从饥饿切换到写实不会再提高综合难度。");')
    s = s.replace('addButton(6, Han.tr("Hunger (Off)","settings"), disableHungerModifierForReal);',
                  '''addButton(6, Han.tr("Hunger (Off)","settings"), disableHungerModifierForReal)
                .hint("同时关闭饥饿和写实模式。");''')
    s = s.replace('addButton(5, Han.tr("Gameplay(2)","settings"), settingsScreenGameSettings2);',
                  '''addButton(5, Han.tr("Gameplay(2)","settings"), settingsScreenGameSettings2)
                .hint("切换调试、恶搞、降低择偶标准、只增不减和永久节日模式，也可以分别选择力量、速度、智慧和智力的攻击加成算法。");''')
    s = s.replace(', settingsScreenInterfaceSettings);',
                  ', settingsScreenInterfaceSettings).hint("调整字号、背景、角色预览、立绘、计量单位和双方属性条。天使阵营的开关也在这里。");')
    s = s.replace(', sceneHunter_inst.settingsPage);',
                  ', sceneHunter_inst.settingsPage).hint("选择场景分支，查看判定条件，或调整模拟战、孕期和婚姻选项。");')
    s = s.replace(', resetControls);', ', resetControls).hint("确认后将所有操作恢复为默认键位。");')
    s = s.replace(', clearControls);', ', clearControls).hint("确认后解除全部绑定，包括快速存读档。可用鼠标重新设置。");')
    s = s.replace('addButton(4, Han.tr("Controls","settings"), displayControls);',
                  '''addButton(4, Han.tr("Controls","settings"), displayControls)
                .hint("每项操作可设两个快捷键，任选其一即可。主菜单的「游戏指南」列出当前键位。");''')
    s = s.replace(', kFLAGS.LOW_STANDARDS_FOR_ALL, settingsScreenGameSettings2);',
                  ', kFLAGS.LOW_STANDARDS_FOR_ALL, settingsScreenGameSettings2).hint("只放宽对体型的要求，不改变性别偏好和身体部位要求。");')
    s = s.replace(', kFLAGS.HYPER_HAPPY, settingsScreenGameSettings2);',
                  ', kFLAGS.HYPER_HAPPY, settingsScreenGameSettings2).hint("减少变异引起的性征缩小。主动使用缩小膏或鹰嘴豆泥仍然有效。");')
    s = s.replace('Han.tr("Toggle Debug","settings"), toggleDebug)',
                  'Han.tr("Toggle Debug","settings") + (debug ? "·开" : "·关"), toggleDebug)')
    s = s.replace('addButtonDisabled(10, Han.tr("Easier Mode","settings"), "Diffulty setting is too high to allow toggle easy mode.");',
                  '''addButtonDisabled(10, Han.tr("Easier Mode","settings") + (flags[kFLAGS.EASY_MODE_ENABLE_FLAG] ? "·开" : "·关"),
                    "当前综合难度：" + flags[kFLAGS.GAME_DIFFICULTY] + "。" +
                    Han.tr("Diffulty setting is too high to allow toggle easy mode.","settings"));''')
    s = s.replace('Han.tr("Worms","settings"), toggleWormsMenu)',
                  '''Han.tr("Worms","settings") + (player.hasStatusEffect(StatusEffects.WormsOff) ?
                "·关" : player.hasStatusEffect(StatusEffects.WormsHalf) ? "·减半" : "·开"), toggleWormsMenu)''')
    for args, note in [('true, false', '恢复山地蠕虫群和寄生地狱犬的正常遭遇权重。'),
                       ('true, true', '蠕虫群和寄生地狱犬的遭遇权重各减半，仍有被寄生的风险。'),
                       ('false, false', '不再随机遇到山地蠕虫群和寄生地狱犬。已有的寄生不会消失。')]:
        action = f', setWorms, {args})'
        s = s.replace(action + ';', action + f'.hint("{note}");')
    s = s.replace('Han.tr("Mindbreaker","settings"), toggleMindbreaker,',
                  '''Han.tr("Mindbreaker","settings") + (Mindbreaker.MindBreakerQuest ==
                Mindbreaker.QUEST_STAGE_MBOFF ? "·关" : "·开"), toggleMindbreaker,''')
    s = s.replace('sp.option(1, "ON", "[font-blue]<b>ON, Manual Increase',
                  'sp.option(1, "手动指定", "[font-blue]<b>ON, Manual Increase')
    s = s.replace('sp.option(1, "OLD", "[font-dred]<b>OLD</b>[/font]',
                  'sp.option(1, "外观页", "[font-dred]<b>OLD</b>[/font]')
    s = s.replace('Han.tr("Auto level","settings"), toggleSetting,',
                  'Han.tr("Auto level","settings") + (settings.autoLevel ? "·开" : "·关"), toggleSetting,')
    return _switch_labels(s)


def _persist_switches(patch):
    # Use the existing CoC_Main record so reload, new games and browser
    # backups share the same options. Restore flags without replaying clicks.
    patch('classes/GlobalFlags/kFLAGS.as',
          ('SILLY_MODE_ENABLE_FLAG, SCENEHUNTER_PRINT_CHECKS,',
           '''SILLY_MODE_ENABLE_FLAG, LOW_STANDARDS_FOR_ALL, HYPER_HAPPY,
	SCENEHUNTER_PRINT_CHECKS, SCENEHUNTER_SHORT_PREG,'''))
    patch('classes/GameSettings.as',
          ('flags[flagID] = !flags[flagID];',
           '''flags[flagID] = !flags[flagID];
		if (flagID == kFLAGS.LOW_STANDARDS_FOR_ALL || flagID == kFLAGS.HYPER_HAPPY)
			CoC.instance.saves.savePermObject(false);'''))
    patch('classes/SceneHunter.as',
          ('flags[kFLAGS.SCENEHUNTER_SHORT_PREG] = !flags[kFLAGS.SCENEHUNTER_SHORT_PREG];',
           '''flags[kFLAGS.SCENEHUNTER_SHORT_PREG] = !flags[kFLAGS.SCENEHUNTER_SHORT_PREG];
        CoC.instance.saves.savePermObject(false);'''))
    patch('classes/Saves.as',
          ('saveFile.data.permObjVersionID = CoC.instance.permObjVersionID;',
           '''saveFile.data.permObjVersionID = CoC.instance.permObjVersionID;
        if (!isFile) saveFile.flush();'''),
          ('loadGameObject(tmpObj);', 'loadGameObject(tmpObj);\n\t\tloadPermObject(true);'))


def apply(c, patch, addhan, *, extras=True):
    if extras:
        _persist_switches(patch)
    # Translate before composing the header. The description and tooltip must
    # see identical parser markup both initially and after an option changes.
    patch('coc/view/SettingsPanel.as',
          ('new SettingObj(name, getter, setter)',
           'new SettingObj(Han.tr(name,"settings"), getter, setter)'),
          ('currentSetting.name+": "+description',
           'currentSetting.name+"："+Han.tr(description,"settings")'),
          ('new OptionObj(name, description, selectedFn, clickFn, enabledFn)',
           'new OptionObj(Han.tr(name,"settings"), Han.tr(description,"settings"), selectedFn, clickFn, enabledFn)'),
          ('header.htmlText = setting.descriptionFn();',
           'header.htmlText = Han.layout(setting.descriptionFn());'))

    patch('classes/GameSettings.as',
          ('return "Font Size: " + (settings.customFontSize || "Default")',
           'return Han.tr("Font Size:","settings") + (settings.customFontSize || Han.tr("Default","settings"))'),
          ('"Watersports "+(flags[kFLAGS.WATERSPORTS_ENABLED] < 1? "OFF" : "ON")',
           'Han.tr("Watersports","settings")+"："+Han.tr(flags[kFLAGS.WATERSPORTS_ENABLED] < 1 ? "OFF" : "ON","settings")'),
          ('"Mindbreaker "+(Mindbreaker.MindBreakerQuest == Mindbreaker.QUEST_STAGE_MBOFF? "OFF":"ON")',
           'Han.tr("Mindbreaker","settings")+"："+Han.tr(Mindbreaker.MindBreakerQuest == Mindbreaker.QUEST_STAGE_MBOFF ? "OFF" : "ON","settings")'))
    p = c / 'classes/GameSettings.as'
    s = _scope(p.read_text(encoding='utf-8-sig'))
    # In v3 the wrath warning is the second line of six concatenated prompts.
    warning = '" If you want to spellcast or use magic specials, you have to pay attention to your accumulated wrath. Additionally, the negative effects of internal mutations begin immediately."'
    s = s.replace(warning, 'Han.tr(' + warning + ',"settings")')
    s = re.sub(r'\.hint\(("[^"\\\n]+")\)', r'.hint(Han.tr(\1,"settings"))', s)
    s = s.replace('flags[kFLAGS.EXP_BANKING] > 0 ? "Exp Banking (On)" : "Exp Banking (Off)"',
                  'flags[kFLAGS.EXP_BANKING] > 0 ? "开启经验储存" : "关闭经验储存"')
    addhan(p, _gameplay(_interface_help(s), extras=extras))

    p = c / 'classes/SceneHunter.as'
    s = p.read_text(encoding='utf-8-sig')
    end = s.index('public function toggle(flag:int)')
    s = _switch_labels(_scope(s[:end])) + s[end:]
    # This shortcut recalls the nun, not the playable Scylla race.
    s = s.replace('"Scylla", recallScenes_scylla', '"修女 Scylla", recallScenes_scylla')
    s = s.replace('Han.tr("ShortPreg","settings"), toggleShortPreg)',
                  'Han.tr("ShortPreg","settings") + (flags[kFLAGS.SCENEHUNTER_SHORT_PREG] ? "·开" : "·关"), toggleShortPreg)')
    s = s.replace('Han.tr("Polygamy","settings"), togglePolygamy)',
                  'Han.tr("Polygamy","settings") + (polygamy ? "·开" : "·关"), togglePolygamy)')
    # These strings occur in prompts only. Never translate compareBy itself:
    # findCock checks its raw value. Its lower bound is inclusive.
    s = s.replace('"Requires dick " + compareBy + " less than "',
                  '"需要阴茎" + Han.tr(compareBy,"settings") + "小于 "')
    s = s.replace('"Requires dick " + compareBy + " greater than "',
                  '"需要阴茎" + Han.tr(compareBy,"settings") + "至少为 "')
    s = s.replace('" but less than " + totalMax', '" 且小于 " + totalMax')
    s = s.replace('" and less than " + bigMin', '" 且小于 " + bigMin')
    s = s.replace('"Not enough dicks." + (maxSize2 >= 0 ? "Requires another cock fitting "+maxSize2+" "+compareBy',
                  '"符合条件的阴茎数量不足。" + (maxSize2 >= 0 ? "还需要一根" + Han.tr(compareBy,"settings") + "小于 " + maxSize2 + " 的阴茎。"')
    s = s.replace(' + " " + compareBy);', ' + "（" + Han.tr(compareBy,"settings") + "）");')
    s = s.replace(' + " or " + bigMin', ' + " 或 " + bigMin')
    # The actual bounds are inclusive, after applying corruption tolerance.
    s = s.replace('''"You're too corrupted for it! (req. corruption less than " + maxForPure + ")"''',
                  '"腐化值不能超过 " + maxForPure + "。当前：" + player.cor + "。"')
    s = s.replace('''"You're too pure to even think of it! (req. corruption more than " + minForCor + ")"''',
                  '"腐化值至少需达到 " + minForCor + "。当前：" + player.cor + "。"')
    s = s.replace('print("Loss scene (random) check failed: " + arr[3]);',
                  'print("随机战败场景未通过判定：" + Han.tr(arr[3],"settings"));')
    s = re.sub(r'\bprint\(("(?:Failed|Passed\?)[^"]*")', r'print(Han.tr(\1,"settings")', s)
    # The numeric size in a prompt may be a length, a width or the game's
    # area score. The latter is a unitless gate shared with the stats page.
    begin = s.index('public function selectFitNofit(')
    end = s.index('public function get lossSelect()', begin)
    size = s[begin:end]
    size = re.sub(r'(?<=\+ )(bigMin|smallMax|totalMax|maxSize2?)\b',
                  r'displayThreshold(\1, compareBy)', size)
    for old, label in [('Big', '大号'), ('Medium', '中号'), ('Small', '小号')]:
        size = size.replace(', "' + old + '",', ', "' + label + '",')
    s = s[:begin] + '''private function displayThreshold(value:Number, compareBy:String):String {
        return compareBy == "length" || compareBy == "thickness" ? Han.dimension(value) : String(value);
    }

    ''' + size + s[end:]
    addhan(p, s)

    # BoundControlMethod.Name also identifies the callback in old saves. Use
    # one display-only formatter for both the list and its key capture prompt.
    p = c / 'classes/display/BindingPane.as'
    s = p.read_text(encoding='utf-8-sig')
    s = s.replace('_textFormatLabel.size = 20;', '_textFormatLabel.size = 20;\n\t\t\t_textFormatLabel.font = "CoCXHan";')
    s = re.sub(r'(?m)^(\s*)newLabel\.htmlText = .*?;$',
               r'\1newLabel.htmlText = "<b>" + actionTitle(_functions[i].Name) + "：</b>";', s)
    s = re.sub(r'(helpLabel\.htmlText \+?= )(?:Han\.tr\()?("[^"\n]+")\)?;',
               r'\1Han.tr(\2,"settings");', s)
    first = s.index('private static function humanize(')
    last = s.index('// Build the keyCode', first)
    s = s[:first] + Path(__file__).with_name('ControlText.asinc').read_text('utf-8').strip() + '\n\t\t' + s[last:]
    s = re.sub(r'_keyDict\[(_functions\[i\]\.(?:Primary|Secondary)Key)\]', r'bindingLabel(\1)', s)
    addhan(p, s)
    patch('classes/display/BindDisplay.as', ("font: 'Times New Roman'", "font: 'CoCXHan'"))
    patch('coc/view/CoCButton.as', ("ButtonKeyFontName:String = 'Arial'", "ButtonKeyFontName:String = 'CoCXHan'"))
    p = c / 'classes/MainMenu.as'
    s = p.read_text(encoding='utf-8-sig').replace('import coc.view.MainView;',
                                                'import coc.view.MainView;\nimport classes.display.BindingPane;')
    first = s.index('outputText(Han.tr("<b>Controls:</b>')
    last = s.index('\n', first)
    s = s[:last] + '\n\t\toutputText(BindingPane.shortcutGuide(CoC.instance.inputManager));' + s[last:]
    addhan(p, s)
    p = c / 'classes/InputManager.as'
    s = re.sub(r'(?m)^(\s*)_mainText\.htmlText = .*Hit the key that you want to bind.*?;$',
               r'\1_mainText.htmlText = BindingPane.bindingPrompt(_controlMethods[funcName], isPrimary);',
               p.read_text(encoding='utf-8-sig'))
    addhan(p, s)
