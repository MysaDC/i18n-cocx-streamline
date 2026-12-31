"""Camp services: show the same ingredients, charges and time as the action."""


def hive_construction(c, patch):
    # Construction starts strictly above the hatch threshold. At equality
    # the original hint claimed that only the passage of time was needed.
    hints = []
    for room in ('Brewers', 'Forge'):
        limit = 'BEES_FOR_' + room.upper()
        old = f'(BeesHatched < {limit} ? "(Not enough sizzterz born yet)" : "(Not enough time passed yet)")'
        hint = (f'({room}Timeout < 0 ? "(Not enough sizzterz born yet)" + BeesHatched + " / " + ({limit} + 1) + " 只蜂娘。"'
                f' : "(Not enough time passed yet)" + {room}Timeout + " 小时。")')
        hints.append((old, hint))
    patch('classes/Scenes/NPCs/TifaHive.as', *hints,
          # Keep the brewer's quote alongside the item card. Both prices
          # use the same divisor as the purchase and the strict funds gate.
          (r'outputText("Will you buy " + honey.longName + "?\n\n\n");',
           r'''outputText(MultiBuy.offerText(honey, honey.value / 5) + "\n\n");
    outputText("Will you buy " + Han.tr(honey.shortName, "item") + "？\n"
        + "支付后至少要剩 1 颗宝石。随身花妖蜜：" + player.itemCount(consumables.RAUNENECT) + " 瓶。\n\n");'''),
          ('buttons.add(i[0].shortName, curry(forgeBeestStuff, i), d)',
           r'''d += "\n随身材料：甲壳片 " + player.itemCount(useables.B_CHITN) + " 块"
            + (i[2] ? "、花妖蜜 " + player.itemCount(consumables.RAUNENECT) + " 瓶" : "")
            + "、宝石 " + player.gems + " 颗。";
        buttons.add(Han.itemLabel(i[0], true), curry(forgeBeestStuff, i),
            d + "\n" + i[0].description, Han.itemLabel(i[0]))'''),
          # Upgrade materials are fixed. The loop variable i still points
          # to the last crafting recipe and says nothing about this slot.
          *((f'if(i[{idx}]) d += rgf(BEE_ITEM_UPGRADE_', 'd += rgf(BEE_ITEM_UPGRADE_')
            for idx in (1, 2, 3)),
          ('buttons.add(s.itype.shortName, curry(upgradeBeestStuff, s.itype), d)',
           r'''var quality:int = (s.itype as IDynamicItem).quality;
            if (quality < BEE_ITEM_UPGRADE_MAXLVL)
                d += "\n随身材料：巨蜂蜜 " + player.itemCount(consumables.BEEHONY)
                    + " 瓶、花妖蜜 " + player.itemCount(consumables.RAUNENECT) + " 瓶、宝石 " + player.gems + " 颗。";
            buttons.add(Han.itemLabel(s.itype, true), curry(upgradeBeestStuff, s.itype),
                "品质 " + quality + (quality < BEE_ITEM_UPGRADE_MAXLVL ? " → " + (quality + 1) : "")
                    + "　" + d + "\n" + s.itype.description, Han.itemLabel(s.itype))'''),
          ('"Craft",   amberforgeCraft);',
           '"打造", amberforgeCraft).hint("用甲壳片和宝石打造武器、盾牌或护甲。部分配方还需要花妖蜜。选定后耗时 1 小时。");'),
          ('"Upgrade", amberforgeUpgrade);',
           '''"强化", amberforgeUpgrade)
        .hint("从背包中选择一件可强化的蜂巢装备。品质提高 1 级，最高 " + BEE_ITEM_UPGRADE_MAXLVL
            + " 级。耗时 1 小时。消耗 " + BEE_ITEM_UPGRADE_BEEHONY + " 瓶巨蜂蜜、"
            + BEE_ITEM_UPGRADE_RAUNECT + " 瓶花妖蜜和 " + BEE_ITEM_UPGRADE_GEMS
            + " 颗宝石。宝石余额须高于标价。");'''))

    # The copy has a different quality suffix. Announce the item actually
    # handed over, after moddedCopy constructs it, before opening inventory.
    hive = 'classes/Scenes/NPCs/TifaHive.as'
    source = (c / hive).read_text('utf-8-sig')
    result = next(line.strip() for line in source.splitlines() if 'The bees get to work tempering' in line)
    handoff = 'inventory.takeItem(n, camp.returnToCampUseOneHour);'
    patch(hive, (result, ''), (handoff, result.replace('i.longName', 'Han.itemLabel(n)') + '\n\t' + handoff))

    patch('classes/Scenes/NPCs/TifaFollower.as',
          ('addButton(1, "Talk", tifaMainMenuTalk);',
           """addButton(1, "Talk", tifaMainMenuTalk)
        .hint(SceneLib.tifaHive.HiveComplete ? "和 Tifa 聊聊她自己和蜂群的生活。"
            : SceneLib.tifaHive.HiveTimeout < 0 ? "蜂巢开工进度：已孵化 " + SceneLib.tifaHive.BeesHatched + " / " + (TifaHive.BEES_FOR_HIVE + 1) + " 只蜂娘。"
            : "蜂巢还需 " + SceneLib.tifaHive.HiveTimeout + " 小时建成。");"""))


def zenji_training(patch):
    # The three physical exercises are also available before recruitment.
    # In camp Zenji increments the repetition counter *before* trainStat.
    hints = [
        ('public function part2TrollEncounterTrain():void {',
         r'''private function zenjiLesson(stat:String, current:Number, repetitions:int, fieldGain:int, inCamp:Boolean):String {
    var limit:Number = player.trainStatCap(stat, inCamp ? 100 : 90);
    var gain:Number = inCamp ? 4 - Math.min(3, repetitions + 1) : fieldGain;
    var text:String = "训练值：" + current + " / " + limit + "。";
    if (!inCamp && player.fatigue > player.maxOverFatigue() * 0.5)
        return text + "疲劳超过 " + Math.floor(player.maxOverFatigue() * 0.5) + "，这次训练会失败。"
            + (flags[kFLAGS.ZENJI_PROGRESS] < 7 && flags[kFLAGS.ZENJI_PERSPECTIVE_ON_PLAYER] > 0 ? "Zenji 对你的评价也会降低。" : "");
    if (current >= limit) text += "已达本项训练上限。";
    else text += "本次可增加 " + Math.min(gain, limit - current) + " 点。";
    if (!inCamp) return text + (flags[kFLAGS.ZENJI_PROGRESS] < 7 && flags[kFLAGS.ZENJI_PERSPECTIVE_ON_PLAYER] < 100 ? "Zenji 对你的评价会提高。" : "");
    var sessions:int = player.statusEffectv3(StatusEffects.ZenjiTrainingsCounters2);
    if (sessions < 30) {
        var milestone:int = sessions < 5 ? 5 : sessions < 15 ? 15 : 30;
        text += "\n再练 " + (milestone - sessions) + " 次任意项目，可获得「Zenji 的影响 "
            + (milestone == 5 ? 1 : milestone == 15 ? 2 : 3) + "」。";
    }
    return text;
}

public function part2TrollEncounterTrain():void {'''),
        (', part2TrollEncounterTrain);',
         ''', part2TrollEncounterTrain).hint("从力量、体质和速度中选练一项。疲劳不能超过 "
            + Math.floor(player.maxOverFatigue() * 0.5) + "，当前为 " + player.fatigue + "。");'''),
        ('"Train with Zenji to increase your stats.");',
         '''"Train with Zenji to increase your stats." + "同一项目的训练值首次最多增加 3 点，第二次 2 点，此后每次 1 点。"
            + (player.fatigue >= player.maxOverFatigue() * 0.75 ? "疲劳过高，请先休息。" : ""));'''),
    ]
    for i, (lesson, stat, gain) in enumerate((('Strength', 'str', 2), ('Toughness', 'tou', 1),
                                              ('Speed', 'spe', 2), ('Intelligence', 'int', 0),
                                              ('Wisdom', 'wis', 0))):
        args = f'"{stat}", player.{stat}Stat.train.value'
        if gain:
            field = f', part2TrollEncounterTrain{lesson})'
            hints.append((field + ';', f'{field}.hint(zenjiLesson({args}, 0, {gain}, false));'))
        camp = f', followerZenjiMainCampMenuTraining{lesson})'
        count = f'player.statusEffectv{i % 3 + 1}(StatusEffects.ZenjiTrainingsCounters{i // 3 + 1})'
        hints.append((camp + ';', f'{camp}.hint(zenjiLesson({args}, {count}, 0, true));'))
    patch('classes/Scenes/NPCs/ZenjiScenes.as', *hints)


def neisa_pay(patch):
    # The counter advances at midnight. Neisa collects at 06:00, but the
    # camp button can settle the same invoice earlier, even on the last day.
    patch('classes/Scenes/NPCs/NeisaFollower.as',
          ('public function neisaCampMenu():void {',
           '''private function neisaDue():Number {
        var stage:Number = flags[kFLAGS.NEISA_FOLLOWER];
        return neisaMPA() + (stage == 17 ? 3 : stage == 16 ? 2 : stage == 15 ? 1 : 0);
    }
    public function neisaCampMenu():void {'''),
          ('addButton(0, "Appearance", neisaAppearance)',
           r'''var stage:Number = flags[kFLAGS.NEISA_FOLLOWER];
    var due:Number = neisaDue();
    var balance:Number = flags[kFLAGS.SPIRIT_STONES];
    outputText("好感度：" + flags[kFLAGS.NEISA_AFFECTION] + "　每周工钱：" + neisaMPA() + " 块灵石。"
        + (stage < 14 ? "距离发薪日还有 " + (14 - stage) + " 天。到期当天早上 6 点结算。" :
            "\n本次应付 " + due + " 块灵石，现有 " + balance + " 块。"
            + (balance < due ? "还差 " + (due - balance) + " 块。" : "")
            + (stage == 17 ? "这次再付不清，Neisa 就会离队回客栈。" : "逾期每过一晚加收 1 块。")));
    addButton(0, "Appearance", neisaAppearance)'''),
          ('"Pay Neisa due payment (make sure to not lack spirit stones for it)"',
           '"Pay Neisa due payment (make sure to not lack spirit stones for it)" + "应付 " + due + " 块灵石。耗时 5 分钟。"'),
          ('outputText("You pay the spirit stone you owe Neisa as she comes over to collect.',
           r'''outputText("支付 " + neisaDue() + " 块灵石，还剩 " + (flags[kFLAGS.SPIRIT_STONES] - neisaDue()) + " 块。\n");
        outputText("You pay the spirit stone you owe Neisa as she comes over to collect.'''))


def phylla_supplies(c, patch):
    # Copy only the deterministic colony thresholds. Opening the menu
    # must never roll for gems or advance either daily counter.
    path = 'classes/Scenes/NPCs/PhyllaScene.as'
    source = (c / path).read_text(encoding='utf-8-sig')
    gem_start = source.index('var kidsMod:int = 0;')
    gem_steps = source[gem_start:source.index('//Success', gem_start)]
    stone_steps = source[source.index('var kidsMod2:int = 0;'):source.index('var stones:int = 3 + rand(7)')]
    patch(path,
          ('addButton(5, "Find Gems", phyllaDigsForGems);',
           gem_steps + stone_steps + '''
            var room:Number = Math.max(0, SceneLib.campUpgrades.checkMaterialsCapStones() - CampStatsAndResources.StonesResc);
            outputText("\\n\\n蚁群：" + flags[kFLAGS.ANT_KIDS] + " / " + (250 * (1 + flags[kFLAGS.ANTHILL_EXPANSION]))
                + "　石料还能存 " + room + " 块。");
            addButton(5, "Find Gems", phyllaDigsForGems).hint(flags[kFLAGS.PHYLLA_GEMS_HUNTED_TODAY] == 0
                ? "耗时 10 分钟。有 " + ((9 + kidsMod) * 5) + "% 的几率找到 " + (10 + kidsMod * 2)
                    + "～" + (19 + kidsMod * 2) + " 颗宝石。每天只能尝试一次。"
                : "今天已经找过了。再问也要花 10 分钟，明天再来吧。");'''),
          ('addButton(6, "Take Stones", phyllaStones);',
           '''addButton(6, "Take Stones", phyllaStones).hint("每次耗时 10 分钟，可取 "
                + (3 + kidsMod2 * 5) + "～" + (9 + kidsMod2 * 5) + " 块石料。"
                + (room == 0 ? "仓库已满，无法入库。" : room < 9 + kidsMod2 * 5 ? "超出容量的部分无法入库。" : ""));'''),
          ('CampStatsAndResources.StonesResc += stones;',
           '''var stored:Number = Math.max(0, Math.min(stones,
                SceneLib.campUpgrades.checkMaterialsCapStones() - CampStatsAndResources.StonesResc));
            CampStatsAndResources.StonesResc += stones;'''),
          (r'outputText("\n\nYou gain " + stones + " stones.");',
           r'''outputText("\n\n取到 " + stones + " 块石料，已入库 " + stored + " 块。");'''))


def michiko_appraisal(patch):
    # The fee applies to one occupied inventory slot, not to each unit.
    patch('classes/Scenes/NPCs/Michiko.as',
          ('if (items.length > 1) {',
           r'''outputText("\n待鉴定：" + items.length + " 格　全部鉴定：" + (items.length * 100)
            + " 颗宝石　现有：" + player.gems + " 颗");
        if (items.length > 1) {'''),
          ('player.gems -= items.length*100;',
           r'''player.gems -= items.length*100;
        outputText("\n\n已鉴定 " + items.length + " 格物品，花费 " + (items.length * 100) + " 颗宝石。还剩 " + player.gems + " 颗。");'''))


def urta_bar(patch):
    # "Be Yourself" resets the usual schedule. "No Change" in the
    # Scylla conversation really does leave the existing schedule alone.
    advice = r'''outputText("\n\n多喝：从 9:00 起喝醉。少喝：保持清醒。"
            + (pregnancy.isPregnant ? "Urta 怀孕期间不喝酒。" : ""));
        '''
    patch('classes/Scenes/NPCs/Urta.as',
          ('addButton(0,"Urta",urtaDiscussesSelf);',
           '''addButton(0,"Urta",urtaDiscussesSelf).hint("聊聊 Urta 自己的事、她的工作和遇到的偏见。"
        + (urtaJustFriends() ? "" : flags[kFLAGS.URTA_QUEST_STATUS] == 0.5 ? "还可以问起不孕的事。"
            : flags[kFLAGS.URTA_QUEST_STATUS] == 1 ? "还可以商量是否恢复生育能力。" : ""));'''),
          ('addButton(1,"Edryn",urtaDiscussesEdryn);',
           '''addButton(1,"Edryn",urtaDiscussesEdryn).hint("打听 Urta 和 Edryn 是怎么认识的，以及两人共事的经历。");'''),
          ('addButton(2,"The Watch",urtaDiscussesTheWatch);',
           '''addButton(2,"The Watch",urtaDiscussesTheWatch).hint("了解城卫队的成员、职责、管辖范围，以及如何处置罪犯。");'''),
          ('addButton(3, "Alcoholism", urtaDiscussesAlcholism);',
           '''addButton(3, "Alcoholism", urtaDiscussesAlcholism)
        .hint("和 Urta 商量以后喝多少酒。" + (pregnancy.isPregnant ? "她现在怀着孕，不会喝醉。"
            : flags[kFLAGS.URTA_DRINK_TOOGLE] == -1 ? "她现在只喝几杯，不会喝醉。"
            : "按现在的喝法，她从 " + (flags[kFLAGS.URTA_DRINK_TOOGLE] == 1 ? "9:00" : "13:00") + " 起就醉了。"));'''),
          ('simpleChoices("Drink More", tellUrtaToBeADrunkenHussy',
           advice + 'simpleChoices("Drink More", tellUrtaToBeADrunkenHussy'),
          ('simpleChoices("Drink More", urtaDiscussAlcoholDrinkMore',
           advice + r'''outputText("照常喝：从 13:00 起喝醉。选「分手」会直接结束恋情。");
        simpleChoices("Drink More", urtaDiscussAlcoholDrinkMore'''),
          ('simpleChoices("Drink A Lot", urtaDiscussAlcoholDrinkMore',
           advice + '''outputText("照常喝：从 13:00 起喝醉。");
        simpleChoices("Drink A Lot", urtaDiscussAlcoholDrinkMore'''),
          ('"Requires a fitting cock or Deluxe Dildo.");',
           '"Requires a fitting cock or Deluxe Dildo." + "尺寸值须小于 " + urtaCapacity() + "。");'),
          # Plurals and the sh/s contrast are already in the Chinese text.
          ('if(y >= 0) outputText("s");', ''),
          ('if(cocks > 1 && y >= 0) outputText("s");', ''),
          ('if(player.cockTotal() > 1) outputText("s");', ''),
          ('if(!urtaDrunk()) outputText("s");\n\telse outputText("h");',
           'if(urtaDrunk()) outputText("h");'))


def apply(c, patch, addhan, *, extras=True):
    urta_bar(patch)
    michiko_appraisal(patch)
    phylla_supplies(c, patch)
    neisa_pay(patch)
    hive_construction(c, patch)
    zenji_training(patch)
    # The wedding line has a closing italic tag only. Keep the original
    # lookup key intact and complete the span at the call site.
    reply = r'"\"Ah! [name]... D-don’t stop…</i>\" Zenji moans.\n"'
    patch('classes/Scenes/NPCs/ZenjiScenes.as',
          (reply, '"<i>" + ' + reply),
          (r'as you thrust into him")+".\n\n");', r'as you thrust into him")+"。\n\n");'),
          ('"Nightwatch", loverZenjiNightWatch).hint("Toggle Zenji’s night watch on or off.");',
           'ZenjiNightWatch == 0 ? "Nightwatch" : "停止守夜", loverZenjiNightWatch)'
           '.hint(ZenjiNightWatch == 0 ? "Toggle Zenji’s night watch on or off." : "让 Zenji 夜里休息，不必再看守营地。");'),
          ('addButton(3, "Leave him", loverZenjiShowoffYesLeaveHim);',
           'addButton(3, "让他自理", loverZenjiShowoffYesLeaveHim);'),
          # Stored lengths are in half-inches; the two tusk states use
          # whole inches. A refusal does not spend the selected item.
          ('public function loverZenjiGiveItem():void {',
           r'''private function zenjiGiftSize(grow:Boolean, tusks:Boolean):String {
            var current:Number = tusks ? player.statusEffectv4(StatusEffects.ZenjiModificationsList)
                : player.statusEffectv3(StatusEffects.ZenjiModificationsList) / 2;
            var target:Number = tusks ? (grow ? 7 : 1) : grow ? (current < 12 ? 12 : 16) : (current > 12 ? 12 : 7.5);
            if (current == target) return "当前长度：" + Han.dimension(current) + "。Zenji 不愿再改变，不消耗物品。";
            return "长度：" + Han.dimension(current) + " → " + Han.dimension(target)
                + (grow ? "。消耗 1 支增大针。" : "。消耗 1 份缩小膏。")
                + (tusks ? (grow ? "\n长獠牙会妨碍部分亲密互动。" : "\n缩短獠牙后可进行更多亲密互动。") : "");
        }

        public function loverZenjiGiveItem():void {'''),
          ('"Reducto", loverZenjiGiveItemReducto);',
           '"Reducto", loverZenjiGiveItemReducto).hint("选择要缩小的部位。生效后消耗 1 份缩小膏。");'),
          *((f', loverZenjiGiveItem{drug}{part});',
             f', loverZenjiGiveItem{drug}{part}).hint(zenjiGiftSize({grow}, {tusks}));')
            for drug, grow in (('GroPlus', 'true'), ('Reducto', 'false'))
            for part, tusks in (('Penis', 'false'), ('Tusks', 'true'))))
    if extras:
        # Slot 10 was immediately overwritten by a different action.
        patch('classes/Scenes/NPCs/ZenjiScenes.as',
              ('addButtonDisabled(10, "Get Blown", "Your dick is too big for him.',
               'addButtonDisabled(2, "Pitch Anal", "Your dick is too big for him.'))
        patch('classes/Scenes/NPCs/ValeriaScene.as',
              ('if (player.isGenderless()) gooFlation(false);',
               'if (player.isGenderless()) { gooFlation(false); addButton(14, "返回", valeriaFollower); }'))

    # The first matching button replays Relations, then the return menu
    # offers the actual handmaiden pledge. Keep both original callbacks.
    patch('classes/Scenes/NPCs/TifaFollower.as',
          ('if (player.gender == 3) outputText(" and ");',
           'if (player.gender == 3) outputText("，");'),
          ('(player.chitinColor == "black"?"brown":"black")',
           '(player.chitinColor == "black"?"棕色":"黑色")'),
          ('addButton(2, "Handmaiden", tifaMainMenuTalkRelations).hint("Become her handmaiden.");',
           'addButton(2, "了解侍女", tifaMainMenuTalkRelations).hint("先了解加入蜂群的条件，谈话结束后可选「蜂后侍女」。");'),
          ('also have an affection rating with Tifa of 100)");',
           r'''also have an affection rating with Tifa of 100)" + "\n当前好感度：" + flags[kFLAGS.TIFA_AFFECTION] + " / 100。"
                + (flags[kFLAGS.TIFA_FOLLOWER] == 6 ? "接下来谈「她自己」。"
                    : flags[kFLAGS.TIFA_FOLLOWER] == 7 ? "接下来谈「蜂群生活」。"
                    : flags[kFLAGS.TIFA_FOLLOWER] == 8 ? "接下来谈「蜂群外交」。" : ""));'''),
          ('addButton(1, "Yes", tifaMainMenuTalkBecomeHerHandmaidenYes)',
           'addButton(1, "永久转变", tifaMainMenuTalkBecomeHerHandmaidenYes)'),
          ('addButton(3, "No", tifaMainMenuTalkBecomeHerHandmaidenNo)',
           'addButton(3, "再考虑一下", tifaMainMenuTalkBecomeHerHandmaidenNo)'))
    patch('classes/Scenes/NPCs/ValeriaScene.as',
          ('addButton(0, "Appearance", valeriaAppearance)',
           r'''if (valeriaFluidsEnabled()) outputText("\n\n<b>体液：</b>" + flags[kFLAGS.VALERIA_FLUIDS] + "%　<b>胶质甲物防：</b>" + armors.GOOARMR.def);
    addButton(0, "Appearance", valeriaAppearance)'''),
          ('player.hasVagina() ? "Have her penetrate you vaginally."',
           'player.isGenderless() ? "当前形态下会转为胶液灌腹，不会给 Valeria 补充体液。" : player.hasVagina() ? "Have her penetrate you vaginally."'),
          ('despite your genderlessness");\n\t\toutputText(".");',
           'despite your genderlessness");\n\t\toutputText("？");'))
    patch('classes/Scenes/Areas/Lake/GooGirlScene.as',
          ('addButton(10, "Valeria", SceneLib.valeria.valeriaAndGooThreeStuff);',
           'addButton(10, "Valeria", SceneLib.valeria.valeriaAndGooThreeStuff)'
           '.hint("让身上的胶质甲参与。可充饥，并进入「黏液填充」状态 10 至 309 小时，期间无法受孕。乳房或睾丸有可能增大。可在「外观」查看剩余时间。");'))
    # Translate the shade for display only: the original lowercase key is
    # passed to applyDye and is also compared with the current hair colour.
    patch('classes/Scenes/NPCs/PatchouliScene.as',
          ('outputText("e");', 'outputText("i");'),
          ('Patchoul"+(tiedUp?"i":"e"));', 'Patchoul"+"i");'),
          ('+ flags[kFLAGS.PATCHOULI_HAIR_COLOR] + " and purple,',
           '+ (flags[kFLAGS.PATCHOULI_HAIR_COLOR] == "blonde" ? "铂金色" : Han.color(flags[kFLAGS.PATCHOULI_HAIR_COLOR])) + " and purple,'),
          ('addButton(5, "Yes", patchouliExploreLuckyWheel)', 'addButton(5, "跟她探索", patchouliExploreLuckyWheel)'),
          ('addButton(1, "Stay", patchouliExploreWonderlandStay);',
           'addButton(1, "Stay", patchouliExploreWonderlandStay).hint("留在仙境，迎战炸脖龙。");'),
          ('addButton(2, "Kill Him", patchouliKillHim);',
           'addButton(2, "Kill Him", patchouliKillHim).hint("杀死 Patchouli。今后将无法再请他带路。");'),
          ('addButton(3, "Finish Him", patchouliKillHim, true);',
           'addButton(3, "Finish Him", patchouliKillHim, true).hint("以终结技杀死 Patchouli。今后将无法再请他带路。");'),
          ('''outputText("You tell Patchouli you have a few questions "+(tiedUp?"he":"she"));
		var tiedUp:Boolean = flags[kFLAGS.PATCHOULI_FOLLOWER] == TIEDINCAMP;''',
           '''var tiedUp:Boolean = flags[kFLAGS.PATCHOULI_FOLLOWER] == TIEDINCAMP;
        outputText("You tell Patchouli you have a few questions "+(tiedUp?"he":"she"));'''),
          ('"Who is "+(tiedUp?"he":"she")+"?"', '"Who is "+(tiedUp?"he":"she")'),
          ('flags[kFLAGS.PATCHOULI_COCK] + " inch")',
           'Han.units(Measurements.inchesOrCentimetres(flags[kFLAGS.PATCHOULI_COCK])))'),
          ('Appearance.breastCup(flags[kFLAGS.PATCHOULI_CUP_SIZE])',
           'Han.tr(Appearance.breastCup(flags[kFLAGS.PATCHOULI_CUP_SIZE]))'),
          ('function itemButton(item:ItemType)', 'function patchouliGift(item:ItemType, effect:String)'),
          ('''return buttons.add(item.shortName, curry(giveItem, item)).disableIf(!player.hasItem(item), "You don't have any!");''',
           '''return buttons.add(Han.tr(item.shortName,"item"), curry(giveItem, item))
                .hint("消耗 1 件。" + effect, Han.tr(item.longName,"item"))
                .disableIf(!player.hasItem(item), "你没有这件道具。" + effect);'''),
          ('itemButton(consumables.P_DRAFT).disableIf',
           '''patchouliGift(consumables.P_DRAFT, flags[kFLAGS.PATCHOULI_COCK] < 6
                    ? "长出一根长约 " + Han.units(Measurements.inchesOrCentimetres(6)) + " 的阴茎。"
                    : "阴茎增长 " + Han.units(Measurements.inchesOrCentimetres(2)) + "。")
                .disableIf'''),
          ('itemButton(consumables.W_FRUIT).hint(', 'patchouliGift(consumables.W_FRUIT, '),
          ('itemButton(consumables.PINKEGG).hint(', 'patchouliGift(consumables.PINKEGG, '),
          ('itemButton(consumables.P_S_MLK);',
           '''patchouliGift(consumables.P_S_MLK, flags[kFLAGS.PATCHOULI_GIRL_OR_MORPH] == 1
                ? "增大两个罩杯。" : "褪去脸颊和躯干上的毛，变成更接近人类的猫女。");'''),
          ('itemButton(consumables.REDUCTO).disableIf',
           '''patchouliGift(consumables.REDUCTO, "选择缩小两个罩杯，或将阴茎缩短 "
                + Han.units(Measurements.inchesOrCentimetres(2)) + "。").disableIf'''),
          ('buttons.add(name, curry(applyDye, dye, colour)).disableIf(colour == current || !player.hasItem(dye));',
           '''buttons.add(Han.color(colour), curry(applyDye, dye, colour))
                    .hint("消耗一瓶染发剂，把 Patchouli 的头发染成" + Han.color(colour) + "。", Han.tr(dye.longName, "item"))
                    .disableIf(!player.hasItem(dye), "你没有这种染发剂。")
                    .disableIf(colour == current, "已经是这种发色了。");'''),
          (r'colour + ".\n\n");', r'Han.color(colour) + "。\n\n");'))
    path = c / 'classes/Scenes/NPCs/NadiaFollower.as'
    source = path.read_text('utf-8-sig')
    a = source.index('public function breakingInYourMare():void')
    b = source.index('public function breakingInYourMare2():void', a)
    ending = source[a:b].replace(' + (player.cocks.length == 1 ? "" : "s")', '')
    ending = ending.replace(r'+ "" + ".\n\n");', r'+ "。\n\n");')
    addhan(path, source[:a] + ending + source[b:])
    patch('classes/Scenes/NPCs/NadiaFollower.as',
          ('addButton(2, "Rape", wonOverNadiaRape);',
           '''addButton(2, "Rape", wonOverNadiaRape).hint(mocking ? "模拟战，不影响招募状态。"
                : flags[kFLAGS.NADIA_FOLLOWER] < 3 ? "警告：选择此项后，将无法再通过野外交战招募 Nadia。" : "这条招募路线已经关闭。");'''),
          ('else if (player.cockTotal() >= 1) outputText("She reaches out and grabs hold of your other cock,',
           'else if (player.cockTotal() == 2) outputText("She reaches out and grabs hold of your other cock,'),
          ('buffer += "rock";', 'buffer += "岩石";'),
          ('buffer += "tree stump";', 'buffer += "树桩";'),
          ('buffer += "fallen tree";', 'buffer += "倒下的树干";'),
          ('addButton(0, "Yes", breakingInYourMare);',
           '''addButton(0, "答应她", breakingInYourMare)
            .hint((player.hasCock() ? "" : "你会服下调配好的药剂，长出一根马型阴茎。")
                + "接受后，Nadia 会以恋人的身份搬进营地，并赠送 1 枚辉光碎片。");'''),
          ('addButton(1, "No", beMyStallionNo);',
           'addButton(1, "再考虑一下", beMyStallionNo).hint("暂不答应，之后还可以再谈。");'),
          ('addButton(13, "ToothacheQ", BelisaNadiaTalk);',
           'addButton(13, "ToothacheQ", BelisaNadiaTalk).hint("请 Nadia 前往湖边，替 Belisa 解除毒牙上的诅咒。");'),
          ('addButton(10, "Healing", HealingScene);',
           '''addButton(10, "Healing", HealingScene).hint("恢复生命，清除战伤，最多减轻 "
                + Math.round(player.maxFatigue() * 0.5) + " 点疲劳。欲望增加 33 点，耗时 45 分钟。");'''),
          ('"Nadia is not yet ready to cure your curses again.");',
           '"Nadia is not yet ready to cure your curses again." + "还需 " + flags[kFLAGS.NADIA_CURE_COOLDOWN] + " 小时。");'),
          ('+ Appearance.breastCup(NadiaCupSize) +', '+ Han.tr(Appearance.breastCup(NadiaCupSize)) +'),
          ('+ (player.hasCock() ? "" : "wo") + "manhood.', '+ (player.hasCock() ? "阴茎" : "阴部") + "manhood.'))
    patch('classes/Scenes/NPCs/LunaFollower.as',
          ('player.mf("Master","Mistres")', 'player.mf("Master","Mistress")'),
          ('''else outputText(player.mf("Master","Mistress") + ", there's no need for words.''',
           '''else outputText("“<i>" + player.mf("Master","Mistress") + ", there's no need for words.'''),
          ('(player.gender == 3 ? " and your" : "")', '(player.gender == 3 ? " and your" : (player.hasVagina() ? "，你的" : ""))'),
          ('"What fun is life in Mareth without terrible ideas?"',
           r'''"What fun is life in Mareth without terrible ideas?" + "\n获得狼人症，腐化 +20。立即改变多处身体特征，变为双足单尾的狼人，失去翅膀、触角和角。"'''),
          ('else if (model.time.hours <= 18) outputText("<i>afternoon</i>");',
           'else if (model.time.hours >= 12 && model.time.hours <= 18) outputText("<i>afternoon</i>");'),
          ('addButton(3, "Meal", mealLuna);',
           '''addButton(3, "Meal", mealLuna).hint(flags[kFLAGS.LUNA_MEAL] == 1 ? "今天已经用过餐了。"
                : "用餐耗时 1 小时。补充饱腹度，恢复 5% 生命和法力，减轻 20% 疲劳。力量、体质、速度各提高 5%，持续 1 天。");'''),
          ('addButton(4, "Nurse", nurseLuna)',
           '''addButton(4, "Nurse", nurseLuna)
                .hint("恢复 10% 生命，战伤减轻至多 5 个百分点，欲望增加 " + Math.round(player.maxLust() * 0.2)
                    + " 点。治疗后需等待 24 小时。" + (flags[kFLAGS.LUNA_FOLLOWER] > 10
                        ? "若谢绝后续邀请，1 小时后回营。" : "耗时 4 小时。")
                    + curseRelief(false, [10, 5]) + curseRelief(true, [10, 5]))'''),
          ('Nursed, "Luna needs time to recharge her Mana before she can heal you again. Try tomorrow."',
           'Nursed, "Luna needs time to recharge her Mana before she can heal you again. Try tomorrow." + "还需 " + NursedCooldown + " 小时。"'))
    patch('classes/Scenes/NPCs/LilyFollower.as',
          ('"Req. 80%+ submissiveness.", "???"',
           '"Req. 80%+ submissiveness." + "目前为 " + LilySubmissivenessMeter + "%。", "收服带回"'),
          ('"Req. 50%+ affection.", "???"',
           '"Req. 50%+ affection." + "目前为 " + LilyAffectionMeter + "%。", "邀请入营"'))
    # The battlefield and the camp use the same session counter. 0.5 means
    # that the introductory conversation, not a full session, has taken place.
    patch('classes/Scenes/NPCs/TyrantiaFollower.as',
          ('addButton(1, "Anger", AmilyAnger);',
           'addButton(1, "Anger", AmilyAnger).hint("Amily 会离开营地。如果你怀着她的孩子，孕型将转为普通鼠人。");'),
          ('addButton(2, "Explain", AmilyExplain);',
           'addButton(2, "Explain", AmilyExplain).hint("向 Amily 解释来龙去脉。两人都能留在营地。");'),
          ('addButton(3, "KickTyr", MakeTheSpoodLeaveYouMotherFucker);',
           'addButton(3, "KickTyr", MakeTheSpoodLeaveYouMotherFucker).hint("Tyrantia 将永久离开，之后无法再招募。");'),
          ('addButton(1, "StayHidden", TyrantiaLetDieYouMonster);',
           'addButton(1, "StayHidden", TyrantiaLetDieYouMonster).hint("不出手相救。Tyrantia 会死在这里，之后无法再招募她。");'),
          ('addButton(3, "JumpIn", TyrantiaSaveFight);',
           'addButton(3, "JumpIn", TyrantiaSaveFight).hint("冲出掩体，和 Tyrantia 并肩迎战恶魔群。");'),
          (', talkHerKids);',
           ''', talkHerKids).hint("谈谈组建家庭的事，耗时 15 分钟。"
                + (player.hasStatusEffect(StatusEffects.CampRathazul)
                    ? "之后可找 Rathazul 商量怎样净化蛛人卵。"
                    : "需要 Rathazul 在营地才能继续。等他入营后，再和 Tyrantia 聊一次。"));'''),
          ('addButton(2, "FightStyle", repeatEncounterBattlefieldTalkFightingStyle);',
           '''addButton(2, "FightStyle", repeatEncounterBattlefieldTalkFightingStyle)
                .hint("好感度超过 30% 时，她才愿意传授战斗心法。当前好感度：" + TyrantiaAffectionMeter + "%。");'''),
          ('addButton(10, "ThePhalluspear", talkThePhalluspear);',
           '''addButton(10, "ThePhalluspear", talkThePhalluspear)
                .hint("找 Konstantin 研究仿制阳具矛。谈话耗时 15 分钟，之后可到铁匠处打造。");'''),
          ('TyraniaThePhalluspear = true;',
           r'''TyraniaThePhalluspear = true;
        outputText("\n<b>已解锁锻造：阳具矛。</b>材料：致命长矛 ×1、催情饮剂 ×5、坚韧蛛丝 ×1、金属片 ×3。\n");'''),
          ('addButton(1, "Spar", TyrantiaHoldsBack);',
           'addButton(1, "点到为止", TyrantiaHoldsBack).hint("请 Tyrantia 保留实力，和你切磋一场。");'),
          ('addButton(2, "Fight", TyrantiaAllOut);',
           'addButton(2, "全力一战", TyrantiaAllOut).hint("让 Tyrantia 全力出手。战斗中她会释放欲望光环。");'),
          ('addButton(3, "Training", TyrantiaTraining);',
           'addButton(3, "Training", TyrantiaTraining).hint(trainingHint());'),
          ('public function TyrantiaTraining():void {',
           r'''private function trainingHint():String {
        var count:int = int(TyrantiaTrainingSessions);
        var step:int = int(count / 5);
        var rewards:Array = ["霸主状态", "霸主状态的近战伤害加成提高 20 个百分点", "虚假武器",
            "开战时自动进入霸主状态的开关", "高欲望时减免物理和欲望伤害",
            "霸主状态下延后两回合判定欲望落败", "蓄势不息", "心灵堡垒"];
        return "已训练 " + count + " / 40 次。第 " + (step * 5 + 5) + " 次：" + rewards[step] + "。"
            + "\n每次提高欲望上限倍率 1 个百分点，增加相当于上限 30% 的欲望，敏感度 −1，腐化 +1。";
    }
    public function TyrantiaTraining():void {'''))
    if extras:
        # The input is cleared after the chosen name is copied. Read the
        # saved spelling when deciding which naming line to display.
        patch('classes/Scenes/NPCs/MilkWaifu.as',
              ('mainView.nameBox.text = "Bath Slut";', 'mainView.nameBox.text = "浴奴";'),
              ('if(mainView.nameBox.text == "Bath Slut")',
               'if(flags[kFLAGS.MILK_NAME] == "浴奴" || flags[kFLAGS.MILK_NAME] == "Bath Slut")'),
              ('else if(mainView.nameBox.text == "Biscuit")', 'else if(flags[kFLAGS.MILK_NAME] == "Biscuit")'))
    patch('classes/Scenes/NPCs/MilkWaifu.as',
          ('if(player.lactationQ() >= 200) outputText("milky ");',
           'if(player.lactationQ() >= 200) outputText("奶水充盈");'),
          ('outputText(".");', 'outputText("。");'),
          (r'if (flags[kFLAGS.JOJO_BIMBO_STATE] == 3) outputText("\n\nThe white-furred Joy',
           r'if (flags[kFLAGS.JOJO_BIMBO_STATE] == 3 || flags[kFLAGS.JOJO_BIMBO_STATE] == 5) outputText("\n\nThe white-furred Joy'),
          ('addButton(2,"Comm.Bath",communalBath);',
           'addButton(2,"Comm.Bath",communalBath).hint("和同伴一起泡 1 小时牛奶浴。恢复 33% 生命值，饱腹度 +50，疲劳 −40。");'),
          ('addButton(4,"Relax",relaxWithMilkWaifu);',
           'addButton(4,"Relax",relaxWithMilkWaifu).hint("休息 1 小时，疲劳 −34。欲望上升，敏感度越高，升幅越大。");'),
          ('+ flags[kFLAGS.MILK_NAME] + ".");', '+ flags[kFLAGS.MILK_NAME] + "。");'),
          ('addButton(3,"Reducto",superReductoUsage);',
           '''addButton(3,"Reducto",superReductoUsage).hint(flags[kFLAGS.MILK_SIZE] == 0
                   ? "第一次用药：缩至 HHH 杯。她将能独自行走，仍可提供牛奶浴。耗时 1 小时。"
                   : "第二次用药：缩至 DD 杯。她仍会产奶，但将不再提供牛奶浴。耗时 1 小时。");'''),
          ('addButton(5, "Farm Work", sendToFarm);',
           'addButton(5, "Farm Work", sendToFarm).hint("让她去湖边的农场帮忙，提高产奶量。");'))
    # The same three status slots are replenished by PlayerEvents and
    # decremented by the respective inventory.takeItem callbacks.
    barrels = [('Goblin Ale', 'GoblinAle', 'GOB_ALE'), ('Lust Draft', 'LustDraft', 'L_DRAFT'),
               ('Ovi Elixir', 'OviElixir', 'OVIELIX')]
    patch('classes/Scenes/NPCs/MitziFollower.as',
          ('addButton(1, "Barrels", MitziDaughtersBarrels);',
           'addButton(1, "Barrels", MitziDaughtersBarrels).hint("每天随机补充一种：哥布林麦酒、催情饮剂或催卵灵药，每次 5 份。");'),
          *((f'addButton({i}, "{label}", MitziDaughtersBarrels{action});',
             f'''addButton({i}, "{label}", MitziDaughtersBarrels{action})
            .hint("木桶里还有 " + player.statusEffectv{i+1}(StatusEffects.MitziDaughtersBarrels)
                + " 份。点击取出 1 份。\\n" + consumables.{item}.description, Han.tr(consumables.{item}.longName, "item"));''')
            for i, (label, action, item) in enumerate(barrels)))
    patch('classes/Scenes/NPCs/MagnoliaFollower.as',
          ('addButton(1, "Water It", waterIt);',
           'addButton(1, "Water It", waterIt).hint("到小溪边打水。耗时 1 小时，增加 50 点疲劳。");'),
          ('addButton(2, "Use SFIB", useSouforceInfusedBlood);',
           'addButton(2, "Use SFIB", useSouforceInfusedBlood).hint("耗时 1 小时，消耗 150 点生命值和 50 点魂力。生长进度为普通浇水的 4 倍。");'))
    patch('classes/Scenes/NPCs/SiegweirdFollower.as',
          (', siegweirdAdvancedStudy_0);',
           ', siegweirdAdvancedStudy_0).hint(player.cor > 0 ? "腐化值须为 0 才能开始进阶课程。" : "了解制作圣徽所需的材料。耗时 5 分钟。");'),
          (', siegweirdAdvancedStudy_1_choose);',
           ', siegweirdAdvancedStudy_1_choose).hint("选择制作圣徽的材料：神圣树皮板或纯净珍珠。两种做法都要用掉完美钻石和银锭各 1 份。");'),
          ('"You don\'t have any.", player.hasItem(useables.DBAPLAT, 1));',
           '"You don\'t have any.", player.hasItem(useables.DBAPLAT, 1), "交出神圣树皮板、完美钻石和银锭各 1 份。耗时 5 分钟。");'),
          ('"You don\'t have any.", player.hasItem(consumables.P_PEARL, 1));',
           '"You don\'t have any.", player.hasItem(consumables.P_PEARL, 1), "交出纯净珍珠、完美钻石和银锭各 1 份。耗时 5 分钟。");'),
          # The daily tick advances the knight from 7 (or 9 after purification) to 10.
          ('(It may take around three days)");',
           '(It may take around three days)" + (10 - flags[kFLAGS.SIEGWEIRD_FOLLOWER]) + "（每天午夜减 1）。");'),
          (', siegweirdAdvancedStudy_2);',
           ', siegweirdAdvancedStudy_2).hint("领取圣徽，耗时 5 分钟。");'),
          (', siegweirdAdvancedStudy_3);',
           ', siegweirdAdvancedStudy_3).hint((SceneLib.alvinaFollower.AlvinaPurified ? "" : "交出 Alvina 的破碎命匣，") + "领取《流星雨》法术典籍。耗时 5 分钟。");'),
          ('+ Math.round(soupRecovery() * 100) + "%."', '+ Math.round(soupRecovery() * 100) + "%。"'),
          ('addButton(5, "Soup", siegweirdCampSoup);',
           '''addButton(5, "Soup", siegweirdCampSoup).hint(player.hasStatusEffect(StatusEffects.SiegweirdSoup)
                ? "每天可喝一碗，耗时 15 分钟。补充饱腹度，恢复生命并减轻疲劳。"
                : "听 Siegweird 介绍他的汤和可以添加的食材。");'''),
          ('addButton(9, "Add an ingredient", addIngredientMenu);',
           'addButton(9, "Add an ingredient", addIngredientMenu).hint("每加一种新食材，汤的恢复比例就提高 5 个百分点，最高 80%。");'),
          ('addButton(bnum, item.shortName, addSomething, item, effect, val);',
           r'''addButton(bnum, item.shortName, addSomething, item, effect, val)
                .hint("消耗 1 件，耗时 5 分钟。恢复比例：" + Math.round(soupRecovery() * 100)
                    + "% → " + (Math.round(soupRecovery() * 100) + 5) + "%。\n" + item.description, Han.tr(item.longName,"item"));'''),
          ('''addButtonDisabled(bnum, item.shortName, "You don't have this!");''',
           r'''addButtonDisabled(bnum, item.shortName, "You don't have this!" + "\n" + item.description, Han.tr(item.longName,"item"));'''),
          ('addButton(10, "Study", siegweirdCampStudy);',
           '''addButton(10, "Study", siegweirdCampStudy)
                .hint("基础课程要求腐化值不超过 30。每次练习耗时 6 小时，会让你筋疲力尽。"
                    + (flags[kFLAGS.SIEGWEIRD_FOLLOWER] == 5 ? "下一阶段需要智力超过 50。"
                       : flags[kFLAGS.SIEGWEIRD_FOLLOWER] == 6 ? "结业需要智力超过 70。" : ""));'''))
