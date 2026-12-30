"""Display-only additions to the special actions and key-item menus."""


def prepare(patch):
    # Separate noun and inflection calls cannot be translated independently:
    # the Chinese measure word already expresses "one of many".
    patch('classes/Scenes/Masturbation.as',
          ('if (player.averageNipplesPerBreast() > 1) outputText("many ");', ''),
          ('else if (player.averageNipplesPerBreast() > 1)\n\t\t\t\toutputText("s");', ''),
          ('if (player.tentacleCocks() >= 5 || player.stamenCocks() > 4) outputText("s");', ''),
          ('if (player.cocks.length > 1) outputText("s");', ''),
          ('num2Text(player.cocks[player.biggestCockIndex()].cockLength)',
           'Han.dimension(player.cocks[player.biggestCockIndex()].cockLength)'),
          ('outputText(player.cockHead() + " of ");', 'outputText(player.cockHead() + "突出的");'),
          *((f'outputText("one of your " + num2Text(player.{kind}Cocks()) + " " + player.cockDescript(randomCock) + "s ");',
             'outputText("其中一根" + Han.phrase(player.cockDescript,randomCock));') for kind in ('normal', 'horse', 'dog')))


def apply(c, patch, addhan):
    # The short names are substrings of AN Stim-Belt, AN Onahole and
    # D Onahole. Don't overwrite their distinct translated descriptions.
    patch('classes/EngineCore.as',
          ('if (buttonText.indexOf("Stim-Belt") != -1)', 'if (buttonText == "Stim-Belt")'),
          ('if (buttonText.indexOf("Onahole") != -1)', 'if (buttonText == "Onahole")'))

    # addButton already supplies the description from EngineCore. Replacing
    # it with hint("", keyItem) erases that text. Keep the exact English
    # header for the ownership check; ToolTipView translates it for display.
    patch('classes/Scenes/Masturbation.as',
          ('return addButton(btn, btnText, fun).hint("", keyItem);',
           r'''var toy:CoCButton = addButton(btn, btnText, fun);
                toy.toolTipHeader = keyItem;
                if (keyItem == "Dildo")
                    toy.toolTipText = btnText == "Dildo (Vag)" ? "用假阳具刺激阴道。" : "用假阳具刺激后庭。";
                else if (keyItem == "Deluxe Dildo")
                    toy.toolTipText = "这根粉色假阳具柔软而富有弹性，遇到体液会膨胀。敏感度低于 80 时，使用会提高敏感度。";
                else if (keyItem == "Plain Onahole" || keyItem == "Deluxe Onahole")
                    toy.toolTipText += "\n使用后敏感度会降低，豪华款的影响更大。";
                else if (keyItem == "All-Natural Onahole")
                    toy.toolTipText += "\n使用后腐化值上升，自慰杯本身也会提高敏感度。";
                else if (keyItem == "Dual Belt")
                    toy.toolTipText += "\n可能提升性欲、减轻敏感度诅咒。体质高于 50 时会受到体质诅咒。";
                else if (keyItem == "All-Natural Self-Stimulation Belt" && player.hasStatusEffect(StatusEffects.UsedNaturalSelfStim))
                    toy.toolTipText += "\n再次使用会提高腐化值。若因此达到 100，游戏将结束。";
                return toy;'''),
          ('"-2-", specialOptions, page + 1', '"下一页", specialOptions, page + 1'),
          ('"-1-", specialOptions, page - 1', '"上一页", specialOptions, page - 1'),
          (', gobomechImpregnator1)', ', gobomechImpregnator1).hint("消耗储精罐内的全部 4 份精液进行授精，可能怀孕。")'),
          (', gobomechFuckingMachine)', ', gobomechFuckingMachine).hint("启动机甲的娱乐模式，消耗储精罐内的全部 4 份精液，可能怀孕。")'),
          (', undeadMinionsSex, 1)',
           ', undeadMinionsSex, 1).hint("消耗 " + Math.round(player.maxSoulforce() * 0.5) + " 点魂力（上限的 50%），强化木乃伊 24 小时。效果结束前不能再次使用。")'),
          (', undeadMinionsSex, 2)',
           ', undeadMinionsSex, 2).hint("消耗 " + Math.round(player.maxSoulforce() * 0.5) + " 点魂力（上限的 50%），强化丧尸 168 小时。再次使用会刷新持续时间。")'))
    # Inflectional suffixes for fingers, tentacles and flowers are separate
    # output calls, not keys. Other scenes in this file still need their "s".
    patch('classes/Scenes/Masturbation.as',
          ('if (player.cockTotal() == 1) outputText("s");', ''),
          ('if (player.ass.analLooseness >= 3) outputText("s");', ''),
          ('if (player.cocks.length > 2) outputText("es");', ''),
          ('if (player.tentacleCocks() > 1 || player.stamenCocks() > 1) outputText("s");', ''),
          ('minion = "mummy";', 'minion = "木乃伊";'),
          ('minion2 = "mummie";', 'minion2 = minion;'),
          ('minion = "zombie";', 'minion = "丧尸";'),
          ('minion2 = "zombie";', 'minion2 = minion;'))

    # Show the deltas immediately after meditation so caps, perk checks and
    # corruption modifiers are reflected, before exploration advances time.
    patch('classes/Scenes/Masturbation.as',
          ('public function meditate(description:String = "rock"):void {',
           '''public function meditate(description:String = "rock"):void {
            var prevLust:Number = player.lust;
            var prevCor:Number = player.cor;
            var prevFatigue:Number = player.fatigue;
            var prevHP:Number = player.HP;'''),
          ('fatigue( -10);',
           r'''fatigue( -10);
            var effects:Array = [];
            function showChange(label:String, diff:Number):void {
                var n:Number = Math.round(diff * 100) / 100;
                if (n != 0) effects.push(label + (n > 0 ? " +" : " ") + n);
            }
            showChange("欲望", player.lust - prevLust);
            showChange("腐化值", player.cor - prevCor);
            showChange("疲劳", player.fatigue - prevFatigue);
            showChange("生命值", player.HP - prevHP);
            if (effects.length > 0) outputText("\n\n<b>冥想：</b>" + effects.join("，") + "。");'''))
    # In foreplay "many" is a complete clause for one body type and
    # a modifier for another. Keep it local to those display branches.
    patch('classes/Scenes/Masturbation.as',
          ('else if (player.averageNipplesPerBreast() > 1)\n\t\t\t\t\toutputText("many ");',
           'else if (player.averageNipplesPerBreast() > 1)\n\t\t\t\t\toutputText("乳头上的一处处开口。");'),
          ('if (player.totalNipples() > 2) outputText("many ");',
           'if (player.totalNipples() > 2) outputText("一颗颗");'))
