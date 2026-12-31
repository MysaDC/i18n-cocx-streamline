"""Sophie keeps two historical sets of egg keys; only display text is Chinese."""


def apply(c, patch, addhan, *, extras=True):
    for name in ('SophieFollowerScene', 'SophieBimbo'):
        # The callback stores its argument verbatim. Use the resulting item for
        # the localized label and dialogue, never a translated array index.
        label = 'Han.tr(eggTypes[i].shortName,"item")'
        if name == 'SophieBimbo':
            label += ' + ["（胶）","（缩阴）","（臀）","（缩阳）","（髋）","（乳头）"][i]'
        patch('classes/Scenes/NPCs/' + name + '.as',
              ('addButton(i, eggColors[i], postEggSelector, eggColors[i]);',
               'addButton(i, ' + label + ', postEggSelector, eggColors[i])'
               '.hint(flags[kFLAGS.FOLLOWER_PRODUCTION_SOPHIE_COLORCHOICE] == eggColors[i] ? '
               '"继续收这种蛋，保留库存和当前进度。" : "每 7 天留一枚。更换蛋种会清空未领的蛋，并重新计时。");'),
              ('selected.toLowerCase()', 'Han.tr(eggTypes[eggColors.indexOf(selected)].shortName,"item")'))

    patch('classes/Scenes/NPCs/SophieFollowerScene.as',
          (',kissSophieRecruitment);', ',kissSophieRecruitment).hint("回应 Sophie 的心意。之后还可以决定是否让她留下。");'),
          (',getOutSophieRecruitment);', ',getOutSophieRecruitment).hint("让 Sophie 回高山去。以后她不会再主动来营地请求留下。");'),
          (',sophieRecruitmentFinale);', ',sophieRecruitmentFinale).hint("邀请 Sophie 入住营地，之后可以在「追随者」菜单中找到她。");'))

    # v3 used only the Bimbo array, leaving regular Sophie’s eggs uncollectable.
    # The collection screen and takeItems share this single lookup.
    if extras:
        patch('classes/Scenes/Places/Farm/FarmCorruption.as',
              ('if (flag == kFLAGS.FARM_EGG_STORED) return SceneLib.sophieBimbo.eggTypes[SceneLib.sophieBimbo.eggColors.indexOf(flags[kFLAGS.FOLLOWER_PRODUCTION_SOPHIE_COLORCHOICE])];',
               '''if (flag == kFLAGS.FARM_EGG_STORED) {
                var color:String = flags[kFLAGS.FOLLOWER_PRODUCTION_SOPHIE_COLORCHOICE];
                var index:int = SceneLib.sophieBimbo.eggColors.indexOf(color);
                if (index >= 0) return SceneLib.sophieBimbo.eggTypes[index];
                index = SceneLib.sophieFollowerScene.eggColors.indexOf(color);
                if (index >= 0) return SceneLib.sophieFollowerScene.eggTypes[index];
            }'''))
    patch('classes/Scenes/Places/Farm/FarmCorruption.as',
          ('getItemObj(kFLAGS.FARM_EGG_STORED).shortName, takeItems',
           'Han.tr(getItemObj(kFLAGS.FARM_EGG_STORED).shortName,"item"), takeItems'))

    # Without the parentheses, the greeting up to Arian's name becomes the
    # ternary's condition and the output consists only of the last word.
    patch('classes/Scenes/NPCs/SidonieFollower.as',
          ('+(flags[kFLAGS.ARIAN_VAGINA] > 0)?Han.scene("gal","NPCs/SidonieFollower"):Han.scene("guy","NPCs/SidonieFollower")',
           '+ ((flags[kFLAGS.ARIAN_VAGINA] > 0) ? Han.scene("gal","NPCs/SidonieFollower") : Han.scene("guy","NPCs/SidonieFollower"))'),
          (', SidonieRecollection);',
           ', SidonieRecollection).hint(flags[kFLAGS.SIDONIE_RECOLLECTION] > 0 ? "Sidonie 还需休息 " + flags[kFLAGS.SIDONIE_RECOLLECTION] + " 小时。" : "一起去森林伐木，耗时 4 小时。");'))

    patch('classes/Scenes/NPCs/ShouldraScene.as',
          ('"Wait, no!", curry(genderlessGhostBuster, true)', '"等等，不！", curry(genderlessGhostBuster, true)'))
    patch('classes/Scenes/NPCs/ShouldraFollower.as',
          ('simpleChoices(Han.scene("Normal Talk","NPCs/ShouldraFollower"),',
           r'''if (flags[kFLAGS.SHOULDRA_PLOT_LEVEL] >= 2 && flags[kFLAGS.SHOULDRA_MAGIC_COOLDOWN] > 0)
        outputText("\n再等 " + flags[kFLAGS.SHOULDRA_MAGIC_COOLDOWN] + " 小时。");
    simpleChoices(Han.scene("Normal Talk","NPCs/ShouldraFollower"),'''))
    # The talk option reinitializes the lesson counter, even after graduation.
    patch('classes/Scenes/NPCs/SamirahScene.as',
          ('public function samirahHypnosisTraining():void {',
           '''private function samirahTrainingHint():String {
        var stage:int = flags[kFLAGS.SAMIRAH_HYPNOSIS];
        if (stage == 6) return "课程已完成。娜迦形态可用肚皮舞挑逗，并能对单个敌人施展「战术干扰」和「催眠」。";
        var text:String = "已上 " + int(stage / 2) + " / 3 堂课。";
        if (stage == 2 || stage == 4) return text + "今天已练过，过了午夜再来。";
        return text + (stage == 5 ? "上完这一堂就能学会肚皮舞、战术干扰和催眠。" : "继续跟 Samirah 练习催眠术。");
    }

    public function samirahHypnosisTraining():void {'''),
          (', samirahHypnosisTraining);', ', samirahHypnosisTraining).hint(samirahTrainingHint());'),
          (', samirahTalkHypnosis);',
           ''', samirahTalkHypnosis).hint(!player.isNaga() ? "了解娜迦如何催眠猎物，耗时 10 分钟。以娜迦形态来请教才能解锁训练。"
                : flags[kFLAGS.SAMIRAH_HYPNOSIS] == 6 ? "再次请教会重置已完成的课程。重新学完之前，三种招式都将无法使用。"
                : flags[kFLAGS.SAMIRAH_HYPNOSIS] > 1 ? "再次请教会重置催眠训练进度。要继续练习，请返回上一级菜单选择「催眠」。"
                : "请教催眠原理，耗时 20 分钟。随后可在上一级菜单选择「催眠」，开始第一堂课。");'''))
