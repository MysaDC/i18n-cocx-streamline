"""Read-only labels for cultivation, clone assignments and resource exchanges."""
import re
from pathlib import Path


def clone_text(s):
    # The roster iterates all four slots, even when only one clone exists.
    # Both a newly formed clone (0) and a resting one (10) have no task.
    start = s.index('outputText(Han.tr("Your clone","p0")')
    end = s.index('} else outputText(Han.tr("You do not have a clone', start)
    s = s[:start] + r'''outputText("分身留在[camp]，每小时修炼一次。修炼进度与你共享。\n\n");
            for (clone = 0; clone < Soulforce.clones.length; ++clone) {
                if (!player.hasStatusEffect(Soulforce.clones[clone])) continue;
                var task:int = player.statusEffectv1(Soulforce.clones[clone]);
                var assignment:String = "待命";
                for each (var path:Array in Soulforce.daos.concat(Soulforce.daosnot)) {
                    if (task == path[2]) assignment = SceneLib.soulforce.studyLine(path);
                }
                outputText("<b>分身 " + (clone + 1) + "：</b>" + assignment + "\n");
            }
        ''' + s[end:]
    s = s.replace('addButton(13, "Create", FormClone)', r'''addButton(13, "凝聚分身", FormClone)
            .hint("耗时 8 小时，生命和魂力各消耗其上限的 85%。接下来 " + Soulforce.clonelevelcost +
                  " 次升级只抵消负等级，不提高等级或获得点数。\n需要生命高于 90%、魂力不低于 90%。")''')
    s = s.replace('player.maxHP() * 0.9, "Your HP is too low."',
                  'player.maxHP() * 0.9, "凝聚分身需要生命值高于上限的 90%。"')
    s = s.replace('player.maxSoulforce() * 0.9, "Your Soulforce is too low."',
                  'player.maxSoulforce() * 0.9, "凝聚分身需要魂力达到上限的 90%。"')
    s = s.replace(r'String(newClone+2)+Han.tr(".\n\n","p0")', r'String(gcc()+1)+" 人了。\n\n"')
    # The status has already been created by the time this narration runs.
    s = s.replace('(gcc(true) ? Han.tr("next","p0")', '(gcc() > 1 ? Han.tr("next","p0")')
    s = s.replace('"Contempl. (" + (clone + 1) + ")"', '"分身 " + (clone + 1)')
    s = s.replace('"Task your clone (" + (clone + 1) + ") with contemplating one of the Daos you know."',
                  '"为分身 " + (clone + 1) + " 选择要参悟的道，或让分身练武、待命。"')
    s = s.replace('"Req. fully formed clone (" + (clone + 1) + ")."',
                  '"分身 " + (clone + 1) + " 尚未成形。"')
    s = s.replace('Han.tr("Maybe your clone (","p0")+clone+', 'Han.tr("Maybe your clone (","p0")+(clone + 1)+')
    for entry in ('Soulforce.daos[d]', 'Soulforce.daosnot[e]'):
        s = s.replace(f'btn++, {entry}[0], cloneContemplateDaoSet',
                      f'btn++, Han.scene({entry}[0],"Soulforce"), cloneContemplateDaoSet')
        action = f'cloneContemplateDaoSet, clone, {entry}[2])'
        s = s.replace(action, action + '\n                .hint(SceneLib.soulforce.studyHint(' + entry + ', true))')
    s = s.replace('addButton(13, "None", cloneContemplateDaoSet, clone, 10)',
                  'addButton(13, "待命", cloneContemplateDaoSet, clone, 10).hint("暂停分身修炼，保留现有进度。")')
    for suffix, phrase in [('this Dao.', '正在参悟此道。'), ('this.', '正在修习这一项。')]:
        s = s.replace('"Your clone ("+clone+") is currently contemplating ' + suffix + '"',
                      '"分身 " + (clone + 1) + " ' + phrase + '"')
    s = s.replace('"Your clone ("+clone+") is currently not contemplating any Dao."',
                  '"分身 " + (clone + 1) + " 已在待命。"')
    s = s.replace('"You need to regain your power before you can create another clone. Unrecovered levels: " + player.negativeLevel',
                  '"先恢复损失的等级才能再创造分身。尚未恢复：" + player.negativeLevel + " 级。"')
    s = s.replace('"You cannot have more than " + maximumClonesCount() + " clone" + (maximumClonesCount() > 1 ? "s" : "") + " right now."',
                  '"目前最多只能拥有 " + maximumClonesCount() + " 个分身。"')
    s = s.replace('"You cannot have more than " + maximumClonesCount() + " clones."',
                  '"最多只能拥有 " + maximumClonesCount(true) + " 个分身。"')
    return s


def study_text(c, addhan):
    path = c / 'classes/Scenes/Soulforce.as'
    s = path.read_text('utf-8-sig')
    # Ordinary breakthroughs deduct soulforce. A tribulation starts an
    # hourly countdown instead; the player gets a separate confirmation.
    start = s.index('outputText(Han.scene("Requirements:', s.index('public function Contemplations()'))
    end = s.index('//Primary', start)
    s = s[:start] + r'''outputText("等级：" + player.level + " / " + level);
        if (stage[0] != 1) outputText("　智慧：" + Math.floor(player.wis) + " / " + stage[3]);
        if (stage[0] == 2) {
            if (player.hasStatusEffect(StatusEffects.TribulationCountdown))
                outputText("\n天劫将至，还剩 " + player.statusEffectv1(StatusEffects.TribulationCountdown) + " 小时。");
            else outputText("\n确认迎劫后，天劫将在 2～5 小时内降临。");
        } else {
            var need:Number = stage[0] == 0 ? player.maxSoulforce() : Math.round(player.maxSoulforce() * 0.3);
            outputText("\n耗时 2 小时，消耗 " + need + " 点魂力（上限的 " + (stage[0] == 0 ? 100 : 30) +
                "%）。当前魂力：" + Math.floor(player.soulforce) + "。");
        }
        var lecture:String = "";
        if (flags[kFLAGS.SOUL_CULTIVATION] == 3 && !player.hasPerk(PerkLib.Dantain))
            lecture = "听第二讲，开辟丹田。学费 5 块灵石。";
        if (flags[kFLAGS.SOUL_CULTIVATION] == 6 && !player.hasPerk(PerkLib.SoulSense)) {
            if (player.hasKeyItem("'Soul Sense and You' Manual") >= 0)
                outputText("\n你已拿到《魂识与你》。等游戏时间推进到下一个整点，便可领悟魂识。");
            else lecture = "听第三讲，领取《魂识与你》。学费 10 块灵石。";
        }
        if (flags[kFLAGS.SOUL_CULTIVATION] == 9 && player.hasKeyItem("Heavenly Tribulation: Myths and Facts") < 0)
            lecture = "第四讲介绍首次天劫，附赠《天劫的传说与真相》。学费 15 块灵石。";
        if (lecture) outputText("\n\n<b>河心岛 → 灵魂竞技场 → 魂修讲堂</b>（12:00～16:59）\n" + lecture);
        ''' + s[end:]
    # V3 negates an inventory index here. This branch is reachable only
    # with the manual in slot zero. Don't tell the player to buy it again.
    s = s.replace('!player.hasKeyItem("Heavenly Tribulation: Myths and Facts"), Han.scene("You have to attend another lecture.","Soulforce")',
                  '!player.hasKeyItem("Heavenly Tribulation: Myths and Facts"), "你已经有《天劫的传说与真相》，但原版无法识别排在关键物品首位的这本讲义。"')
    s = s.replace('!player.hasPerk(PerkLib.SoulSense), Han.scene("You have to attend another lecture and walk around a little.","Soulforce")',
                  '!player.hasPerk(PerkLib.SoulSense), "突破到魂武初期前，需要先领悟魂识。"')
    # Read the two local gain calculations up to the first output or state
    # change. Use the ends of each roll for display, never the roll itself.
    text = Path(__file__).with_name('CultivationText.asinc').read_text('utf-8')
    for name, last in [('dao', 'dao *= 2;'), ('martial', 'martial = 2 + rand(5);')]:
        start = s.index('var ' + name + ':int;')
        rolls = s[start:s.index(last, start) + len(last)]
        rolls = re.sub(r'//[^\n]*', '', rolls)
        rolls = re.sub(r'rand\((\d+)\)', lambda m: f'(upper ? {int(m[1]) - 1} : 0)', rolls)
        steps = re.search(r'var thres:Array = (\[[\d, ]+\]);', s[start:])[1]
        text = text.replace('__' + name.upper() + '_GAIN__', rolls)
        text = text.replace('__' + name.upper() + '_STEPS__', steps)
    anchor = 'public function DaoContemplations():void'
    s = s.replace(anchor, text.strip() + '\n\n    ' + anchor)
    s = re.sub(r'outputText\(Han\.scene\((daon?)\[0\],"Soulforce"\) \+ Han\.scene\(": Level - "[^;\n]+;',
               r'outputText(studyLine(\1) + "\\n");', s)
    s = s.replace('daoContemplationsEffect, dao[1], dao[0])',
                  'daoContemplationsEffect, dao[1], dao[0]).hint(studyHint(dao))')
    s = s.replace('.hint(Han.scene("Practice and refine your martial arts.","Soulforce"))',
                  '.hint(studyHint(daon))')
    s = s.replace('Han.scene(daoname,"Soulforce")+"。");',
                  'Han.scene(daoname,"Soulforce")+"之道进度 +" + dao + "。");')
    s = s.replace('player.addStatusValue(StatusEffects.MartialTraining, 1, martial);',
                  'if (!clone) outputText("武道进度 +" + martial + "。");\n        '
                  'player.addStatusValue(StatusEffects.MartialTraining, 1, martial);')
    start = s.index('public function demonicEnergyCorruptElement():void')
    end = s.index('public function demonicEnergyStrengthenBody()', start)
    page = s[start:end].replace('menu();', r'''outputText("每次消耗 " + deCost(200) +
            " 点恶魔能量，当前有 " + Math.floor(player.demonicenergy) + " 点。\n\n");
        for each (var entry:Array in daos) {
            var level:int = player.statusEffectv2(entry[1]);
            if (level > 0) outputText(Han.scene(entry[0],"Soulforce") + "之道　第 " + level +
                " 层　" + layerBenefits(entry, level) + "\n");
        }
        menu();''')
    page = re.sub(r'(addButtonIfTrue\((\d+), [^\n]+?demonicEnergyCorruptElementImprove[^\n]+?< 12)\);',
                  r'\1, empowerHint(daos[\2]));', page)
    addhan(path, _resource_text(s[:start] + page + s[end:]))


def _resource_text(s):
    # Use the amount passed to the callback, not the old numeric label.
    # The ninth hunger choice says 90 but actually passes 93 percent.
    for action, field, label, rate in (
        ('SelfSustain', 'hunger', '饱腹 +', 5),
        ('RepresLust', 'lust', '欲望 −', 2),
    ):
        start = s.index('public function ' + action + '():void')
        end = s.index('doNext(' + action + ');', start)
        page = s[start:end]
        for match in re.finditer(r'"-(\d+)-", ' + action + r'0, (.+?)\)\.hint\((Han\.scene\("Spend soulforce [^\n;]+)\);', page):
            number, amount, note = match.groups()
            percent = '93' if '0.93' in amount else number
            caption = f'"{label}{percent}%"'
            page = page.replace(match[0], f'{caption}, {action}0, {amount}).hint(expenditureHint({note}, {amount}, {rate}));')
            page = page.replace(f'"-{number}-"', caption)
        title = '饱腹度' if field == 'hunger' else '欲望'
        page = page.replace('menu();', rf'''outputText("\n\n当前{title}：" + Math.floor(player.{field}) + " / " +
            player.max{field.capitalize()}() + "　魂力：" + Math.floor(player.soulforce));
        menu();''')
        before = 'player.soulforce -= Math.round(ratio * '
        page = page.replace(before, f'var previous:Number = player.{field};\n        ' + before)
        page += rf'''outputText("\n\n魂力 −" + Math.round(ratio * {rate}) + "　{title}：" +
            Math.round(previous * 100) / 100 + " → " + Math.round(player.{field} * 100) / 100 + "。");
        '''
        s = s[:start] + page + s[end:]
    # ManaChange may also restore soulforce for a lich. Read the final
    # values after both changes instead of assuming a fixed net exchange.
    start = s.index('public function ManaAndSoulforce()')
    end = s.index('public function CorruptionAndSoulforce()', start)
    page = s[start:end]
    page = page.replace('var maxM:Number = player.maxMana();', r'''var maxM:Number = player.maxMana();
        outputText("\n\n魂力：" + Math.floor(player.soulforce) + " / " + maxS +
            "　法力：" + Math.floor(player.mana) + " / " + maxM);
        outputText("\n超出可储存上限的部分会损失。");''')
    # V3 checks soulforce even for the last two mana payments. Leave
    # those eligibility gates unchanged and identify the resource clearly.
    page = re.sub(r'(addButtonDisabled\(1[23], "[^"]+", )Han\.scene\("Your current mana is too low.","Soulforce"\)',
                  r'\1"当前魂力未达此档的开启门槛。兑换时扣除的是法力。"', page)
    page = re.sub(r'(addButton\(1[23], "[^"]+", convertMana, (.+?)\)\.hint\([^\n;]+)\);',
                  r'\1 + (player.mana < \2 ? "\\n当前法力不足，继续会耗尽剩余法力。" : ""));', page)
    page = re.sub(r'(addButton\(11, "[^"]+", convertSoulforce, maxM\)\.hint\([^\n;]+)\);',
                  r'\1 + (player.soulforce < maxM ? "\\n当前魂力不足，继续会耗尽剩余魂力。" : ""));', page)
    page = re.sub(r'(\bpc\.(?:Mana|Soulforce)Change\(-amount\);)',
                  r'var manaBefore:Number = player.mana, soulBefore:Number = player.soulforce;\n        \1', page)
    page = page.replace('doNext(ManaAndSoulforce);', 'exchangeResult(manaBefore, soulBefore);\n        doNext(ManaAndSoulforce);')
    s = s[:start] + page + s[end:]
    s = s.replace('player.cor += change;', 'var beforeCor:Number = player.cor;\n            player.cor += change;')
    s = s.replace('if (player.cor < -100) player.cor = -100;', r'''if (player.cor < -100) player.cor = -100;
            outputText("\n\n魂力 −" + cost + "　腐化值：" + beforeCor + " → " + player.cor + "。");''')
    return s
