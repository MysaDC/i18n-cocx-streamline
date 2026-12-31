"""NPC service labels and quotes. Preserve all recipe IDs and companion state."""


def joy_gifts(patch):
    # In both appearances the third size has a separate singular/plural
    # selector. Keep its number and unit together when changing unit systems.
    for name, prefix in (('JojoScene', 'joyScene.'), ('JoyScene', '')):
        size = prefix + 'joyBallSize()'
        patch('classes/Scenes/NPCs/' + name + '.as',
              (f'{size} + " " + ({size} == 1 ? "inch" : "inches")', 'Han.dimension(' + size + ')'))

    # Several gifts have different effects on Joy than when the player uses
    # the same item. Her normal and purified drinks share a button position.
    hints = {
        'giveJoyAScholarsTea': '"喝掉 1 杯学者茶。Joy 的智力：" + flags[kFLAGS.JOY_INTELLIGENCE] + " / 50，本次 +" + (flags[kFLAGS.JOY_INTELLIGENCE] < 40 ? 2 : 1) + "。"',
        'giveJoyAnIncubiDraft, false': '"Joy 只接受纯净淫魔饮剂。这瓶她不会喝，会退还给你。"',
        'giveJoyAnIncubiDraft, true': '''"确认后消耗 1 瓶。" + (!joyHasCock() ? "长出 " + Han.dimension(5.5) + " 的阴茎。"
                : joyCockLength() >= 8.5 ? "长度已达上限，饮用后不再增长。" : "长度增加 " + Han.dimension(1) + "。")''',
        'giveJoyASuccubiMilk, false': '"Joy 只接受纯净魅魔乳。这瓶她不会喝，会退还给你。"',
        'giveJoyASuccubiMilk, true': '''"确认后消耗 1 瓶。" + (flags[kFLAGS.JOY_BREAST_SIZE] >= BreastCup.G ? "胸部已达 G 罩杯上限。" : "胸部增大一级。")
                + (flags[kFLAGS.JOY_VAGINAL_WETNESS] >= 5 ? "湿润度已满。" : "湿润度 +1。")''',
        'giveJoyALactaidYummyMilkTime': '''"消耗 1 瓶，喝下 Joy 的乳汁。恢复 " + ((flags[kFLAGS.JOY_BREAST_SIZE] + 6) * 5)
                + " 点饱腹度与 50 + 生命上限 20% 的生命，疲劳 −40。欲望上升，性欲和腐化值降低。耗时 1 小时。"''',
        'giveJoyAReducto': '"选择缩小部位。涂抹前可预览结果，也可以取消。"',
        'giveJoyADebimbo': '"立即消耗 1 瓶去艳剂，让 Joy 恢复为 Jojo。腐化值 −3。耗时 1 小时。"',
    }
    for large in ('true', 'false'):
        hints['giveJoyAPinkEgg, ' + large] = '"确认后消耗 1 枚蛋，Joy 会失去阴茎。之后仍可用纯净淫魔饮剂恢复。"'
        hints['giveJoyABlueEgg, ' + large] = '"立即消耗 1 枚蛋，使 Joy 的胸部恢复到 DD 罩杯。她只肯吃一次。"'
    patch('classes/Scenes/NPCs/JoyScene.as',
          ('text += " ";', ''),
          *((f', {action});', f', {action}).hint({hint});') for action, hint in hints.items()),
          ('addButton(0, "Breasts", reductoJoysBreasts);',
           '''var oldSize:int = flags[kFLAGS.JOY_BREAST_SIZE];
            var newSize:int = oldSize < BreastCup.DD ? BreastCup.DD : oldSize - 1;
            addButton(0, "Breasts", reductoJoysBreasts)
                .hint("消耗 1 份缩小膏。" + Han.tr(Appearance.breastCup(oldSize)) + " → " + Han.tr(Appearance.breastCup(newSize)) + "。");'''),
          ('addButton(1, "Cock", reductoJoysCock);',
           '''addButton(1, "Cock", reductoJoysCock)
                .hint("消耗 1 份缩小膏。" + (joyCockLength() < 5.5
                    ? "原版会把长度设为 " + Han.dimension(5.5) + "，即使原来没有阴茎。"
                    : "长度由 " + Han.dimension(joyCockLength()) + " 减至 " + Han.dimension(joyCockLength() - 1) + "。"));'''))


def charybdis_training(patch):
    # The instrument caps depend on the player's mutations and training perks.
    instruments = []
    for lesson, stat in (("Percussion Training (train str+)", "str"),
                         ("String Training (train spe+)", "spe"),
                         ("Trumpet Training (train tou+)", "tou")):
        hint = f'.hint("{lesson}")'
        instruments.append((hint, f'.hint("{lesson}" + "耗时 1 小时。每次最多增加 5 点。当前训练值："'
                            f' + player.{stat}Stat.train.value + " / " + player.trainStatCap("{stat}", 100) + "。")'))

    # Keep the disabled text separate: addButtonIfTrue discards the normal
    # tooltip when the affection requirement or the lesson cap blocks study.
    progress = '"已练习 " + CharyVocalTrained + " / 35 次。好感度：" + CharyAffectionMeter + "%。"'
    affection = '"好感度：" + CharyAffectionMeter + "% → " + Math.min(100, CharyAffectionMeter + 5) + "%。"'
    patch('classes/Scenes/NPCs/CharybdisFollower.as', *instruments,
          (', charyJoinCamp);',
           ', charyJoinCamp).hint("邀请 Charybdis 带船入驻营地，获得 1 枚辉光碎片。耗时 3 小时。");'),
          (', charyJamOut);', f', charyJamOut).hint("合奏 1 小时。" + {affection});'),
          ('"Req. 30%+ affection", CharyAffectionMeter >= 30);',
           '"Req. 30%+ affection" + "当前好感度：" + CharyAffectionMeter + "%。", CharyAffectionMeter >= 30, '
           '"选鼓、吉他或小号，分别训练力量、速度或体质。每次 1 小时。");'),
          ('"Req. 50%+ affection (and have less then 35 trainings)", CharyAffectionMeter >= 50 && CharyVocalTrained < 35);',
           f'"Req. 50%+ affection (and have less then 35 trainings)" + {progress}, '
           f'CharyAffectionMeter >= 50 && CharyVocalTrained < 35, {progress}'
           ' + "每次耗时 1 小时。再练 " + (5 - CharyVocalTrained % 5) + " 次可获得下一项特质。");'),
          ('"Req. 60%+ affection", CharyAffectionMeter >= 60);',
           '"Req. 60%+ affection" + "当前好感度：" + CharyAffectionMeter + "%。", '
           f'CharyAffectionMeter >= 60, "出海后可选择钓鱼、游泳或用餐。" + {affection});'),
          (', charyFish);', ', charyFish).hint("随船垂钓，收获 2 至 5 条鲜鱼。");'))


def alvina_lessons(patch):
    # Basic study gates on trained values, not the totals on the stat panel.
    # The ritual consumes the statue's crystal first if the player owns both.
    patch('classes/Scenes/NPCs/AlvinaFollower.as',
          ('public function alvinaCampStudy():void',
           r"""private function alvinaStudyHint():String {
    var stage:int = flags[kFLAGS.ALVINA_FOLLOWER];
    var text:String = "需要持有 50 颗宝石，欲望至少 50。上课不扣宝石，耗时 6 小时。";
    if (stage == 14 || stage == 15) {
        text += "\n" + (stage == 14 ? "下一课要求" : "结业要求") + "：智力和性欲的训练值都要超过 "
            + (stage == 14 ? 50 : 80) + "。当前训练值：智力 " + player.intStat.train.value + "，性欲 " + player.libStat.train.value + "。";
    }
    if (stage == 15 && player.gems >= 50 && player.lust >= 50 && (player.intStat.train.value <= 80 || player.libStat.train.value <= 80))
        text += "现在上课会退回上一阶段。";
    return text;
}

private function alvinaRitualHint(custom:Boolean):String {
    var crystal:String = player.hasKeyItem("Stone Statue Lethicite") >= 0 ? "石像魂晶 1 枚" : "Marae 的魂晶 1 份";
    return "立即消耗无瑕紫晶项链 1 条、催情饮剂 5 瓶、灵魂宝石 5 颗和" + crystal
        + "。耗时 6 小时，获得「命匣」，腐化值不足 100 时升至 100。"
        + (custom ? "\n自创仪式还会让你变成巫妖，改变外貌，并移除部分内在突变。" : "");
}

private function alvinaAdvancedHint():String {
    if (!player.hasStatusEffect(StatusEffects.AlvinaTraining2))
        return player.cor >= 50 ? "开始进阶课程，耗时 6 小时。" : "开始进阶课程需要腐化值至少达到 50。";
    var stage:int = player.statusEffectv1(StatusEffects.AlvinaTraining2);
    if (stage == 0) return "腐化值达到 100 后，向 Alvina 请教下一步。耗时 5 分钟。";
    if (stage == 1) return "需要魔鬼、恶魔或小恶魔达到 1 阶。后两种形态还须有性别。耗时 5 分钟。";
    if (stage == 2) return alvinaRitualHint(false);
    return "交出 Siegweird 的圣徽，领取「极夜」法术卷轴。耗时 5 分钟。";
}

public function alvinaCampStudy():void"""),
          (', alvinaCampStudy);', ', alvinaCampStudy).hint(alvinaStudyHint());'),
          (', alvinaCampAdvancedStudy);', ', alvinaCampAdvancedStudy).hint(alvinaAdvancedHint());'),
          (', alvinaCampTryACustomRitual);', ', alvinaCampTryACustomRitual).hint(alvinaRitualHint(true));'),
          ('very powerful Lethicite before you can progress.");',
           r"""very powerful Lethicite before you can progress."
                + "\n现有：无瑕紫晶项链 " + player.itemCount(useables.AMETIST) + " / 1，催情饮剂 "
                + player.itemCount(consumables.L_DRAFT) + " / 5，灵魂宝石 " + player.itemCount(useables.SOULGEM) + " / 5。"
                + (player.hasKeyItem("Stone Statue Lethicite") >= 0 ? "已有石像魂晶。"
                    : player.hasKeyItem("Marae's Lethicite") >= 0 && player.keyItemvX("Marae's Lethicite", 1) > 0 ? "已有 Marae 的魂晶。"
                    : "还缺石像魂晶或 Marae 的魂晶。"));"""),
          ('addButton(2, "Infernal Oil", alvinaPureInfernalOil)',
           """addButton(2, AlvinaInfernalOilAsked ? "领取药剂" : "Infernal Oil", alvinaPureInfernalOil)
            .hint(AlvinaInfernalOilAsked ? "领取 1 瓶贤者药剂，耗时 15 分钟。"
                : "交给 Alvina 一瓶地狱酒，耗时 15 分钟。下次早上 6 点后可领取贤者药剂。")"""))


def arian_lessons(patch):
    # The lesson limit resets at midnight. A visit after the fourth lesson
    # still advances the clock, but cannot grant another spell.
    patch('classes/Scenes/NPCs/ArianScene.as',
          ('private function arianMagicLessons():void {',
           r"""private function arianLessonHint():String {
    var lessons:int = flags[kFLAGS.ARIAN_LESSONS];
    if (lessons >= 4) return "今天已上完 4 堂课。明天再来吧。现在请教仍会耗时 1 小时。";
    var text:String = "今天已上 " + lessons + " / 4 堂课。每堂课 1 小时。\n";
    if (player.inte < 25) return text + "学习魔法基础。智力达到 25 后可学「武器充能」。";
    if (!player.hasStatusEffect(StatusEffects.KnowsCharge)) return text + "本课可学会「武器充能」。";
    if (player.inte < 50) return text + "继续练习魔力引导。智力达到 50 后可学「致盲」。";
    if (!player.hasStatusEffect(StatusEffects.KnowsBlind)) return text + "本课可学会「致盲」。";
    if (player.inte < 75) return text + "继续练习造物术。智力达到 75 后可学「白焰」。";
    if (!player.hasStatusEffect(StatusEffects.KnowsWhitefire)) return text + "本课可学会「白焰」。";
    return text + "已学会全部三种法术。仍可上课锻炼智力。";
}

private function arianMagicLessons():void {"""),
          (',arianMagicLessons);', ',arianMagicLessons).hint(arianLessonHint());'),
          (',treatCorruption);',
           ',treatCorruption).hint(flags[kFLAGS.ARIAN_TREATMENT] == 1 ? "今天已经治疗过了，明天再来吧。" : "每天一次，腐化值 −1，疲劳 +20。耗时 1 小时。");'),
          ('"Arian is too weak")', '"Arian is too weak" + "健康值需达到 75，当前为 " + arianHealth() + "。")'),
          ('addButton(6, "Cursed Item", removeCursedItem)',
           'var wornCurses:Array = player.equippedKnownCursedItems();\n\t\taddButton(6, "Cursed Item", removeCursedItem)'),
          ('your cursed item. Costs 500 gems. ")',
           'your cursed item. Costs 500 gems. " + (wornCurses.length ? "将直接卸下：" + Han.itemLabel(wornCurses[0]) + "。装备本身仍有诅咒。" : ""))'),
          ('.disableIf(player.equippedKnownCursedItems().length == 0,', '.disableIf(wornCurses.length == 0,'),
          (',imbueTalisman);', ',imbueTalisman).hint("查看护符附魔配方。材料齐备的法术才会出现在下方。");'),
          *((f'arianSpellPlace,"{spell} Spell");',
             f'arianSpellPlace,"{spell} Spell").hint("消耗{items}，耗时 1 小时。");')
            for spell, items in (("Shielding", "甲壳片 ×2、坚韧蛛丝 ×1"),
                                 ("Immolation", "哥布林麦酒 ×2、粉蛛丝 ×1"),
                                 ("Ice Prison", "冰锥 ×2、麻痹跳糖 ×1"))))


def chichi_lessons(patch):
    # Lesson 6 changes the routine. The following five sessions cost half
    # of max HP, regardless of which attribute the character can train.
    manuals = ('IceFist', 'FirePunch', 'SoulFist', 'HurricaneDance', 'EarthStance', 'PunishingKick')
    patch('classes/Scenes/NPCs/ChiChiFollower.as',
          ('public function TrainingSoulArtsWithChiChi():void {',
           r'''private function chiChiTrainingHint():String {
    if (flags[kFLAGS.CHI_CHI_DAILY_TRAINING] >= 1) return "今天已经练过，明天再来吧。";
    var stage:int = flags[kFLAGS.CHI_CHI_SAM_TRAINING];
    if (stage == 12)
        return ArenaDecline == 2 ? "进入最后一课，听听 Chi Chi 的打算。" : "进入最后一课。确认准备就绪后，要和师父过招。";
    if (stage >= 6 && stage < 12) {
        var loss:Number = Math.round(player.maxHP() * 0.5);
        var trained:String = player.hasPerk(PerkLib.IcyFlesh) ? "智力"
            : player.hasPerk(PerkLib.HaltedVitals) ? "性欲" : "体质";
        return "苦练 4 小时，" + trained + "训练值最多增加 5 点。再练 " + Math.max(1, 11 - stage)
            + " 次可完成「超越极限」的修行。\n消耗 " + loss + " 点生命值（生命上限的 50%）。当前生命值：" + Math.round(player.HP) + "。";
    }
    return "训练 4 小时，力量、速度两项训练值最多各加 5 点。"
        + (stage <= 5 && !player.hasPerk(PerkLib.MightyFist) ? "再练 " + (6 - stage) + " 次可获得「强力拳击」。" : "");
}

private function chiChiManualHint(known:Boolean):String {
    if (known) return "已经学会这一招了。";
    var stones:Number = flags[kFLAGS.SPIRIT_STONES];
    var cost:String = "学这一招需 4 小时，消耗 5 块灵石。现有 " + stones + " 块。";
    if (stones >= 5) return cost;
    return cost + (flags[kFLAGS.CHI_CHI_FOLLOWER] < 4 ? "先备足灵石再来吧。" : "灵石不足也能学，但仍会扣款。");
}

public function TrainingSoulArtsWithChiChi():void {'''),
          ('"Yes", TrainingSoulArtsWithChiChi);', '"开始训练", TrainingSoulArtsWithChiChi).hint(chiChiTrainingHint());'),
          ('"No", NotReadyForTheTraining);', '"回营休息", NotReadyForTheTraining).hint("推迟训练，1 小时后回到营地。");'),
          ('"Shop", SoulskilsManualsShop);', '"学习招式", SoulskilsManualsShop).hint("挑选一门武技。每招耗时 4 小时，消耗 5 块灵石。");'),
          ('"No", NotReadyForTheFinalTraining);', '"再等等", NotReadyForTheFinalTraining);'),
          ('"Yes", VeryReadyForTheFinalTraining);', '"准备好了", VeryReadyForTheFinalTraining).hint("开始和 Chi Chi 对战。");'),
          *((f', SoulskilsManualsShop{skill});',
             f', SoulskilsManualsShop{skill}).hint(chiChiManualHint(player.hasStatusEffect(StatusEffects.Knows{skill})));')
            for skill in manuals))


def apply(c, patch, addhan, *, extras=True):
    joy_gifts(patch)
    alvina_lessons(patch)
    arian_lessons(patch)
    charybdis_training(patch)
    chichi_lessons(patch)
    # The smith starts work immediately on some selections. Quote inputs
    # before the click; leave each recipe and its inventory callback intact.
    quotes = {
        'GreenGelArmor': '消耗 5 份绿凝胶，直接制作凝胶铠甲。',
        'RedGelArmor': '消耗 5 份红凝胶，直接制作赤红凝胶铠甲。',
        'ChitinItems': '消耗 5 块甲壳片，直接制作护甲。',
        'SpiderSilkItems': '每件需 500 颗宝石。护甲或长袍用 5 份坚韧蛛丝，内衣用 2 份。',
        'DragonscaleItems': '护甲或长袍用 5 片龙鳞，内衣用 2 片。',
        'EbonbloomItems': '护甲或外衣用 8 朵乌花，内衣用 3 朵。改制异端服会消耗原衣，另需持有黑魔导师的魔典。',
        'YggdrasilItems': '消耗 1 根世界树枝，任选巨剑、剑、弓或法杖。',
        'ThePhalluspear': '消耗致命长矛、5 瓶催情饮剂、1 份坚韧蛛丝和 3 块金属片，耗时 1 小时。',
        'DivineBarkArmor': '消耗 1 份神圣树皮板，耗时 1 小时。',
        'TentacledBarkArmor': '消耗 1 份触手树皮板，耗时 1 小时。',
        'Puritas': '消耗巫师法杖和 1 份神圣树皮板，耗时 1 小时。',
        'Depravito': '消耗巫师法杖和 1 份触手树皮板，耗时 1 小时。',
        'PuritasAscensus': '消耗「纯洁」和 1 份触手树皮板，耗时 4 小时。',
        'DepravitoAscensus': '消耗「堕落」和 1 份神圣树皮板，耗时 4 小时。',
    }
    hints = [(f', KonstantinCrafting{recipe});', f', KonstantinCrafting{recipe}).hint("{hint}");')
             for recipe, hint in quotes.items()]
    for i, material in enumerate(('铁矿石', '月长石', '天金', '乌金锭'), 1):
        hints.append((f', KonstantinCraftinArrowItems, {i});',
                      f', KonstantinCraftinArrowItems, {i}).hint("消耗 1 份{material}，制作 100 枚箭头，耗时 1 小时。");'))
    # Single batches go through takeItem; five at a time go straight into the bag.
    for recipe, note in (
        ('"copper and tin", 1', '铜矿石、锡矿石各 1 块，炼成 1 根青铜条。'),
        ('"copper and tin", 2, true', '铜矿石、锡矿石各 5 块，炼成 5 根青铜条，直接存入矿石袋。'),
        ('"ebonbloom", 3', '用 1 朵乌花炼成 1 块乌金锭。'),
        ('"ebonbloom", 4, true', '用 5 朵乌花炼成 5 块乌金锭，直接存入矿石袋。'),
    ):
        action = f', KonstantinSmeltingMenuProcess, {recipe})'
        hints.append((action + ';', action + f'.hint("{note}耗时 1 小时。");'))
    patch('classes/Scenes/NPCs/Konstantin.as', *hints,
          ('+atype+', '+(arrowsType == 1 ? "铁" : arrowsType == 2 ? "月长石" : arrowsType == 3 ? "天金" : "乌花")+'),
          ('freshly smelted "+material+"."', 'freshly smelted "+(craft <= 2 ? "青铜条" : "乌金锭")+(amount ? " ×5。" : "。")'),
          ('+material+', '+(material == "copper and tin" ? "铜矿和锡矿" : "乌花")+'))

    # These state labels never pass through individual button lookups. Leave
    # status-effect checks alone; the local string is only a button caption.
    patch('classes/Scenes/NPCs/JojoScene.as',
          ('"You can hear Ember cleaning" + emberScene.emberMF("his", "her") + "scales."',
           '"You can hear Ember cleaning" + "自己的" + "scales."'),
          (r'outputText(item.longName +"\n");', r'outputText(Han.tr(item.longName,"item") + "\n");'),
          ('addButton(button++, item.shortName, jojoDevilPurificationScene, item);',
           '''addButton(button++, Han.tr(item.shortName,"item"), jojoDevilPurificationScene, item)
                .hint("仪式会消耗这件传说物品，腐化值降低 50。耗时 4 小时。", Han.tr(item.longName,"item"));'''),
          (r'''outputText("You ask " + (flags[kFLAGS.JOJO_BIMBO_STATE] !=5? "Joy": flags[kFLAGS.JOJO_BIMBO_STATE] ==4? "Jojo":"") + " what " + (flags[kFLAGS.JOJO_BIMBO_STATE] !=5? "She": flags[kFLAGS.JOJO_BIMBO_STATE] ==4? "he":"") + " thinks of their time as a " + (flags[kFLAGS.JOJO_BIMBO_STATE] !=4? "man": flags[kFLAGS.JOJO_BIMBO_STATE] ==5? "woman":"") + ". \n\n");''',
           r'''outputText(flags[kFLAGS.JOJO_BIMBO_STATE] == 4
            ? "你问 Jojo，回想起当女人的那段日子，他有什么感受。\n\n"
            : "你问 Joy，回想起当男人的那段日子，她有什么感受。\n\n");'''),
          ('"Req. a cock fitting "+capacity+" capacity."', '"需要一根能适应容量 " + capacity + " 的阴茎。"'),
          ('jojoDefense:String = "N.Watch:"', 'jojoDefense:String = "守夜："'),
          ('jojoDefense += "On"', 'jojoDefense += "开"'),
          ('jojoDefense += "Off"', 'jojoDefense += "关"'),
          ('"Ask him about the village" +(flags[kFLAGS.JOJO_BIMBO_STATE] == 4?"He":"She") +" was raised in."',
           '"问问儿时生活的村子。"'),
          ('"Ask " +(flags[kFLAGS.JOJO_BIMBO_STATE] == 4?"Him":"Her") +" about how and why " +(flags[kFLAGS.JOJO_BIMBO_STATE] == 4?"Joy":"Jojo") +" became a monk."',
           '"问问当初为何出家，又是怎样成为武僧的。"'),
          ('"Ask " +(flags[kFLAGS.JOJO_BIMBO_STATE] == 4?"Joy":"Jojo") +" about the demise of the monks."',
           '"问起武僧们的覆灭。"'),
          ('"Ask " +(flags[kFLAGS.JOJO_BIMBO_STATE] == 4?"Him":"Her") +" about how he ended up in the forest."',
           '"问问当初是如何来到森林的。"'))

    if extras:
          # Training and the ship quest both open this menu directly.
          # If neither follow-up is available, explain why and offer the
          # same exit as the cove instead of opening an empty button bar.
        patch('classes/Scenes/NPCs/CharybdisFollower.as',
              ('addButton(2, "TentFun", CharyTentFun);',
               '''addButton(2, "TentFun", CharyTentFun).disableIf(!player.hasCock() && !player.hasVagina(), "需要有阴茎或阴道。");
        if (!player.hasCock() && !player.hasVagina()) addButton(14, "离开", explorer.done);'''))
        # Keep Ride Holli in its own slot when the duel is disabled.
        patch('classes/Scenes/NPCs/HolliPureScene.as',
              ('addButtonDisabled(2, "TentacleDuel",', 'addButtonDisabled(3, "TentacleDuel",'))
    patch('classes/Scenes/NPCs/CharybdisFollower.as',
          ('addButton(3, "Attack!", charyFirstFight);',
           'addButton(3, "Attack!", charyFirstFight).hint("向 Charybdis 发起攻击。若战败时腐化值高于 80，你会死亡，游戏结束。");'),
          ('addButton(5, "Skulls", charyGiveSkulls);',
           'addButton(5, "Skulls", charyGiveSkulls).hint("交出 1 颗恶魔头骨，获得 " + '
           '(CharySeenSkulls2 ? 100 : 60) + " 颗宝石。已交付 " + CharyGivenSkulls + " 颗头骨。");'))

    for scene in ('HolliScene', 'HolliPureScene'):
        extra = "腐化 +1。" if scene == 'HolliScene' else ""
        sap = "腐化 +1" if scene == 'HolliScene' else "腐化 −1"
        guard = 'askBrokenHolliToGuard' if scene == 'HolliScene' else 'askHolliToGuard'
        patch(f'classes/Scenes/NPCs/{scene}.as',
              (f', {guard});',
               f', {guard}).hint(flags[kFLAGS.HOLLI_DEFENSE_ON] == 1 ? '
               '"Holli 正在守夜。可以请她休息。" : "Holli 目前不守夜。可以请她看守营地。");'),
              ('Num2Text(flags[kFLAGS.HOLLI_FRUIT])', 'String(flags[kFLAGS.HOLLI_FRUIT])'),
              ('"Drink Sap", haveAMapleSyrupSnack);',
               '"Drink Sap", haveAMapleSyrupSnack).hint("疲劳 −100，饱腹度 +20，欲望 +15，性欲 +0.5，敏感度 +1，' + sap + '。耗时 1 小时。");'),
              ('"Mara Fruit", getMaraFruit)',
               '"Mara Fruit", getMaraFruit).hint("每天可领 1 颗玛拉果。领取时即用掉今天的次数。")'),
              ('"Eat A Fruit", eatHolliFruit)',
               '"Eat A Fruit", eatHolliFruit).hint("摘下并吃掉 1 枚果实，饱腹度 +25。' + extra +
               '力量、体质不足 50 的各 +1。有非触手型阴茎时，50% 概率将其中一根变为触手型。耗时 1 小时。")'))
    patch('classes/Scenes/NPCs/HolliScene.as',
          ('if (player.isLiliraune()) outputText("s");', 'if (player.isLiliraune()) outputText("们");'),
          ('.disableIf(flags[kFLAGS.HOLLI_FRUIT] == 0);',
           '.disableIf(flags[kFLAGS.HOLLI_FRUIT] == 0, "树上还没有成熟的果实。");'),
          ('.disableIf(flags[kFLAGS.DAILY_MARA_FRUIT_COUNTER] > 0);',
           '.disableIf(flags[kFLAGS.DAILY_MARA_FRUIT_COUNTER] > 0, "今天已经领过玛拉果了。");'),
          ('num2Text(Math.round(player.biggestCockLength()))', 'Han.dimension(Math.round(player.biggestCockLength()))'),
          ('if(player.biggestTitSize() >= 1) outputText("s");',
           'if(player.biggestTitSize() >= 1) outputText("双乳上");'),
          ('if(player.cockTotal() > 1) outputText("s");\n\toutputText(" drooling aftershocks',
           'outputText(" drooling aftershocks'),
          ('addButton(2,"Assert Self",domUpSomeHolli);',
           '''var presence:Number = player.level + player.tallness / 12
                + (player.horns.count > 0 ? 3 : 0) + (player.cor > 66 ? 2 : 0);
        addButton(2,"Assert Self",domUpSomeHolli)
            .hint("威慑：" + (Math.floor(presence * 100) / 100) + " / 20。达到 20 可让 Holli 服从你。等级、身高、头角和腐化程度都会影响威慑。");'''),
          ('"Call Jojo",callDatJojo);',
           '"Call Jojo",callDatJojo).hint("消耗 Jojo 的护符，请他纵火抑制 Holli 再生。战斗胜利后需要 3 小时烧毁树干。");'),
          ('"CutHerDown",cutHerDown);',
           '"CutHerDown",cutHerDown).hint("独自迎战 Holli。胜利后需要 7 小时砍倒大树。");'))

    patch('classes/Scenes/NPCs/EmberScene.as',
          ('bloodForTheBloodGod).hint("Ask Ember if [ember ey]\'s willing to give you some of [ember eir] blood to gain powers.");',
           r'''bloodForTheBloodGod).hint("Ask Ember if [ember ey]'s willing to give you some of [ember eir] blood to gain powers."
            + (flags[kFLAGS.DRANK_EMBER_BLOOD_TODAY] == 1 && !debug ? "\n今天已经喝过了。"
                : flags[kFLAGS.EMBER_AFFECTION] <= 25 ? "\n好感度须高于 25，当前为 " + flags[kFLAGS.EMBER_AFFECTION] + "。"
                : "\n力量、体质、速度或智力随机一项 +1。选择「继续喝」还可能引发变异。"));'''),
          ('''outputText("your " + num2Text(player.cockTotal()) + " stiff as iron");
            if (player.hasVagina()) outputText(" and ");''',
           '''outputText("你的 " + player.cockTotal() + " stiff as iron");
            if (player.hasVagina()) outputText("，");'''),
          ('"your " + vaginaDescript() + " slick and wet with moisture, ready to fuck"',
           '"你的" + vaginaDescript() + " slick and wet with moisture, ready to fuck"'),
          ('num2Text(flags[kFLAGS.EMBER_EGGS])', 'String(flags[kFLAGS.EMBER_EGGS])'),
          ('num2Text(timeQ)', 'String(timeQ)'),
          ('+ emberMF("-boy", "-girl") + ".");', '+ emberMF("-boy", "-girl") + "。");'),
          ('private function eggDescribe():void {\n        var genderColor:Array = ["white", "blue", "pink", "lavender"];',
           'private static const genderColor:Array = ["白", "蓝", "粉红", "淡紫"];\n\n    private function eggDescribe():void {'),
          (r'''outputText("Ember is a 7' 3</i>\" tall ");''',
           'outputText("Ember 是一位身高约 " + Measurements.footInchOrMetres(87) + " 的");'),
          ('outputText(" dragon-" + emberMF("boy", "girl") + ', 'outputText("龙人" + '),
          ('for each (var itemFun:Array in itemFuns)\n            addButton(btn++, itemFun[0].shortName, itemFun[1])',
           r'''outputText("\n\n喂养次数：" + flags[kFLAGS.EMBER_EGG_FLUID_COUNT] + "（至少 5 次）"
                + "　蛋壳：" + genderColor[flags[kFLAGS.EMBER_GENDER]] + "色\n");
        for each (var itemFun:Array in itemFuns)
            addButton(btn++, Han.tr(itemFun[0].shortName,"item"), itemFun[1])
                .hint("消耗 1 份，喂养次数 +1。\n" + eggEffect(itemFun[0]), Han.tr(itemFun[0].longName,"item"))'''),
          ('private function eggMenu():void {',
           '''private function eggEffect(item:ItemType):String {
        if (item == consumables.EXTSERM) return "蛋壳会出现虎斑纹，再用一次，花纹会变得更密。";
        if (item == consumables.OVIELIX) return "蛋壳上会出现绿色斑点。";
        if (item == consumables.LACTAID) return "蛋壳上会浮现黄色脉纹。";
        var blue:Boolean = item == consumables.INCUBID || item == consumables.P_DRAFT;
        var purple:Boolean = flags[kFLAGS.EMBER_GENDER] == (blue ? 2 : 1);
        return "使用后蛋壳呈" + (purple ? "淡紫" : blue ? "蓝" : "粉红") + "色。";
    }

    private function eggMenu():void {'''))

    # Only the text next to the barrel is localized; the weapon flag is
    # an inventory ID and is also used when taking the item back.
    patch('classes/Scenes/NPCs/KidAScene.as',
          ('weaponT:String = "Give Weapon"', 'weaponT:String = "交给武器"'),
          ('weaponT = "Take Weapon"', 'weaponT = "取回武器"'),
          ('ItemType.lookupItem(flags[kFLAGS.ANEMONE_WEAPON_ID]).longName',
           'Han.tr(ItemType.lookupItem(flags[kFLAGS.ANEMONE_WEAPON_ID]).longName,"item")'),
          ('outputText(itype.longName + ".");', 'outputText(Han.tr(itype.longName,"item") + "。");'))

    patch('classes/Scenes/NPCs/EtnaDaughterScene.as',
          ('return player.mf("Daddy","Mom");', 'return player.mf("爸爸","妈妈");'))

    # In v3 Electra can increment an existing shard record but cannot create
    # the first one. Match the reward text to the actual inventory operation.
    patch('classes/Scenes/NPCs/ElectraFollower.as',
          ('outputText("<b>Before setting in, as if remembering something, Electra',
           'if (player.hasKeyItem("Radiant shard") < 0) '
           'outputText("<b>Electra 递给你一块辉光碎片。本版没有为这份赠礼建立新的物品记录，你的碎片数量未增加。</b>");\n'
           '    else outputText("<b>Before setting in, as if remembering something, Electra'),
          ('addButton(1, "Sure", ElectraRecruitingSure);',
           'addButton(1, "Sure", ElectraRecruitingSure).hint(player.hasKeyItem("Radiant shard") < 0 ? '
           '"邀请 Electra 以恋人身份入营。尚无辉光碎片记录，本版无法将她的赠礼计入背包。" : '
           '"邀请 Electra 以恋人身份入营，获得 1 块辉光碎片。");'),
          ('addButton(3, "Nah", ElectraRecruitingNah);',
           'addButton(3, "Nah", ElectraRecruitingNah).hint("拒绝邀请，好感度归零。好感度重新达到 100 后可再次遇到她的告白。");'))

    patch('classes/Scenes/NPCs/EtnaFollower.as',
          ('''outputText("You're under attack by Etna again!");''',
           r'''outputText("You're under attack by Etna again!");
	if (flags[kFLAGS.ETNA_TALKED_ABOUT_HER] == 2)
		outputText("\n\n<b>战败警告：Etna 会削弱你的体质。结算时体质低于 30 有触发坏结局的风险。</b>");'''),
          ('addButton(1, "No", etnaRapeNoCamp);',
           'addButton(1, "No", etnaRapeNoCamp).hint("拒绝入营，好感度降低 30。此后再击败她时，好感度须高于 75 才有机会再次收到请求。");'),
          ('"Break off", breakOffInfidelity);',
           '"Break off", breakOffInfidelity).hint("结束恋爱关系，好感度降低 60，不再同眠。");'),
          ('"You dont have enough cum to satisfy her", player.cumQ() >= 2000);',
           '"You dont have enough cum to satisfy her", player.cumQ() >= 2000, "向 Etna 承诺今后每天由你喂饱她。");'))

    # The same missing-inventory-record case applies to Diva. Distinguish
    # declining once from closing the castle encounter permanently.
    patch('classes/Scenes/NPCs/DivaScene.as',
          ('_sexMenu.add("Moonlight Sonata", moonlightSonata);',
           '''_sexMenu.add("Moonlight Sonata", moonlightSonata)
            .hint("选择阴茎分支时，若没有长度低于 " + Han.dimension(24) + " 的阴茎，Diva 会将尺寸值最小的一根缩短至 " + Han.dimension(18) + "。");'''),
          ('+x1+"].\\n"', '+x1+"]。\\n"'),
          ('start shaking the tent" : "") + ".\\n"', 'start shaking the tent" : "") + "。\\n"'),
          (r'outputText("\n\n<b>Before leaving for your camp, as if remembering something, Diva',
           'if (player.hasKeyItem("Radiant shard") < 0) '
           r'outputText("\n\n<b>Diva 递给你一块辉光碎片。本版没有为这份赠礼建立新的物品记录，你的碎片数量未增加。</b>");'
           '\n            else ' + r'outputText("\n\n<b>Before leaving for your camp, as if remembering something, Diva'),
          ('addButton(0, "Yes", finalChoice, 0);',
           'addButton(0, "一起回营", finalChoice, 0).hint(player.hasKeyItem("Radiant shard") < 0 ? '
           '"接受告白。尚无辉光碎片记录，本版无法将她的赠礼计入背包。" : "接受告白并获得 1 块辉光碎片。");'),
          ('addButton(1, "No", finalChoice, 1);',
           'addButton(1, "以后再说", finalChoice, 1).hint("暂时离开。下次再打赢她，仍可重新选择。");'),
          ('addButton(2, "Never", finalChoice, 2);',
           'addButton(2, "Never", finalChoice, 2).hint("拒绝 Diva 并永久结束这段城堡遭遇。");'))

    # Giving an item here consumes it immediately. These are its effects on
    # Excellia, not the player's item-use effects. Leave the original slots
    # alone: the cure takes precedence over purified La Bova until recovery.
    gifts = {
        'MANUP_B': '"增强她的肌肉。已喝 " + flags[kFLAGS.EXCELLIA_MAN_UP_BEER] + "／4 罐。"',
        'HUMMUS_': '"让牛角和牛尾消失，耳朵恢复人形。之后无法再给她纯净牛化剂。"',
        'P_LBOVA': '(flags[kFLAGS.EXCELLIA_LA_BOVA] == 0 ? "让她长出牛蹄。之后无法再给她鹰嘴豆泥。" : "让她长出牛脸、厚指甲和一身红毛。")',
        'PROBOVA': '(flags[kFLAGS.EXCELLIA_LA_BOVA] == 0 ? "让她长出牛蹄和四个乳头。" : "让她长出牛脸、厚指甲和一身红毛。")',
        'SUCMILK': '["胸部增至 G 罩杯。", "胸部增至 H 罩杯，牛尾变为恶魔尾。", "使牛角变成恶魔角，长出小蝠翼和恶魔长舌。"][flags[kFLAGS.EXCELLIA_HUMMUS_OR_SUCCUBUS_MILK]]',
    }
    gift_hints = []
    for item, effect in gifts.items():
        check = f'.disableIf(!player.hasItem(consumables.{item}), "You don\'t have any!")'
        gift_hints.append((check, f'.hint("消耗 1 份，耗时 1 小时。" + {effect}, Han.tr(consumables.{item}.longName, "item"))'
                           f'\n\t\t\t.disableIf(!player.hasItem(consumables.{item}), "++\\n你没有这种道具。")'))
    horns = '''"A pair of short bovine horns decorated with gold horn rings stick up from her head. They're not as long as minotaur horns but much longer than cow horn. "'''
    patch('classes/Scenes/NPCs/ExcelliaFollower.as', *gift_hints,
          # The same "girl" also names an adult companion in this scene.
          ('StatusEffects.ExcelliaChildbirth) == 1 ? "boy":"girl"',
           'StatusEffects.ExcelliaChildbirth) == 1 ? "boy":"女婴"'),
          ('"him":"her") + ". " + (player.statusEffectv1(StatusEffects.ExcelliaChildbirth)',
           '"him":"her") + "。" + (player.statusEffectv1(StatusEffects.ExcelliaChildbirth)'),
          ('"Up to 3 doses. Giving all 3 will full cure her without need to wait.")',
           '"Up to 3 doses. Giving all 3 will full cure her without need to wait." + "每剂耗时 1 小时。按当前进度，还需 " + Math.ceil((33 - flags[kFLAGS.EXCELLIA_RECRUITED]) / 10) + " 剂。")'),
          (f'humanCow({horns},"")', f'humanCow("",{horns})'),
          ('if (flags[kFLAGS.EXCELLIA_HUMMUS_OR_SUCCUBUS_MILK] == 1) outputText("G");',
           'else if (flags[kFLAGS.EXCELLIA_HUMMUS_OR_SUCCUBUS_MILK] == 1) outputText("G");'),
          ('addButton(1, "Fix Her", ExcelliaPathChoiceFixHer);',
           'addButton(1, "Fix Her", ExcelliaPathChoiceFixHer).hint("花 4 小时帮她安顿下来。她将成为追随者，之后可给她去艳剂，帮助她康复。");'),
          ('addButton(3, "Make Slave", ExcelliaPathChoiceMakeSlave);',
           'addButton(3, "Make Slave", ExcelliaPathChoiceMakeSlave).hint("花 4 小时将她收为奴隶，走上与治疗不同的路线。");'))

    patch('classes/Scenes/NPCs/EcihtelFollower.as',
          ('addButton(3, "Yes", coccoonFoundedCrackYes);',
           'addButton(3, "带回营地", coccoonFoundedCrackYes).hint("让她在营地休养。她会成为追随者，并赠送 1 块辉光碎片。");'))

    # The v3 blood button stays enabled if any of the three checks passes,
    # but the callback still subtracts the full costs. Show the warning on
    # the page itself, including for players without mouse hover.
    patch('classes/Scenes/NPCs/HolliPureScene.as',
          ('"TentacleDuel", SceneLib.holliScene.alrauneExtraSceneWithHollicyntiaTentacleDuel);',
           '"TentacleDuel", SceneLib.holliScene.alrauneExtraSceneWithHollicyntiaTentacleDuel).hint("与 Holli 比试耐力，可能使你怀上花妖。耗时 1 小时。");'),
          ('addButtonDisabled(6,"Eat A Fruit");', 'addButtonDisabled(6,"Eat A Fruit", "树上还没有成熟的果实。");'),
          ('addButtonDisabled(7, "Mara Fruit");', 'addButtonDisabled(7, "Mara Fruit", "今天已经领过玛拉果了。");'),
          ('public function treeMenu():void {\n\tclearOutput();',
           r'''public function treeMenu():void {
    clearOutput();
    var stage:int = flags[kFLAGS.FLOWER_LEVEL];
    if (stage >= 1 && stage <= 3) {
        outputText("生长进度：" + flags[kFLAGS.FUCK_FLOWER_GROWTH_COUNTER] + "/" +
                   (stage == 1 ? 7 : stage == 2 ? 25 : 40) + "\n\n");
        if (stage >= 2 && (player.HP <= 150 || player.soulforce < 50)) {
            outputText("<b>生命值或魂力不足。即使「以血浇灌」仍可点选，也会扣除 150 点生命值和 50 点魂力。</b>\n\n");
        }
    }'''),
          ('"Water It", waterIt).disableIf',
           '"Water It", waterIt).hint("生长进度 +1，疲劳 +50，耗时 1 小时。").disableIf'),
          ('"Use SFIBL", useSouforceInfusedBlood).disableIf',
           '"Use SFIBL", useSouforceInfusedBlood).hint("消耗 150 点生命值和 50 点魂力，生长进度 +4，耗时 1 小时。").disableIf'),
          ('"Use SFIBO", useSouforceInfusedBlood, true).disableIf',
           '"Use SFIBO", useSouforceInfusedBlood, true).hint("消耗 1 瓶魂血，生长进度 +4，耗时 1 小时。").disableIf'),
          ('"Drink Sap", drinkThePlantGirlsSap);',
           '"Drink Sap", drinkThePlantGirlsSap).hint("疲劳 −50，欲望 +15，性欲 +0.5，敏感度 +1，腐化 −1。耗时 1 小时。");'),
          ('"Torch It", torchP3Tree);',
           '"Torch It", torchP3Tree).hint("永久烧毁这棵树。疲劳 +100，耗时 2 小时。");'))

    # Camp checks the same thresholds for both trees, but uprooting them
    # has opposite effects on corruption. These are the actual early choices.
    for scene, callbacks, change in (
        ('HolliPureScene', ('destroyDatTree', 'destroyDatFuckingPlantAtP2'), '+5'),
        ('HolliScene', ('destroyDatFukkinTree', 'destroyDatFukkinTree2', 'destroyDatFuckingPlantAtP2'), '−5'),
    ):
        patch(f'classes/Scenes/NPCs/{scene}.as', *(
            (f', {callback});', f', {callback}).hint("永久除掉植物，腐化 {change}。耗时 1 小时。");')
            for callback in callbacks))

    growth = []
    for stage, threshold in enumerate((7, 25, 40), 1):
        heading = f'public function flowerStage{stage}Menu(output:Boolean = true):void {{\n\tif(output) clearOutput();'
        growth.append((heading, heading + '\n\tif (output && !recalling) '
                       f'outputText("生长进度：" + flags[kFLAGS.FUCK_FLOWER_GROWTH_COUNTER] + "/{threshold}\\n\\n");'))
    patch('classes/Scenes/NPCs/HolliScene.as', *growth,
          ('"Drink Sap", drinkThePlantGirlsSap);',
           '"Drink Sap", drinkThePlantGirlsSap).hint(recalling ? "回忆喝树汁的经历。" : '
           '"疲劳 −50，欲望 +15，性欲 +0.5，敏感度 +1，腐化 +1。耗时 1 小时。");'),
          ('"Torch It", torchP3Tree);',
           '"Torch It", torchP3Tree).hint("永久烧毁这棵树。疲劳 +100，耗时 2 小时。");'))
