"""Display names for the two scene browsers and the transformation menu."""
from pathlib import Path


def apply(c, patch, addhan):
    patch('classes/display/DebugInfo.as',
          ('addButton(5, "Parser Tests", doThatTestingThang,this.debugPane);',
           '''addButton(5, "解析示例", doThatTestingThang,this.debugPane)
                .hint("用当前角色数据展示剧情标签的解析结果。示例中有故意写错的标签，开启「出错中止」时可能中断。");'''),
          ('addButton(6, "Halt on Errors", toggleHaltSettings);',
           '''addButton(6, CoC_Settings.haltOnErrors ? "改为仅警告" : "改为出错中止", toggleHaltSettings)
                .hint("切换文本解析或描述出错时的处理方式。");'''))
    rel = 'classes/Scenes/DebugMenu.as'
    path = c / rel
    s = path.read_text('utf-8-sig')
    start = s.index('/** Names of all scene objects in SceneLib.')
    helpers = Path(__file__).with_name('DebugDirectory.asinc').read_text('utf-8')
    s = s[:start] + helpers + '\n        ' + s[start:]

    # "Impossible" isn't a disabled link in the original menu. Keep the
    # handler intact and tell the player what a click actually does.
    start = s.index('outputText(Han.tr("<b>Test transformations:')
    end = s.index('menu();', start)
    s = s[:start] + r'''outputText("<b>变异测试</b>\n点击名称会直接尝试应用效果。标有「条件不符」的条目仍可点击，请先另存一档。\n\n");
            var list:Array = keys(transformations, true).sort();
            for each (var key:String in list) {
                var tf:PossibleEffect = transformations[key] as PossibleEffect;
                if (tf) outputText(effectLine(key, tf));
            }
            ''' + s[end:]
    addhan(path, s)

    # Both layouts use the same method labels. Show input requirements from
    # the metadata already being enumerated, without invoking the method.
    patch(rel,
          # Public cross-screen label formatters are not game scenes.
          ('for each (var m:XML in desc.method) {', '''for each (var m:XML in desc.method) {
                if (isDisplayHelper(m)) continue;'''),
          ('for each(var item:XML in funsxml[type]){', '''for each(var item:XML in funsxml[type]){
                    if (type == "method" && isDisplayHelper(item)) continue;'''),
          ('var funs:Array = [];\n\t\t\tvar hidden:int = 0;',
           'var funs:Array = [];\n            var requiredArgs:Object = {};\n            var hidden:int = 0;'),
          ('var isStatus:Boolean = String(m.@returnType) == "Boolean" && m.parameter.(@optional == "false").length() == 0;',
           '''requiredArgs[String(m.@name)] = m.parameter.(@optional == "false").length();
                var isStatus:Boolean = String(m.@returnType) == "Boolean" && requiredArgs[String(m.@name)] == 0;'''),
          (r'outputText(Han.tr("<u><a href=\"event:fn:") + fn + "\">" + fn + Han.tr("</a></u>\n"));',
           'outputText(directoryMethod(codeName, fn, "fn:", requiredArgs[fn]));'),
          ('selectedScene = selected;', '''selectedScene = selected;
            var owner:String = "";
            if (selected !== SceneLib) {
                for each (var code:String in testSceneAllNames()) {
                    if (SceneLib[code] === selected) { owner = code; break; }
                }
            }'''),
          ('+type.toUpperCase()+', '+(type == "method" ? "函数" : scene === SceneLib ? "角色与地点" : "变量")+'),
          (r'outputText(Han.tr("<u><a href=\"event:")+fun.@name+"\">"+fun.@name+Han.tr("</a></u>\n"))',
           '''var id:String = String(fun.@name);
                    if (type == "method") {
                        outputText(directoryMethod(owner, id, "", fun.parameter.(@optional == "false").length()));
                    } else {
                        outputText(directoryLink(id, id, scene === SceneLib ? directoryTitle(id) : id, 0));
                    }'''),
          # EnemyList includes six callbacks from a commented-out override.
          # Diana actually inherits Monster.won/defeated in v3.
          ('if (e[2]) outputText(Han.tr("Scenes its win/lose code leads to:',
           '''if (e[0] == "Horse morph (Diana)") outputText("本版的 Diana 使用通用战斗结算，没有专属战后事件。\\n\\n");
            else if (e[2]) outputText(Han.tr("Scenes its win/lose code leads to:'''),
          ('+ e[2] + Han.tr("</i>', '+ sceneReferences(e[2]) + Han.tr("</i>'),
          ('+ e[3] + Han.tr("</i>', '+ sceneReferences(e[3]) + Han.tr("</i>'))
