"""Chinese display values for the body editor and its palette."""
import re
from pathlib import Path


def apply(c, patch, addhan, *, extras=True):
    path = c / 'classes/Scenes/DebugMenu.as'
    s = path.read_text('utf-8-sig')
    start = s.index('private function addBeComboBox(')
    end = s.index('private function addBeTextInput(', start)
    controls = Path(__file__).with_name('BodyEditor.asinc').read_text('utf-8')
    if not extras:
        # Translate the captions but return the original entry to each
        # upstream callback. The linked skin/material handlers are optional.
        controls = controls[:controls.index('private function addSkinLayer(')]
    s = s[:start] + controls + '\n        ' + s[end:]
    # Fit the fourteen material colors above the corner stats at 1420x800.
    start = s.index('private function addBeControl(')
    end = s.index('private function addBeTextInput(', start)
    row = s[start:end].replace('height: 24', 'height: 21')
    row = row.replace('text: label,', 'text: Han.tr(label, "bodyedit"),')
    row = row.replace('defaultTextFormat:{color:style.statTextColor}',
                      'defaultTextFormat:{color:style.statTextColor, font:"CoCXHan", size:13}')
    s = s[:start] + row + s[end:]
    addhan(path, s)
    patch('classes/Scenes/DebugMenu.as',
          ('Parser.recursiveParser("[" + tag + "]").replace', '(Han.phrase(Parser.recursiveParser, "[" + tag + "]") || "—").replace'),
          ('outputText(generateTagDemos(', 'outputText("<b>皮肤描述标签</b>\\n" + generateTagDemos('),
          ('"skinfurscales", "color") + ".\\n"', '"skinfurscales", "color") + "。\\n"'),
          ('label:colorname+suffix+', 'label:Han.swatch(colorname)+suffix+'),
          ("(' ('+mapname+')')", "('（'+Han.tr(mapname,'bodyedit')+'）')"),
          ('CoC.instance.showComboBox(palette,"Known colors",',
           'CoC.instance.showComboBox(palette,"已知颜色",'))
    if not extras:
        patch('classes/Scenes/DebugMenu.as',
              ('addBeTextInput("Hair length",', 'addBeTextInput("发长（英寸）",'),
              ('capitalizeFirstLetter(type.name)+" color1"', 'Han.tr(type.name, "bodyedit")+"主色"'),
              ('capitalizeFirstLetter(type.name)+" color2"', 'Han.tr(type.name, "bodyedit")+"副色"'),
              ('+race.name+Han.tr(" score: ")', '+Han.tr(race.name,"raceui")+"评分："'),
              ('+pickerMode+Han.tr(\' color</b>.\')',
               '+(pickerMode == "skin" ? "肤色" : "发色")+"</b>。"'),
              ("].join('</i>, <i>')",
               """].map(function(tone:String, ...rest:Array):String {
                            var parts:Array = tone.split("(");
                            return Han.swatch(parts[0]) + (parts.length == 1 ? "" :
                                parts[1] == "skin)" ? "（皮肤）" : "（头发）");
                        }).join('</i>、<i>')"""))
        return
    _enhance_editor(path, patch, addhan)


def _enhance_editor(path, patch, addhan):
    s = path.read_text('utf-8-sig')
    # Share the handlers for the two skin layers and all material pairs.
    start = s.index('addBeComboBox("Base type",')
    end = s.index('menu();', start)
    s = s[:start] + '''addSkinLayer(player.skin.base, "base", "Base");
            addSkinLayer(player.skin.coat, "coat", "Coat");
            for each (var type:EnumValue in BodyMaterial.Types) addMaterialColors(type);
            ''' + s[end:]
    s = re.sub(r'dumpPlayerData\(\);\s*tagDemosSkin\(\);', 'dumpPlayerData(true);', s)
    start = s.index('private function dumpPlayerData(')
    end = s.index('private var bodyEditorControls:', start)
    s = s[:start] + r'''private function dumpPlayerData(skinTags:Boolean = false):void {
            CoC.instance.playerAppearance.appearance(true);
            // describeRace requested a fresh player.race() just above, except
            // for elementals. raceObject substitutes 1 for the human score.
            var elemental:Boolean = player.hasPerk(PerkLib.ElementalBody);
            var body:BodyData = player.bodyData();
            var scores:Array = [];
            for each (var race:Race in Races.AllRacesByName) {
                var score:int = elemental || race == Races.HUMAN ? race.totalScore(body) : player.racialScoreCached(race);
                if (score != 0) scores.push(Han.tr(race.name,"raceui") + "：" + score + " 分");
            }
            if (scores.length) outputText("[pg]<b>种族评分</b>\n" + scores.join("\n") + "\n");
            if (skinTags) tagDemosSkin();
            flushOutputTextToGUI();
        }
        ''' + s[end:]

    # Read the current color without replacing it with a rounded HSL value.
    # Returning from the picker applies the last named swatch, not the sliders.
    start = s.index("if (c.charAt(0) != '$')", s.index('private function colorPickerRoot('))
    end = s.index('displayHeader(', start)
    s = s[:start] + r'''var m:Array = c.match(/^\$hsl\((\d+),(\d+),(\d+)\)$/);
            if (m) {
                h = int(m[1]); s = int(m[2]); l = int(m[3]);
            } else {
                // A two-tone material is rendered from two separate names.
                hsl = Color.toHsl(mainView.charView.lookupColorValue(pickerMode, c.split(" and ")[0]));
                h = hsl.h; s = hsl.s; l = hsl.l;
            }
            ''' + s[end:]
    # Both bundled XMLs resolve a name on the material palette first and
    # then on the common one. The upstream static lists predate these maps.
    start = s.index('outputText(', s.index('oldColor = item.data.name;'))
    end = s.index('menu();', start)
    s = s[:start] + r'''var activeMap:Object = maps[pickerMode];
            var fallbackMap:Object = maps["common"];
            var absent:Array = [];
            for each (var preset:String in COLOR_CONSTANTS) {
                if (preset in activeMap || preset in fallbackMap) continue;
                if (preset.indexOf(" and ") >= 0) continue;
                absent.push(Han.swatch(preset));
            }
            var kept:String = oldColor.charAt(0) == "$" ? "自定义色" : Han.color(oldColor, false);
            outputText("\n\n<b>返回或切换模式后保留：</b>" + Han.literal(kept) + "。");
            if (oldColor.indexOf(" and ") >= 0) outputText("双色时，上方数值按主色显示。");
            for each (var savedTone:String in oldColor.split(" and ")) {
                if (savedTone.charAt(0) == "$") continue;
                if (!(savedTone in activeMap) && !(savedTone in fallbackMap))
                    outputText("\n「" + Han.literal(Han.swatch(savedTone)) + "」不在当前模式的色板中，立绘将使用默认色。");
            }
            outputText("\n色名相同时，立绘优先使用当前模式的专属色，其次使用通用色。");
            if (absent.length) outputText("\n\n<b>当前色板缺少的身体编辑器预设：</b>" + absent.join("、") + "。");
            ''' + s[end:]
    addhan(path, s)

    # race() recalculates every racial score and tier. A single appearance
    # page uses the same name in the backstory, the gender check and the text.
    patch('classes/PlayerAppearance.as',
          ('var pcrace:String = player.race();', ''),
          ('if (player.race() != player.startingRace) outputText(Han.tr("You began',
           'var pcrace:String = player.race();\n            if (pcrace != player.startingRace) outputText(Han.tr("You began'),
          ('[race], with [bodytype]."));', '[race], with [bodytype].").replace("[race]", Han.tr(pcrace,"raceui")));'))

    # The lower-body setter may switch from the legacy centaur ID to hooves,
    # and both it and the tail setter can change counts. Reflect just these
    # values, rather than recreating all the widgets inside a SELECT handler.
    patch('classes/Scenes/DebugMenu.as',
          ('import classes.BodyParts.Skin;', 'import classes.BodyParts.Skin;\nimport classes.BodyParts.SkinLayer;'),
          ('var tailTypes:Array = mapForComboBox(Tail.Types, "id");',
           '''var tailCountBox:ComboBox, legCountBox:ComboBox, legTypeBox:ComboBox, wingDescBox:ComboBox;
            var tailTypes:Array = mapForComboBox(Tail.Types, "id");'''),
          ('addBeComboBox("Wing desc",', 'wingDescBox = addBeComboBox("Wing desc",'),
          ('player.wings.type = item.data.value;',
           '''player.wings.type = item.data.value;
                        reflectBodyChoice(wingDescBox, WING_DESC_CONSTANTS, player.wings.desc, "Wing desc");'''),
          ('addBeComboBox("Tail count",', 'tailCountBox = addBeComboBox("Tail count",'),
          ('player.tail.type = item.data.value;',
           '''player.tail.type = item.data.value;
                        reflectBodyChoice(tailCountBox, TAIL_COUNT_CONSTANTS, player.tail.count);'''),
          ('addBeComboBox("Lower body type",', 'legTypeBox = addBeComboBox("Lower body type",'),
          ('addBeComboBox("Leg count",', 'legCountBox = addBeComboBox("Leg count",'),
          ('player.lowerBodyPart.type = item.data.value;\n\t\t\t\t\t\tbodyPartEditorTorso();',
           '''player.lowerBodyPart.type = item.data.value;
                        reflectBodyChoice(legTypeBox, legTypes, LowerBody.Types[player.lowerBodyPart.type]);
                        reflectBodyChoice(legCountBox, LEG_COUNT_CONSTANTS, player.lowerBodyPart.legCount);
                        dumpPlayerData();'''),
          ('addBeTextInput("Hair length",\n\t\t\t\t\t""+player.hairLength,',
           '''var hairUnit:Number = settings.useMetrics == 1 ? 2.54 : 1;
            addBeTextInput(hairUnit == 1 ? "发长（英寸）" : "发长（厘米）",
                    String(Math.round(player.hairLength * hairUnit * 100) / 100),'''),
          ('player.hairLength = parseInt(item);', 'player.hairLength = parseFloat(item) / hairUnit;'),
          ('addButton(3,"AlrauneDebug",AlrauneDebug);',
           'addButton(3,"AlrauneDebug",AlrauneDebug).hint("立即换成花妖下身和 10 根雄蕊。会移除现有阴茎、睾丸和植物翅膀。");'),
          (r'outputText(Han.tr("\n\nSet all cocks to tentacle and lower body to alraune!"));', ''),
          ('player.legCount = 12;', 'player.legCount = 12;\n            dumpPlayerData();'),
          ('"Color Picker", colorPickerRoot', '"Color Picker", startColorPicker'),
          ('pickerMode = mode;\n\t\t\tcolorPickerRoot();',
           'pickerMode = mode;\n            startColorPicker();'),
          ('private function colorPickerRoot():void {',
           '''private function startColorPicker():void {
            oldColor = pickerMode == "skin" ? player.skin.base.color : player.hairColor;
            colorPickerRoot();
        }
        private function colorPickerRoot():void {'''),
          ('mainViewManager.showPlayerDoll(false);\n\t\t\tvar c:String = pickerMode',
           '''mainViewManager.showPlayerDoll(false);
            if (!mainView.charView.isLoaded()) {
                outputText("正在载入立绘色板，请稍候。");
                doNext(colorPickerRoot);
                return;
            }
            var c:String = pickerMode'''),
          (r"outputText(Han.tr('\nCurrent color:'));", r'outputText("\n当前预览：");'),
          ('+pickerMode+Han.tr(\' color</b>.\')',
           '+ (pickerMode == "skin" ? "肤色" : "发色") + "</b>。从「已知颜色」选取色名，手动微调只影响预览。"'))
