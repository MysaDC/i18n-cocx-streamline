"""Seasonal quests and camp dialogue."""


def quest_hints(patch):
    # The clock starts when the player accepts, not on picking up the key.
    # PlayerEvents ticks it hourly; the return scene requires a value < 150.
    patch('classes/Scenes/Holidays.as',
          (', encounterQuoteUnquoteAngel);',
           ', encounterQuoteUnquoteAngel).hint("循声前去一探究竟。接下委托后要在限时内往返山地和高山。");'),
          (', dontExploreGatsChristmasTale);',
           ', dontExploreGatsChristmasTale).hint("这次转身离开，今后就不会再遇到雪天使了。");'),
          ('flags[kFLAGS.GATS_ANGEL_TIME_TO_FIND_KEY] = 1;',
           r'''flags[kFLAGS.GATS_ANGEL_TIME_TO_FIND_KEY] = 1;
                outputText("\n\n<b>雪天使的委托：</b>去山地寻找北极星钥匙，再回高山。须在圣诞活动期间完成，限时从现在算起，只有 149 小时。");'''),
          ('player.createKeyItem("North Star Key", 0, 0, 0, 0);',
           r'''player.createKeyItem("North Star Key", 0, 0, 0, 0);
            outputText("\n\n<b>获得北极星钥匙。</b>" + (flags[kFLAGS.GATS_ANGEL_TIME_TO_FIND_KEY] >= 150
                ? "已经错过了约定的时间。" : "快回高山找雪天使。距离时限还有 " + (150 - flags[kFLAGS.GATS_ANGEL_TIME_TO_FIND_KEY]) + " 小时。"));'''),
          (', jizzSnowOnMyCampPlease);',
           ', jizzSnowOnMyCampPlease).hint("请 Jack Frost 给营地下雪。回营后触发冬庆节活动。");'),
          (', noJizzingInMyCampPlease);',
           ', noJizzingInMyCampPlease).hint("谢绝好意。今年不会再遇到 Jack Frost。");'),
          (', leaveValentinesDayForever);',
           ', leaveValentinesDayForever).hint("向 Scylla 告辞，结束今年的情人节活动。");'),
          (', getARoastPiggueOinkOinkOinkMotherfucker);',
           ', getARoastPiggueOinkOinkOinkMotherfucker).hint("投出 1 颗宝石。");'),
          (', disablePigSlut);',
           ', disablePigSlut).hint("以后再去酒馆，也不会触发这场感恩节活动。");'))


def holiday_choices(patch):
    # The Valentine callbacks award a perk only on its first acquisition.
    dates = (
        ('cuddleWithScyllaVDay', 'PureAndLoving', '纯洁与爱', ''),
        ('makeOutWithScyllaVDay', 'SensualLover', '多情恋人', ''),
        ('feedScyllaVDay', 'OneTrackMind', '一根筋', ''),
        ('pleasureAbbyVDay', 'PureAndLoving', '纯洁与爱', '欲望 +80。'),
        ('fuckAbbyVDay', 'SensualLover', '多情恋人', '敏感度 −3。'),
    )
    patch('classes/Scenes/Holidays.as',
          *((f', {action});',
             f', {action}).hint("耗时 2 小时。{effect}" + (player.hasPerk(PerkLib.{perk})'
             f' ? "已拥有「{name}」。" : "获得特质「{name}」。"));')
            for action, perk, name, effect in dates),
          (', goHomeFromVDay);', ', goHomeFromVDay).hint("和大家道别，返回营地。耗时 2 小时，欲望 +10。");'),
          (', unwrapPolarPete);', ', unwrapPolarPete).hint("接受 Polar Pete 的亲密邀请，告别时获赠 1 瓶白薄荷液。");'),
          (', leaveDisFukkinPolarBear);',
           ', leaveDisFukkinPolarBear).hint("婉拒邀请，仍可带走 1 瓶白薄荷液。");'))


def nieve_hints(patch):
    # The winter reunion asks about the old snowman. Only the original
    # build consumes items, even though the material labels are identical.
    patch('classes/Scenes/Holidays.as',
          ('flags[kFLAGS.NIEVE_STAGE] = 3;',
           r'''flags[kFLAGS.NIEVE_STAGE] = 3;
            outputText("\n\n<b>雪人的鼻子：</b>探索 Whitney 的农场可免费取得胡萝卜，也可在特尔阿德雷找 Oswald 花 500 颗宝石购买。");'''),
          (', nieveCoalEyes);',
           ', nieveCoalEyes).hint("消耗 1 块煤，做出墨黑色的眼睛和笑脸。");'),
          (', nieveGemEyes);',
           ', nieveGemEyes).hint("消耗 9 颗宝石，做出紫色的眼睛和笑脸。现有 " + player.gems + " 颗。");'),
          (', fixNieveMouth, 0);',
           ', fixNieveMouth, 0).hint("恢复紫色的眼睛，不消耗宝石。");'),
          (', fixNieveMouth, 1);',
           ', fixNieveMouth, 1).hint("恢复墨黑色的眼睛，不消耗煤块。");'),
          ('"Yes", yesKeepNieve);',
           '"留下来吧", yesKeepNieve).hint("让 Nieve 留在营地过冬。可以在「恋人」菜单里找到这位冰灵。");'),
          ('"No", noNoKeepNieve);',
           '"送别", noNoKeepNieve).hint("谢绝 Nieve 的陪伴，营地里的积雪也会融化。");'),
          (', nieveToFemale)', ', nieveToFemale).hint("消耗 1 瓶纯净魅魔乳，让 Nieve 变成女性。")'),
          (', nieveToMale)', ', nieveToMale).hint("消耗 1 瓶纯净淫魔饮剂，让 Nieve 变成男性。")'))


def apply(c, patch, addhan):
    quest_hints(patch)
    holiday_choices(patch)
    nieve_hints(patch)
    # Nieve's local selector calls either of two English description
    # builders before outputText sets the language of the surrounding line.
    patch('classes/Scenes/Holidays.as',
          ('+ cockClit(x) +', '+ Han.phrase(cockClit, x) +'))
    # The original reuses Jojo's button text for Amily's fireside embrace.
    patch('classes/Scenes/Holidays.as',
          ('addButton(1, Han.scene("Ride Cock","Holidays"), makeOutWithPureMouseWaifu);',
           'addButton(1, "拥吻", makeOutWithPureMouseWaifu);'))
    # Other scenes in this file also emit bare English suffixes. Only
    # plural people take 们; the singular verb "listens" has its own suffix.
    patch('classes/Scenes/Holidays.as',
          ('if (SceneLib.camp.companionsCount() > 1) outputText("s");',
           'if (SceneLib.camp.companionsCount() > 1) outputText("们");'),
          ('if (flags[kFLAGS.MARBLE_KIDS] > 1) outputText("s");',
           'if (flags[kFLAGS.MARBLE_KIDS] > 1) outputText("们");'),
          ('if (flags[kFLAGS.MARBLE_KIDS] == 1) outputText("s");',
           'if (flags[kFLAGS.MARBLE_KIDS] == 1) outputText("着");'))

    # "they" is also used for non-human objects in the Halloween story.
    path = c / 'classes/Scenes/Holidays.as'
    before, marker, camp = path.read_text(encoding='utf-8-sig').partition(
        'public function processJackFrostEvent():void')
    before = before.replace('outputText("they");', 'outputText("它们");')
    # The sled scene assumes every child is a daughter. A son can be
    # present too; keep all other uses of she/they (including Ember) intact.
    for word, boy, girl in (('she', '他', '她'), ('She', '他', '她'),
                            ('They', '他们', '她们'), ('they', '他们', '她们')):
        subject = f'Han.scene("{word}","Holidays")' if word != "they" else '"they"'
        camp = camp.replace(f'outputText({subject});',
                            f'outputText(flags[kFLAGS.MARBLE_BOYS] > 0 ? "{boy}" : "{girl}");')
    text = before + marker + camp
    for test, suffix in (('> 1', 's'), ('== 1', 's'), ('> 1', 'es')):
        text = text.replace(f'if (player.cockTotal() {test}) outputText("{suffix}");', '')
    addhan(path, text)
