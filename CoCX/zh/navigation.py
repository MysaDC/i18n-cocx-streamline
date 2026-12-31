"""Shared controls and save instructions, after the scene pass."""
import re
from cultivation_ui import clone_text, study_text
from scenes import joined_output


def _tooltips(patch):
    # The parser expands [camp], [name] etc. An English lookup after expansion
    # cannot find the original template. Only the body is presentation-only:
    # some menus use the unmodified toolTipHeader as a key-item ID.
    patch('coc/view/CoCButton.as',
          ('Parser.recursiveParser(this.toolTipText)', 'parseHint(this.toolTipText)'),
          ('Parser.recursiveParser(toolTipText)', 'parseHint(toolTipText)'),
          ('public function hint(toolTipText:String = "",toolTipHeader:String=""):CoCButton {',
           r'''private static function parseHint(value:String):String {
            var append:Boolean = value.indexOf("++") == 0;
            var text:String = Han.block(append ? value.substr(2) : value);
            var previous:Boolean = Han.chineseText;
            Han.chineseText = /[\u3400-\u9fff]/.test(text);
            try { text = Parser.recursiveParser(text); }
            finally { Han.chineseText = previous; }
            return (append ? "++" : "") + text;
        }

        public function hint(toolTipText:String = "",toolTipHeader:String=""):CoCButton {'''))


def _history(patch):
    # labelText is the original ID for hotkeys and callbacks. History is
    # plain HTML and should record what appeared on the button instead.
    patch('coc/view/CoCButton.as',
          ('private var rawButtonLabel:String = "";',
           '''public function get displayedLabel():String { return this._labelField.text; }
        private var rawButtonLabel:String = "";'''))
    patch('classes/CoC.as',
          ('EngineCore.rawOutputText(txt);',
           'EngineCore.rawOutputText(txt ? txt : "还没有可以回顾的文字。");'),
          ('textHistory.push("<br>["+button.labelText+"]<br>");',
           'textHistory.push("<br><b>【"+Han.literal(button.displayedLabel)+"】</b><br>");'),
          ('EngineCore.addButton(0, "Rescue", EventParser.playerMenu);',
           '''EngineCore.addButton(0, "尝试返回", EventParser.playerMenu)
                .hint("尝试回到游戏菜单。不会撤销出错前已经发生的变化。");'''),
          (r'"\n----\nError in scene: "+error.message+"\n"+error.getStackTrace()+"\n----\n";',
           r'''"\n\n<b>当前场景出错</b>\n" + Han.alertText(error.message, true) +
                    "\n请先记下报错信息，再点「尝试返回」。若角色状态异常，请读取之前的存档。\n" +
                    Han.literal(error.getStackTrace()) + "\n";'''))
    patch('classes/CoC_Settings.as',
          (r'EngineCore.outputText(Han.tr("\n\n<b>ERROR: ") + description + Han.tr("</b>\n\n"));',
           r'EngineCore.rawOutputText("\n\n<b>错误：</b>" + Han.alertText(description) + "\n\n");'))


def _saves(c, addhan):
    path = c / 'classes/Saves.as'
    s = path.read_text('utf-8-sig')
    first = s.index('outputText(Han.tr("<b>Where are my saves located?</b>', s.index('public function saveLoad('))
    last = s.index('menu();', first)
    # Both launchers use this SWF. Only the web player has the JSON toolbar;
    # neither the standalone player nor the patch page can import its backup.
    s = s[:first] + r'''outputText("<b>存档与备份</b>\n\n");
	if (player && !EventParser.badEnded && !inDungeon) {
		outputText("点「保存」选择存档栏。再次保存到当前栏会直接覆盖原进度。\n");
		if (player.slotName && player.slotName != "VOID") outputText("当前使用：" + slotCaption(player.slotName) + "。\n");
		if (flags[kFLAGS.HARDCORE_MODE] > 0 && flags[kFLAGS.TEMP_STORAGE_SAVE_DELETION] > 0)
			outputText("<b>硬核模式：坏结局会删除存档栏 " + flags[kFLAGS.TEMP_STORAGE_SAVE_DELETION] + "。</b>\n");
		if (player.autoSave) {
			if (!player.slotName || player.slotName == "VOID")
				outputText("自动保存已开，请先手动保存到一个存档栏。\n");
			else outputText("自动保存已开：在营地睡觉前会覆盖当前栏。\n");
		}
	} else if (EventParser.badEnded) {
		outputText("当前结局不能保存。点「读取」选择之前的进度。\n");
	} else if (inDungeon) {
		outputText("离开地下城后才能保存进度。\n");
	} else {
		outputText("点「读取」选择已有存档。新角色进入游戏后才能保存。\n");
	}
	outputText("\n<b>用播放器打开 SWF</b>\n");
	outputText("存档栏由播放器保管。换版本、播放器或目录前，先备份播放器的存档数据，保留原文件和路径。补丁页只生成 SWF，不会迁移存档。\n\n");
	outputText("如播放器支持文件读写，「保存到文件」可单独导出当前角色。「从文件读取」只认这种单档，不接受网页备份 JSON。\n\n");
	outputText("<b>用网页启动器游玩</b>\n");
	outputText("换目录、换浏览器或清理数据前，先在游戏里保存，再点网页顶栏「导出备份」。JSON 包含已保存的存档栏、栏位备份和通用设置。\n\n");
	outputText("JSON 只能在网页启动器中恢复。先备份现有进度，再点顶栏「恢复备份」选择文件。确认后会覆盖同名记录并重启游戏，未保存的进度会丢失。重启后点「存档 → 读取」选栏。");
	''' + s[last:]
    s = s.replace('public function loadSaveDisplay(saveFile:Object, slotName:String):String',
                  '''private function slotCaption(id:String):String {
	if (!id || id == "VOID") return "尚未选择存档栏";
	var base:String = id.replace(/_backup$/, "");
	var index:int = saveFileNames.indexOf(base);
	return index < 0 ? Han.literal(id) : "存档栏 " + (index + 1) + (base != id ? " 的备份" : "");
}

public function loadSaveDisplay(saveFile:Object, slotName:String):String''')
    s = s.replace('bdl.add("Slot "+(i+1),', 'bdl.add("存档栏 "+(i+1),')
    s = s.replace(' + player.slotName + Han.tr("</b>', ' + slotCaption(player.slotName) + Han.tr("</b>')
    s = s.replace(' + saveFileNames[slotNumber] + Han.tr("</b>', ' + slotCaption(saveFileNames[slotNumber]) + Han.tr("</b>')
    s = s.replace('outputText(saveFileNames[slotNumber] + Han.tr(" has ","p0") + blah[select] + ".");',
                  'outputText(slotCaption(saveFileNames[slotNumber]) + " 已删除。\\n" + Han.tr(blah[select],"p0") + "。");')
    s = s.replace('outputText(Han.tr("You are about to overwrite the following save slot: ","p0") + slot + ".");',
                  'outputText("即将覆盖<b>" + slotCaption(slot) + "</b>。");')
    s = s.replace('outputText(Han.tr("Saved to slot","p0") + slot + "!");',
                  'outputText("进度已保存至" + slotCaption(slot) + "。");')
    s = s.replace(r'outputText(Han.tr("<b><u>Slot: Sex,  Game Days Played</u></b>\r","p0"));',
                  r'outputText("<b><u>存档栏　角色与备注</u></b>\r");')
    s = s.replace(r'outputText(Han.tr("Slot,  Race,  Sex,  Game Days Played\n","p0"));',
                  r'outputText("<b>选择要删除的存档栏</b>\n");')
    s = s.replace(r'''outputText(Han.tr("<b>Leave the notes box blank if you don't wish to change notes.\r<u>NOTES:</u></b>","p0"));''',
                  r'''outputText("<b>留空沿用当前角色的备注，最多可输入 " + mainView.nameBox.maxChars +
        " 个字符。\r<u>备注：</u></b>");''')
    s = s.replace('outputText(Han.tr("Attempted to save to file.","p0"));',
                  'outputText("已请求导出当前角色。请到所选位置确认文件已生成。若通过网页启动器游玩，也可查看浏览器的下载记录。\\n\\n请再手动保存到一个存档栏，以便睡前自动保存。");')
    s = s.replace('outputText(Han.tr("Loaded Save","p0"));',
                  r'outputText("\n已读取角色文件。请先核对角色和进度，再点「存档 → 保存」，另选空栏保存。");')
    s = s.replace('outputText(Han.tr("<b>!</b> File is either corrupted or not a valid save","p0"));',
                  'outputText("<b>无法读取角色文件。</b>请确认文件完整，且由游戏内「保存到文件」导出。若是 JSON，请回到网页启动器，点顶栏「恢复备份」。");')
    s = s.replace('outputText(Han.tr("Would you like to load the backup version of this slot?","p0"));',
                  'outputText("要改读" + slotCaption(slot) + " 的游戏内备份吗？这只会载入备份，不会直接覆盖原栏。");')
    # A slot contains a name and notes, not a race. Leaving the box empty
    # copies the session note, which can differ from the destination slot.
    s = s.replace('holding += ":  <b>";', 'holding += "：<b>";')
    s = s.replace('holding += "</b> - <i>"', 'holding += "</b>　<i>"')
    s = s.replace('holding += saveFile.data.short;', 'holding += Han.literal(saveFile.data.short);')
    s = s.replace('(saveFile.data.notes=="No notes available."?"暂无备注":saveFile.data.notes)',
                  '(!saveFile.data.notes || saveFile.data.notes == "No notes available." ? "暂无备注" : Han.literal(saveFile.data.notes))')
    s = s.replace('outputText(Han.tr("Game Loaded","p0"));',
                  r'''outputText("\n已读取" + slotCaption(slot) + "。" +
            (slot.indexOf("_backup") >= 0 ? "请先核对进度，睡觉前手动保存到另一个空栏，以免自动保存覆盖备份。" : ""));''')
    s = s.replace('outputText(Han.tr("Restored backup of ","p0") + slotName);',
                  'outputText("已将栏位备份写回" + slotCaption(slotName) + "。当前角色没有切换。请点「存档 → 读取」重新读取该栏，核对进度。");')
    s = s.replace('addButton(6, "Load File", onLoadFromFileClick);',
                  'addButton(6, "Load File", onLoadFromFileClick).hint("读取「保存到文件」导出的单个角色。用播放器打开 SWF 时，请把要读取的文件副本放在 SWF 同一目录。网页备份 JSON 只能在网页启动器顶栏恢复。");')
    s = s.replace('addButton(5, "Save to File", onSaveToFileClick);',
                  '''addButton(5, "Save to File", onSaveToFileClick)
            .hint("导出当前角色，不包含其他存档栏。需要播放器支持文件保存。导出后请手动存档，重新指定自动保存的栏位。");''')
    s = s.replace('addButton(3, "AutoSave: " + autoSaveSuffix, autosaveToggle);',
                  '''addButton(3, "AutoSave: " + autoSaveSuffix, autosaveToggle)
            .hint(player.autoSave ? "点击关闭睡前自动保存。修改后请手动存档。" :
                "点击开启。每次在营地睡觉前自动写入当前栏，换栏后改存到新栏。");''')
    s = s.replace('addButton(9, "Restore", restore, slot);',
                  'addButton(9, "恢复栏位备份", restore, slot).hint("立即用该栏的游戏内备份覆盖" + slotCaption(slot) + "，不会切换当前角色。");')
    # Saving copies the slot into its backup before checking the property
    # count. Restoring that copy cannot guarantee a return to an earlier save.
    start = s.index('outputText(Han.tr("<b>Aborting save.')
    end = s.index('trace("Backup Save Aborted!', start)
    s = s[:start] + r'''outputText("<b>" + slotCaption(slot) + " 写入后数据不完整，本次保存未通过检查。</b>\n\n");
            outputText("要保留当前进度，请点「继续」，在睡觉或读档前另选空栏保存。\n\n");
            outputText("「恢复栏位备份」会立即覆盖本栏。备份也可能不完整，未必能找回上一次的进度。网页启动器导出的 JSON 只能用该启动器顶栏的「恢复备份」读取。\n");
            ''' + s[end:]
    s = s.replace('outputText(dataError.message);', 'EngineCore.rawOutputText(Han.alertText(dataError.message, true));')
    s = s.replace('outputText(dataError.getStackTrace());', 'EngineCore.rawOutputText(Han.literal(dataError.getStackTrace()));')
    s = re.sub(r'outputText\(Han\.tr\("<b>!</b> Save file not found,[^\n]+?;',
               'outputText("<b>未能打开角色文件。</b>用播放器打开 SWF 时，游戏会按文件名查找单档。请将副本放在 SWF 同一目录，确认播放器允许读取本地文件。若是网页备份 JSON，请用网页启动器顶栏的「恢复备份」。");', s)
    addhan(path, s)


def _save_updates(c, addhan):
    # Only output calls are localized. Old perk, equipment and colour strings
    # are part of the migration protocol, even when they look like UI text.
    path = c / 'classes/SaveUpdater.as'
    s = path.read_text('utf-8-sig')
    s = s.replace('"You now have " + color +', '"You now have " + Han.color(color) +')
    s = s.replace('"Next", furColorSelection2', '"下一页", furColorSelection2')
    s = s.replace('var oldCoreTotal:int = 0;',
                  'var attrLabels:Array = ["力量", "体质", "速度", "智力", "智慧", "性欲"];\n'
                  '\t\t\t\tvar oldCoreTotal:int = 0;')
    for value in ('stat.core.value', 'primaryStats[i].train.value'):
        s = s.replace('outputText(" "+' + value + ');',
                      'outputText("　" + attrLabels[i] + " " + ' + value + ');')
    s = s.replace('oldCoreTotal+"."', 'oldCoreTotal+"。"')
    addhan(path, joined_output(s, 'saveupdate'))


def _body_steps(s):
    # The original labels show just "2" or "12". The stored steps are
    # inches, even when the player has chosen metric display.
    start = s.index('public function BodyStateMenu()')
    end = s.index('public function AddTallness1()', start)
    menu = s[start:end]

    def step(m):
        slot, callback, direction, field, inches = m.groups()
        sign = '+' if direction == 'Add' else '-'
        if field == 'Tallness':
            title = '身高'
            clamp = 'Math.min(132' if sign == '+' else 'Math.max(42'
            hint = (f'"身高：" + Measurements.footInchOrMetres(player.tallness) + " → " + '
                    f'Measurements.footInchOrMetres({clamp}, player.tallness {sign} {inches}))')
        elif field == 'HairLength':
            title = '发长'
            value = f'player.hairLength {sign} {inches}'
            if sign == '-':
                value = f'Math.max(0, {value})'
            hint = f'"发长：" + Han.dimension(player.hairLength) + " → " + Han.dimension({value})'
        else:
            title = '长度'
            value = f'player.cocks[0].cockLength {sign} {inches}'
            result = f'Han.dimension({value})'
            if sign == '-':
                result = f'({value} < 2 ? "低于 " + Han.dimension(2) + "，将被移除" : {result})'
            hint = ('player.cockTotal() == 0 ? "当前没有阴茎，请先添加再调整长度。" : '
                    f'"第一根阴茎：" + Han.dimension(player.cocks[0].cockLength) + " → " + {result}')
        return (f'addButton({slot}, "{title}{sign}" + Han.dimension({inches}).replace(" ", ""), '
                f'{callback}).hint({hint});')

    menu = re.sub(r'addButton\((\d+), "[^"]+", ((Add|Sub)(Tallness|HairLength|CockLength)\d?)\)'
                  r'\.hint\("(?:Add|Substract) (\d+) [^"]+"\);', step, menu)
    return s[:start] + menu + s[end:]


def _trial_labels(s):
    # The test fight called The Dummy actually starts a Minotaur in v3.
    # "Aria" and "Pierce" are attack names in the shared battle dictionary.
    for old, callback, new in (
            ('The Dummy', 'FightTheDummy', '牛头人'), ('Aria', 'FightAria', '女猎手 Aria'),
            ('Pierce', 'FightPierce', '首领 Pierce'), ('Oculicorn', 'FightIridesian', '初遇 Iridesian')):
        s = s.replace(f'buttons.add("{old}", {callback},', f'buttons.add("{new}", {callback},')
    # Marble is a material here, not the follower. In the arm selector
    # the second button calls BatsWings, not BatsArms, in the original.
    s = s.replace('"Marble", MarbleGargoyleForm', '"大理石", MarbleGargoyleForm')
    s = s.replace('"Gargy", BirdArms', '"石爪", BirdArms')
    s = s.replace('"Human", BatsWings);',
                  '"改用蝠翼", BatsWings).hint("原版的「人形手臂」实际会改用蝠翼，再回到手臂选择。");')
    s = s.replace('"Gargy", BirdLegs', '"石像鬼腿", BirdLegs')
    s = s.replace('"Human", BatsLegs', '"人形腿", BatsLegs')
    s = s.replace('"Soulforce", BirdSustain);', '"魂力", BirdSustain).hint("以魂力维生，成为纯洁石像鬼，获得变异免疫。");')
    s = s.replace('"Milk & Cum", BatsSustain);', '"乳汁与精液", BatsSustain).hint("以体液维生，成为腐化石像鬼，获得变异免疫。");')
    # The seven booleans are independent checks, not an exhaustive type list.
    start = s.index('outputText(', s.index('public function TestWeaponType()'))
    end = s.index(';', start) + 1
    types = {'Staff': '法杖', 'Sword': '剑', 'Axe': '斧', 'MaceHammer': '锤类',
             'Spear': '长矛', 'Scythe': '镰刀', 'Dueling': '决斗武器'}
    checks = re.findall(r'player\.weapon\.is(\w+)Type\(\)', s[start:end])
    result = [r'outputText("\n\n<b>主手武器：" + Han.itemLabel(player.weapon) + "</b>\n");']
    for name in checks:
        result.append(f'outputText("{types[name]}：" + (player.weapon.is{name}Type() ? "是" : "否") + "\\n");')
    return s[:start] + '\n\t\t'.join(result) + s[end:]


def _cheats(c, addhan):
    path = c / 'classes/Scenes/TestMenu.as'
    s = path.read_text('utf-8-sig')
    # A single Han character is a useful gear query. Keep the existing
    # minimum for codes and Latin names and pass the original item to takeItem.
    s = s.replace('if (q.length < 2) {', r'if (q.length < 2 && !/[\u3400-\u9fff]/.test(q)) {')
    s = s.replace('it.id + " " + it.shortName + " " + it.longName',
                  'it.id + " " + it.shortName + " " + it.longName + " " + Han.tr(it.shortName,"item") + " " + Han.tr(it.longName,"item")')
    s = s.replace('bd.add(item.shortName, curry(cheatTakeItem, item, q), item.longName);',
                  'bd.add(item.shortName, curry(cheatTakeItem, item, q)).forItem(item);')
    s = s.replace(' + item.longName + Han.tr(', ' + Han.tr(item.longName,"item") + Han.tr(')
    s = s.replace('.hint("Add 1 " + consumables.METHIRC.longName + ".")',
                  '.itemHints(consumables.METHIRC)')
    # All three texts are passed to the helper separately. Translate before
    # the warning prefix and HTML are concatenated, including the confirmation.
    s = s.replace(r'''return bd.add("(!)" + label, curry(cheatConfirm, label, warning, action), hint + "\n\n<b>Risky:</b> " + warning);''',
                  r'''label = Han.tr(label, "buttons");
        warning = Han.tr(warning, "buttons");
        return bd.add("(!)" + label, curry(cheatConfirm, label, warning, action),
            Han.tr(hint,"buttons") + "\n\n<b>风险：</b>" + warning);''')
    s = s.replace('return on ? "ON" : "OFF";', 'return on ? "开" : "关";')
    for label in ('Mut.Reqs:', 'Chimera U:', 'Anty-Dex:', 'Dantian Ph:'):
        s = s.replace(f'"{label} " + cheatOnOff(', f'Han.tr("{label}") + cheatOnOff(')
    s = s.replace('+ cheatAmountName(w) +', '+ Han.tr(cheatAmountName(w)) +')
    s = s.replace('+ cheatAmountName(what) +', '+ Han.tr(cheatAmountName(what)) +')
    s = s.replace(' + ": " + cheatCurrentAmount(w)', ' + "：" + cheatCurrentAmount(w)')
    s = s.replace(r'outputText("\"" + typed +', 'outputText("「" + Han.literal(typed) +')
    s = s.replace('+ player.perkPoints + "."', '+ player.perkPoints + "。"')
    s = s.replace('+ player.level + "."', '+ player.level + "。"')
    s = s.replace('+ CoC.instance.levelCap + ")."', '+ CoC.instance.levelCap + "）。"')
    s = s.replace('ModTextInput.show("<b>Set "', 'ModTextInput.show("<b>设置"')
    s = s.replace(r'"</b>\n\nCurrent: "', r'"</b>\n\n当前值："')
    s = s.replace(r'"\nAllowed: " + lim[0] + " to " + lim[1] + "."',
                  r'"\n可用范围：" + lim[0] + " 至 " + lim[1] + "。"')
    s = s.replace('" (that was below the minimum, so it was raised to " + n + ")"', '"（输入值过小，已按下限设置）"')
    s = s.replace('" (that was above the maximum, so it was lowered to " + n + ")"', '"（输入值过大，已按上限设置）"')
    s = s.replace('+ n + note + "."', '+ n + note + "。"')
    s = s.replace('+ cheatCurrentAmount(what) + "."', '+ cheatCurrentAmount(what) + "。"')
    s = re.sub(r'\.hint\("Add (\d+) to " \+ type \+"\."\)',
               r'.hint(Han.tr(type,"playerui") + "增加 \1 点。")', s)
    s = re.sub(r'\.hint\("Substract (\d+) from " \+ type \+"\."\)',
               r'.hint(Han.tr(type,"playerui") + "减少 \1 点。")', s)
    s = s.replace('"-1 Neg LvL (" + player.negativeLevel + ")"', '"负等级 −1（" + player.negativeLevel + "）"')
    addhan(path, _trial_labels(_body_steps(s)))


def _pocket_watch(s):
    # The menu tests only the prerequisite, not every perk that the watch
    # replaces. Read the removals and refund from each v3 callback.
    start = s.index('public function mainPagePocketWatch(')
    end = s.index('private function mainPagePocketWatchDaoOfTheElementsPerkLayer1(', start)
    menu = s[start:end].replace('"Next", mainPagePocketWatch, page + 1', '"下一页", mainPagePocketWatch, page + 1')
    helper = r'''private function watchHint(replaced:Array, points:int):String {
        var names:Array = [];
        for each (var perk:PerkType in replaced) {
            if (player.hasPerk(perk)) names.push(Han.tr(perk.name(), "perk"));
        }
        return "返还 " + points + " 点特质点。" +
            (names.length ? "\n将替换：" + names.join("、") + "。" : "");
    }

    '''
    for match in re.finditer(r'private function (mainPagePocketWatch\w+)\(\):void \{(.*?)\n\s*\}', s[end:], re.S):
        action, body = match.groups()
        removed = re.findall(r'player\.removePerk\((PerkLib\.\w+)\);', body)
        refund = re.search(r'player\.perkPoints(?:\+\+| \+= (\d+));', body)
        if not removed or not refund:
            continue
        hint = 'watchHint([' + ', '.join(removed) + '], ' + (refund[1] or '1') + ')'
        if action.endswith('DaoOfTheElementsPerkLayer1'):
            # addButtonIfTrue supplies the reason instead when disabled.
            menu = re.sub(r'(addButtonIfTrue\([^\n]+, ' + action + r', [^\n]+)\);',
                          r'\1, ' + hint + ');', menu)
        else:
            menu = menu.replace(', ' + action + ')', ', ' + action + ').hint(' + hint + ')')
    return s[:start] + helper + menu + s[end:]


def _fusion_menu(c, s):
    # Spell names depend on the element. A hover must not create ElementalBody
    # just to ask an ability for its name, so read the same name tables here.
    skills = c / 'classes/Scenes/Combat/SpecialsMagic'
    forms = []
    for suffix in ('1st', '2nd', '4th', '5th'):
        source = (skills / f'FusionSpecial{suffix}Skill.as').read_text('utf-8-sig')
        names = re.findall(r'\["([^"]+)", "[^"]+", StatusEffects\.SummonedElementals(\w+)E,', source)
        forms.append({family: title for title, family in names})
    # The fire stance is defined but not in ALL_ELEMENTAL_FUSION_ATTACKS.
    special = {'Air': 'True Evasion', 'Earth': 'Adamantine Shell', 'Water': 'Moment of Clarity'}
    start = s.index('private function druidMenu():void')
    end = s.index('private function druidMenuFuseScene(', start)
    menu = s[start:end]
    for element, kind in [('Air', 'sylph'), ('Earth', 'gnome'), ('Fire', 'ignis'), ('Water', 'undine')]:
        spells = [form[element] for form in forms]
        spells.insert(2, special.get(element, ''))
        labels = ', '.join(f'"{name}"' for name in spells)
        hint = f'fusionHint("{kind}", StatusEffects.SummonedElementals{element}E, [{labels}])'
        menu = re.sub(rf'(addButton\(\d+, "{element}", druidMenu(?:{element}|FuseScene, [^;]+)\));',
                      rf'\1.hint({hint});', menu)
    # "Corruption" ordinarily names the player's stat; "No" still starts
    # the fusion, without bringing a second elemental into it.
    menu = menu.replace('"Corruption",', '"腐化元素",').replace('"Purity",', '"纯洁元素",')
    menu = menu.replace('"No", druidMenuFuseScene,', '"只融主元素", druidMenuFuseScene,')
    menu = menu.replace('addButton(13, "Unfuse", druidMenuUnfuseScene);',
                        'addButton(13, "Unfuse", druidMenuUnfuseScene).hint("解除元素形态与亲和效果，保留当前生命比例。");')
    menu = menu.replace('outputText(Han.tr("Would you like to also add an aligned elemental to your fusion?","p0"));',
                        r'''outputText(Han.tr("Would you like to also add an aligned elemental to your fusion?","p0"));
        outputText("\n\n黄道灌注按当前腐化值提供的伤害加成：\n纯洁元素 +" +
            (player.playerCorruption2() - player.playerCorruption()) +
            "%　腐化元素 +" + player.playerCorruption() + "%。");''')
    helper = r'''private function fusionHint(kind:String, status:StatusEffectType, names:Array):String {
        var rank:int = player.statusEffectv2(status);
        var tier:String = rank > 9 ? "primordial" : rank > 6 ? "greater" : rank > 3 ? "adept" : "lesser";
        var text:String = "融合形态：" + Han.tr(tier + " " + kind, "raceui");
        var known:Array = [], later:Array = [];
        var minimum:Array = [1, 1, 5, 6, 8];
        var ranks:Array = SceneLib.campMakeWinions.ELITE_ELEMENTAL_RANKS;
        for (var i:int = 0; i < names.length; ++i) {
            if (!names[i]) continue;
            var title:String = Han.tr(names[i], "combat");
            if (rank >= minimum[i]) known.push(title);
            else later.push(title + Han.scene(ranks[minimum[i]], "Camp/CampMakeWinions"));
        }
        text += "\n融合特技：" + known.join("、");
        if (later.length) text += "\n元素升阶后解锁：" + later.join("、");
        if (player.hasPerk(PerkLib.SharedPower))
            text += "\n力量共享：生命上限和伤害倍率 +" + (10 * druidMenuSharedPowerPerkCounting()) + "%。";
        return text + (player.hasPerk(PerkLib.EclipticInfusion) ? "\n下一步可选择额外融入的元素。" : "\n点击立即融合。");
    }

    '''
    return s[:start] + helper + menu + s[end:]


def _camp(c, addhan):
    path = c / 'classes/Scenes/Camp.as'
    s = _fusion_menu(c, _pocket_watch(path.read_text('utf-8-sig')))
    # The singular verb has a different role in each of these descriptions.
    s = s.replace('outputText(Han.tr("is ","p0"));', 'outputText("也");')
    s = s.replace('(gcc() > 1 ? Han.tr("s are","p0") : Han.tr(" is","p0"))', '"正"')
    s = s.replace('(gcc() > 1 ? Han.tr("them","p0") : Han.tr("[him]","p0"))',
                  '(gcc() > 1 ? "这些分身" : "分身")')
    s = s.replace('(flags[kFLAGS.CAMP_WALL_SKULLS] == 1 ? Han.tr("is","p0") : Han.tr("are","p0"))', '"共"')
    s = s.replace(' + (flags[kFLAGS.CAMP_WALL_SKULLS] == 1 ? "" : "")', '')

    # Only change the account of the fusion. The original elemental IDs
    # go on to select the summoned status, rank, upkeep and body changes.
    start = s.index('outputText(Han.tr("You concentrate on the ","p0")+element')
    end = s.index('if (type == 1) outputText(Han.tr("A constant gust of wind', start)
    s = s[:start] + r'''var aspect:String = Han.tr(element, "p0");
        var spirit:String = ["", "风精灵", "地精灵", "火精灵", "水精灵"][type];
        var tone:String = ["", "light green", "dark brown", "tan", "light blue"][type];
        var iris:String = ["", "暮色般的橙色", "树叶般的绿色", "余烬闪烁的橙色", "海水般的碧蓝色"][type];
        outputText("你将心神集中在" + aspect + "元素身上，让它的精华慢慢融入体内。");
        if (type2 > 0) outputText("融合进行到一半，" + (type2 == 2 ? "纯洁" : "腐化") + "元素也加入了进来。");
        outputText("你的身体随之变化，渐渐显露出" + aspect + "元素的特征。\n\n");
        outputText("几秒后，你睁开双眼。此时你已与" + aspect + "元素融为一体，化身为" + spirit + "。\n\n");
        outputText("你欣赏着自己" + Han.swatch(tone) + "的皮肤。这颜色正好衬托出你的元素本色。");
        outputText(type == 4 ? "你的耳朵长出了鳍，就像水生生物一样。" : "你的耳朵变得像精灵一样尖。");
        outputText("你的虹膜也变成了" + iris + "。\n\n");
        ''' + s[end:]
    # Tooltip quantities come from the same level and ascension bonuses
    # as levelUp(). Keep the computations; do not spell them out in English.
    for points in ('statpoints', 'perkpoints'):
        s = s.replace('num2Text(' + points + ',100)', 'String(' + points + ')')
    s = s.replace(' + String(player.statPoints) + ".";', ' + player.statPoints + " 点属性点。";')
    s = s.replace(' + String(player.perkPoints) + ".";', ' + player.perkPoints + " 点特质点。";')
    s = s.replace('helperArray[helperArray.length] = "A group of your ant children";',
                  'helperArray.push("你的一群蚁族孩子");')
    s = s.replace('formatStringArray(helperArray)', 'helperArray.join("、")')

    # Isabella's child categories are counters, not gender pronouns. Keep
    # the game checks for which categories are present and list each once.
    for kind, title in [('HUMAN_BOYS', '人类儿子'), ('HUMAN_GIRLS', '人类女儿'),
                        ('HUMAN_HERMS', '双性人类孩子'), ('COWGIRLS', '牛族女儿'),
                        ('COWFUTAS', '双性牛族孩子')]:
        count = f'isabellaScene.getIsabellaChildType(IsabellaScene.OFFSPRING_{kind})'
        s = re.sub(r'babiesList\.push\(\(' + re.escape(count) + r' == 1 \?[^\n]*;',
                   'babiesList.push(' + count + ' + " 个' + title + '");', s)
    s = re.sub(r'outputText\(Han.tr\("  Isabella has set up a small part [^\n]*;',
               '''outputText("Isabella 在[camp]的一角辟出了一间育婴室。她把 " +
                        Math.ceil(isabellaScene.totalIsabellaChildren() / 2) +
                        " 个木桶各锯成两半，铺上毯子和枕头，做成摇篮。");''', s)
    s = re.sub(r'outputText\(Han.tr\("You have ","p0"\) \+ formatStringArray\(babiesList\)[^\n]*;',
               '''outputText("你们有" + babiesList.join("、") +
                        "，如今都住在这里。和土生土长的玛雷斯人不同，他们还需要多年的悉心照料，才能独自外出闯荡。");''', s)
    s = s.replace('"Check up on Ember the dragon-" + (flags[kFLAGS.EMBER_ROUNDFACE] == 0 ? "morph" : flags[kFLAGS.EMBER_GENDER] == 1 ? "boy" : "girl") + ""',
                  '"去看看" + (flags[kFLAGS.EMBER_ROUNDFACE] == 0 ? "龙人" : flags[kFLAGS.EMBER_GENDER] == 1 ? "龙人少年" : "龙人少女") + " Ember。"')
    # Format both halves of the same weapon recipe, including unavailable rows.
    s = s.replace('"You need more than one " + weapongroup[0].name + "to make a " + weapongroup[1].name + "!"',
                  '"合成" + weapongroup[1].name + "需要 2 件" + weapongroup[0].name + "。"')
    s = s.replace('"Combine 2 "+ weapongroup[0].name + " into a " + weapongroup[1].name',
                  '"将 2 件" + weapongroup[0].name + "合成为" + weapongroup[1].name + "。"')
    s = s.replace('"You need at least one " + weapongroup[1].name + "to break back down into two " + weapongroup[0].name + "!"',
                  '"需要 1 件" + weapongroup[1].name + "，可拆成 2 件" + weapongroup[0].name + "。"')
    s = s.replace('"Disassemble "+ weapongroup[1].name + " to get 2 " + weapongroup[0].name',
                  '"拆解" + weapongroup[1].name + "，获得 2 件" + weapongroup[0].name + "。"')
    first = s.index('public function menuCombineStaging(')
    last = s.index('submenu(bd,', s.index('public function menuSeperateStaging(', first))
    s = s[:first] + re.sub(r'weapongroup\[[01]\]\.name', r'Han.tr(\g<0>,"item")', s[first:last]) + s[last:]

    s = s.replace(' + emberScene.emberMF("his", "her") + ', ' + emberScene.emberMF("他", "她") + ')
    s = s.replace('Holidays.nieveMF("man", "woman")', 'Holidays.nieveMF("男人", "女人")')
    # The mech adds capacity to every Ayo suit, but PlayerEvents only
    # charges its extra hourly drain with HB armor. Both the inactive
    # penalty and the active bonus use the same buff tag; read its sign.
    start = s.index('public function AyoArmorsMaintance()')
    end = s.index('public function AyoArmorRecharge(', start)
    panel = s[start:end].replace('if (player.vehicles == vehicles.HB_MECH)',
                                 'if (player.armor == armors.HBARMOR && player.vehicles == vehicles.HB_MECH)', 1)
    panel = panel.replace('Han.tr("Currently used Ayo Armor name: ","p0")+player.armorName',
                          'Han.tr("Currently used Ayo Armor name: ","p0")+Han.armor(player.armorName)')
    panel = panel.replace('menu();', r'''var stored:Number = flags[kFLAGS.SOULFORCE_STORED_IN_AYO_ARMOR];
        var room:Number = maxSFCapacity - stored;
        var active:Boolean = player.buff("Ayo Armor").getValueOfStatBuff("spe.mult") > 0;
        var powerStats:String = player.armor == armors.HBARMOR ? "力量 +18%，速度 +60%"
            : player.armor == armors.UHAYOARM ? "力量 +40%，速度 +30%，体质 +10%"
            : player.armor == armors.HAYOARM ? "力量、速度各 +20%" : "力量、速度各 +10%";
        outputText("自身魂力：" + Math.floor(player.soulforce) + "\n\n");
        if (active) outputText("<b>已启动强化：</b>" + powerStats + "。\n");
        else outputText(stored > 0 ? "<b>已充能，尚未启动强化。</b>\n" : "先充能，再点「启动强化」。\n");
        if (player.hasPerk(PerkLib.ConductionSoulforceCharge))
            outputText("魂力传导充能：自身魂力足够支付整小时的消耗时，优先消耗自身魂力。");
        menu();''')
    for amount, label in [('amnt', '"充能 " + amnt'), ('-1', '"Full Charge"')]:
        original = '"Charge " + amnt' if amount == 'amnt' else label
        amount_read = 'amnt' if amount == 'amnt' else 'Math.floor(player.soulforce)'
        action = ', AyoArmorRecharge, ' + amount + ')'
        panel = panel.replace(original + action, label + action +
                              '.hint(room == 0 ? "储能已满。" : room < 0 ? "退回超出当前容量的 " + (-room) + " 点魂力。"'
                              ' : "从自身转入 " + Math.min(' + amount_read + ', room) + " 点魂力。" + (active ? "" : "充能后仍需单独启动强化。"))')
    panel = panel.replace('.hint("Activate Ayo Armor (increases strength and speed)")',
                          '.hint((active ? "已启动：" : "启动后：") + powerStats + "。")')
    s = s[:start] + panel + s[end:]
    s = s.replace('Han.tr(" before you re-dress yourself in your ","p0") + player.armorName',
                  'Han.tr(" before you re-dress yourself in your ","p0") + Han.armor(player.armorName)')
    s = s.replace('''"FillBottle(" + bottles[i][2].charAt(0).toUpperCase() + ")"''',
                  '''"装瓶·" + Han.tr(bottles[i][2],"item") + "品"''')
    s = s.replace('"Fill up one of your pill bottles with "+bottles[i][2]+"-grade soulforce recovery pills."',
                  r'''"用 1 个空丹瓶装入 10 枚" + Han.tr(bottles[i][0].longName,"item") + "。\n" + bottles[i][1].description''')
    s = s.replace('"You need an empty pill bottle and ten "+bottles[i][2]+"-grade soulforce recovery pills."',
                  '"需要 1 个空丹瓶和 10 枚" + Han.tr(bottles[i][0].longName,"item") + "。"')
    s = s.replace('"You need empty pill bottle, 150+ HP and 50+ SF"',
                  '"需要 1 个空丹瓶、超过 150 点生命值和至少 50 点魂力。"')
    s = s.replace('"Fill up one of your pill bottles with soulforce infused blood."',
                  '"消耗 1 个空丹瓶、150 点生命值和 50 点魂力，制成一瓶魂血。"')
    s = re.sub(r'outputText\(Han\.tr\("You pick up one of your empty pill bottles[^\n]+',
               'outputText("你把 10 枚" + Han.tr(pills.longName,"item") + "装进空丹瓶，盖紧瓶塞，收进背包。");', s)

    for text in [r'"\"<i>Good night, sis.</i>\"\n\n"', r'"\"<i>Good night.</i>\"\n\n"']:
        s = s.replace(text, 'Han.tr(' + text + ',"p0")')
    addhan(path, clone_text(s))


def _soul_training(c, addhan):
    path = c / 'classes/Scenes/Soulforce.as'
    s = path.read_text('utf-8-sig')
    # A second axe counts towards speed but not the cap. Keep the original
    # counters and extract the exact growth formula for both uses. Calling
    # soulforceItemTraining on hover would grant Dao of Training ranks.
    start = s.index('public function soulforceItemTraining(hours:int):void')
    end = s.index('if (flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING] >= 100)', start)
    rate = s[s.index('var itemCnt:Number = sfTrainingItems();', start):
             s.index('var limit:int = cultivationBonusMaxSF_limit();', start)]
    s = s[:start] + '''private function trainingGain(hours:int):int {
        ''' + rate + '''var remaining:int = cultivationBonusMaxSF_limit() - flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING];
        return remaining > 0 ? Math.min(int(itemCnt * hours), remaining) : 0;
    }

    public function soulforceItemTraining(hours:int):void {
        var gain:int = trainingGain(hours);
        if (gain > 0) flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING] += gain;
        ''' + s[end:]
    # The 8, 12 and 16 hour repair multipliers stack. Read the same amount
    # in the tooltip, bounded by the points actually missing.
    start = s.index('var scma:Number = 1;', s.index('private function meditate(hours:int)'))
    end = s.index('player.addStatusValue(StatusEffects.SoulCohesion, 1, -scma);', start)
    repair = s[start:end]
    s = s[:start] + 'var scma:Number = cohesionRepair(hours);\n            ' + s[end:]
    s = s.replace('public function SoulforceRegeneration():void {',
                  r'''private function cohesionRepair(hours:int):Number {
        ''' + repair + r'''return scma;
    }

    private function trainingStatus():String {
        var current:int = flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING];
        var limit:int = cultivationBonusMaxSF_limit();
        var count:int = sfTrainingItems();
        var text:String = "<b>炼魂加成：</b>+" + current + "%（最高 +" + cultivationBonusMaxSF_maxPossible + "%）\n";
        if (count == 0) text += "穿上炼魂装备再冥想，可提高加成。卸下装备后保留已练成的加成。";
        else {
            text += "已穿 " + count + " 件炼魂装备，当前可练至 +" + limit + "%。";
            if (limit <= current && current < cultivationBonusMaxSF_maxPossible)
                text += "想继续提升，需要换上修炼上限更高的组合。";
        }
        if (!player.hasPerk(PerkLib.JobSoulCultivator)) text += "就职魂修后，此加成才会计入魂力上限。";
        return text + "\n";
    }

    private function trainingForecast(hours:int):String {
        var current:int = flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING];
        var gain:int = trainingGain(hours);
        var text:String = "";
        if (gain > 0) text += "\n炼魂加成：+" + current + "% → +" + (current + gain) + "%。";
        else if (sfTrainingItems() > 0) text += "\n已达到当前装备的修炼上限。";
        var missing:Number = player.statusEffectv1(StatusEffects.SoulCohesion);
        if (missing > 0 && player.hasPerk(PerkLib.Dantain)) {
            text += hours < 4 ? "\n修复灵魂需要连续冥想至少 4 小时。"
                : "\n灵魂凝聚度：" + (100 - missing) + "% → " + Math.min(100, 100 - missing + cohesionRepair(hours)) + "%。";
        }
        return text;
    }

    public function SoulforceRegeneration():void {''')
    start = s.index('outputText(Han.scene("<b>Additional Soulforce from training:</b>')
    s = s[:start] + 'outputText(trainingStatus());' + s[s.index('\n', start):]
    s = s.replace('meditationPredict(hours)  + Han.scene(" soulforce).","Soulforce"));',
                  'meditationPredict(hours) + Han.scene(" soulforce).","Soulforce") + trainingForecast(hours));')
    s = s.replace('soulforceItemTraining(hours); //incremental bonus to MAX soulforce after each cultivation. Scales with hours',
                  r'''var beforeTraining:int = flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING];
        soulforceItemTraining(hours);
        if (flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING] > beforeTraining)
            outputText("炼魂加成：+" + beforeTraining + "% → +" + flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING] + "%。\n\n");''')
    addhan(path, s)


def _training_perk(c, addhan):
    path = c / 'classes/Perks/DaoOfTraningPerk.as'
    s = path.read_text('utf-8-sig')
    start = s.index('var descS:String =')
    end = s.index('return descS;', start)
    addhan(path, s[:start] + '''var bonus:int = flags[kFLAGS.SOULFORCE_GAINED_FROM_CULTIVATING];
            var descS:String = "魔法魂技效果倍率 +" + bonus + "%。";
            if (pVal > 1) descS += "全体魂技效果倍率另加 " + (bonus / 10) + "%。";
            descS += "（阶位：" + params.value1 + "）";
            ''' + s[end:])


def _party(c, addhan):
    # A shared English caption names the slot, not the direction of the action.
    # Slots 0/1 enlist; 5/6 send the same party member back to camp.
    label = re.compile(r'(\baddButton\(([0156]),\s*)(?:Han\.scene\()?"(?:Team|JoinMe|Assist Me) \(([12])\)"'
                       r'(?:,"NPCs/[^"]+"\))?(?=,\s*\w+HenchmanOption2\b)', re.I)
    def direction(m):
        return m[1] + '"' + ('入队' if int(m[2]) < 5 else '离队') + '·' + m[3] + '号位"'
    for path in (c / 'classes/Scenes/NPCs').glob('*.as'):
        s = path.read_text('utf-8-sig')
        if 'HenchmanOption2' not in s:
            continue
        result = label.sub(direction, s)
        if result != s:
            addhan(path, result)


def _pearl_mastery(s):
    # The last two help strings still quote the fourth tier's price.
    # Use what each callback spends, including on the disabled buttons.
    costs = dict(re.findall(r'function perkSkyPoisonPearlMasteryStage(\d+)\(\):void \{\s*'
                            r'player\.ascensionPerkPoints -= (\d+);', s))
    for stage in range(1, 7):
        hint = 'pearlRankHint(' + str(stage) + ', ' + costs[str(stage)] + ')'
        s = re.sub(r'(, perkSkyPoisonPearlMasteryStage' + str(stage) + r'\)\.hint\()[^\n;]*;',
                   r'\1' + hint + ');', s)
        if stage == 6:
            s = s.replace('"SPPearlMst5", "You already bought the Sky Poison Pearl Mastery 6 perk."',
                          '"SPPearlMst6", "You already bought the Sky Poison Pearl Mastery 6 perk."')
        s = re.sub(r'(addButtonDisabled\(btn, "SPPearlMst' + str(stage) + r'", )[^\n;]*;',
                   r'\1' + hint + ');', s)
    anchor = 'private function rarePerks2():void {'
    s = s.replace(anchor, r'''private function pearlRankHint(rank:int, price:int):String {
            var current:int = player.perkv1(PerkLib.AscensionSkyPoisonPearlMasteryStageX);
            var points:Number = player.ascensionPerkPoints;
            var text:String = Han.pearlMastery(rank) + "\n";
            if (current >= rank) return text + "已学会。当前为第 " + current + " 阶。";
            if (current < rank - 1) return text + "需先学会第 " + (rank-1) + " 阶。本阶消耗 " + price + " 点飞升特质点。";
            if (points < price) return text + "需要 " + price + " 点飞升特质点，还差 " + (price-points) + " 点。";
            return text + "点击即消耗 " + price + " 点飞升特质点，剩余 " + (points-price) + " 点。";
        }

        private function inheritanceText():String {
            var level:int = flags[kFLAGS.NEW_GAME_PLUS_LEVEL] + (player.hasPerk(PerkLib.AscensionMenuChoiceMaybe) ? 0 : 1);
            var rank:int = player.perkv1(PerkLib.AscensionSkyPoisonPearlMasteryStageX);
            var limit:int = 100 * (1 + Math.min(5, level)) * (1 + rank);
            var stones:Number = flags[kFLAGS.SPIRIT_STONES];
            var text:String = "\n\n<b>转生后：NG+" + level + "</b>\n可带走 " + Math.min(stones,limit) + " 块灵石，上限 " +
                limit + " 块。" + (stones > limit ? "超出的 " + (stones-limit) + " 块将失去。" : "");
            text += "\n营地储物箱、仓库、装备架和乾坤袋里的物品不会保留。";
            if (player.hasKeyItem("Sky Poison Pearl") >= 0 || player.hasKeyItem("Dimensional Pocket") >= 0)
                text += "\n天毒珠与次元口袋的共用储物空间会保留。转生后等级较低时，部分格子需要重新解锁才能取用。";
            return text;
        }

        ''' + anchor)
    return re.sub(r'(outputText\(Han\.tr\("Would you like to (?:reincarnate|time travel)[^\n]+;)',
                  r'\1\n            outputText(inheritanceText());', s)


def _ascension_points(c, addhan):
    # The normal and dark endings use the same award function. It rounds
    # only the total, not weapon mastery and children separately.
    path = c / 'classes/Scenes/Camp.as'
    s = path.read_text('utf-8-sig')
    start = s.index('private function promptAscend():void')
    s = s[:start] + r'''public function ascensionPointsText(full:Boolean = false):String {
        var gain:Number = possibleToGainAscensionPoints();
        var total:Number = player.ascensionPerkPoints + gain;
        var text:String = "\n<b>飞升特质点</b>　现有 " + player.ascensionPerkPoints +
            "　预计获得 " + gain + "　合计 " + total + "\n";
        if (!full) {
            return text + (total >= 50 ? "结算后可花 50 点维持当前周目难度，剩余 " + (total-50) + " 点。"
                : "维持当前周目难度需要 50 点，还差 " + (50-total) + " 点。继续飞升将提高难度。");
        }
        var cleared:Number = possibleToGainAscensionPointsDungeons();
        var quests:Number = possibleToGainAscensionPointsQuests();
        var built:Number = possibleToGainAscensionPointsCampStructures();
        var mastery:Number = possibleToGainAscensionPointsMasteries();
        var dao:Number = possibleToGainAscensionPointsDaoOfElements();
        var children:Number = possibleToGainAscensionPointsChildren();
        var rest:Number = gain - Math.round(cleared + quests + built + mastery + children);
        text += "等级、技能与同伴：" + rest + "　子女：" + Math.round(children*100)/100 + "\n";
        text += "地下城：" + cleared + " / 22　任务：" + quests + " / 32　建设：" + built +
            " / " + (84 + SceneLib.ruinedTown.housesAscensionPoints()) + "\n";
        text += "精通：" + Math.round(mastery*100)/100 + "（元素之道与武修 " + dao + " / 125，武器 " +
            Math.round((mastery-dao)*100)/100 + "）\n";
        return text + "斜线后为原版参考值。各项相加后再四舍五入。\n";
    }

    ''' + s[start:]
    first = s.index('if (flags[kFLAGS.NEW_GAME_PLUS_LEVEL] == 0)', s.index('private function promptAscend()'))
    last = s.index('outputText(Han.tr(". Your items stored', first)
    s = s[:first] + 'outputText("<b>NG+" + (flags[kFLAGS.NEW_GAME_PLUS_LEVEL] + 1) + "</b>");\n\t\t' + s[last:]
    for needle in (r'outputText(Han.tr("\n\n<b>Proceed?</b>"', 'outputText(Han.tr("Will you achieve transcendence'):
        pos = s.index(needle)
        s = s[:pos] + 'outputText("\\n" + ascensionPointsText() + "\\n");\n\t\t' + s[pos:]
    addhan(path, s)

    path = c / 'classes/PlayerInfo.as'
    s = path.read_text('utf-8-sig')
    first = s.index('miscStats += Han.tr("<b>Ascension points (currently possessed)')
    last = s.index('miscStats += Han.tr("<b>Ascensions:', first)
    addhan(path, s[:first] + 'miscStats += camp.ascensionPointsText(true);\n\t\t' + s[last:])

    path = c / 'classes/CharCreation.as'
    s = path.read_text('utf-8-sig')
    s = s.replace('"Next", ascensionPermeryMenu,', '"下一页", ascensionPermeryMenu,')
    # Show what "No" actually spends before the irreversible choice.
    for callback in ('ascensionMenu', 'darkAscensionMenu'):
        pos = s.index('addButton(1, "Yes", ' + callback + ').hint("Ascend WITH')
        end = s.index('\n', s.index('else addButtonDisabled(3, "No", "50 ascension points required.");',pos))
        s = s[:pos] + r'''outputText("\n现有 " + player.ascensionPerkPoints + " 点飞升特质点。\n" +
                "提高难度：转生后进入 NG+" + (flags[kFLAGS.NEW_GAME_PLUS_LEVEL]+1) + "，不扣点。\n" +
                "保持难度：立即消耗 50 点，" +
                (player.ascensionPerkPoints >= 50 ? "剩余 " + (player.ascensionPerkPoints-50) + " 点。" :
                    "还差 " + (50-player.ascensionPerkPoints) + " 点。"));
            addButton(1, "提高难度", ''' + callback + r''').hint("进入下一周目，保留全部飞升特质点。");
            if (player.ascensionPerkPoints >= 50)
                addButton(3, "保持难度", ascensionMenuChoiceMaybe).hint("立即消耗 50 点飞升特质点，周目数不变。");
            else addButtonDisabled(3, "保持难度", "还差 " + (50-player.ascensionPerkPoints) + " 点飞升特质点。");''' + s[end:]
    prompt = r'''outputText(Han.tr("\n\n(When you're done, select ","p0") + (migration ? Han.tr("Return","p0") : Han.tr("Reincarnate","p0")) + ".)");'''
    s = s.replace(prompt, r'''outputText(migration ? "\n\n分配完毕后，点「返回」回到营地。" : "\n\n分配完毕后，点「转生」开始新的冒险。");''', 1)
    s = s.replace(prompt, r'''outputText("\n\n分配完毕后，点「穿越时空」重新开始冒险。");''')
    addhan(path, _pearl_mastery(s))
    path = c / 'classes/Perks/AscensionSkyPoisonPearlMasteryX.as'
    s = path.read_text('utf-8-sig')
    s = re.sub(r'return [^\n;]*venom recharge speed[^\n]*;', 'return Han.pearlMastery(int(pVal));', s)
    s = s.replace('if (!player || !params) return _desc;', 'if (!player || !params) return Han.pearlMastery(1);')
    addhan(path, s)


def apply(c, patch, addhan, *, extras=True):
    _tooltips(patch)
    _history(patch)
    _saves(c, addhan)
    _save_updates(c, addhan)
    _cheats(c, addhan)
    _camp(c, addhan)
    study_text(c, addhan)
    _ascension_points(c, addhan)
    _training_perk(c, addhan)
    if extras:
        _soul_training(c, addhan)
    _party(c, addhan)
    patch('classes/Scenes/NPCs/JojoScene.as',
          (r'"You need to spend more time with Jojo. \n\nTalk sessions: "',
           r'"再多陪陪 Jojo。\n\n交谈："'),
          (r'"/6 \nTraining sessions: "', r'"/6\n训练："'),
          (r'"/10 \nMeditation sessions: "', r'"/10\n冥想："'),
          (r'"/10 \nYou must be pure enough and have sufficient lust as well."',
           r'"/10\n欲望至少 33，腐化值不高于 10 或拥有「虚假之光」。"'),
          ('"Rape the poor monk." + (player.cor < 0 ? "  Why would you do that?": "")',
           'Han.tr("Rape the poor monk.","buttons") + (player.cor < 0 ? Han.tr("Why would you do that?","buttons") : "")'))
    for scene, limits in (
        ('JojoScene', ('joyScene.joyVagCapacity()', 'joyScene.joyAnalCapacity()')),
        ('JoyScene', ('joyVagCapacity()', 'joyAnalCapacity()')),
        ('KihaScene', ('monster.vaginalCapacity()', 'monster.analCapacity()')),
    ):
        patch('classes/Scenes/NPCs/' + scene + '.as',
              *((f'"Req. a cock fitting "+{limit}+" area!"',
                 f'"需要一根尺寸值小于 " + {limit} + " 的阴茎。"') for limit in limits))
    patch('classes/Scenes/Monsters/ImpScene.as',
          ('"Req. cock with area smaller than " + monster.analCapacity()',
           '"需要一根尺寸值小于 " + monster.analCapacity() + " 的阴茎。"'))
    # Both versions of the expansion hint now use the scene's translations.
    patch('classes/Scenes/NPCs/PhyllaScene.as',
          ('kFLAGS.ANTHILL_EXPANSION]))), ""+(silly()?',
           '''kFLAGS.ANTHILL_EXPANSION]))), "当前蛛人数量：" + flags[kFLAGS.PHYLLA_DRIDER_BABIES_COUNT]
                    + "，上限：" + (50 * (1 + flags[kFLAGS.ANTHILL_EXPANSION])) + "。" + (silly()?'''))
    patch('classes/Scenes/Soulforce.as',
          ('Han.scene("Requires 10 of ","Soulforce") + Han.tr((stages[i][2] as ItemType).shortName,"item")',
           r'''"需要物品：" + Han.tr((stages[i][2] as ItemType).longName,"item") + " × 10\n" + (stages[i][2] as ItemType).description'''))
    patch('classes/Scenes/Achievements.as',
          ('EngineCore.displayHeader("Achievements");', 'EngineCore.displayHeader(Han.tr("Achievements","p0"));'))
    patch('classes/Scenes/Masturbation.as',
          ('"Requires " + button(b).toolTipHeader + "!"',
           '"需要" + Han.tr(button(b).toolTipHeader,"item") + "。"'),
          ('"Attempt to manually masturbate in order to relieve your lust buildup."',
           '"自己动手，缓解积累的欲望。"'),
          ('"  You can also try to meditate instead of masturbating."',
           '"也可以选择冥想。"'),
          ('"You find a flat, comfortable " + description + " to sit down on and meditate.  As always, meditation brings a sense of peace and calm to you, but it eats up one hour of the day."',
           '"你找了块平坦舒适的" + (description == "rock" ? "岩石" : Han.tr(description)) + "，坐下冥想。和往常一样，心绪渐渐平静下来。转眼，一个小时过去了。"'))
    patch('classes/CharCreation.as',
          ('+(player.newGamePlusMod() > 0 ? Han.tr("s","p0"):"")+', '+'))
