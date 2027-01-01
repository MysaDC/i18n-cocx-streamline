"""Construction and harvest text for the camp and its suppliers."""
import re
from pathlib import Path


def _shortfalls(text):
    # Use the admission test, not the amounts later paid. The second
    # warehouse and the elemental conduits deliberately show both figures.
    def replace(m):
        condition = m['condition']
        need = dict(re.findall(r'(?:CampStatsAndResources|player)\.(\w+) >= (\w+)', condition))
        shards = re.search(r'player\.hasItem\(useables\.ELSHARD, (\w+)\)', condition)
        args = [need.get(k, '0') for k in ('NailsResc', 'WoodResc', 'StonesResc')]
        if 'mana' in need:
            args.extend([need.get('HP', '0'), need['mana'], shards[1] if shards else '0'])
        return m['prefix'] + m['owner'] + 'constructionShortfall(' + ', '.join(args) + ');'

    return re.sub(
        r'(?P<prefix>(?P<owner>(?:SceneLib\.camp\.campUpgrades\.)?)checkMaterials\(\);\s*'
        r'(?:outputText\([^\n]*\);\s*)?if \((?P<condition>CampStatsAndResources\.[^\n]+)\)\s*\{?\s*'
        r'doYesNo\([^\n]+;\s*\}?\s*else\s*\{\s*)'
        r'(?:errorNotEnough\(\)|outputText\([^\n]*Unfortunately, you do not have sufficient resources\.[^\n]*\));',
        replace, text)


def _upgrades(text):
    # Read each payment from the confirmation callback. The second
    # warehouse reuses the first one's payment but has a higher threshold.
    def costs(m):
        callback = m[1]
        start = text.index('function ' + callback + '():void')
        body = text[start:text.index('\n    }', start)]
        cost = dict(re.findall(r'CampStatsAndResources\.(\w+) -= (\d+);', body))
        pay = [cost.get(item, '0') for item in ('NailsResc', 'WoodResc', 'StonesResc')]
        build = re.search(r'buildWithHelpers\((\d+), true(?:, (\d+, \d+, \d+))?\);', body)
        return ', '.join(pay + [build[1], build[2] or '4, 2, 1'])

    helper = Path(__file__).with_name('BuildingText.asinc').read_text('utf-8')
    helper = re.sub(r'@(\w+)@', costs, helper)
    hints = {
        'materialgatheringstorageupgrade': 'materialStoreHint()',
        'warehousegranary': 'warehouseHint()',
        'hotspring': 'springHint()',
        'sparringRing': 'ringHint()',
        'arcaneCircle': 'circleHint()',
        'arcaneCircleUpgrade': 'conduitHint()',
        'dam': 'damHint()',
        'fishery': 'fisheryHint()',
        'magicWard': r'''"用《结界法典》在营地布设结界。\n" + constructionStock("石料", 30, CampStatsAndResources.StonesResc) +
                "\n耗时 8 小时。" + fatigueGate(200) +
                "\n完工后计入 2 点飞升特质点。到「营地活动 → 杂项 → 结界」手动开启。"''',
        'anthillExpansion': r'''"扩建蚁巢，挖出 50 份石料。耗时 1 小时，" + fatigueGate(usedFatigue(50, true)) +
                "\n" + constructionStock("钉子", 10, CampStatsAndResources.NailsResc) +
                constructionStock("木材", 100, CampStatsAndResources.WoodResc) +
                "\n每间计入 1 点飞升特质点。石料超出上限的部分无法保留。"''',
    }
    text = re.sub(r'(, (' + '|'.join(hints) + r')\)\.hint\()[^\n;]*\);',
                  lambda m: m[1] + hints[m[2]] + ');', text)
    # The supply callbacks print after adding the haul but before discarding
    # the excess. Show how much of this delivery fits, not the gross haul.
    text = re.sub(r'(outputText\(Han\.scene\("<b>\(\+","Camp/CampUpgrades"\) \+ )amount'
                  r'(?= \+ [^\n]*?Math\.min\((CampStatsAndResources\.\w+),(checkMaterialsCap\w+\(\))\))',
                  r'\1storedAmount(amount, \2, \3)', text)
    prompt = 'outputText(Han.scene("What you want to construct today?","Camp/CampUpgrades"));'
    text = text.replace(prompt, prompt + r"""
        if (flags[kFLAGS.CAMP_UPGRADES_SPARING_RING] < 1)
            outputText("\n切磋擂台：需有 2 名可切磋的同伴，当前计入 " + camp.sparableCampMembersCount() + " 人。");""", 1)
    # All three building menus use the same English question. Only the
    # first offers the ring; the companion menu only has anthill rooms.
    members = text.index('public function buildCampMembersCabinsMenu():void')
    text = text[:members] + text[members:].replace(
        prompt, 'outputText("蚁巢扩建：" + flags[kFLAGS.ANTHILL_EXPANSION] + " / 2 间。" + '
                '(flags[kFLAGS.ANTHILL_EXPANSION] < 2 ? "每次增建一间居室。" : "全部居室都已建好。"));', 1)
    anchor = 'public function buildmisc1Menu():void'
    return text.replace(anchor, helper + '\n    ' + anchor)


def _defenses(text):
    # The v3 camp description assembles the canopy and defenses, then
    # prints just the separator. A completed wall need not have a gate.
    text = re.sub(r'(if \(string != ""\)\s*outputText\()Han\.tr\("\\n\\n","p0"\)',
                  r'\1string + "\\n\\n"', text)
    text = text.replace('flags[kFLAGS.CAMP_WALL_PROGRESS] >= 100 ? Han.tr("near the gateway"',
                        'flags[kFLAGS.CAMP_WALL_GATE] > 0 ? Han.tr("near the gateway"')
    text = text.replace('flags[kFLAGS.CAMP_WALL_PROGRESS] >= 100 ? Han.tr("gateway and "',
                        'flags[kFLAGS.CAMP_WALL_GATE] > 0 ? Han.tr("gateway and "')
    # promptHangImpSkull has a different cap for every completed segment.
    caps = {int(p)//10: count for count, p in re.findall(
        r'CAMP_WALL_SKULLS\] >= (\d+) && flags\[kFLAGS.CAMP_WALL_PROGRESS\] == (\d+)', text)}
    skull_limits = ', '.join(caps[n] for n in range(1, 11))
    helper = r'''private function wallHint(gate:Boolean):String {
        var sections:int = int(flags[kFLAGS.CAMP_WALL_PROGRESS] / 10);
        var helpers:int = 0;
        if (flags[kFLAGS.ANT_KIDS] > 100) helpers++;
        if (marbleFollower()) helpers++;
        if (followerHel() && !player.hasStatusEffect(StatusEffects.HeliaOff)) helpers++;
        if (followerKiha()) helpers++;
        var time:int = gate || helpers >= 2 ? 1 : helpers ? 2 : 4;
        var text:String = gate ? "修好大门，小恶魔夜袭的判定值再减半。完工后计入 11 点飞升特质点。" :
            "修建围墙，防范小恶魔夜袭。已建 " + sections + " / 10 段。";
        text += "\n" + campUpgrades.constructionStock("钉子", gate ? 100 : 80, CampStatsAndResources.NailsResc)
            + campUpgrades.constructionStock("木材", gate ? 100 : 80, CampStatsAndResources.WoodResc)
            + campUpgrades.constructionStock("石料", gate ? 0 : 10, CampStatsAndResources.StonesResc);
        text += "\n耗时 " + time + " 小时，开工前剩余疲劳额度须超过 50 点。";
        if (player.fatigue >= player.maxOverFatigue() - 50) text += "请先休息。";
        return text;
    }

    private function skullHint():String {
        var limits:Array = [0, @CAPS@];
        var cap:int = limits[int(flags[kFLAGS.CAMP_WALL_PROGRESS] / 10)];
        var count:int = flags[kFLAGS.CAMP_WALL_SKULLS];
        var info:String = "已悬挂 " + count + "/" + cap + " 颗小恶魔头骨。";
        if (count >= cap) return info + (cap == 100 ? "小恶魔不再趁夜来袭。" : "先修下一段围墙。");
        return info + "\n每次挂 1 颗普通小恶魔头骨，减少小恶魔夜袭。野性小恶魔头骨不能代替。";
    }

    '''.replace('@CAPS@', skull_limits)
    anchor = 'public function campBuildingSim():void'
    text = text.replace(anchor, helper + anchor)
    for action, gate in [('Wall', 'false'), ('Gate', 'true')]:
        text = re.sub(r'(, buildCamp' + action + r'Prompt\)\.hint\()[^\n]+?;',
                      r'\1wallHint(' + gate + '));', text)
    text = text.replace('"Req. 4+ camp population."', '"营地人口达到 4 人才能动工。当前：" + getCampPopulation() + " 人。"')
    text = text.replace('"Req. Carpenter\'s Toolbox."', '"需要木匠工具箱。特尔阿德雷的木匠铺有售，价格为 200 颗宝石。"')
    text = text.replace('"Req. at least one imp skull."', 'skullHint() + "\\n背包里没有普通小恶魔头骨。"')
    text = text.replace('"Add an imp skull to decorate the wall and to serve as deterrent for imps."', 'skullHint()')
    start = text.index('private function buildCampGatePrompt()')
    end = text.index('private function buildCampGate()', start)
    gate = re.sub(r'outputText\(Han\.tr\("You are too exhausted[^\n]+;',
                  'outputText("你太累了，没法修建[camp]的大门！");', text[start:end])
    text = text[:start] + gate + text[end:]
    return text.replace('"Activate or Deactivate Magic Wards around [camp]."',
                        'flags[kFLAGS.CAMP_UPGRADES_MAGIC_WARD] == 2 ? "结界尚未启动。点击开启，防范夜袭。" : "结界已开启。点击关闭。"')


def _fishery(text):
    start = text.index('private function VisitFishery():void')
    menu = text.index('menu();', start)
    # Only a positive daily balance is deposited by PlayerEvents. Ceani's
    # allowance never takes fish out of yesterday's stock.
    text = text[:start] + r'''private function fishStock():String {
        var crew:Array = [];
        for each (var slot:int in [kFLAGS.FOLLOWER_AT_FISHERY_1, kFLAGS.FOLLOWER_AT_FISHERY_2, kFLAGS.FOLLOWER_AT_FISHERY_3]) {
            if (flags[slot] != "") crew.push(flags[slot]);
        }
        var gross:int = FisheryWorkersCount() * (flags[kFLAGS.CAMP_UPGRADES_FISHERY] >= 2 ? 6 : 5);
        var text:String = "存鱼：" + flags[kFLAGS.FISHES_STORED_AT_FISHERY] + " 条　人手：" +
            crew.length + "/" + FisheryMaxWorkersCount() + (crew.length ? "（" + crew.join("、") + "）" : "");
        text += "\n按目前的人手，每天午夜可捕到 " + gross + " 条";
        if (flags[kFLAGS.CEANI_FOLLOWER] > 0) text += "，留给 Ceani " + Math.min(gross, 5) + " 条";
        text += "，净入库 " + Math.max(0, FisheryDailyProduction()) + " 条。";
        if (crew.length < FisheryMaxWorkersCount()) text += "\n可在营地找 Aurora 或 Izma 安排捕鱼。";
        return text;
    }

    private function VisitFishery():void {
        outputText("\n\n你去渔场查看装鱼的木桶。\n" + fishStock() + "\n");
        ''' + text[menu:]
    text = text.replace('"Visit the Fishery."', 'fishStock()')
    text = text.replace('addButton(0, "Retrieve", Retrieve);',
                        r'''addButton(0, "取 1 条", Retrieve).hint("取出 1 条鲜鱼，可直接食用。\n" + consumables.FREFISH.description);''')
    text = text.replace('addButton(1, "Retrieve Stack", RetrieveStack);',
                        '''addButton(1, "打包 10 条", RetrieveStack).hint(flags[kFLAGS.FISHES_STORED_AT_FISHERY] < 10 ?
            "还差 " + (10-flags[kFLAGS.FISHES_STORED_AT_FISHERY]) + " 条鱼才能打包。" :
            "将 10 条鱼打成一包，可带到当铺出售。打包后不能直接吃。");''')
    return text


def _training(text):
    # Keep the encounter switch distinct from toggling individual NPCs.
    text = text.replace('addButton(4, "NPC\'s", SparrableNPCsMenu);',
                        'addButton(4, "角色管理", SparrableNPCsMenu).hint("设置同伴切磋、野外相遇加成或个别角色是否出现。");')
    text = text.replace('addButton(10, "Train", NPCsTrain);',
                        'addButton(10, "开始训练", NPCsTrain).hint("同伴在切磋中败给你时，累积自己的升级进度。");')
    text = text.replace('addButton(10, "Relax", NPCsRelax);',
                        'addButton(10, "暂停训练", NPCsRelax).hint("保留已有进度，暂停通过切磋培养同伴。");')
    text = text.replace('addButton(11, "Activate", GottaCampThemALLOn)', 'addButton(11, "开启寻人", GottaCampThemALLOn)')
    text = text.replace('addButton(11, "Deactivate", GottaCampThemALLOff)', 'addButton(11, "关闭寻人", GottaCampThemALLOff)')
    text = text.replace('addButton(12, "Members", SparrableNPCsMenuCampNPCs)', 'addButton(12, "营地角色", SparrableNPCsMenuCampNPCs)')
    text = text.replace('addButton(13, "Others", SparrableNPCsMenuOthers)', 'addButton(13, "野外角色", SparrableNPCsMenuOthers)')
    start = text.index('private function SparrableNPCsMenuText():void')
    end = text.index('private function NPCsTrain()', start)
    section = text[start:end].replace('outputText(", " + flags[kFLAGS.PLAYER_COMPANION_', 'outputText("、" + flags[kFLAGS.PLAYER_COMPANION_')
    section = re.sub(r'outputText\(Han\.tr\(" \(Efficiency of Attacks:[^\n]+;',
                     lambda m: r'''outputText("（同伴攻击效率：" + Math.round(combat.comfoll.increasedEfficiencyOfAttacks()*100) + "%）");
        outputText("\n寻人模式：" + (flags[kFLAGS.GOTTA_CAMP_THEM_ALL_MODE] == 2 ?
            "开启。部分角色的野外相遇权重为平时的 200 倍。" : "关闭。按通常权重遇到角色。"));
        outputText("禁用的角色仍不会出现。\n");
        if (flags[kFLAGS.CAMP_UPGRADES_SPARING_RING] < 2)
            outputText("\n建好切磋擂台后，可在这里切换训练和休息模式。\n");''', section)

    def toggle(m):
        button, name, call, hint = m.groups()
        status = re.search(r'StatusEffects\.(\w+Off)', call)
        flag = status[1] if status else name + 'Off'
        warning = ''
        if name in ('Helia', 'Etna', 'Luna', 'Sophie'):
            warning = (' + (flags[kFLAGS.SLEEP_WITH] == "' + name + '" ? "切换时还会取消当前的同住安排。" : "")')
        if name == 'Shouldra':
            warning = ' + (flags[kFLAGS.SHOULDRA_SLEEP_TIMER] != 0 ? "切换时还会重置 Shouldra 的睡眠计时。" : "")'
        return (button + '(player.hasStatusEffect(StatusEffects.' + flag +
                ') ? "已禁用，点击恢复。\\n" : "已启用，点击禁用。\\n") + Han.tr(' +
                hint + ',"p0")' + warning + ');')

    section = re.sub(r'(addButton\(\d+, "([^"]+)", (toggle\w+[^)]*)\)\.hint\()("Enable or Disable [^"]+")\);',
                     toggle, section)
    text = text[:start] + section + text[end:]

    start = text.index('private function dummyTraining(')
    menu = text.index('menu();', start)
    end = text.index('private function dummyTrainingStart(', menu)
    options = text[menu:end]
    for label, zh in [('Normal', '免疫欲望'), ('Solo', '单体'), ('Group', '群体'), ('Fight', '开始训练')]:
        options = options.replace('"' + label + '", dummyTraining', '"' + zh + '", dummyTraining')
    for level, title in [(3, '扩建为大型擂台'), (4, '扩建为巨型擂台'), (5, '铺好擂台木地板'), (6, '铺好擂台石地板')]:
        options = options.replace('CAMP_UPGRADES_SPARING_RING] < ' + str(level) + ', "You need to improve the sparring ring more first!"',
                                  'CAMP_UPGRADES_SPARING_RING] < ' + str(level) + ', "需先' + title + '。"')
    panel = r'''var ring:int = flags[kFLAGS.CAMP_UPGRADES_SPARING_RING];
        var factor:Number = ring >= 6 ? 10 : ring >= 5 ? 7 : ring >= 4 ? 4.5 : ring >= 3 ? 2.5 : 1;
        var defense:int = 1000 + lvl*6000;
        var kind:String = ["新手", "精英", "勇士", "首领", "巨型首领"][lvl];
        outputText("你走到训练假人前，盘算起今天的练法。\n\n");
        outputText("<b>训练假人</b>　" + (lvl*60) + " 级　" + kind + "　" + (isGroup ? "群体" : "单体") +
            "\n基础物防、魔防各 " + defense + "。" + (lustImmune ? "不受欲望伤害。" : "会模拟受到欲望伤害时的反应。"));
        outputText("\n\n假人不会闪避。你可以练习武器精通，随时撤退。击败假人不会获得角色经验或战利品。" +
            "\n当前擂台提供的武器精通经验倍率：" + factor + " 倍。");
        '''
    return text[:text.index('outputText(', start)] + panel + options + text[end:]


def _carpentry_cost(text, callback):
    start = text.index('function ' + callback + '():void')
    # The chair callback has two branches for the first and second chairs.
    # Stop at the next declaration rather than its first closing brace.
    body = text[start:].split('function ', 2)[1]
    cost = dict(re.findall(r'CampStatsAndResources\.(\w+) -= (\d+);', body))
    back = re.search(r'doNext\(camp\.returnToCampUse(\w+?)Hours?\);', body)
    hours = 0 if 'doNext(enterCabinFirstTime);' in body else {'One': 1, 'Two': 2, 'Four': 4, 'Eight': 8}[back[1]]
    return cost['NailsResc'], cost['WoodResc'], hours


def _cabin(text):
    # The first five steps prepare the site. Only the final four consume
    # materials, and the last one enters the house without advancing time.
    stages = []
    for stage, label in enumerate(('搭建木屋框架', '建造墙壁和屋顶', '安装门窗', '铺设木地板'), 1):
        nails, wood, hours = _carpentry_cost(text, 'doCabinWork' + str(stage))
        stages.append(f'case {stage+5}: return SceneLib.campUpgrades.carpentryHint('
                      f'"木屋施工 {stage} / 4：{label}。", {nails}, {wood}, {hours}, cost);')
    hint = r'''public function cabinPlan():String {
            var stage:int = flags[kFLAGS.CAMP_CABIN_PROGRESS];
            var cost:int = gatherWoodsORquarrySiteMineCost();
            if (stage == 1) return "给木屋选址，耗时 2 小时。";
            var gate:String = "\n需预留 " + cost + " 点疲劳额度。";
            if (stage == 2) return "清理地面，耗时 1 小时。" + gate;
            if (stage == 3) return "查看施工所需的工具，耗时 1 小时。" + gate;
            if (player.hasKeyItem("Carpenter's Toolbox") < 0)
                return "先去特尔阿德雷的木匠铺花 200 颗宝石买木匠工具箱。";
            switch (stage) {
                case 4: return "阅读工具箱附带的《木匠指南》，耗时 1 小时。" + gate;
                case 5: return "绘制木屋图纸，耗时 1 小时。" + gate;
                @STAGES@
            }
            return "木屋已完工。";
        }

        public function gatheringTrip(wood:Boolean):String {
            var stock:Number = wood ? CampStatsAndResources.WoodResc : CampStatsAndResources.StonesResc;
            var cap:Number = wood ? camp.campUpgrades.checkMaterialsCapWood() : camp.campUpgrades.checkMaterialsCapStones();
            var label:String = wood ? "伐木场" : "采石场";
            var text:String = "前往" + label + "采集，1 小时后返回营地。\n" +
                (wood ? "木材" : "石料") + "库存：" + stock + " / " + cap + "。";
            if (stock >= cap) text += (wood ? "木材" : "石料") + "已满，超出的部分无法入库。";
            if (!wood) text += "\n采矿 " + player.miningLevel + " / " + player.maxMiningLevel() +
                " 级。计入矿镐加成后达到 10 级，夜间就有机会采到月长石。持有月长石镐则白天也有机会。";
            var room:Number = player.maxOverFatigue() - player.fatigue;
            var cost:int = gatherWoodsORquarrySiteMineCost();
            return text + "\n需预留 " + cost + " 点疲劳额度。" + (room < cost ? "还差 " + Math.ceil(cost-room) + " 点。" : "");
        }

        '''.replace('@STAGES@', '\n                '.join(stages))
    anchor = 'public function initiateCabin():void {'
    return text.replace(anchor, hint + anchor)


def _furniture(text):
    helper = r'''public function furnitureProgress():String {
            var missing:Array = [];
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_BOOKSHELF] < 1) missing.push("书架");
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_DESK] < 1) missing.push("书桌");
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_DESKCHAIR] < 1) missing.push("书桌椅");
            var ready:String = missing.length ? "" : "每天 06:00～22:59 可以学习。";
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_BED] < 1) missing.push("床");
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_NIGHTSTAND] < 1) missing.push("床头柜");
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_DRESSER] < 1) missing.push("五斗柜");
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_TABLE] < 1) missing.push("桌子");
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_CHAIR1] < 1) missing.push("第一把桌边椅");
            if (flags[kFLAGS.CAMP_CABIN_FURNITURE_CHAIR2] < 1) missing.push("第二把桌边椅");
            return "家具 " + (9 - missing.length) + " / 9。" + ready +
                (missing.length ? "\n尚缺：" + missing.join("、") + "。" : "");
        }

        '''
    anchor = 'private function menuFurniture():void {'
    text = text.replace(anchor, helper + anchor)
    text = text.replace(',"Dungeons/YourCabin"), menuFurniture);',
                        ',"Dungeons/YourCabin"), menuFurniture).hint(furnitureProgress());')
    purposes = {
        'Bed': '"做好床后可制作床头柜和五斗柜。在木屋休息或睡觉时，回复更多生命值，消除更多疲劳。"',
        'Nightstand': '"有了床头柜和闹钟，就能设定叫醒时间。"',
        'Dresser': '"在床对面放一只五斗柜。"',
        'Table': '"做好桌子后可制作两把桌边椅。学习另需书桌和书桌椅。"',
        'Chair': '(flags[kFLAGS.CAMP_CABIN_FURNITURE_CHAIR1] > 0 ? "制作第二把桌边椅。" : "制作第一把桌边椅。")',
        'Bookshelf': '"把书放上书架。与书桌、书桌椅配齐后可学习。"',
        'Desk': '"做好书桌后可制作书桌椅。与书架、书桌椅配齐后可学习。"',
        'ChairForDesk': '"为书桌配椅子。与书桌、书架配齐后可学习。"',
    }
    for name, purpose in purposes.items():
        make = 'constructFurniture' + name
        nails, wood, hours = _carpentry_cost(text, make)
        start = text.index('private function ' + make + 'Prompt():void')
        end = text.index('private function ' + make + '():void', start)
        prompt = text[start:end]
        required = re.search(r'player\.maxOverFatigue\(\) - (\d+)', prompt)[1]
        prompt = prompt.replace('SceneLib.camp.cabinProgress.errorNotEnough();',
                                f'SceneLib.campUpgrades.constructionShortfall({nails}, {wood}, 0);')
        if name in ('Chair', 'ChairForDesk'):
            prompt = prompt.replace('clearOutput();', 'clearOutput();\n            outputText(' + purpose + ' + "\\n");', 1)
        text = text[:start] + prompt + text[end:]
        button = ', ' + make + 'Prompt)'
        quote = f'SceneLib.campUpgrades.carpentryHint({purpose}, {nails}, {wood}, {hours}, {required})'
        text = text.replace(button + ';', button + '.hint(' + quote + ');')
    return text


def _garden(text):
    # A field keeps the countdown set at planting. Gaining a farming
    # level only changes the duration of later plantings.
    plots = [f'GardenSlot{i:02}' for i in range(1, 13)]
    times = [plot + 'Time' for plot in plots]
    helper = r'''public function plotSummary():String {
        var crops:Array = [@PLOTS@];
        var hours:Array = [@TIMES@];
        var available:int = 2 + Math.min(10, Math.floor(player.farmingLevel / 5));
        var free:int = 0;
        var mature:Array = [];
        var soonest:int = 0;
        for (var i:int = 0; i < crops.length; i++) {
            if (!crops[i]) {
                if (i < available) free++;
            } else if (hours[i] <= 0) {
                mature.push((i < 9 ? "0" : "") + (i + 1));
            } else if (!soonest || hours[i] < soonest) soonest = hours[i];
        }
        var summary:String = "空闲药田 " + free + " / " + available + " 块。";
        if (mature.length) summary += "地块 " + mature.join("、") + " 已成熟。";
        if (soonest) summary += "下一批将在 " + soonest + " 小时后成熟。";
        return summary;
    }

    '''.replace('@PLOTS@', ', '.join(plots)).replace('@TIMES@', ', '.join(times))
    anchor = 'public function accessGarden():void {'
    text = text.replace(anchor, helper + anchor)
    text = text.replace('player.farmingLevel + " 级。现在播种，"',
                        'player.farmingLevel + " / " + player.maxFarmingLevel() + " 级。现在播种，"')
    text = text.replace('Han.scene("Check your harvests.","Camp/Garden")',
                        r'plotSummary() + "\n" + Han.scene("Check your harvests.","Camp/Garden")')
    prompt = 'outputText(Han.scene("You take a tour of your garden and survey your crops for readied harvests.","Camp/Garden"));'
    text = text.replace(prompt, prompt + r' outputText("\n" + plotSummary());')
    text = re.sub(r'(outputText\(Han\.scene\("<b>You can\'t store all the seeds[^\n]+;)',
                  r'\1\n            outputText(harvestNote(IngredientName));', text)
    text = text.replace('var FE:Number = 20 + player.level;', r'''outputText("\n本批将在 " + timeUntilHarvest() + " 小时后成熟。");
        var FE:Number = 20 + player.level;''', 1)
    text = text.replace('outputText("收获：" + Han.scene(IngredientName,"Camp/Garden") + " ×5。");',
                        r'''outputText("地块 " + plot + " 收获：" + Han.scene(IngredientName,"Camp/Garden") + " ×5。");
            var harvestIndex:int = seedNames().indexOf(IngredientName);
            if (harvestIndex >= 0) outputText("草药袋里现有 " + herbStock()[harvestIndex == 5 ? 6 : harvestIndex] + " 份。");''')
    # The bag contains nectar in slot six; the sixth seed (ginseng) is
    # stored in slot seven. Use the actual bag slot for each transfer.
    for slot, item in enumerate(('HEALHERB', 'MOONGRASS', 'SNAKEBANE', 'IRONWEED', 'BLADEFERN', 'RAUNENECT', 'GINSENG'), 1):
        stock = f'IngrediantBagSlot{slot:02}'
        key = 'CoC.instance.consumables.' + item
        counts = f'"背包：" + player.itemCount({key}) + " 份。草药袋：" + {stock} + " / " + {stock}Cap + "。"'
        put = ', putInHerbIntoHerbBag, ' + key + ')'
        text = text.replace(put + ';', put + '.hint("存入 1 份。\\n" + ' + counts + ');')
        take = ', putOutHerbFromHerbBag, ' + key + ').hint('
        text = text.replace(take, take + counts + ' + "\\n" + ')
    return text


def _camp_destinations(text):
    text = text.replace('SceneLib.garden.accessGarden).hint("Manage your garden of medicinal plants.")',
                        'SceneLib.garden.accessGarden).hint(SceneLib.garden.plotSummary())')
    text = text.replace('cabinProgress.initiateCabin).hint("Work on your cabin.")',
                        'cabinProgress.initiateCabin).hint(cabinProgress.cabinPlan())')
    text = text.replace('cabinProgress.initiateCabin).hint("Enter your cabin.")',
                        'cabinProgress.initiateCabin).hint(SceneLib.dungeons.cabin.furnitureProgress())')
    text = text.replace('campUpgrades.buildCampMembersCabinsMenu).hint("Work on your camp members cabins.")',
                        'campUpgrades.buildCampMembersCabinsMenu).hint(Han.tr("Work on your camp members cabins.","p0") + '
                        '"\\n已扩建 " + flags[kFLAGS.ANTHILL_EXPANSION] + " / 2 间。")')
    text = text.replace('.hint("You can cut some trees here to get wood.")',
                        '.hint(camp.cabinProgress.gatheringTrip(true))')
    return re.sub(r'\.hint\("You can mine here to get stones, gems and maybe even some rare ores\.[^"]*"\)',
                  '.hint(camp.cabinProgress.gatheringTrip(false))', text)


def _gathering_runs(text):
    # Mouse Town charges before the random roll. The camp's supply handlers
    # discard any excess. Read the price and possible yields without rolling.
    anchor = 'public function MouseTownMining():void {'
    text = text.replace(anchor, r'''private function gatheringQuote(label:String, fee:int, stock:Number, cap:Number,
        low:int, high:int):String {
    var free:int = Math.max(0, cap - stock);
    var minimum:int = Math.min(free, low * prosperityvar);
    var maximum:int = Math.min(free, high * prosperityvar);
    var note:String = label + "库存：" + stock + " / " + cap + "。";
    if (free == 0) note += "已满，出发也无法入库。";
    else if (minimum == maximum) note += "本次可入库 " + minimum + "。";
    else note += "本次可入库 " + minimum + "～" + maximum + "。";
    return note + "\n立即扣除 " + fee + " 颗宝石，4 小时后返营。" +
        (player.gems < fee ? "\n宝石不足仍会扣款，余额将变为 " + (player.gems - fee) + " 颗。" :
        "余 " + (player.gems - fee) + " 颗。");
}
''' + anchor)
    for action, label, field, cap in (
            ('Wood', '木材', 'WoodResc', 'Wood'), ('Nails', '钉子', 'NailsResc', 'Nails'),
            ('Stone', '石料', 'StonesResc', 'Stones'), ('Scrap', '金属片', 'MetalPieces', 'MetalPieces')):
        callback = 'Do' + action + 'Run'
        start = text.index('function ' + callback + '():void')
        body = text[start:text.index('\n}', start)]
        fee = re.search(r'player\.gems -= (\d+);', body)[1]
        yields = [int(n) for n in re.findall(r'= (\d+) \* prosperityvar;', body)]
        button = ', ' + callback + ')'
        text = text.replace(button + ';', button +
                            f'.hint(gatheringQuote("{label}", {fee}, CampStatsAndResources.{field}, '
                            f'camp.campUpgrades.checkMaterialsCap{cap}(), {min(yields)}, {max(yields)}));')
    return text


def _carpentry_prices(text):
    # The original dialogue quotes the base rate even after a bargaining
    # bonus. Reuse each sale's local arithmetic for the preview: only wood
    # and stone stack both bonuses, and they have separate price caps.
    for material, unit in [('Nails', '枚'), ('Wood', '份'), ('Stone', '份')]:
        name = 'carpentryShopSell' + material
        start = text.index('private function ' + name + 'Amount(')
        sale = text.index('private function ' + name + 'Yes()', start)
        end = text.index('doNext(' + name + ');', sale)
        calculation = text.index('var ', sale)
        credit = text.index('player.gems += ', calculation)
        local_price = text[calculation:credit].strip().replace('\n\t\t', '\n\t')
        payout = text[credit + len('player.gems += '):text.index(';', credit)]
        block = text[start:end].replace('outputText(', local_price + '\n\toutputText(', 1)
        # Both lines put the old price immediately before the gems suffix.
        block = re.sub(r' \+ (?:\w+|\(\w+ \* \d+\)) \+ Han\.scene\(" gems([.,])',
                       r' + ' + payout + r' + Han.scene(" gems\1', block)
        block = re.sub(r' \(CampStatsAndResources\.\w+[^?\n]*\? Han\.scene\("piece",'
                       r'"Places/TelAdre"\) : Han\.scene\("pieces","Places/TelAdre"\)\)',
                       ' "' + unit + '"', block)
        text = text[:start] + block + text[end:]
    return text


def apply(c, patch, addhan):
    path = c / 'classes/Scenes/Camp/CampUpgrades.as'
    addhan(path, _upgrades(_shortfalls(path.read_text('utf-8-sig'))))
    path = c / 'classes/Scenes/Camp.as'
    text = _defenses(_shortfalls(path.read_text('utf-8-sig')))
    addhan(path, _camp_destinations(_training(_fishery(text))))
    for scene, display in (('Camp/CabinProgress', _cabin), ('Dungeons/YourCabin', _furniture), ('Camp/Garden', _garden)):
        path = c / ('classes/Scenes/' + scene + '.as')
        addhan(path, display(path.read_text('utf-8-sig')))
    patch('classes/PlayerInfo.as',
          ('+ camp.FisheryDailyProduction() +', '+ Math.max(0, camp.FisheryDailyProduction()) +'))
    path = c / 'classes/Scenes/Places/RuinedTownRebuilt.as'
    addhan(path, _gathering_runs(path.read_text('utf-8-sig')))
    path = c / 'classes/Scenes/Places/TelAdre.as'
    addhan(path, _carpentry_prices(path.read_text('utf-8-sig')))
    patch('classes/Scenes/Places/TelAdre.as',
          (', carpentryShopBuySet);', ''', carpentryShopBuySet).hint(player.hasKeyItem("Carpenter's Toolbox") >= 0 ?
            "已有木匠工具箱。" : "木匠工具箱，200 颗宝石。用于营地建设，附《木匠指南》。买到后还可购买钉子盒。");'''),
          (', carpentryShopBuySet2);', ''', carpentryShopBuySet2).hint(flags[kFLAGS.MATERIALS_STORAGE_UPGRADES] >= 2 ?
            "已有钉子盒。" : "50 颗宝石。钉子上限从 250 增至 1,000。买到后可在营地建造木材库。");'''),
          (', carpentryShopBuySet3);', ''', carpentryShopBuySet3).hint(flags[kFLAGS.MATERIALS_STORAGE_UPGRADES] >= 6 ?
            "已有《石造建筑指南》。" : "《石造建筑指南》，100 颗宝石。学会为切磋擂台铺设石地板。");'''))
