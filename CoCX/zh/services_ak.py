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
          ('"Train with Joy and improve your overall strength")',
           '''"Train with Joy and improve your overall strength"
                + "疲劳值不能超过 " + (player.maxOverFatigue() - 40) + "。"
                + (player.lust >= 70 ? "你现在无法集中精神，Joy 会提议改做别的事。"
                    : player.fatigue > player.maxOverFatigue() - 40 ? "现在太累了，先休息吧。" : ""))'''),
          (', trainStrength);',
           ''', trainStrength).hint("练习力量，耗时 1 小时，疲劳 +40。"
                + (player.str > 33 ? "以你现在的力量，欲望还会增加 20 点。" : ""));'''),
          (', trainToughness);', ', trainToughness).hint("练习体质，耗时 1 小时，疲劳 +40。");'),
          (', trainSpeed);',
           ''', trainSpeed).hint("练习速度，耗时 1 小时，疲劳 +40。"
                + (player.spe < 90 ? "速度越低，额外练习的次数越多。每次练习后重新判定。" : ""));'''),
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
          ('addButton(1, "Stay", charyRangedTraining);',
           '''var archery:Number = player.statusEffectv1(StatusEffects.Kelt);
            addButton(1, "练飞刀", charyRangedTraining)
                .hint((player.hasStatusEffect(StatusEffects.Kelt)
                    ? "基础箭术：" + archery + " → " + Math.min(100, archery + 10) + " / 100。"
                    : "尚未开启基础箭术，练飞刀不会增加熟练度。")
                    + (archery > 80 && CharyAffectionMeter > 79 ? "练完后可选择亲密互动。" : "耗时 2 小时。"));'''),
          ('public function charyVocalTraining():void {',
           '''private function nextVoiceLesson():String {
        var perks:Array = ["命令口吻","横膈膜控制","口令战术家","训练军士","看！那是什么？","战友情谊","歌剧操演家"];
        if (CharyVocalTrained >= 35) return "所有课程均已完成。";
        return "每次耗时 1 小时。再练 " + (5 - CharyVocalTrained % 5)
            + " 次可获得「" + perks[int(CharyVocalTrained / 5)] + "」。";
    }

    public function charyVocalTraining():void {'''),
          (', charyJoinCamp);',
           ', charyJoinCamp).hint("邀请 Charybdis 带船入驻营地，获得 1 枚辉光碎片。耗时 3 小时。");'),
          (', charyJamOut);', f', charyJamOut).hint("合奏 1 小时。" + {affection});'),
          ('"Req. 30%+ affection", CharyAffectionMeter >= 30);',
           '"Req. 30%+ affection" + "当前好感度：" + CharyAffectionMeter + "%。", CharyAffectionMeter >= 30, '
           '"选鼓、吉他或小号，分别训练力量、速度或体质。每次 1 小时。");'),
          ('"Req. 50%+ affection (and have less then 35 trainings)", CharyAffectionMeter >= 50 && CharyVocalTrained < 35);',
           f'"Req. 50%+ affection (and have less then 35 trainings)" + {progress}, '
           f'CharyAffectionMeter >= 50 && CharyVocalTrained < 35, {progress}'
           ' + nextVoiceLesson());'),
          ('"Req. 60%+ affection", CharyAffectionMeter >= 60);',
           '"Req. 60%+ affection" + "当前好感度：" + CharyAffectionMeter + "%。", '
           f'CharyAffectionMeter >= 60, "出海后可选择钓鱼、游泳或用餐。" + {affection});'),
          (', charyFish);', ', charyFish).hint("随船垂钓，收获 2 至 5 条鲜鱼。");'))


def alvina_gifts(patch):
    # The flower picker always takes Fafnir Tear first. Other flowers
    # don't count towards the date, and the wand must be collected again.
    patch('classes/Scenes/NPCs/AlvinaFollower.as',
          ('public function alvinaBarGiftOptions():void {',
           r'''private function alvinaGiftHint():String {
        if (FirstDateSuccess) return "再次约会前需要先击败 Lethice。";
        var left:Array = [];
        if (!GaveAlvinaFafnirTear) left.push("Fafnir 之泪");
        if (!GaveAlvinaChocolate) left.push("巧克力盒");
        if (!GaveAlvinaMrPaw) left.push("泰迪熊");
        if (!GaveAlvinaWand) left.push("旧魔杖");
        var text:String = left.length ? "约会前还要送：" + left.join("、") + "。" : "礼物已送齐。";
        if (GaveAlvinaWand && WandCooldown >= 0)
            text += "\n" + (WandCooldown > 0 ? "等到下一个早上 6 点，" : "") + "回酒馆找她取回修好的魔杖。";
        return text;
    }

    public function alvinaBarGiftOptions():void {'''),
          ('"Gift", alvinaBarGiftOptions);', '"Gift", alvinaBarGiftOptions).hint(alvinaGiftHint());'),
          ('when you will see her again.")',
           r'''when you will see her again." + "\n还要等 " + GiftCooldown + " 天，才有机会再见到她。每天早上 6 点减少 1 天。")'''),
          (', alvinaGiveAFlower).disableIf',
           ''', alvinaGiveAFlower).hint(player.hasItem(consumables.F_TEAR)
                ? "优先选中 Fafnir 之泪。确认送出后，Alvina 会离开酒馆 7 天。"
                : "从随身带的花里随机选一朵，送出前可确认。普通花不能代替 Fafnir 之泪。").disableIf'''),
          (', alvinaGiveChocolate).disableIf',
           ', alvinaGiveChocolate).hint("送出 1 盒巧克力。下一个早上 6 点后，Alvina 才会再来酒馆。").disableIf'),
          (', alvinaGiveMrPaw).disableIf',
           ', alvinaGiveMrPaw).hint("送出 1 只泰迪熊，还可以继续送礼。").disableIf'),
          (', alvinaGiveWand).disableIf',
           ', alvinaGiveWand).hint("把旧魔杖交给 Alvina 修理。下一个早上 6 点后可来酒馆取回。").disableIf'))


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


def arian_gifts(patch):
    # Preserve the effect preview when the item is missing. Reducto
    # consumes the dose in the body-part menu, not on the first click.
    hints = {
        'giveIncubusDraftToArian': '"使用 1 份纯净淫魔饮剂，让 Arian 逐步转为男性。"',
        'succubiMilkForArian': '"使用 1 份纯净魅魔乳，让 Arian 逐步转为女性。"',
        'giveArianLactaid': '''flags[kFLAGS.ARIAN_BREASTS] == 0
                ? "Arian 现在胸部平坦，催乳剂不会生效，仍会消耗 1 份。"
                : "消耗 1 份催乳剂，耗时 1 小时。你可恢复 20% 生命、减轻 15 点疲劳并补充饱腹度。"''',
        'giveArianReducto': '"先选择部位，再使用 1 份缩小膏。选部位时无法取消。"',
        'giveArianReptilum': '''"使用 1 份爬虫化剂，耗时 1 小时。"
                + (flags[kFLAGS.ARIAN_COCK_SIZE] > 0 && !flags[kFLAGS.ARIAN_DOUBLE_COCK]
                    ? "Arian 有一半的机会长出第二根阴茎。" : "这次不会改变 Arian 的身体。")''',
        'arianVitalityTincture': '''"使用 1 瓶活力酊剂，耗时 1 小时。健康值：" + arianHealth()
                + " → " + Math.min(100, arianHealth() + 4) + " / 100。"''',
    }
    for index, color in enumerate(('原本的白底棕纹', '蓝绿色', '粉紫色', '彩虹色'), 1):
        hints[f'giveArianScalesDyeVial{index}'] = f'"消耗 1 瓶染剂，耗时 1 小时。鳞片将变成{color}。"'
    patch('classes/Scenes/NPCs/ArianScene.as',
          ('"Give Item",giveArianAnItem);',
           '''"Give Item",giveArianAnItem)
            .hint("Arian 的健康值：" + arianHealth() + " / 100。"
                + (arianHealth() < 10 ? "达到 10 才能服用活力酊剂，达到 20 才能接受其他物品。"
                    : arianHealth() < 20 ? "目前只肯服用活力酊剂。达到 20 后可赠送其他物品。"
                    : "选择要送给 Arian 的物品。"));'''),
          *((f',{action})' if action == 'arianVitalityTincture' else f', {action})',
             f', {action}).hint({hint})') for action, hint in hints.items()),
          (''', "You don't have any.");''', r''', "++\n" + "You don't have any.");'''))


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


def lake_companions(patch):
    # Belisa can be cured directly by Nadia or by returning with
    # Rathazul's potion. The potion alone does not finish the quest.
    patch('classes/Scenes/NPCs/BelisaFollower.as',
          ('"No", secondEncounterNo);', '"No", secondEncounterNo).hint("这次先离开，今后还能再来。");'),
          ('"Never", secondEncounterNever);',
           '"Never", secondEncounterNever).hint("以后不会再遇到 Belisa。");'),
          ('"Nah", secondEncounterNahFight);',
           '"Nah", secondEncounterNahFight).hint("坚持留下。Belisa 会动手赶你走。");'),
          ('"Hang", BelisaHang);',
           '''"Hang", BelisaHang).hint("好感度：" + BelisaAffectionMeter
            + (BelisaAffectionMeter < 20 ? "。达到 20 后她才愿意和你单独相处，现在开口会结束这次会面。"
                : "。可以一起捕鱼、编织、练习魔法或参观她的住处。"));'''),
          ('addButton(1, "Yourself", BelisaTalkYou);',
           r'''outputText("好感度：" + BelisaAffectionMeter + " / 120\n");
        addButton(1, "Yourself", BelisaTalkYou);'''),
          ('"Req. 80+ affection, healing her tooth injury and finding: Farm, Tel\'Adre, He\'Xin\'Dao."',
           '''"还需满足以下条件："
            + (BelisaAffectionMeter < 80 ? "好感度达到 80。" : "")
            + (BelisaQuestComp ? "" : BelisaFollowerStage == 1 ? "选「伤势」给她用药。"
                : BelisaQuestOn ? "请 Nadia 治疗，或找 Rathazul 配药。" : "好感度达到 50 后，询问「伤势」并选择「治疗」。")
            + (player.statusEffectv1(StatusEffects.TelAdre) >= 1 ? "" : "找到特尔阿德雷。")
            + (flags[kFLAGS.HEXINDAO_UNLOCKED] >= 1 ? "" : "解锁河心岛。")
            + (player.hasStatusEffect(StatusEffects.MetWhitney) && player.statusEffectv1(StatusEffects.MetWhitney) > 1
                ? "" : "跟 Whitney 去过农场。")'''),
          ('"ComeW/Me", BelisaComeCamp);',
           '"ComeW/Me", BelisaComeCamp).hint("邀请她作为恋人搬来营地。安顿好她时已是晚上 9 点。");'),
          ('"Injuries", BelisaTalkInjuries);',
           '''"Injuries", BelisaTalkInjuries).hint(BelisaFollowerStage == 1
            ? "用 Rathazul 配好的药水为她治牙。" : "问问她的毒牙是怎么伤的。");'''),
          ('"Heal", BelisaTalkInjuriesHeal);',
           '"Heal", BelisaTalkInjuriesHeal).hint("答应帮她解除诅咒。回营地后，可以找 Nadia 或 Rathazul 帮忙。");'),
          ('"Spar", BelisaHangSpar);',
           '''"Spar", BelisaHangSpar).hint(BelisaAffectionMeter < 30
            ? "好感度达到 30 后她才愿意切磋。现在提出挑战会吓跑她。" : "和 Belisa 切磋一场。");'''),
          ('"Fish", BelisaHangFish);',
           '"Fish", BelisaHangFish).hint("一起潜到湖里捕鱼。可带走 1 条鲜鱼。");'),
          ('"Weaving", BelisaHangWeave);',
           '"Weaving", BelisaHangWeave).hint("学着把蛛丝编成绳子。好感度提高 5 点。");'),
          ('"House", BelisaHangHouse);',
           '"House", BelisaHangHouse).hint("参观她用蛛丝做成的潜水屋。好感度提高 5 点。");'),
          ('"Magic", BelisaHangMagic);',
           '''"Magic", BelisaHangMagic).hint("锻炼智力，好感度提高 5 点。"
            + (!player.hasStatusEffect(StatusEffects.KnowsWhitefire) ? "这次能学会「白焰」。"
                : !player.hasStatusEffect(StatusEffects.KnowsHeal) ? "这次能学会「治疗」。"
                : !player.hasStatusEffect(StatusEffects.KnowsBlind) ? "这次能学会「致盲」。"
                : "三种白魔法你都学会了。"));'''))

    patch('classes/Scenes/NPCs/AyaneFollower.as',
          ('"ToothacheQ", BelisaAyaneTalk);',
           '"ToothacheQ", BelisaAyaneTalk).hint("花 5 分钟询问牙伤。Ayane 能减轻普通诅咒，但治不了 Belisa 的牙。");'),
          ('"Ayane is not yet ready to cure your curses again."',
           '"Ayane is not yet ready to cure your curses again." + "还需 " + flags[kFLAGS.AYANE_CURE_COOLDOWN] + " 小时。"'))

    # The invitation is available at 100 even if the fishery has no
    # workers. Fishing first closes both training buttons for the day.
    patch('classes/Scenes/NPCs/CeaniScene.as',
          ('addButton(0, "Talk", beachInteractionsTalk);',
           '''addButton(0, "Talk", beachInteractionsTalk).hint("好感度：" + flags[kFLAGS.CEANI_AFFECTION]
            + " / 100。达到 100 后可开口邀请她入营。");'''),
          ('"Come2Camp", come2campCeani);',
           '''"Come2Camp", come2campCeani).hint(camp.FisheryWorkersCount() > 0
            ? "邀请 Ceani 搬进营地。渔场每天会优先为她留出 5 条鱼。"
            : "渔场还没人捕鱼，她不会答应。先安排至少 1 名同伴在渔场工作。");'''),
          ('"Spar", sparringWithCeani);',
           '"Spar", sparringWithCeani).hint("和 Ceani 切磋。打完仍可参加今天的捕鱼比赛。");'),
          ('"Fishing Contest", fishingContestWithCeani);',
           '''"Fishing Contest", fishingContestWithCeani).hint("速度 +2。赛后一起吃鱼。"
            + (flags[kFLAGS.CAMP_UPGRADES_SPARING_RING] >= 2 ? "比完今天就不能再找她切磋了。" : ""));'''))


def kindra_archery(patch):
    # Barrage checks proficiency before bowSkill(10), but speed and
    # intelligence after the drills. Attempting the final test with the
    # wrong bow still consumes today's four-hour session.
    patch('classes/Scenes/NPCs/KindraFollower.as',
          ('public function trainingArcheryWithKindra():void {',
           r'''private function kindraLesson():String {
        var skill:Number = player.statusEffectv1(StatusEffects.Kindra);
        var basic:Number = player.statusEffectv1(StatusEffects.Kelt);
        var barrage:Boolean = player.hasStatusEffect(StatusEffects.KnowsBarrage);
        if (skill < 50 && basic < 100) return "\n先把基础箭术练到 100。当前：" + basic + " / 100。";
        var hint:String = flags[kFLAGS.KINDRA_DAILY_TRAINING] < 1 ? "\n今天还可练 1 次。" : "\n今天已经练过了，明天再来。";
        hint += "\n进阶箭术：" + skill + " / 150。";
        if (skill < 50) return hint + "练到 50 后开始练习多靶速射。";
        if (!barrage) return hint + "学会「弹幕」需课前熟练度达到 90，练习后速度达到 150、智力达到 120。"
            + "\n当前速度 " + player.spe + "，智力 " + player.inte + "。";
        if (skill < 100) return hint + "达到 100 后开始连射靶心。";
        if (skill < 140 || flags[kFLAGS.KINDRA_ADV_ARCHERY] < 5)
            return hint + "练到 140，并在连射靶心时达到速度 150、智力 120，才能参加最后的考验。";
        return hint + (player.isArtifactBow() ? "已装备合适的弓，可以学会「侧卷击」。"
            : "先装备引导弓或 Hodr 之弓。用别的弓也会消耗当天的训练机会，但学不会「侧卷击」。");
    }
    public function trainingArcheryWithKindra():void {'''),
          ('trainingArcheryWithKindra).hint("Train your archery skills with her.");',
           'trainingArcheryWithKindra).hint("Train your archery skills with her." + kindraLesson());'))


def evangeline_recovery(patch):
    # Only five purchases are active in v3. Donations remain available
    # after the last one, and always leave at least one gem on the player.
    patch('classes/Scenes/NPCs/EvangelineFollower.as',
          ('"Ask Evangeline about something."',
           '''"Ask Evangeline about something." + "好感度：" + EvangelineAffectionMeter + "%"
            + (flags[kFLAGS.EVANGELINE_LVL_UP] < 5 ? "，当前上限为 40%。" : "。")'''),
          ('addButtonDisabled(1, "???", "???");',
           'addButtonDisabled(1, "???", "先问问她的眼睛。");'),
          ('addButtonDisabled(2, "???", "???");',
           'addButtonDisabled(2, "???", "先和她谈谈恶魔。");'),
          ('addButtonDisabled(3, "???", "???");',
           'addButtonDisabled(3, "???", "先问问她的过去。");'),
          ('"Light", LightSpar);',
           '"Light", LightSpar).hint("好感度提高 3 个百分点，战斗经验减半。首次选择可解锁「赠送宝石」。");'),
          ('"Hard", HardSpar);',
           '"Hard", HardSpar).hint("全力切磋。好感度提高 10 个百分点，战斗经验不打折。");'),
          (r'outputText("\n\nEvangeline gem purse: " + EvangelineGemsPurse + " gems");',
           r'''outputText("\n\nEvangeline gem purse: " + EvangelineGemsPurse + " gems");
    var step:Number = flags[kFLAGS.EVANGELINE_LVL_UP];
    outputText("　你有 " + player.gems + " 颗。赠送后自己至少要留 1 颗。");
    if (step >= 1 && step <= 5) {
        var nextLevel:int = step == 5 ? 24 : step == 4 ? 16 : 3 * (step + 1);
        var price:int = step == 1 ? 150 : step == 2 ? 450 : 800;
        var hours:int = step == 4 ? 12 : step == 3 ? 10 : step == 2 ? 8 : 6;
        outputText("\n第 " + step + " 次采购需 " + price + " 颗宝石，外出 " + hours + " 小时。采购后升至 " + nextLevel + " 级。"
            + (EvangelineGemsPurse < price ? "还差 " + (price - EvangelineGemsPurse) + " 颗。" : "钱已备齐。")
            + (step == 4 && !player.hasStatusEffect(StatusEffects.CampRathazul) ? "还需要 Rathazul 入营。" : ""));
    } else if (step > 5) outputText("\n采购已全部完成。再赠送宝石也不会解锁新的采购。");'''),
          ('if (player.statusEffectv1(StatusEffects.SoulGemCrafting) == 0)  addButton',
           r'''if (player.statusEffectv1(StatusEffects.SoulGemCrafting) > 0)
            outputText("\n\n灵魂宝石还需 " + player.statusEffectv1(StatusEffects.SoulGemCrafting) + " 小时制成。");
        if (player.statusEffectv1(StatusEffects.SoulGemCrafting) == 0)  addButton'''),
          ('"Ask Evangeline for crafting Soul Gem."',
           '''"Ask Evangeline for crafting Soul Gem." + "材料："
            + (player.hasItem(consumables.S_WATER, 1) ? "纯净泉水已备好" : "缺 1 囊纯净泉水")
            + (player.hasItem(consumables.ECTOPLS, 1) ? "，灵质已备好。" : "，缺 1 份灵质。")
            + (player.gems >= 2500 ? "宝石充足。" : "还差 " + (2500 - player.gems) + " 颗宝石。")'''))


def encounter_choices(patch):
    # The same refusal is used at three different corruption thresholds.
    refusal = '"You are not corrupt enough to just attack her out of the blue."'
    patch('classes/Scenes/NPCs/AikoScene.as', *(
        (f'player.cor <= {limit}, {refusal}',
         f'player.cor <= {limit}, {refusal} + "需要超过 {limit}，当前为 " + player.cor + "。"')
        for limit in (40, 60, 75)
    ))

    # A third win triggers an offer on the next encounter, not on this
    # victory screen. Declining leaves the invitation in the shop.
    patch('classes/Scenes/NPCs/DinahFollower.as',
          ('doYesNo(DinahMoveToCamp, DinahMoveDecline);',
           r'''outputText("\n\n这次婉拒，以后还可以在购物时邀请商人搬来营地。");
        doYesNo(DinahMoveToCamp, DinahMoveDecline);'''),
          ('addButton(2, "Shop", DinahShopMainMenu);',
           r'''if (flags[kFLAGS.DINAH_LVL_UP] < 0.5)
        outputText("\n\n已战胜神秘商人 " + flags[kFLAGS.DINAH_DEFEATS_COUNTER] + " 次。"
            + (flags[kFLAGS.DINAH_DEFEATS_COUNTER] >= 3 ? "下次相遇时可以邀请对方入营。"
                : "累计获胜 3 次后，再次相遇时可以邀请对方入营。"));
    addButton(2, "Shop", DinahShopMainMenu);'''),
          ('"Inv2Camp", DinahMoveToCamp);',
           '"Inv2Camp", DinahMoveToCamp).hint("请商人搬到营地，以后可以在「追随者」里找到她。");'),
          # At zero the status still exists. The next hourly tick removes it.
          ('"Gift", recieveGIFTfromDinah)',
           '"Gift", recieveGIFTfromDinah).hint("收下 1 份狐妖赠礼。领过后要等 17～31 小时才能再领。")'),
          ('''"She doesn't have anything for you right now... Come back later!"''',
           '''"She doesn't have anything for you right now... Come back later!"
                + "再等 " + (player.statusEffectv1(StatusEffects.DinahGift) + 1) + " 小时。"'''))

    # Isabella's counter stops at one rather than zero.
    patch('classes/Scenes/NPCs/IsabellaFollowerScene.as',
          ('"Teach Isabella to talk in normal accent."',
           '''"Teach Isabella to talk in normal accent." + "当前进度：" + flags[kFLAGS.ISABELLA_ACCENT_TRAINING_PERCENT] + "%。"
            + (flags[kFLAGS.ISABELLA_ACCENT_TRAINING_COOLDOWN] > 1
                ? "还要等 " + (flags[kFLAGS.ISABELLA_ACCENT_TRAINING_COOLDOWN] - 1) + " 小时。"
                : player.inte < 20 ? "智力低于 20，辅导不会成功。"
                : player.inte < 60 ? "智力越高越容易教会她。达到 60 后每次练习都能进步。" : "这次练习一定会有进展。")'''),
          ('flags[kFLAGS.ISABELLA_ACCENT_TRAINING_COOLDOWN] = 4 + rand(13);',
           r'''flags[kFLAGS.ISABELLA_ACCENT_TRAINING_COOLDOWN] = 4 + rand(13);
    outputText("\n\n口音训练：" + flags[kFLAGS.ISABELLA_ACCENT_TRAINING_PERCENT] + "%。"
        + (flags[kFLAGS.ISABELLA_ACCENT_TRAINING_PERCENT] < 100
            ? "再过 " + (flags[kFLAGS.ISABELLA_ACCENT_TRAINING_COOLDOWN] - 1) + " 小时可以继续练习。" : "训练完成。"));'''))


def minx_shop(patch):
    # The bazaar and camp sell the same bundles. Both the price and the
    # storage check apply to the entire bundle, not just the first piece.
    metals = []
    for qty in (1, 5, 10, 20, 50):
        label = f'"A metal pieces for something really cool. (x{qty})"'
        metals.append((label, label + ' + "仓库还能存 " + Math.max(0, camp.campUpgrades.checkMaterialsCapMetalPieces()'
                       ' - CampStatsAndResources.MetalPieces) + " 片。"'))
    patch('classes/Scenes/NPCs/JinxFollower.as', *metals,
          ('"A power source for devices."',
           '"A power source for devices." + "库存：" + CampStatsAndResources.EnergyCoreResc + " / 200。"'),
          ('"You need to have 10 spirit stones", flags[kFLAGS.SPIRIT_STONES] >= 10);',
           '''"You need to have 10 spirit stones" + "你有 " + flags[kFLAGS.SPIRIT_STONES] + " 块。",
            flags[kFLAGS.SPIRIT_STONES] >= 10, "支付 10 块灵石。Minx 搬来后，可以直接在营地向她买东西。");'''))


def apply(c, patch, addhan, *, extras=True):
    # Mining reports the amount that fits. Camp stone uses a different
    # store; only the five workshop materials share Forgefather.matCap.
    stocks = []
    for material in ('granite', 'ebony', 'alabaster', 'marble', 'sandstone'):
        stocks.extend((
            (f'"<b>(+" + amount + " {material}!"',
             f'"<b>(+" + Math.min(amount, matCap - {material}) + " {material}!"'),
            (fr'"{material.title()}: " + {material} +"\n"',
             fr'"{material.title()}: " + {material} + " / " + matCap + "\n"'),
        ))
    patch('classes/Scenes/NPCs/Forgefather.as', *stocks)
    patch('classes/Scenes/NPCs/HelFollower.as',
          (r'"\n\nYou lost " + gems + " gems in the game!"',
           r'"\n\nYou lost " + (-gems) + " gems in the game!"'),
          ('"Swim in stream with Helia.")',
           '''"Swim in stream with Helia." + (flags[kFLAGS.HEL_CAN_SWIM] == 0
            ? "她还不会游泳，可以先问问她在怕什么。" : "耗时 1 小时。"))'''),
          ('"Push It",pushHelToSwim);', '"Push It",pushHelToSwim).hint("问清她担心什么，再决定要不要教她。");'),
          ('"Teach Her",teachHelToSwim);',
           '"Teach Her",teachHelToSwim).hint("花 1 小时教会 Helia 游泳。以后再选「洗澡」就能一起下水了。");'))
    minx_shop(patch)
    encounter_choices(patch)
    evangeline_recovery(patch)
    kindra_archery(patch)
    lake_companions(patch)
    joy_gifts(patch)
    alvina_gifts(patch)
    arian_gifts(patch)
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
          ('"Armor", meetKonstantinAtForestArmor);',
           '''"Armor", meetKonstantinAtForestArmor)
                .hint("打磨当前护甲，物防和魔防提高 10%。"
                    + (player.hasStatusEffect(StatusEffects.KonstantinArmorPolishing) ? "再次打磨只刷新持续时间。" : ""));'''),
          ('"Weapon", meetKonstantinAtForestWeapon);',
           '''"Weapon", meetKonstantinAtForestWeapon)
                .hint("磨砺当前近战武器，攻击力提高 10%。"
                    + (player.hasStatusEffect(StatusEffects.KonstantinWeaponSharpening) ? "再次磨砺只刷新持续时间。" : ""));'''),
          ('"No", meetKonstantinAtForest2No);',
           '"No", meetKonstantinAtForest2No).hint("这次先告别。下次在林中请他整修装备时，还能再邀请他。");'),
          ('"Yes", meetKonstantinAtForest2Yes);',
           '"Yes", meetKonstantinAtForest2Yes).hint("请 Konstantin 搬进营地，以后可以在「追随者」里找他锻造和整修装备。");'),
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
          ('jojoDefense:String = "N.Watch:"', 'jojoDefense:String = ""'),
          ('jojoDefense += "On"', 'jojoDefense = "停止守夜"'),
          ('jojoDefense += "Off"', 'jojoDefense = "开始守夜"'),
          ('"Ask him about the village" +(flags[kFLAGS.JOJO_BIMBO_STATE] == 4?"He":"She") +" was raised in."',
           '"问问" + (flags[kFLAGS.JOJO_BIMBO_STATE] == 5 ? " Joy " : " Jojo ") + "小时候住的村子是什么样的。"'),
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
          # A bottle is needed to unlock this option without natural milk,
          # but the only destroyItems call is in the <75 affection branch.
          (r'''"\n\nThis will cost you 1 Lactaid each time you want to suckle milk.") + "");''',
           r'''"\n\nThis will cost you 1 Lactaid each time you want to suckle milk.")
                + "\n基础恢复：生命上限的 33%，疲劳 −50。"
                + (flags[kFLAGS.HUNGER_ENABLED] > 0 ? "普通进食时，饱腹度 +" + (flags[kFLAGS.EMBER_AFFECTION] <= 25 ? 25 : 50) + "。" : "")
                + (flags[kFLAGS.EMBER_AFFECTION] >= 75 && player.tou > 40
                    ? "\n体质高于 40，会受到「虚弱」诅咒：体质 −" + (player.hasPerk(PerkLib.ZenjisInfluence2) ? "0.6" : "1") + "。"
                    : ""));'''),
          ('decideToSparEmbra).hint("Do a quick battle with Ember!")',
           r'''decideToSparEmbra).hint("Do a quick battle with Ember!"
                + "\n好感度：" + flags[kFLAGS.EMBER_AFFECTION] + " / 100。"
                + (flags[kFLAGS.EMBER_AFFECTION] <= 25 ? "胜 +10，负 −10。"
                    : flags[kFLAGS.EMBER_AFFECTION] < 75 ? "胜 +8，负 −5。" : "胜 +5，负 −5。")
                + "\n落败后按生命上限的 33% 恢复生命。")'''),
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

    # The weapon flag stores an inventory ID. The gift resets on a new
    # game day, not after 16 hours as suggested by the old source comment.
    patch('classes/Scenes/NPCs/KidAScene.as',
          ('weaponT:String = "Give Weapon"', 'weaponT:String = "交给武器"'),
          ('weaponT = "Take Weapon"', 'weaponT = "取回武器"'),
          ('addButton(0, "Item", item);',
           'addButton(0, "Item", item).hint("每天可取 1 件。礼物随武器熟练度而变，当前熟练度：" + kidAXP() + " / 100。");'),
          ('addButton(1, weaponT, weaponB);',
           '''addButton(1, weaponT, weaponB).hint(flags[kFLAGS.ANEMONE_WEAPON_ID] == 0
                ? "从背包交给她 1 件武器、黑皮书、白皮书或翼旋镖。"
                : flags[kFLAGS.ANEMONE_WATCH] > 0 ? "取回后她会停止守夜。重新交给她武器后，须再次安排守夜。"
                : "取回她正在保管的物品。");'''),
          ('"Tutor", tutorAnemoneKid);',
           r'''"Tutor", tutorAnemoneKid).hint(player.lust >= player.maxOverLust()
                ? "欲望太高，无法专心教学。仍会耗时 1 小时。"
                : "熟练度：" + kidAXP() + " / 100。武器不合手时可能倒退。"
                    + (flags[kFLAGS.ANEMONE_WEAPON_ID] == consumables.W_STICK.id ? "翼旋镖会在练习中用掉。" : "")
                    + "\n通常耗时 1 小时，基础疲劳 +25。对练中昏倒则要休息 8 小时。");'''),
          ('"Watch", anemoneWatchToggle);',
           '''flags[kFLAGS.ANEMONE_WATCH] > 0 ? "停止守夜" : "Watch", anemoneWatchToggle)
                .hint(flags[kFLAGS.ANEMONE_WATCH] > 0 ? "让 Kid A 今后不再守夜。"
                    : flags[kFLAGS.ANEMONE_WEAPON_ID] == 0 ? "要先交给她一件武器。" : "请 Kid A 每晚留意来犯之敌。");'''),
          ('"Next", giveAnemoneWeapon,', '"下一页", giveAnemoneWeapon,'),
          ('"Prev", giveAnemoneWeapon,', '"上一页", giveAnemoneWeapon,'),
          ('outputText(", " + player.mf("studly", "gorgeous")', 'outputText("、" + player.mf("studly", "gorgeous")'),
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
