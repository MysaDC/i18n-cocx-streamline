"""Shared race score data and Chinese descriptions for both race lists."""
import re
from pathlib import Path


def _phrases(c, patch, addhan):
    inc = Path(__file__).with_name('RacePhrases.asinc').read_text('utf-8')
    anchor = 'public static function slotPhraseFn(slotid:int, suffix:Boolean=true):Function {'
    patch('classes/BodyData.as', (anchor, inc + '\n    ' + anchor))
    # Kitsune and Werefox share an English label but not the minimum or score.
    patch('classes/Races/WerefoxRace.as',
          ('"multiple fox tails, +1 per tail"', '"至少 1 条狐尾，每条 +2 分"'))
    # The Naga check itself has no score ceiling. The other snake forms
    # exclude Naga scores above 10, not every character of Naga tier 1.
    for race in ('Apophis', 'Couatl', 'Gorgon', 'Hydra', 'Marilith', 'Vouivre'):
        patch('classes/Races/' + race + 'Race.as',
              ('"not another snake-like race"', '"娜迦评分不超过 10 分，且不具备其他蛇族的标志性特征"'))
    # These two races build their color lists before attaching a condition.
    # Resolve the elements individually; the joined list is not a string key.
    for family, other in [('Alicorn', 'Nightmare'), ('Unicorn', 'Bicorn')]:
        patch('classes/Races/' + family + 'Race.as',
              *((f'"{source}"+{branch}{part}Colors.join("/")',
                 f'"{label}"+BodyData.scoreColors({branch}{part}Colors)')
                for branch in (family, other)
                for part, source, label in [('Hair', 'hair color: ', '头发主色：'), ('Fur', '; coat color: ', '；毛皮主色：')]))
    folder = 'classes/internals/race/'
    patch(folder + 'RacialRequirement.as',
          ('return _nameFn();', 'return Han.tr(_nameFn(),"raceui");'),
          ('return _name;', 'return Han.tr(_name,"raceui");'),
          ('conditionName+" "+thiz.getName()', 'Han.tr(conditionName,"raceui").replace(/[，；]$/, "")+"："+thiz.getName()'),
          ('return names.join(nameSeparator);', 'return names.join("，");'))
    patch(folder + 'RaceTierBuilder.as',
          ('BodyData.slotPhraseFn(slot)', 'BodyData.scorePhraseFn(slot)'),
          ('perk.name(null)+" perk"', '"特质："+Han.tr(perk.name(null),"perk")'))

    path = c / folder / 'RaceScoreBuilder.as'
    s = path.read_text('utf-8-sig')
    # Both joined slots already carry a label in Chinese. The English tail
    # suffix would add a third label after the count and the tail type.
    a = s.index('const nameFn:Function', s.index('function tailTypeAndCount('))
    b = s.index('return this;', a)
    addhan(path, s[:a] + 'addRequirement(req, customName);\n\t\t' + s[b:])
    patch(folder + 'RaceScoreBuilder.as',
          ('BodyData.slotPhraseFn(slot,suffix)', 'BodyData.scorePhraseFn(slot)'),
          ('BodyData.slotPhraseFn(slot)', 'BodyData.scorePhraseFn(slot)'),
          ('RaceUtils.parseOperatorObject(adj, null)', 'RaceUtils.parseOperatorObject(adj, BodyData.scorePhraseFn(-1, "普通皮肤的质感"))'),
          ('return oo.nameFn()+" plain skin";', 'return oo.nameFn();'),
          ('BodyData.defaultPhraseFn(" plain skin",null)', 'BodyData.scorePhraseFn(BodyData.SLOT_SKIN_COLOR1, "普通皮肤的主色")'),
          ('"$value corruption"', '"腐化值"'),
          ('value === 1 ? "$value breast row" : "$value breast rows"', '"乳房排数"'),
          ('BodyData.defaultPhraseFn("",nameFn)', 'BodyData.scorePhraseFn(-1, pattern)'),
          (r'return pattern.replace(/\$value/g,oo.nameFn())', 'return oo.nameFn()'),
          ('c+" cock or vagina"', '"阴茎或阴道："+Han.tr(c,"raceui")'),
          ('c+" cock or "+v+" vagina"', '"阴茎："+Han.tr(c,"raceui")+"，或阴道："+Han.tr(v,"raceui")'),
          ('type.DisplayName+" cock"', '"阴茎："+Han.tr(type.DisplayName,"raceui")'),
          ('perk.name()+" perk"', '"特质："+Han.tr(perk.name(),"perk")'),
          ('return e.name();', 'return Han.tr(e.name(),"perk");'),
          ('perks.map(function(e:PerkType,...rest:Array):String{',
           '"需同时拥有以下特质："+perks.map(function(e:PerkType,...rest:Array):String{'),
          ('}).join(", ")+" perks"', '}).join("、")'),
          ('names.join(" or ") + " perk"', '"特质："+names.join("或")'),
          ('"any of " + names.join(", ") + " perks"', '"以下特质任选其一："+names.join("、")'))


def _tiers(patch):
    patch('classes/RaceTier.as',
          # Ushi-Oni's naming function supplies sex and element, but omits
          # the tier. Keep nameFor unchanged for game logic and saved names.
          ('public function nameFor(body:BodyData):String {',
           '''public function scoreTitle(body:BodyData):String {
        var title:String = Han.tr(nameFor(body), "raceui");
        if (name == "elder ushi-oni") return "高等" + title;
        if (name == "ancient ushi-oni") return "远古" + title;
        return title;
    }
    public function nameFor(body:BodyData):String {'''),
          ('if (withExtraBonuses) Utils.pushAll(s, extraBonuses);',
           'if (withExtraBonuses) for each (var bonus:String in extraBonuses) s.push(Han.tr(bonus,"raceui"));'),
          ('s.join(separator)', 's.join(separator == ", " ? "、" : separator)'))
    patch('classes/internals/race/DynamicBuffRaceTier.as',
          ('if (s) s += ", "+dynamicBuffDescription;', 'if (s) s += (separator == ", " ? "、" : separator) + Han.tr(dynamicBuffDescription,"raceui");'),
          ('else s = dynamicBuffDescription;', 'else s = Han.tr(dynamicBuffDescription,"raceui");'))
    patch('classes/Races/HumanRace.as',
          ('outputText(ics == 1 ? Han.tr("Mutation") : Han.tr("Mutations"), -ics);',
           '''outputText("内在突变扣分：内在奇美拉评分 × " + Math.round(icsp * 100) +
                    "%（四舍五入），再减去内在人类评分", -ics);'''),
          ('s.push("+" + boost + " bonus EXP gains");', 's.push("战斗经验 +" + boost);'),
          ('s.push("Additional EXP gains");', 's.push("额外战斗经验");'),
          ('return s.join(", ");', 'return s.join(separator == ", " ? "、" : separator);'))
    # Character.maxHunger already includes these two races. Like dragon and
    # orca, the value is a flat addition, not part of the scaled stat buffs.
    for race, title, amount in (('Troll', 'troll', 50), ('GlacialTroll', 'glacial troll', 75)):
        tier = f'buildTier(10, "{title}")'
        patch('classes/Races/' + race + 'Race.as',
              (tier, tier + f'\n                .withExtraBonuses("饥饿上限 +{amount}")'))


def _details(patch):
    patch('classes/Race.as',
          # This callback is for the breakdown. Both bonuses use the running
          # score, before Hybrid Theory and the other final adjustments.
          ('if (outputText != null) outputText(Han.tr("Bloodline"), bonus);',
           '''if (outputText != null) {
                var sourceLabel:String = "后裔或血脉";
                if (bonus > 0) sourceLabel = Han.tr(perk.name(), "perk");
                else if (score < mutationThreshold) sourceLabel += "：计入前须达到 " + mutationThreshold + " 分";
                else sourceLabel += "：没有对应特质";
                outputText(sourceLabel, bonus);
            }'''),
          ('Han.tr("Mutation: ")+pt.name(pc)',
           '''"内在突变：" + Han.tr(pt.name(pc),"perk") +
                    (stage > 0 && score < mutationThreshold ? "，计入前须达到 " + mutationThreshold + " 分" : "")'''),
          ('Han.tr("Chimerical Body: Semi-")+', '"奇美拉之躯·准"+'),
          ('Han.tr(" (Ex) Stage")', '"（Ex）"'),
          ('s1text = Han.tr("Superior")', 's1text = "高阶"'),
          ('s2text = Han.tr("Superior")', 's2text = "高阶"'),
          (r'"\t<b>After score "+rr.minScore+":</b>\n"',
           r'rr.minScore ? "\n<b>达到 "+rr.minScore+" 分后计入：</b>\n" : "\n<b>不设最低分：</b>\n"'),
          # The eligibility threshold uses the running subtotal before this
          # row. A deferred check earns neither its reward nor its penalty.
          ('var pass:Boolean = rr.check(body, score);',
           '''var deferred:Boolean = rr.minScore > 0 && score < rr.minScore;
            var pass:Boolean = rr.check(body, score);'''),
          ('s += rr.getName();', '''s += rr.getName();
            if (deferred) s += "（尚未计入）";
            else if (!pass && rr.failScore == 0 && rr.varyingScore()) s += "（未满足）";'''),
          ('" [/font][font-red](required)"', '" [/font][font-red]（必需，未满足）"'),
          ('" [/font][font-red]("+rscore+" penalty)"', '" [/font][font-red]（未满足，"+rscore+" 分）"'),
          ('s += " (" + (pscore>0?"+"+pscore:pscore)+")";',
           '''if (pscore != 0) {
                    var points:String = (pscore > 0 ? "+" : "") + pscore + " 分";
                    s += pass ? "（" + points + "）" : "（符合时 " + points + "）";
                }'''),
          ('s += " (required)"', 's += pass || deferred ? "（必需）" : "（必需，未满足）"'),
          ('s += " (" + rr.failScore + " penalty)";',
           's += (pass || deferred ? "（未满足时 " : "（未满足，") + rr.failScore + " 分）";'),
          (r'"\t<b>Other:</b>\n"', r'"\n<b>其他评分修正：</b>\n"'),
          # These branches return 0, not an additive score. In particular,
          # Paragon passes -1 even when the running score is already zero.
          ('if (change > 0) s += "[font-green]"',
           r'''if (reason == Han.tr("Racial Paragon") || reason == Han.tr("Gargoyle") ||
                    reason == Han.tr("Elemental") || reason == Han.tr("Lich")) {
                s += "[font-red]" + reason + "：本种族评分归零[/font]\n";
                return;
            }
            if (change > 0) s += "[font-green]"'''),
          ('reason+" ("+(change>0?"+"+change:change)+")"', 'Han.tr(reason,"raceui")+"（"+(change>0?"+"+change:change)+" 分）"'),
          # Player sets the corruption floor from the Arigean score alone,
          # including when the corresponding tail requirement is unmet.
          (r's += "\t<b>Tiers:</b>\n";',
           r'''if (this == Races.ARIGEAN)
                s += "\n腐化值下限按评分提高，不要求达到相应阶位。评分达到 9、16、18、20、23 分时，累计提高 5、10、25、45、65 点。\n";
            s += "\n<b>种族阶位与加成（仅当前阶位生效）：</b>\n";'''),
          # Mirror getTier's previous-tier gate in the colour and condition
          # text. Retrieving the actual tier and its benefits stays unchanged.
          ('var actualTier:RaceTier = getTier(body, score);',
           '''var actualTier:RaceTier = getTier(body, score);
        var previousMet:Boolean = false;'''),
          ('var present:Boolean = tier.check(body, score);',
           '''if (tiers.length > 1) s += "第 " + tier.tierNumber + " 阶　";
            var priorText:String = previousMet ? "[font-green]（已满足）达到上一阶[/font]" :
                    "[font-red]（未满足）达到上一阶[/font]";
            var present:Boolean = tier.check(body, score) && (!tier.requiresPreviousTier || previousMet);
            previousMet = present;'''),
          ('"[font-lblue]"+tier.nameFor(body)', '"[font-lblue]"+tier.scoreTitle(body)+"（当前）"'),
          ('"[font-green]"+tier.nameFor(body)', '"[font-green]"+tier.scoreTitle(body)'),
          ('"[font-default]"+tier.name;', '"[font-default]"+Han.tr(tier.name == "tierName" ? name : tier.name,"raceui");'),
          ('" ("+tier.minScore+")[/font] </b>"',
           '''"　需 " + tier.minScore + " 分" +
                (score < tier.minScore ? "（还差 " + (tier.minScore - score) + " 分）" : "") + "[/font]</b>　"'''),
          ("s += '. Requires ';", r's += "\n　　条件：";'),
          ('rtr.check(body) ? "[font-green]" : "[font-red]"',
           'rtr.check(body) ? "[font-green]（已满足）" : "[font-red]（未满足）"'),
          ('rtr.name + "[/font]"', 'Han.tr(rtr.name,"raceui") + "[/font]"'),
          ('})).join(", ");', '})).join("；");'),
          ('s += " and previous tier";', 's += "；" + priorText;'),
          ('s+=".";', 's+="。";'),
          ('s += ". Requires previous tier."', r's += "\n　　条件：" + priorText + "。"'))


def _sheet(c, patch, addhan):
    path = c / 'classes/PlayerAppearance.as'
    s = path.read_text('utf-8-sig')
    # Keep both sides of the starting-race comparison in the original
    # language; translate the current race only inside the reflection text.
    s = s.replace('Han.tr(player.startingRace)', 'Han.tr(player.startingRace,"raceui")')
    s = s.replace(' + player.race() + Han.tr(" for better or for worse',
                  ' + Han.tr(player.race(),"raceui") + Han.tr(" for better or for worse')
    s = s.replace('NUMBER_WORDS_NORMAL[chainLinks]', 'String(chainLinks)')
    # The paragon picker and the debug links feed real race objects and raw
    # form names back to the game. Only their visible labels are localized.
    s = s.replace('label: Han.tr(x.name), race: x', 'label: Han.tr(x.name,"raceui"), race: x')
    s = s.replace('selectedracetext = player.racialParagonSelectedRace().name',
                  'selectedracetext = Han.tr(player.racialParagonSelectedRace().name,"raceui")')
    s = s.replace('printLink(tfname, "tf,"', 'printLink(Han.tr(tfname,"raceui"), "tf,"')
    # v3 attaches the opposite tooltip to each already-selected display mode.
    s = s.replace('"Bigger boob disabled"', '"当前已显示超过 F 罩杯的胸部。"')
    s = s.replace('"Bigger boob enabled"', '"当前不显示超过 F 罩杯的胸部。"')
    # The two pregnancy slots use a sentinel of 500. Valeria's own timer
    # is what actually ends the status, one tick per in-game hour.
    s = s.replace('if (player.hasStatusEffect(StatusEffects.GooStuffed)) {',
                  'if (player.hasStatusEffect(StatusEffects.GooStuffed)) {\n'
                  r'            specialCasesDesc += "<b>黏液填充：</b>剩余 " + player.statusEffectv1(StatusEffects.GooStuffed) + " 小时。\n";')
    # Lookup names before capitalization: e.g. full tier names are usually
    # lowercase in the race declaration but capitalized on the sheet.
    s = s.replace('Han.tr(Utils.capitalizeFirstLetter(rtier?rtier.nameFor(body):race.name))',
                  '(rtier ? rtier.scoreTitle(body) : Han.tr(race.name,"raceui"))')
    s = s.replace('.show(race.name, curry(race_clicked_display, race,sortBy))',
                  '.show(Han.tr(race.name,"raceui"), curry(race_clicked_display, race,sortBy))')
    s = s.replace('printLink("score", "sort,1");', 'printLink("评分", "sort,1");')
    s = s.replace("""printLink('name',"sort,0");""", 'printLink("名称","sort,0");')
    s = s.replace('outputText(". ");\n\t\toutputText(Han.tr("Click on a race', 'outputText("。");\n\t\toutputText(Han.tr("Click on a race')
    s = s.replace('outputText(": "+rscore);', 'outputText("："+rscore+" 分");')
    s = re.sub(r'(player\.effectiveTallness\)\)\);\s*outputText\(")\)', r'\1）', s)
    s = re.sub(r'outputText\(" \("\);(?=\s*outputText\(s\);)', 'outputText("（");', s)
    s = re.sub(r'(outputText\(s\);\s*outputText\(")\)', r'\1）', s)
    # Player uses Tracheal System, including its fourth stage. Only the
    # grid's calculation is current; the text list still reads a retired one.
    grid = s.index('score = player.perkv1(IMutationsLib.TrachealSystemIM);')
    old = s.index('score = player.perkv1(IMutationsLib.MantislikeAgilityIM);',
                  s.index('private function RacialScores_old('))
    s = s[:old] + s[grid:s.index('if (bonus > 0)', grid)] + s[s.index('if (bonus > 0)', old):]
    s = s.replace('"Mantislike Agility","blue", "+"+bonus+"% Speed"', '"气管系统","blue", "速度倍率 +" + bonus + "%"')
    for suffix in ('% Speed', '% Speed.'):
        s = s.replace(r'Han.tr("\n[font-lblue]Mantislike Agility[/font]: +")+bonus+Han.tr("' + suffix + '")',
                      r'"\n[font-lblue]气管系统[/font]：速度倍率 +" + bonus + "%。"')
    s = s.replace('"Naga lower body","blue", "+15% Strength, +15% Toughness."',
                  '"蛇形下身","blue", "力量和速度倍率各 +15%。"')
    s = s.replace(r'Han.tr("\n[font-lblue]Naga lower body[/font]: +15% Strength, +15% Toughness.")',
                  r'"\n[font-lblue]蛇形下身[/font]：力量和速度倍率各 +15%。"')
    # The grid passes pre-composed hints to local_button, so translate the
    # parts containing numbers before they get joined.
    s = s.replace(r'"(Ascension)\n+"+', '"飞升：核心属性 +" + ')
    s = re.sub(r'"[+]"(\+(?:player\.level|\(2\*player\.level\))\+)"% to core stats\."',
               r'"核心属性 +"\1"%"', s)
    s = s.replace('+"% to core stats."', '+"%"')
    s = s.replace(r'" ("+player.internalChimeraRating()+") "+score+"\n(+" + (5 * score) + "% to Str racial multi / Tou / Spe / Int / Wis / Lib"',
                  r'"评级：" + player.internalChimeraRating() + "　评分：" + score + "\n力量、体质、速度、智力、智慧、性欲的种族倍率均 +" + (5 * score) + "%"')
    s = s.replace('Han.tr("INTERNAL CHIMERICAL DISPOSITION: (") + player.internalChimeraRating() + ") " + score',
                  '"内在奇美拉倾向　评级：" + player.internalChimeraRating() + "　评分：" + score')
    s = s.replace('else outputText(" (+" + (5 * score) + Han.tr("% to Str racial multi / Tou / Spe / Int / Wis / Lib"));',
                  'else outputText("，力量、体质、速度、智力、智慧、性欲的种族倍率均 +" + (5 * score) + "%。");')
    addhan(path, s)
    patch('classes/PlayerAppearance.as',
          (r'Han.tr("[/font]</b> racial scores (and bonuses to stats if applicable):\n")',
           r'"[/font]</b>　当前评分：" + rscore + " 分\n"'))
    patch('classes/BodyParts/Face.as',
          ('return Han.sentences([desc, formatDescription((Types[id].appearanceDescFunc ? Types[id].appearanceDescFunc(creature) : Types[id].appearanceDesc) || "", creature)], "，不过")',
           '''var feature:String = formatDescription((Types[id].appearanceDescFunc ? Types[id].appearanceDescFunc(creature) : Types[id].appearanceDesc) || "", creature);
        if ((Han.onSheet || Han.chineseText) && /^(?:除了.+，你的脸与人无异|你的脸形和骨相|你的脸大致与人无异)/.test(feature)) return feature;
        return Han.sentences([desc, feature], "，不过");'''))


def _preview(c, patch):
    # The viewer must still receive the real Player for its equipment logic.
    # Override only model variables, and use the same palette for each frame.
    src = Path(__file__).parent
    (c / 'classes/RacePortrait.as').write_text((src / 'RacePortrait.as').read_text('utf-8'), 'utf-8')
    patch('coc/view/CharView.as',
          ('import flash.events.Event;', 'import flash.events.Event;\nimport flash.geom.Rectangle;'),
          ('public function setCharacter(value:Object):void {',
           '''private var raceLook:Object;
    private var raceFrame:Rectangle;
    private var fitFrame:Boolean;
    public function setCharacter(value:Object, look:Object = null, frame:Rectangle = null):void {
        raceLook = look;
        raceFrame = frame;'''),
          ('''parts.execute(new CharViewContext(this,_character));

		composeFrame();
		this.scaleX = scale;
		this.scaleY = scale;''',
           '''if (raceLook && raceLook.wholeSprite) {
            composite.setVisibility(raceLook.wholeSprite, false, true);
        } else {
            var ctx:CharViewContext = new CharViewContext(this, _character);
            if (raceLook) ctx.scopes.splice(1, 0, raceLook);
            parts.execute(ctx);
        }
        scaleX = scaleY = scale;
        fitFrame = raceFrame != null;
        composeFrame();'''),
          ('_palette.calcKeyColors(_character)', '_palette.calcKeyColors(raceLook || _character)'),
          ('var bd:BitmapData    = composite.draw(keyColors);',
           '''var bd:BitmapData    = composite.draw(keyColors);
        if (fitFrame) {
            // Fit the visible pixels once, not on every wing animation frame.
            fitFrame = false;
            var bounds:Rectangle = bd.getColorBoundsRect(0xff000000, 0, false);
            if (!bounds.isEmpty()) {
                scaleX = scaleY = Math.min(scale, raceFrame.width / bounds.width, raceFrame.height / bounds.height);
                x = Math.round(raceFrame.x + (raceFrame.width - bounds.width * scaleX) / 2 - bounds.x * scaleX);
                y = Math.round(raceFrame.bottom - bounds.bottom * scaleY);
            }
        }'''))

    # Clearing a page covers navigation via the top row and hotkeys as well
    # as Back/Exit. No player state, equipment, race caches or settings change.
    patch('coc/view/MainView.as',
          ('import flash.text.TextField;', 'import flash.text.TextField;\nimport flash.geom.Rectangle;'),
          ('public function clearOutputText():void {',
           '''private var raceCaption:TextField;
    private var raceHadSidebar:Boolean;
    public function showRacePortrait(look:Object, caption:String):void {
        if (!raceCaption) {
            raceHadSidebar = charView.visible && CoC.instance.settings.charviewStyle != 2;
            raceCaption = UIUtils.newTextField({
                x: STATBAR_X, y: CHARVIEW_Y, width: STATBAR_WIDTH, height: 30,
                selectable: false, mouseEnabled: false,
                defaultTextFormat: {font: CoCButton.ButtonLabelFontName, size: 20, bold: true, align: "center",
                    color: theme.dark ? 0x93e1e9 : 0x144356}
            });
            addElementBelow(charView, notificationView);
            addElementBelow(raceCaption, notificationView);
        }
        raceCaption.text = caption;
        charView.setCharacter(CoC.instance.player, look,
            new Rectangle(STATBAR_X + 8, CHARVIEW_Y + 36, STATBAR_WIDTH - 16, CHARVIEW_H - 46));
        charView.visible = true;
        charView.redraw();
    }

    public function clearOutputText():void {
        if (raceCaption) {
            removeElement(raceCaption);
            raceCaption = null;
            charView.setCharacter(CoC.instance.player);
            if (raceHadSidebar && charView.visible) {
                placeCharviewAtRight();
                charView.redraw();
            } else {
                charView.visible = false;
            }
        }'''))
    controls = (src / 'RacePreviewControls.asinc').read_text('utf-8')
    anchor = 'private function race_clicked_display(race:Race = null,sortby:int=0):void{'
    patch('classes/PlayerAppearance.as',
          (anchor, controls + '\n\t' + anchor),
          ('addButton(0, "Back", curry(RacialScores,race,sortby));',
           'addButton(0, "Back", curry(RacialScores,race,sortby));\n\t\tpreviewRace(race);'),
          ('addButton(14, "New UI",curry(set_ui_version,true,true,true))',
           'addButton(14, "New UI",curry(set_ui_version,true,true,true));\n\t\tif (clickedRace) previewRace(clickedRace);'))


def _score_labels(c, patch, extras):
    if not extras:
        # Pure v3 declares this slot but never populates it. Still show
        # the full colour list and the nominal points from the requirement.
        anchor = 'if (slot == SLOT_SKIN_BASE_TYPE) label = "底层皮肤";'
        patch('classes/BodyData.as',
              (anchor, anchor + '\n            if (slot == SLOT_SKIN_COLOR2) label = "皮肤副色（原版未读取，无法得分）";'))
    # The editor calls this field "Horn count", but deer count points
    # and rhinos store a size step. Respect existing branch-specific names.
    labels = {'DEMON': '恶魔角', 'ANTLERS': '鹿角分叉数', 'RHINO': '犀牛角大小', 'STONE_RHINO': '石犀角大小'}
    operators = {'AT_LEAST': '至少', 'AT_MOST': '不超过', 'GREATER_THAN': '超过'}
    rule = re.compile(r'\.hornTypeAndCount\(Horns\.(DEMON|ANTLERS|RHINO|STONE_RHINO), '
                      r'(AT_LEAST|AT_MOST|GREATER_THAN)\((\d+)\), [+-]\d+\)')
    for race in ('Imp', 'Demon', 'MoonReindeer', 'Wendigo', 'Rhino'):
        path = f'classes/Races/{race}Race.as'
        names = []
        for m in rule.finditer((c / path).read_text('utf-8-sig')):
            unit = ' 支' if m[1] == 'DEMON' else ''
            title = f'{labels[m[1]]}{operators[m[2]]} {m[3]}{unit}'
            names.append((m[0], m[0][:-1] + f', 0, "{title}")'))
        if names:
            patch(path, *names)

    # The common rare colors are accepted even without the add-on.
    extra_colors = ''' + "。主色或副色为" + Han.swatch("fair") +
                                "或" + Han.swatch("milky white") + "也符合"''' if extras else ''
    patch('classes/Races/ImpRace.as',
          ('"Male red or Female purple skin"',
           '''function():String {
                            return "皮肤主色：男性或无性用" + BodyData.scoreColors(ImpSkinColorsMale) +
                                "，女性用" + BodyData.scoreColors(ImpSkinColorsFemale) +
                                "，双性可用上述任一色或灰黑色" +
                                "；通用主色：" + BodyData.scoreColors(ImpRareSkinColors)''' + extra_colors + ''';
                        }'''))


def _extra_scores(patch):
    # v3 declares the secondary skin slot and scores it in DemonRace, but
    # skips it when refreshing the snapshot used by every score calculation.
    patch('classes/BodyData.as',
          ('data[SLOT_SKIN_COLOR1]       = player.skinColor1;\n\t\tdata[SLOT_SKIN_COVERAGE]',
           'data[SLOT_SKIN_COLOR1]       = player.skinColor1;\n'
           '\t\tdata[SLOT_SKIN_COLOR2]       = player.skinColor2;\n'
           '\t\tdata[SLOT_SKIN_COVERAGE]'))
    # Extend only the score predicates. The same source arrays also supply
    # transformation colors, and DemonSkinColors already includes fair.
    patch('classes/Races/DemonRace.as',
          ('.hornType(Horns.DEMON, +1)',
           '.hornType(ANY(Horns.DEMON, Horns.ARCH_IMP), +1)'),
          ('.hornTypeAndCount(Horns.DEMON, GREATER_THAN(4), +4)',
           '.hornTypeAndCount(ANY(Horns.DEMON, Horns.ARCH_IMP), GREATER_THAN(4), +4, 0, '
           '"恶魔角超过 4 支，或高阶小恶魔角长于 4 英寸（10.16 厘米）")'),
          ('.wingType(Wings.BAT_LIKE_TINY, +2)',
           '.wingType(ANY(Wings.BAT_LIKE_TINY, Wings.IMP), +2)'),
          ('.skinBasePattern(Skin.PATTERN_DEMONIC_PLEASURE_RUNE, +1)',
           '.skinBasePattern(ANY(Skin.PATTERN_DEMONIC_PLEASURE_RUNE, Skin.PATTERN_ARCH_IMP_RUNIC_TATTOO), +1)'),
          ('.skinColor1(ANY(DemonSkinColors), +1)',
           '.skinColor1(ANY(DemonSkinColors, "milky white"), +1)'),
          ('.skinColor2(ANY(DemonSkin2Colors), +1)',
           '.skinColor2(ANY(DemonSkin2Colors, "fair", "milky white"), +1)'))
    # Imp has a single mandatory check (+1 or -1000), not two color slots
    # worth a point each. Keep the old sex-specific test for all other tones.
    patch('classes/Races/ImpRace.as',
          # Arch-imp horns are always a pair; hornCount stores their length.
          ('.hornTypeAndCount(Horns.DEMON, AT_MOST(2), +1)',
           '''.customRequirement("horn", "恶魔角不超过 2 支，或高阶小恶魔角（不限长度）",
                        function (body:BodyData):Boolean {
                            return (body.hornType == Horns.DEMON && body.hornCount <= 2) ||
                                body.hornType == Horns.ARCH_IMP;
                        }, +1)'''),
          ('return (body.hasCock && body.hasVagina ? Utils.InCollection(body.skinColor1,',
           '''if (Utils.InCollection(body.skinColor1, "fair", "milky white") ||
                                Utils.InCollection(body.skinColor2, "fair", "milky white")) return true;
                            return (body.hasCock && body.hasVagina ? Utils.InCollection(body.skinColor1,'''))


def _mindbreaker_brain(patch):
    # Replace the existing value1 contribution, not the separate tier gate.
    # The display name stops at Prime, but recruitment keeps advancing value1.
    for branch in ('Female', 'Male'):
        patch('classes/Races/' + branch + 'MindbreakerRace.as',
              ('.givePerkV1(PerkLib.MindbreakerBrain1toX)',
               '''.customScoreRequirement("perk", "特质：摧心魔之脑（每阶 +2 分）",
                        RaceUtils.hasPerkFn(PerkLib.MindbreakerBrain1toX),
                        function(body:BodyData):int {
                            return 2 * body.player.perkv1(PerkLib.MindbreakerBrain1toX);
                        })'''))
    patch('classes/Perks/MindBreakerBrain.as',
          ('+params.value1+"";', '''+ params.value1 +
                "。每阶为摧心魔种族评分增加 2 分，当前共 +" + (2 * params.value1) + " 分。";'''))


def apply(c, patch, addhan, *, extras=True):
    _phrases(c, patch, addhan)
    _tiers(patch)
    _details(patch)
    _sheet(c, patch, addhan)
    if extras:
        _extra_scores(patch)
        _mindbreaker_brain(patch)
        _preview(c, patch)
    _score_labels(c, patch, extras)
