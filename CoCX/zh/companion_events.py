"""Project companion events without changing names, counters or menu gates."""
import re


def monk_dialogue(source):
    # In these conversations state 5 is Joy, all other speaking states are
    # Jojo. English possessives sometimes test state 4 instead. In Chinese
    # those fragments belong to the surrounding sentence, not to the subject.
    pronoun = re.compile(
        r'\(flags\[kFLAGS\.JOJO_BIMBO_STATE\]\s*(?:==|!=)\s*[45]\s*\?\s*"(\w+)"\s*:'
        r'\s*flags\[kFLAGS\.JOJO_BIMBO_STATE\]\s*(?:==|!=)\s*[45]\s*\?\s*"(\w+)"\s*:\s*""\)')
    terms = {
        ('Joy', 'Jojo'): '(flags[kFLAGS.JOJO_BIMBO_STATE] == 5 ? "Joy" : "Jojo")',
        ('she', 'he'): '(flags[kFLAGS.JOJO_BIMBO_STATE] == 5 ? "她" : "他")',
        ('Her', 'His'): '""', ('her', 'him'): '""', ('himself', 'herself'): '""',
    }
    for begin, end in (('jojoTalkVillage', 'apparantlyJojoDOESlift'), ('JoJoyBimboTalk', 'JoJoyGender')):
        first = source.index('function ' + begin + '(')
        last = source.index('function ' + end + '(', first)
        talk = pronoun.sub(lambda m: terms.get(m.groups(), m[0]), source[first:last])
        talk = talk.replace(' + "" + " " + ', ' + ').replace(' + "" + ', ' + ')
        # The old role-play exchange has three unclosed italic spans.
        for tail in ('circumstances aside. ', r'of that, at least.  \n\n', r'put it on for you.\n \n\n'):
            talk = talk.replace(tail + '"', tail + '" + "</i>"')
        source = source[:first] + talk + source[last:]
    return source


def prayers(c, patch):
    # Only the additions before createStatusEffect are read-only. Mirror
    # those in the tooltip, keeping the prayer and its effects untouched.
    path = 'classes/Scenes/Places/TempleOfTheDivine.as'
    source = (c / path).read_text('utf-8-sig')
    start = source.index('var blessingPower:Number = 0;')
    end = source.index('player.createStatusEffect(StatusEffects.BlessingOfDivineMarae', start)
    anchor = 'public function PlayerPrayAtTemple():void {'
    preview = '''private function maraeBlessingHint():String {
        ''' + source[start:end].rstrip() + '''
        return "本次祝福：白魔法威力与治疗量各 +" + Math.round(blessingPower * 100) + "%。";
    }
    '''
    hint = 'Han.scene("Pray to Marae for empowered white magic.","Places/TempleOfTheDivine")'
    locked = '''Han.scene("You haven't restored this altar yet.","Places/TempleOfTheDivine")'''
    reasons = []
    for slot, god in [(1, 'Taoth'), (2, 'Fera'), (4, 'Fenrir')]:
        button = f'addButtonDisabled({slot}, "{god}", '
        reasons.append((button + locked, button + f'flags[kFLAGS.TEMPLE_OF_THE_DIVINE_{god.upper()}] != 1 '
                        f'? "请先修复 {god} 的祭坛。" : ' + locked))
    patch(path, (anchor, preview + anchor), (hint, hint + ' + "\\n" + maraeBlessingHint()'), *reasons)


def _wedding_choices(patch):
    # The temple flag is set by speaking to Sapphire after restoring
    # Marae's altar. It doesn't require renovating the entire temple.
    patch('classes/Scenes/Places/TempleOfTheDivine.as',
          ('else addButton(btn, name, fun);',
           '''else addButton(btn, name, fun).hint("消耗 50 份石料，耗时 8 小时。"
                + (name == "Marae" ? "修好后，找 Sapphire 询问「婚礼」即可请她主婚。" : ""));'''))
    patch('classes/Scenes/Places/TempleOfTheDivine/Sapphire.as',
          ('talkWeddings).hint("Ask if you can have a wedding in the temple.");',
           '''talkWeddings).hint("Ask if you can have a wedding in the temple." + "\\n" +
                (flags[kFLAGS.TEMPLE_OF_THE_DIVINE_MARAE] ? "祭坛已经修好。交谈后即可在此举办婚礼。" :
                 "先向 Sapphire 打听「众神殿」，再到「修缮 → 祭坛」修复 Marae 祭坛。"));'''))
    patch('classes/Scenes/NPCs/Michiko.as',
          ('"LoveInMareth", campMichikoTalkMarriage);',
           '"LoveInMareth", campMichikoTalkMarriage).hint("了解玛雷斯的婚俗。向 Etna 或 Alvina 求婚前，需要先谈过这件事。");'))

    # The ring is a normal inventory item rather than a key item.
    ring_hint = '''.hint((player.hasItem(jewelries.ENDGRNG, 1)
            ? "已备好订婚戒指。正式求婚时消耗 1 枚。" : "要先买一枚订婚戒指。去特尔阿德雷的珠宝店，选「特殊戒指」。")
            + (SceneLib.templeofdivine.canMarry() ? "众神殿已可举办婚礼。" :
               "修复众神殿的 Marae 祭坛，再找 Sapphire 询问「婚礼」。"))'''
    for name, button in [('ChiChiFollower', 'addButton(0, "Wedding", chichiSex1)'),
                         ('EtnaFollower', 'addButton(6, "Marriage", etnaMarriage)')]:
        patch('classes/Scenes/NPCs/' + name + '.as', (button, button + ring_hint))

    # Kiha supplies her own ring. Both affirmative answers are engagements;
    # only the first takes the player straight to the wedding.
    patch('classes/Scenes/NPCs/KihaFollower.as',
          ('outputText((player.hasCock() ? "y" : "Y") + "ou begin to drool from your lower lips, ");',
           'outputText("你的阴唇间渗出了爱液。");'),
          # The original checks are reversed for an outfit with just one piece.
          ('''if (!player.armor.isNothing)
                    outputText("your [undergarment] displaced, ");
                if(!player.lowerGarment.isNothing)''',
           '''if (!player.lowerGarment.isNothing)
                    outputText("your [undergarment] displaced, " + (player.armor.isNothing ? "。" : "，"));
                if (!player.armor.isNothing)'''),
          ('addButton(1, "YES!", KihaProposalYes)',
           'addButton(1, "直接办婚礼", KihaProposalYes).hint("答应求婚，时间推进 3 天，随后举行婚礼。婚礼中会有战斗。")'),
          ('addButton(2, "Repair 1st", KihaProposalRepair);',
           'addButton(2, "先订婚", KihaProposalRepair).hint("答应求婚，婚礼留到以后。修好 Marae 祭坛并找 Sapphire 问过婚礼后，可回营筹备。");'),
          ('addButton(3, "Maybe", KihaProposalDelay);',
           'addButton(3, "再考虑", KihaProposalDelay).hint("暂不答复，之后可以再提这件事。");'),
          ('addButton(4, "No", KihaProposalNo);',
           'addButton(4, "拒绝求婚", KihaProposalNo).hint("明确拒绝。这个选项会关闭求婚入口。若只是想晚点答复，请选「再考虑」。");'),
          ('"You need to repair the temple first!"',
           '"请先修复众神殿的 Marae 祭坛，再找 Sapphire 询问「婚礼」。"'),
          ('"WeddingReady", KihaWedding2)',
           '"WeddingReady", KihaWedding2).hint("使用 Kiha 的星火指环，进入婚礼。婚礼中会有战斗，建议先存档。")'))

    patch('classes/Scenes/NPCs/ZenjiScenes.as',
          ('addButton(0, "Yes", ZenjiMarriageSceneCuatro, 1);',
           'addButton(0, "我愿意", ZenjiMarriageSceneCuatro, 1);'),
          ('addButton(1,"No", ZenjiMarriageSceneCuatro, 2);',
           '''addButton(1, "当场悔婚", ZenjiMarriageSceneCuatro, 2)
                    .hint("此时反悔，本周目将无法再见到 Zenji，也无法进入巨魔村。原版这条分支没有返回按钮。");'''),
          ('public function ZenjiMarriagePreCheck():Boolean{',
           r'''private function proposalProgress():String {
            var s:String = "相恋 " + ZenjiLoverDays + "/20 天，交谈 " + ZenjiTalkCount
                + "/15 次，同寝 " + ZenjiSleepCount + "/5 次。";
            if (TrollVillage.ZenjiVillageStage <= 0) s += "\n先处理 Zenji 在巨魔村的烦恼。";
            var charm:int = player.hasKeyItem("Jabala's Charm");
            if (charm < 0) s += "\n到巨魔村拜访 Jabala，取得她的护身坠。";
            if (charm == 0) s += "\n已持有护身坠，但原版求婚判定无法识别排在关键物品首位的护身坠。";
            if (!player.hasItem(jewelries.ENDGRNG, 1)) s += "\n还需准备一枚订婚戒指。";
            return s;
        }

        public function ZenjiMarriagePreCheck():Boolean{'''),
          (r'he’s not ready for marriage. Perhaps another time?\n");',
           r'he’s not ready for marriage. Perhaps another time?\n" + proposalProgress());'),
          (r'perhaps you should propose with the engagement ring you have?\n");',
           r'''perhaps you should propose with the engagement ring you have?\n" +
                    (sceneHunter.canMarry() ? "正式求婚会消耗 1 枚订婚戒指。" : "你已有配偶，Zenji 会拒绝求婚，不消耗戒指。"));'''))


def _garden_services(c, addhan):
    # Rathazul's recipes use slots 1–6. The sixth *seed* is ginseng,
    # stored in slot 7, since alraune nectar cannot be planted.
    path = c / 'classes/Scenes/Camp/Garden.as'
    s = path.read_text('utf-8-sig')
    seeds = re.findall(r'if \(Item == \d+\) herb = ("[^"]+");', s)
    stock = ', '.join(f'IngrediantBagSlot{i:02}' for i in range(1, 8))
    capacity = ', '.join(f'IngrediantBagSlot{i:02}Cap' for i in range(1, 8))
    helpers = r'''private function seedNames():Array {
        return [@SEEDS@];
    }
    private function herbStock():Array {
        return [@STOCK@];
    }
    private function harvestNote(herb:String):String {
        var index:int = seedNames().indexOf(herb);
        if (index < 0) return "";
        if (index == 5) index = 6;
        var caps:Array = [@CAPS@];
        var stored:int = herbStock()[index];
        var room:int = caps[index] - stored;
        return "\n草药袋：" + stored + " / " + caps[index] + "。"
            + (room < 5 ? "还需腾出 " + (5 - room) + " 份空间，作物会留在田里。" :
               "收获后共 " + (stored + 5) + " 份。");
    }
    private function seedNote(item:int):String {
        var stock:int = herbStock()[item == 6 ? 6 : item - 1];
        return Han.scene(seedNames()[item - 1],"Camp/Garden") + "：现有 " + stock +
            " 份，播种后剩 " + (stock - 1) + " 份。\n" + timeUntilHarvest() + " 小时后可收获 5 份。";
    }

    '''
    helpers = helpers.replace('@SEEDS@', ', '.join(seeds)).replace('@STOCK@', stock).replace('@CAPS@', capacity)
    anchor = 'private function timeUntilHarvest():Number {'
    s = s.replace(anchor, helpers + anchor)
    anchor = 'outputText("You move over to your gardening fields. You can plant and grow herbs here.");'
    s = s.replace(anchor, anchor + r'''
        outputText("\n农耕 " + player.farmingLevel + " 级。现在播种，" + timeUntilHarvest() + " 小时后成熟。");
        if (player.farmingLevel < 50)
            outputText("升至 " + (5 * (1 + Math.floor(player.farmingLevel / 5))) +
                       " 级可多开 1 块药田，新作物少等 12 小时。");
        if (IngrediantBagSlot07Cap == 0)
            outputText("\n农耕达到 5 级后，找 Giacomo 买低级草药袋，才能存放和种植人参。");''')
    s = s.replace('outputText("Which plot would you like to use?");',
                  r'outputText(seedNote(Item) + "\n\n");' + '\n\t\toutputText("Which plot would you like to use?");')
    anchor = 'outputText("Planting a new herb will consume one of your herbs, proceed anyway?");'
    s = s.replace(anchor, r'outputText("地块 " + plot + "　" + seedNote(Item) + "\n\n");' + '\n\t\t' + anchor)
    for i in range(1, 7):
        call = f'Seed1, {i}).hint("Plant new seeds."'
        s = s.replace(call, call + rf' + "\n" + seedNote({i})')
    for i in range(1, 13):
        plot = f'GardenSlot{i:02}'
        label = f'"{i:02}·" + Han.scene({plot},"Camp/Garden")'
        ready = f'({plot}Time > 0 ? "还需 " + {plot}Time + " 小时。" : "已成熟，可收获。")'
        s = s.replace(f'"-{i:02}-", curry(Seed2, Item, {i})', f'"地块 {i:02}", curry(Seed2, Item, {i})')
        s = s.replace(f'"-{i:02}-", "This plot is already occupied.',
                      f'{label}, {ready} + "This plot is already occupied.')
        s = s.replace(f'"-{i:02}-", Harvest2,{plot}, {i}).hint("Harvest your ingredients.")',
                      f'{label}, Harvest2,{plot}, {i}).hint("Harvest your ingredients." + harvestNote({plot}))')
        s = s.replace(f'"-{i:02}-","Your crops are still growing."',
                      f'{label}, "Your crops are still growing." + {ready}')

    # A single craft has its own roll before the five common rolls in
    # HerbalismCraftItem4. Show the possible range without consuming RNG.
    anchor = 'private function HerbalismCraftItem(Item:Number, IngrediantName:String, CraftingResult:String):void {'
    s = s.replace(anchor, r'''private function batchNote(item:int, amount:int):String {
        var stock:int = herbStock()[item - 1];
        if (stock < amount) return "草药袋里只有 " + stock + " 份原料，还差 " + (amount - stock) + " 份。";
        var factor:int = player.hasPerk(PerkLib.NaturalHerbalism) ? 3 : 1;
        var text:String = "消耗 " + amount + " 份原料，剩余 " + (stock - amount) +
            " 份。\n药剂袋需有一格至少能再放 " + (amount * factor) + " 份。";
        if (player.hasPerk(PerkLib.SkilledHerbalist)) {
            var rolls:int = amount == 1 ? 6 : 5;
            text += "\n熟练草药师：额外判定 " + rolls + " 次，每次有 " +
                (100 - skilledHerbalistExtraChance()) + "% 的几率多制 " + factor + " 份。";
            text += "\n本批共可制 " + (amount * factor) + " 至 " + ((amount + rolls) * factor) + " 份。";
        } else text += "\n本批共可制 " + (amount * factor) + " 份。";
        return text;
    }

    ''' + anchor)
    for batch, method in [(1, 2), (5, 3)]:
        call = f'HerbalismCraftItem{method}, Item, IngrediantName, CraftingResult)'
        s = s.replace(call + ';', call + f'.hint(batchNote(Item, {batch}));')
        for i in range(1, 11):
            call = f'HerbalismCraftItem{method}a, Item, {i}, CraftingResult'
            slot = f'PotionsBagSlot{i:02}'
            s = s.replace(f'"-{i:02}-", {call}', f'"{i:02}·" + {slot} + "/" + {slot}Cap, {call}')
    anchor = 'outputText("In which slot do you want to store the crafted potion?");'
    s = s.replace(anchor, anchor + r'''
        outputText("\n数字为格号和已有数量／容量。选定后立即制作。");''')
    # The potion switch consumes one dose before checking for a perfume
    # effect. Swift Consume only returns directly to combat for poultices.
    anchor = 'public function PotionMenu(page:int = 1):void {'
    s = s.replace(anchor, r'''private function doseNote(name:String, slot:int, amount:int):String {
        var text:String = "第 " + slot + " 格：" + Han.scene(name,"Camp/Garden") +
            "，使用后剩 " + (amount - 1) + " 份。";
        if (name == "Perfume" && player.isAlraune()) return text + "\n你是花妖，仍会消耗香水，但不会获得效果。";
        text += "\n" + SceneLib.combat.potionPreview(name);
        if (name == "Poultice" && player.hasPerk(PerkLib.SwiftConsume)) text += "\n快速服用：用药后可继续行动。";
        if (name == "Stimulant" && player.hasPerk(PerkLib.ChemicalRage)) {
            var amountWrath:Number = Math.round(player.maxWrath() * 0.2);
            if (player.gaindHoldWithAllHandBonus()) amountWrath *= 2;
            text += "\n化学狂暴：额外获得 " + amountWrath + " 点怒气，最多恢复至 " + player.maxOverWrath() + " 点。";
        }
        return text;
    }

    ''' + anchor)
    for i in range(1, 7):
        slot = f'PotionsBagSlot{i:02}'
        call = f'PotionMenuUse, {slot}Potion, {i})'
        s = s.replace(call + ';', call + f'.hint(doseNote({slot}Potion, {i}, {slot}));')
    addhan(path, s)


def _cabin_supplies(c, addhan):
    path = c / 'classes/Scenes/Camp/CabinProgress.as'
    s = path.read_text('utf-8-sig')
    # Camp shortcuts go through explorer.done's uninitialized return
    # (one hour). In the field it uses the requested minutes, or the
    # encounter's normal time for bare hands and the goblin mech.
    anchor = 'public function canGatherWoods():Boolean {'
    helpers = r'''private function supplyPreview(wood:Boolean, amount:int, quick:Boolean = false):String {
            var held:Number = wood ? CampStatsAndResources.WoodResc : CampStatsAndResources.StonesResc;
            var cap:Number = wood ? camp.campUpgrades.checkMaterialsCapWood() : camp.campUpgrades.checkMaterialsCapStones();
            var kept:Number = Math.min(amount, Math.max(0, cap - held));
            var text:String = (wood ? "木材" : "石料") + "库存：" + held + " / " + cap +
                "。本次可采 " + amount + "，入库 " + kept + "。";
            if (amount > kept) text += "超出的 " + (amount - kept) + " 无法保留。";
            if (!explorer.inEncounter) return text + "\n从地点菜单出发，1 小时后回营。";
            return text + (quick ? "\n本次采集耗时 10 分钟。" : "\n本次采集耗时 2 小时。");
        }

        private function woodcuttingNote(method:Function):String {
            var strength:Number = player.strStat.core.value + player.strStat.train.value;
            var amount:Number = 10 + strength * 4;
            var mech:Boolean = method == cutTreeMechTIMBER && player.isInGoblinMech();
            if (mech) amount = 22 + strength * 5;
            else if (method == getHelpFromKiha) amount = 20 + strength * 8;
            else if (method == cutTreeMechTIMBER) {
                amount = 13 + strength * 4;
                if (player.weapon == weapons.TMACGRSW || player.weapon == weapons.TRIPPER1 || player.weapon == weapons.TRIPPER2)
                    amount = Math.round(amount * 1.5);
            } else if (method == cutTreeTIMBER && player.weapon == weapons.DL_AXE_) amount = Math.round(amount * 1.5);
            return supplyPreview(true, int(amount), mech || method == punchTreeMinecraftStyle) +
                (mech ? "\n使用机甲锯刃不增加疲劳。" : "\n基础疲劳：" + gatherWoodsORquarrySiteMineCost() + " 点。");
        }

        private function quarryNote(night:Boolean):String {
            var cost:Number = gatherWoodsORquarrySiteMineCost();
            var spare:Number = player.maxOverFatigue() - player.fatigue;
            if (spare < cost) return "\n开采需预留 " + cost + " 点疲劳额度，还差 " + Math.ceil(cost - spare) + " 点。请先休息。";
            var amount:int = int(13 + (player.strStat.core.value + player.strStat.train.value) * player.miningLevel);
            var text:String = "\n" + supplyPreview(false, amount) + "基础疲劳：" + cost + " 点。";
            var guaranteed:Boolean = player.miscJewelry1 == miscjewelries.MINPBAG || player.miscJewelry2 == miscjewelries.MINPBAG;
            text += "\n" + (guaranteed ? "采矿奇才袋：必出矿石。" : "有 25% 的几率采到矿石。") + "另有 10% 的几率挖到宝石。";
            var level:Number = player.miningLevel;
            var moonPick:Boolean = player.hasKeyItem("Moonstone Pickaxe") >= 0;
            if (moonPick) level += 7;
            if (player.hasKeyItem("Mithril Pickaxe") >= 0) level += 2;
            if (player.hasKeyItem("Orichalcum Pickaxe") >= 0) level += 3;
            if (player.hasKeyItem("Adamantine Pickaxe") >= 0) level += 3;
            if (player.hasKeyItem("Skymetal Pickaxe") >= 0) level += 5;
            var ores:Array = ["锡矿石", "铜矿石"];
            if (level > 4) ores.push("铁矿石");
            if (level > 9 && (night || moonPick)) ores.push("月长石");
            if (level > 14) ores.push("秘银");
            if (level > 24) ores.push("精金");
            return text + "\n按当前采矿等级和矿镐估算（合计 " + level + " 级）：" + ores.join("、") + "。";
        }

        '''
    s = s.replace(anchor, helpers + anchor)
    s = re.sub(r'(addButton\(\d+, "[^"]+", (cutTreeTIMBER|cutTreeMechTIMBER|punchTreeMinecraftStyle|getHelpFromKiha)\));',
               r'\1.hint(woodcuttingNote(\2));', s)
    s = s.replace('quarrySiteMine, true);', 'quarrySiteMine, true).hint("夜间采矿：21:00 至次日 05:59。" + quarryNote(true));')
    s = s.replace('quarrySiteMine).hint("Some ores may only be available at night.");',
                  'quarrySiteMine).hint("Some ores may only be available at night." + quarryNote(false));')
    s = s.replace('quarrySitePickaxe);',
                  'quarrySitePickaxe).hint("拾取旧矿镐和破旧矿石袋。拾取后会重新进入采石场，解锁进度再加 1（最多 5）。");')
    for slot, name in [(1, '伐木场'), (2, '采石场')]:
        marker = f'player.addStatusValue(StatusEffects.ResourceNode1, {slot}, 1);'
        count = f'player.statusEffectv{slot}(StatusEffects.ResourceNode1)'
        s = s.replace(marker, marker + f'\n\t\t\t\tif ({count} < 5) outputText("\\n「地点 → {name}」解锁进度：" + {count} + " / 5。\\n");')

    # Display the shortfall before "Yes"; use the actual four deductions,
    # since the camp construction menu does not manage these cabin stages.
    for stage, nails, wood in re.findall(
            r'private function doCabinWork(\d)\(\):void\s*\{[^{}]*?NailsResc -= (\d+);\s*CampStatsAndResources.WoodResc -= (\d+);', s):
        first = s.index('private function buildCabinPart' + stage + '():void')
        at = s.index('SceneLib.camp.campUpgrades.checkMaterials();', first)
        at = s.index(';', at) + 1
        s = s[:at] + rf'''
            var nailGap:Number = {nails} - CampStatsAndResources.NailsResc;
            var woodGap:Number = {wood} - CampStatsAndResources.WoodResc;
            if (nailGap > 0) outputText("还差 " + nailGap + " 枚钉子。");
            if (woodGap > 0) outputText("还差 " + woodGap + " 份木材。");
            if (nailGap <= 0 && woodGap <= 0) outputText("材料齐全。施工基础疲劳：" + (2 * gatherWoodsORquarrySiteMineCost()) + " 点。");
            outputText("\n");''' + s[at:]
    addhan(path, s)


def _rathazul_services(patch):
    # The invitation is offered on an actual encounter, not on returning
    # from the shop. PlayerEvents resets a declined offer at midnight.
    anchor = 'private function rathazulWorkOffer():Boolean {'
    patch('classes/Scenes/NPCs/Rathazul.as',
          (anchor, r'''private function rathazulTradeNote():String {
    var trades:int = player.statusEffectv2(StatusEffects.MetRathazul);
    var text:String = "\n已计入的交易：" + trades + " 笔。现有宝石：" + player.gems + " 颗。";
    if (trades < 5) text += "\n满 5 笔可委托调制蝎化剂。";
    if (trades < 8) text += "\n满 8 笔可选更多染发剂颜色。";
    return text;
}

private function rathazulStockNote():String {
    var trades:int = player.statusEffectv2(StatusEffects.MetRathazul);
    var cost:int = flags[kFLAGS.AMILY_MET_RATHAZUL] >= 2 ? 50 : 100;
    var text:String = "\n单价：" + cost + " 颗宝石。现有：" + player.gems + " 颗。";
    if (!player.hasStatusEffect(StatusEffects.CampRathazul)) text += "\n需先邀请 Rathazul 入营。";
    if (trades < 4) text += "\n交易进度：" + trades + " / 4 笔。";
    return text;
}

''' + anchor),
          ('offered = rathazulWorkOffer();', r'''if (!player.hasStatusEffect(StatusEffects.CampRathazul)) {
        var deals:int = player.statusEffectv2(StatusEffects.MetRathazul);
        if (deals < 2) {
            outputText("\n<b>邀请入营：" + deals + " / 2 笔交易。</b>请他净化药剂，或购买染发剂、护肤油等商品。"
                + "满 2 笔后，白天再到湖畔找他。\n\n");
        } else {
            outputText(player.statusEffectv3(StatusEffects.MetRathazul) == 1 ?
                "\n今天已经谈过入营的事，明天白天可再到湖畔找他。\n\n" :
                "\n已满足入营条件，白天再次在湖畔遇到他时可谈入营的事。\n\n");
        }
    }
    offered = rathazulWorkOffer();'''),
          ('''.hint("Check Rathazul's wares.");''', '''.hint("Check Rathazul's wares." + rathazulTradeNote());'''),
          ('''"Rathazul isn't currently producing this item or you can't afford to buy it.");''',
           '''"Rathazul isn't currently producing this item or you can't afford to buy it." + rathazulStockNote());'''))


def _curse_relief(patch):
    # Match Creature.removeCurse without calling it: the three tiers have
    # separate limits, and only sensitivity is harmful when positive.
    preview = r'''private function curseRelief(mult:Boolean, limits:Array):String {
    var stats:Array = ["str","spe","tou","int","wis","lib","sens"];
    var names:Array = ["力量","速度","体质","智力","智慧","性欲","敏感度"];
    var tags:Array = ["Weakened","Drained","Damaged"];
    var changes:Array = [];
    for (var index:int = 0; index < stats.length; index++) {
        var sensitivity:Boolean = stats[index] == "sens";
        if (mult && sensitivity) continue;
        var stat:String = stats[index] + (mult ? ".mult" : "");
        var relief:Number = 0;
        for (var tier:int = 0; tier < limits.length; tier++) {
            var value:Number = player.statStore.findBuffableStat(stat).valueOfBuff(tags[tier]);
            var penalty:Number = sensitivity ? value : -value;
            if (penalty > 0) relief += Math.min(limits[tier], penalty * (mult ? 100 : 1));
        }
        if (relief > 0) changes.push(names[index] + (sensitivity ? " −" : " +")
            + Math.round(relief * 100) / 100 + (mult ? " 个百分点" : " 点"));
    }
    return "\n" + (mult ? "倍率" : "固定值") + "：" + (changes.length
        ? changes.join("、") + "。" : "这次没有能减轻的诅咒。");
}

'''
    for scene, method in (('NadiaFollower', 'CuringCurseScene1'),
                          ('AyaneFollower', 'ayaneCuringCurse'),
                          ('LunaFollower', 'nurseLuna')):
        anchor = f'public function {method}():void {{'
        patch(f'classes/Scenes/NPCs/{scene}.as', (anchor, preview + anchor))
    patch('classes/Scenes/NPCs/NadiaFollower.as',
          ('"Cure curses that affect stats non-multiplier bonuses.")',
           '"Cure curses that affect stats non-multiplier bonuses." + curseRelief(false, [20, 20, 20]))'),
          ('"Cure curses that affect stats multiplier bonsues.")',
           '"Cure curses that affect stats multiplier bonsues." + curseRelief(true, [20, 20, 20]))'),
          (', uncurseItemsMenu).disableIf',
           ', uncurseItemsMenu).hint("查看背包和身上已鉴定的诅咒装备。只检查宝石余额，不会扣款。").disableIf'))
    patch('classes/Scenes/NPCs/AyaneFollower.as',
          ('"Cure curse effects.");',
           '"Cure curse effects." + curseRelief(false, [15, 10, 5]) + curseRelief(true, [15, 10, 5]));'))


def _camp_gifts(patch):
    # Each scene uses a local button factory. Attach the preview before
    # disableIf so the inventory warning is still shown for missing items.
    patch('classes/Scenes/NPCs/AmilyScene.as',
          ('return addButton(num, item.shortName, fun)',
           '''var effect:String = "";
                if (fun == giveAmilyAPinkEgg) effect = "让 Amily 的阴茎和睾丸消失。";
                if (fun == giveAmilyAWhiteEgg) effect = "让 Amily 的乳头变长。";
                if (fun == giveAmilyABrownEgg) effect = "让 Amily 的臀部更丰满。";
                if (fun == giveAmilyAPurpleEgg) effect = "让 Amily 的胯部变宽。";
                if (fun == giveAmilySomeReducto) effect = "先选要缩小的部位。确认部位后消耗 1 份缩小膏。";
                if (fun == giveAmilySomePants) effect = "送给 Amily 一套衣服，换下她身上的破布。";
                if (fun == makeTheMouseAMilkCowMoo) effect = "增加泌乳量。当前：" + flags[kFLAGS.AMILY_LACTATION_RATE] + " / 5。";
                if (fun == giveAmilyPurifiedSuccubusMilk) effect = "让 Amily 的胸部变大。";
                if (fun == giveAmilyPureIncubusDraft) effect = flags[kFLAGS.AMILY_WANG_LENGTH] > 0
                    ? "增大 Amily 的阴茎。" : "让 Amily 长出阴茎。";
                if (fun == giveAmilyPureSuccubusDelight)
                    effect = flags[kFLAGS.AMILY_HAS_BALLS_AND_SIZE] > 0 ? "Amily 不想再增大睾丸，不会服用。"
                        : flags[kFLAGS.AMILY_WANG_LENGTH] > 0 ? "确认后让 Amily 长出睾丸。" : "Amily 需要先长出阴茎才肯服用。";
                if (fun == giveCorruptAmilySuccubusDelight)
                    effect = flags[kFLAGS.AMILY_HAS_BALLS_AND_SIZE] >= 6 ? "睾丸已达上限。" : "让 Amily 长出睾丸，或使已有的睾丸变大。";
                return addButton(num, item.shortName, fun).hint(effect, Han.tr(item.longName, "item"))'''),
          ('''!player.hasItem(item), "You don't have any!"''',
           r'''!player.hasItem(item), "++\n" + "You don't have any!"'''))
    patch('classes/Scenes/NPCs/MarbleScene.as',
          ('return addButton(num, item.shortName, fun)',
           '''var effect:String = "";
        if (item == consumables.PROBOVA)
            effect = "永久强化牛类特征。已服用 " + flags[kFLAGS.MARBLE_BOVA_LEVEL] + " / 2 剂。确认后耗时 1 小时。";
        if (item == consumables.P_LBOVA)
            effect = "推进净化，耗时 1 小时。已服用 " + flags[kFLAGS.TIMES_GIVEN_MARBLE_PURE_LABOVA] + " 剂。";
        if (item == consumables.P_DRAFT) effect = "让 Marble 长出阴茎，耗时 1 小时。";
        if (item == consumables.PINKEGG || item == consumables.L_PNKEG)
            effect = "让 Marble 的阴茎消失。两种大小的粉蛋效果相同，耗时 1 小时。";
        if (item == consumables.P_S_MLK) effect = flags[kFLAGS.MARBLE_BREAST_SIZE] >= 3
            ? "胸部已达上限，不会消耗魅魔乳。" : "确认后胸部增大一级，Marble 的欲望增加 5 点，最高 100 点。";
        if (item == consumables.REDUCTO) effect = flags[kFLAGS.MARBLE_BREAST_SIZE] <= 0
            ? "胸部已到下限，不会消耗缩小膏。" : "确认后胸部缩小一级，Marble 的欲望降低 5 点，最低 0 点。";
        if (item == consumables.LACTAID) effect = flags[kFLAGS.MARBLE_PURIFICATION_STAGE] >= 5
            ? "立即恢复奶量，Marble 的欲望增加 20 点。" : "耗时 1 小时，锻炼你的力量、体质和智力。";
        return addButton(num, item.shortName, fun).hint(effect, Han.tr(item.longName, "item"))'''),
          ('''!player.hasItem(item), "You don't have any!"''',
           r'''!player.hasItem(item), "++\n" + "You don't have any!"'''),
          (', breakUpWithMarble);', ', breakUpWithMarble).hint("分手前可再确认一次。分手后，Marble 不会再回到你身边。");'),
          ('"Sleep With",marbleSleepToggle);',
           '"Sleep With",marbleSleepToggle).hint("今后由 Marble 陪你入睡，替换当前的同寝安排。");'),
          ('"Sleep Alone",marbleSleepToggle);',
           '"Sleep Alone",marbleSleepToggle).hint("取消与 Marble 同寝的安排，不会分手。");'))


def apply(c, patch, addhan, *, extras=True):
    _curse_relief(patch)
    _camp_gifts(patch)
    _rathazul_services(patch)
    _cabin_supplies(c, addhan)
    _garden_services(c, addhan)
    _wedding_choices(patch)
    # Clara inherits the same method from Creature. The unqualified
    # reference prints a Function object; the attack describes the player.
    patch('classes/Scenes/NPCs/Clara.as',
          (' + multiCockDescriptLight + ', ' + Han.phrase(player.multiCockDescriptLight) + '))
    # Each has a hit printed separately and others whose opening
    # parenthesis is part of the preceding sentence in the scene table.
    for scene, opening in (('Sophie', '('), ('Alvina', ' (')):
        patch(f'classes/Scenes/NPCs/{scene}.as',
              (f'outputText("{opening}" + damage', 'outputText("（伤害：" + damage'),
              (r'+ damage + ")\n', r'+ damage + "）\n'))
    patch('classes/Scenes/NPCs/Zenji.as',
          ('"<b>([font-damage]" + damage + "[/font])</b>"',
           '"<b>[font-damage]" + damage + "[/font]</b> 点"'))
    patch('classes/Scenes/FollowerInteractions.as',
          ('simpleChoices("Fix Him",',
           r'''outputText("\n\n答应帮忙：腐化值 −5。交出纯净蜂蜜后，Jojo 会离开营地。\n赶走 Amily：腐化值 +10。");
    simpleChoices("Fix Him",'''),
          ('simpleChoices("Stop Her!",',
           r'''outputText("\n\n说服 Amily 需要 40 点智力，当前为 " + player.inte + "。无论选哪一项，都要花 1 小时。");
    simpleChoices("Stop Her!",'''))
    # Both answers follow an unfinished line of dialogue. The other
    # conversation only makes the pillow and nap optional, not the closing
    # sentence, which is needed even with silly mode off.
    patch('classes/Scenes/NPCs/SheilaScene.as',
          (r'else outputText("\n\n\"<i>Into girly boys instead',
           r'''else outputText("</i>”" + "\n\n\"<i>Into girly boys instead'''),
          ('''outputText(" and clutching the life-sized [name] bodypillow I made");''',
           '''outputText(" and clutching the life-sized [name] bodypillow I made");
        }'''),
          (r'''outputText(".  But it's not going to happen right now.</i>\"");''',
           r'''outputText(".  But it's not going to happen right now.</i>\"");
        if (silly()) {'''))
    # Neither the hot spring nor the fourth menu choice requires genitals.
    # Avoid sending a missing part to the parser on those two paths.
    patch('classes/Scenes/NPCs/Konstantin.as',
          # The optional apprenticeship memory belongs to the player, not the smith.
          ('outputText("You have to agree with him on this,',
           'outputText("</i>”");\n\t\t\t\toutputText("You have to agree with him on this,'),
          ('Well years of working in your past life. ");',
           'Well years of working in your past life. ");\n\t\t\t\toutputText("“<i>");'),
          ('addButton(2, "69", KonstantinSexMenu69)', 'addButton(2, "六九式", KonstantinSexMenu69)'),
          ('outputText(", ");', 'outputText("，");'),
          ('if (player.cockTotal() > 1) outputText("s");', ''),
          ('else outputText("your [cock] leaking pre in excitement ");',
           '''else if (player.hasCock()) outputText("your [cock] leaking pre in excitement ");
            else outputText("兴奋得浑身发颤");'''),
          ('else {\n\t\t\t\toutputText("poor prostate is smashed by',
           'else if (player.hasCock()) {\n\t\t\t\toutputText("poor prostate is smashed by'),
          ('outputText(". Above, your ursine stud seems close too.',
           '''else outputText("身体也随之一阵战栗，终于迎来了高潮");
            outputText(". Above, your ursine stud seems close too.'''),
          ('else outputText("Your own arousal gets a spike from this, your [cock] exploding',
           '''else if (!player.hasCock()) outputText("这一下，你自己也兴奋到了极点，浑身一颤");
            else outputText("Your own arousal gets a spike from this, your [cock] exploding'''))
    if extras:
        # The three callbacks need the first index from cockThatFits.
        # findCockWithType can return -1, which is truthy in AS3.
        patch('classes/Scenes/NPCs/NadiaFollower.as',
              ('if (player.cockThatFits(36, "length") >= 0 || player.findCockWithType(CockTypesEnum.TENTACLE, 1, -1, -1)) addButton(3, "Titfuck",',
               'if (player.cockThatFits(36, "length") >= 0) addButton(3, "Titfuck",'),
              ('"You\'re Too Big!");',
               '"You\'re Too Big!" + "需要至少一根长度小于 " + Han.dimension(36) + " 的阴茎。");'))
    patch('classes/Scenes/NPCs/NadiaFollower.as',
          (' + (tentacock >= 0 ? "" : "s") + ', ' + '),
          (' + (player.cocks.length == 1 ? "" : "s") + ', ' + '),
          ('against her womb") + ". ");', 'against her womb") + "。");'))
    patch('classes/Scenes/NPCs/MitziFollower.as',
          ('"cabin":"tent")+". "+(player.isNaked()', '"cabin":"tent")+"。"+(player.isNaked()'))
    p = c / 'classes/Scenes/NPCs/PhyllaScene.as'
    text = p.read_text('utf-8-sig')
    start = text.index('function scene(x:int):void')
    end = text.index('//Pure BJ:', start)
    scene = text[start:end]
    for word, phrase in (('it', '它'), ('them', '它们'), ('is', '终于')):
        scene = scene.replace('outputText("' + word + '");', 'outputText("' + phrase + '");')
    text = text[:start] + scene + text[end:]
    # In this reply the Chinese sentence continues without a pronoun.
    # Other scenes also use the same two literals, with different referents.
    text, replaced = re.subn(
        r'if \(player\.cockTotal\(\) == 2\) outputText\("it"\);\s*'
        r'else outputText\("them"\);\s*(?=outputText\("slowly\."\);)', '', text)
    if replaced != 1:
        raise ValueError('PhyllaScene: pronoun branch changed')
    begin = text.index('private function pureBJEnding(')
    end = text.index('var x:int = player.smallestCockIndex();', begin)
    scene = text[begin:end].replace('outputText(", ");', 'outputText("，");')
    scene = scene.replace('if (!linked) outputText(".");', 'if (!linked || flags[kFLAGS.TIMES_LINKED_BJ_SUCK] > 0) outputText("。");')
    addhan(p, text[:begin] + scene + text[end:])
    # Visiting Luna's pack is also possible before any children are born.
    patch('classes/Scenes/NPCs/LunaFollower.as',
          (' + (player.cocks.length == 1 ? "" : "s") + ', ' + '),
          (' + (player.cocks.length == 2 ? "" : "s") + ', ' + '),
          ('if (player.cocks[x].cockLength >= 7) outputText(" She soon reaches',
           'if (x >= 0 && player.cocks[x].cockLength >= 7) outputText(" She soon reaches'),
          (r'outputText(".\n\n");', r'outputText("\n\n");'),
          ('if (player.cocks.length > 1) outputText("s");', ''),
          ('(player.inRut ? "and your " : "")', '(player.inRut ? "和你自己" : "")'),
          (r'(mooning ? "night" : "day") + ".\n\n"', r'(mooning ? "night" : "day") + "的第一道命令。\n\n"'),
          ('enclosure. "+ LunaTotalKidsNum +" little heads perk up,',
           r'''enclosure. ");
            if (LunaTotalKidsNum == 0) outputText("\n\n");
            else outputText(LunaTotalKidsNum +" little heads perk up,'''),
          ('outputText("As you approach, your betas raise their heads.',
           r'''if (LunaTotalKidsNum == 0) outputText("你一走近，狼群里的副手们便抬起头。她们仍是狼形，守在 Luna 的小院四周，恭敬地朝你点了点头。\n\n");
                else outputText("As you approach, your betas raise their heads.'''))
    patch('classes/Scenes/NPCs/SidonieFollower.as',
          ('if (player.hasCock()) outputText("[cock]");\n\t\t\t\tif (player.hasVagina()) outputText("[vagina]");',
           '''if (player.hasCock()) outputText("，目光落在[cock]上");
                if (player.hasVagina()) outputText(player.hasCock() ? "，又移到[vagina]上" : "，目光落在[vagina]上");'''),
          (r'outputText("\"<i>Seems like you enjoyed it too, sweetheart',
           r'''if (player.isGenderless()) outputText("“<i>看样子你也挺享受的嘛，亲爱的。</i>”她笑着说");
            else {
                outputText("\"<i>Seems like you enjoyed it too, sweetheart'''),
          (r'outputText(". \"<i>Hope that I wasn’t too rough',
           r'''}
            outputText(". \"<i>Hope that I wasn’t too rough'''))
    # The cleanup function immediately clears the previous page. All three
    # choices at this prompt share the same return to camp.
    if extras:
        patch('classes/Scenes/NPCs/ElectraFollower.as',
              ('ElectraPregBJCleanup();', 'doNext(ElectraPregBJCleanup);'),
              ('//doNext(playerMenu);', 'doNext(playerMenu);'))
    p = c / 'classes/Scenes/NPCs/CeraphFollowerScene.as'
    text = p.read_text('utf-8-sig')
    start = text.index('private function barkToCeraphOnce(')
    end = text.index('private function barkOrMeowTwiceToCeraph(', start)
    scene = text[start:end].replace('player.mf("boy", "girl")', '(dog ? "小狗" : "小猫")')
    scene = scene.replace('outputText(".  ");', 'outputText("。");')
    scene = re.sub(r'if \(player\.cockTotal\(\) > 1\) outputText\("e?s"\);', '', scene)
    text = text[:start] + scene + text[end:]
    text = text.replace('if (y >= 0) outputText("s");', '')
    text = text.replace('num2Text(player.totalNipples())', 'String(player.totalNipples())')
    addhan(p, text)
    # Both helpers return a description to be interpolated in camp scenes.
    patch('classes/Scenes/Camp.as', ('return textToChoose;', 'return Han.tr(textToChoose);'))
    patch('classes/Scenes/NPCs/SamirahScene.as',
          ('var name:String = flags[kFLAGS.SAMIRAH_AFFECTION] >= 20 ? "Samirah" : "the naga";',
           'var name:String = flags[kFLAGS.SAMIRAH_AFFECTION] >= 20 ? "Samirah" : "那位娜迦";'))
    patch('classes/Scenes/NPCs/KihaScene.as',
          (r'''if(player.hasVagina()) outputText(vaginaDescript());
	outputText(".\n\n");
}''', r'''if(player.hasVagina()) outputText(vaginaDescript());
	if(player.isGenderless()) outputText("平滑的下身");
	outputText("。\n\n");
}'''))
    # In Lily's camp event these sentences split the character's name
    # and pronouns into individual letters. Preserve both branch conditions.
    patch('classes/Scenes/NPCs/LilyFollower.as',
          ('+(player.cockTotal() > 1 ? "s":"")+', ' + '),
          ('outputText("Ember sticks "+((flags[kFLAGS.EMBER_GENDER] == 2 || flags[kFLAGS.EMBER_GENDER] == 3)?"her":"his")+" head out of "+((flags[kFLAGS.EMBER_GENDER] == 2 || flags[kFLAGS.EMBER_GENDER] == 3)?"her":"his")+" lair, seeing you establish your dominance. She rolls "+((flags[kFLAGS.EMBER_GENDER] == 2 || flags[kFLAGS.EMBER_GENDER] == 3)?"her":"his")+" eyes at the crass display, taking off.\\n\\n");',
           r"""outputText("Ember 从巢穴里探出头，正看见你在宣示主导权。见你这么粗俗，" +
                ((flags[kFLAGS.EMBER_GENDER] == 2 || flags[kFLAGS.EMBER_GENDER] == 3) ? "她" : "他") +
                "翻了个白眼，振翅飞走了。\n\n");"""),
          ('outputText("Your shark-lover, Izma"+(flags[kFLAGS.IZMA_BROFIED] == 1?"el":"")+" surfaces, seeing your display. Already rock-hard, "+(flags[kFLAGS.IZMA_BROFIED] == 1?"":"s")+"he approaches, a grin on h"+(flags[kFLAGS.IZMA_BROFIED] == 1?"is":"er")+" face. <i>\\"Having some fun, my Alpha?\\"</i>\\n\\n");',
           r"""outputText("你的鲨人恋人 " + (flags[kFLAGS.IZMA_BROFIED] == 1 ? "Izmael" : "Izma") +
                " 浮出水面，正巧看见你这场表演。" + (flags[kFLAGS.IZMA_BROFIED] == 1 ? "他" : "她") +
                "胯下早已硬得发胀，咧嘴笑着朝你走来。“<i>玩得开心吗，我的首领？</i>”\n\n");"""))
    # In the meditation scene the first conjunction separates clauses,
    # while the second joins the two nouns and follows the scene lexicon.
    p = c / 'classes/Scenes/NPCs/JoyScene.as'
    text = p.read_text('utf-8-sig')
    both = 'if (player.hasCock() && player.hasVagina()) outputText('
    text = text.replace(both + '"and");', both + '"，");', 1)
    text = text.replace('player.mf("boy", "girl")', 'player.mf("帅哥", "美女")')
    # Birth announcements use the noun; the same bare adjective occurs in
    # an unrelated dialogue, so leave the general scene entry alone.
    first = text.index('public function joyGivesBirthPart2()')
    last = text.index('public function playerGivesBirthToJoyBabiesPart2()', first)
    birth = text[first:last].replace('outputText("herm");', 'outputText("双性宝宝");')
    birth = birth.replace('+ "is " + (player.isNaga() ? "slithering" :',
                          '+ "随即扶着你" + (player.isNaga() ? "蜿蜒爬行" :')
    text = text[:first] + birth + text[last:]
    first = text.index('public function penetrateJoysPussy(')
    last = text.index('public function joyPregnancyUpdate(', first)
    visit = text[first:last]
    visit = re.sub(r'\+ "\. ?"', '+ "。"', visit)
    visit = visit.replace('joyHasCockText(" and " + joyCockDescript()', 'joyHasCockText("，" + joyCockDescript()')
    visit = visit.replace('player.armorDescript() + " and "', 'player.armorDescript() + "，"')
    visit = visit.replace('Index()) + " and " : "")', 'Index()) + "，" : "")')
    visit = visit.replace('joyCockLength() + "-inch cock', 'Han.dimension(joyCockLength()) + "-inch cock')
    text = text[:first] + visit + text[last:]
    addhan(p, text)

    # findCock includes the lower bound only. A draft is actually consumed
    # only when neither stat suffices, even if the player carries one.
    p = c / 'classes/Scenes/NPCs/KihaFollower.as'
    text = p.read_text('utf-8-sig')
    start = text.index('var lustyReject:String')
    end = text.index('addButton(3, "LustyFuck",', start)
    text = text[:start] + '''var lustyReject:String = "需要尺寸值至少为 40、低于 200 的阴茎。还需满足一项：性欲至少 80、最低欲望至少 50，或持有催情饮剂。";
            ''' + text[end:]
    # The original x1 repeats the first match for all four rewards. Only
    # the narrative needs the second, third and fourth eligible indices.
    # findCockWithType returns -1 for missing ranks; parser tags start at 1.
    scene = text.index('private function fuckKihaWithATentacle():void')
    first = text.index('if (x1[4] <= 0) sceneHunter.print(', scene)
    last = text.index('//{conclusion}', first)
    narrative = text[first:last].replace('x1[', 'shownTentacles[')
    text = text[:first] + '''var shownTentacles:Array = [0, x1[1]];
        for (var rank:int = 2; rank <= 4; ++rank)
            shownTentacles[rank] = player.findCockWithType(CockTypesEnum.TENTACLE, rank, 18, -1, "length") + 1;
        ''' + narrative + text[last:]
    addhan(p, text)
    patch('classes/Scenes/NPCs/KihaFollower.as',
          # The gift stores 1 for panties and 2 for the loincloth.
          ('KIHA_UNDERGARMENTS] == 0 ? "spider-silk panties"',
           'KIHA_UNDERGARMENTS] == 1 ? "spider-silk panties"'),
          (', giveKihaUndergarments, 1);', ', giveKihaUndergarments, 1).hint("送出 1 条蛛丝内裤，之后无法换成兜裆布。");'),
          (', giveKihaUndergarments, 2);', ', giveKihaUndergarments, 2).hint("送出 1 条蛛丝兜裆布，之后无法换成内裤。");'),
          # After the lab, the original town conversation starts at the
          # first kill. The boss encounter needs 20 and Kiha in the party.
          ('addButton(2, "Town", KihaTalkTown);',
           '''{
        var townHint:String = "问问 Kiha 调查家乡的进展。";
        var noReply:Boolean = false;
        if (DemonLab.MainAreaComplete == 4) {
            townHint = "已击败播火者：" + FlameSpreaderKillCount + " 名。";
            if (FlameSpreaderBossKilled) {
                townHint += "已击败首领。";
                noReply = FlameSpreaderKillCount >= 5 && FlameSpreaderKillCount < 10;
                if (noReply) townHint += "击败 10 名播火者后再来交谈。";
            } else {
                noReply = FlameSpreaderKillCount == 0;
                if (noReply) townHint += "先在野外击败 1 名播火者，再回来告诉 Kiha。";
                else if (FlameSpreaderKillCount < 20) townHint += "带上 Kiha 探索更容易遇到播火者。累计击败 20 名后，带她探索才可能遇到首领。";
                else townHint += "带上 Kiha 探索，有机会遇到首领。";
            }
        }
        addButton(2, "Town", KihaTalkTown).hint(townHint)''' + ('.disableIf(noReply, townHint)' if extras else '') + ''';
    }'''),
          ('addButton(3, "LustyFuck", boneTheShitOutofKihaHolesWithHorsecock)',
           '''addButton(3, "LustyFuck", boneTheShitOutofKihaHolesWithHorsecock)
                .hint(player.minLust() < 50 && player.lib < 80 ? "本次会消耗 1 瓶催情饮剂。" : "无需消耗催情饮剂。")'''),
          ('outputText("As you head over towards (Kiha/Electra)',
           'outputText("你正要去找 " + (fromElectra ? "Electra" : "Kiha") + "As you head over towards (Kiha/Electra)'),
          ('num2Text(eggCounter)', 'String(eggCounter)'),
          *((f'childList.push(num2Text({count}) + " " + ({count} > 1 ? "{noun}s" : "{noun}"));',
             f'childList.push({count} + " 个{title}");')
            for count, noun, title in [('maleCount', 'boy', '男孩'), ('femaleCount', 'girl', '女孩'),
                                       ('hermCount', 'hermaphrodite', '双性宝宝')]),
          ('formatStringArray(childList)', 'childList.join("、")'))

    p = c / 'classes/Scenes/NPCs/JojoScene.as'
    text = monk_dialogue(p.read_text('utf-8-sig'))
    # The later-litter branch repeats the preceding recovery paragraph.
    a = text.index('public function giveBirthToPureJojoBabies(')
    b = text.index('flags[kFLAGS.JOJO_LITTERS_AMILY_REACTION_COUNTER]++;', a)
    birth = re.sub(r'(?m)^\t{3}outputText\("Soon, you are back to your old self again,[^\n]*\n', '', text[a:b])
    addhan(p, text[:a] + birth + text[b:])
    patch('classes/Scenes/NPCs/JojoScene.as',
          ('(player.gender > 0 ? ", " : "")', '(player.gender > 0 ? "，" : "")'),
          ('(player.gender == 3 ? " and " : "")', '(player.gender == 3 ? "，" : "")'),
          (', "You", jojoTalkYourOrigin)', ', "我的出身", jojoTalkYourOrigin)'),
          ('public function meditateInForest():void {',
           """private function jojoForestHint():String {
    var count:int = player.statusEffectv1(StatusEffects.JojoMeditationCount);
    var left:int = 5 - count % 5;
    var text:String = "已一起冥想 " + count + " 次。";
    if (flags[kFLAGS.FUCK_FLOWER_LEVEL] >= 4 && flags[kFLAGS.FUCK_FLOWER_KILLED] == 0)
        return text + "营地里的妖树还在，Jojo 暂时不能来营地。";
    if (player.hasStatusEffect(StatusEffects.EverRapedJojo) || flags[kFLAGS.JOJO_MOVE_IN_DISABLED] == 1)
        return text + "即使提出邀请，Jojo 也不会搬进营地。";
    return text + "再冥想 " + left + " 次，就能邀请 Jojo 搬进营地。";
}

public function meditateInForest():void {"""),
          (', meditateInForest);', ', meditateInForest).hint(jojoForestHint());'),
          (', SceneLib.jojoScene.meditateInForest);', ', SceneLib.jojoScene.meditateInForest).hint(jojoForestHint());'),
          ('doYesNo(meditateInForest, explorer.done);',
           r'outputText("\n\n" + jojoForestHint());' + '\n    doYesNo(meditateInForest, explorer.done);'),
          ('"Join him in a training session.")', '"Join him in a training session." + monkTrainingHint(false))'),
          ('"Join her in a training session.")', '"Join her in a training session." + monkTrainingHint(true))'),
          ('public function jojoFollowerMeditate(doClear:Boolean = true):void {',
           r'''private function monkTrainingHint(withJoy:Boolean):String {
    var count:int = flags[kFLAGS.TIMES_TRAINED_WITH_JOJO];
    var progress:String = "\n已训练 " + count + " 次。";
    if (!withJoy) {
        if (player.fatigue >= player.maxOverFatigue() - 150)
            return progress + "请先休息，疲劳值须低于 " + (player.maxOverFatigue() - 150) + "。";
        if (player.cor >= 25 + player.corruptionTolerance)
            return progress + "腐化值须低于 " + (25 + player.corruptionTolerance) + "，请先冥想。";
    } else progress += "跟 Joy 训练不会增加这个次数。";
    if (!player.hasPerk(PerkLib.Enlightened)) {
        if (player.hasPerk(PerkLib.CleansingPalm))
            return progress + "训练满 15 次且智力达到 70 时，可领悟「悟道」。当前智力：" + player.inte + "。";
        if (player.hasPerk(PerkLib.ControlledBreath)) return progress + "第 10 次可习得「净化掌」。";
        return progress + "第 5 次可习得「调息」。";
    }
    return progress + "可继续锻炼力量、智力和智慧。";
}

private function jointMeditationHint():String {
    if (flags[kFLAGS.JOJO_LAST_MEDITATION] == model.time.days)
        return "今天已一起冥想过。再冥想只会平复 30 点欲望。";
    return "平复 30 点欲望。今天第一次一起冥想，还能降低腐化、锻炼属性。"
        + (player.statusEffectv1(StatusEffects.SoulCohesion) > 0 ? "灵魂凝聚度恢复 1 个百分点。" : "");
}
public function jojoFollowerMeditate(doClear:Boolean = true):void {'''),
          (', "Meditate", jojoFollowerMeditate);', ', "Meditate", jojoFollowerMeditate).hint(jointMeditationHint());'),
          ('addButton(0, "Village", jojoTalkVillage)',
           r'''if (flags[kFLAGS.TIMES_TALKED_WITH_JOJO] < 4)
        outputText("\n\n再交谈 " + (4 - flags[kFLAGS.TIMES_TALKED_WITH_JOJO]) + " 次，就能讲起自己的出身并请教武艺。");
    addButton(0, "Village", jojoTalkVillage)'''))

    # All three consultations take the same time, but only the alchemist
    # advances the quest. The other conversations then become unavailable.
    for scene, npc, clue in (
        ('JojoScene', 'JoJo', '问问武僧，能不能用咒文净化蛛人卵。'),
        ('ArianScene', 'Arian', '问问 Arian，能不能用法术净化蛛人卵。'),
        ('Rathazul', 'Rathazul', '请 Rathazul 想办法净化蛛人卵。谈妥后，其他同伴的相关话题将关闭。'),
    ):
        callback = f', TyrantiaEggQuest{npc})'
        patch(f'classes/Scenes/NPCs/{scene}.as',
              (callback + ';', callback + f'.hint("{clue}耗时 15 分钟。");'))

    # Only the age panel hardcodes the default name. Use the same parser
    # field as the greetings so the chosen name survives save/load.
    patch('classes/Scenes/NPCs/MidokaScene.as',
          ('return player.mf("Daddy","Mommy");', 'return player.mf("爸爸","妈妈");'),
          (r'outputText("\nMidoka is a young Hinezumi of about "',
           r'outputText("\n[midokaname]" + "Midoka is a young Hinezumi of about "'),
          ('she just decided to take it on by herself.”[pg]");',
           'she just decided to take it on by herself.”[pg]" + "</i>");'),
          ('talk about guarding camp[pg]]");',
           'talk about guarding camp[pg]]".replace("[pg]]","[pg]"));'),
          ('addButton(0,"Talk",talkToMidoka)',
           'addButton(0,"Talk",talkToMidoka).hint("和女儿聊聊天，耗时 1 小时。部分话题本版尚未写完。")'),
          ('addButton(1, "Guard Camp", toggleMidokaGuardingCamp)',
           'addButton(1, "Guard Camp", toggleMidokaGuardingCamp)'
           '.hint("本版守夜开关的条件有误。点选后只会让她停止守夜，之后按钮将不可用。")'),
          ('public function midokaMainMenu():void {\n\t\tclearOutput();',
           r'''public function midokaMainMenu():void {
        clearOutput();
        if (MidokaAge > 6) outputText("[midokaname]的后续成长情节尚未开放。\n\n");
        else if (GrowUpTime > 0) outputText("距下一成长阶段还需 " + GrowUpTime + " 小时。\n\n");'''))

    patch('classes/Scenes/NPCs/EtnaDaughterScene.as',
          ('addButton(0,"Talk",talkToEtnaDaughter);',
           'addButton(0,"Talk",talkToEtnaDaughter).hint("问问她今天做了什么。日常话题随机出现，可能解锁守夜。");'))

    # navigation._party labels the active callbacks. The disabled buttons
    # have no callback, but the same positions still mean join or leave.
    for scene, label in (('GhoulishVampireServant', 'Team'), ('TyrantiaFollower', 'JoinMe')):
        patch(f'classes/Scenes/NPCs/{scene}.as', *(
            (f'addButtonDisabled({index}, "{label} ({slot})",',
             f'addButtonDisabled({index}, "{action}·{slot}号位",')
            for index, slot, action in ((0, 1, '入队'), (5, 1, '离队'), (1, 2, '入队'), (6, 2, '离队'))
        ))

    # Name the next action rather than showing the same guard toggle both ways.
    patch('classes/Scenes/NPCs/GhoulishVampireServant.as',
          ('"Turn Male", ghoulishVampireServantMainTurnMale',
           'player.statusEffectv3(StatusEffects.Familiar) == 1 ? "转为双性" : "转为男性", ghoulishVampireServantMainTurnMale'),
          ('"Turn Female", ghoulishVampireServantMainTurnFemale',
           'player.statusEffectv3(StatusEffects.Familiar) == 3 ? "转为双性" : "转为女性", ghoulishVampireServantMainTurnFemale'),
          ("""addButton(2, "Guard Camp", ghoulishVampireServantMainGuardCamp).hint("Set to 'defend / not defend' the camp.");""",
           """var onGuard:Boolean = player.statusEffectv1(StatusEffects.Familiar) != 0;
    addButton(2, onGuard ? "停止守夜" : "开始守夜", ghoulishVampireServantMainGuardCamp)
        .hint("让 " + flags[kFLAGS.GHOULISH_VAMPIRE_SERVANT_NAME] + (onGuard ? " 休息，不必再守夜。" : " 夜里守卫营地。"));"""),
          ('addButton(5, "Team", ghoulishVampireServantHenchmanOption);',
           'addButton(5, "Team", ghoulishVampireServantHenchmanOption).hint("安排 " + flags[kFLAGS.GHOULISH_VAMPIRE_SERVANT_NAME] + " 随队出战或留在营地。");'))

    # The English sentence spans six output calls and interleaves several
    # gender-specific pronouns. Read the same stored form once for the page.
    p = c / 'classes/Scenes/NPCs/GhoulishVampireServant.as'
    source = p.read_text('utf-8-sig')
    start = source.index('outputText("Your ghoulish servant currently has a ')
    end = source.index('menu();', start)
    addhan(p, source[:start] + '''var form:int = player.statusEffectv3(StatusEffects.Familiar);
    outputText("你的食尸鬼仆人" + flags[kFLAGS.GHOULISH_VAMPIRE_SERVANT_NAME]);
    if (form == 1) outputText("容貌艳丽，双唇微翘，胸前是一对柔软丰满的 E 罩杯乳房。她期待着你接下来的摆布，阴户已湿得往下滴水。");
    if (form == 2) outputText("面容清秀，下颌方正，胸部是 C 罩杯。仆人的阴茎长 " + Han.dimension(9) + "，阴户也已因期待你的摆布而湿透了。");
    if (form == 3) outputText("面容英俊，下颌方正，胸膛平坦。他的阴茎长 " + Han.dimension(15) + "，正满怀期待地渗着前液，等你随意摆布。");
    ''' + source[end:])

    # The request at breakfast and the postponed trip use the same timer.
    trip = '.hint("Marble 会离营探亲，约 10 天后才会有消息。若正与她同睡，之后需要重新邀请。")'
    patch('classes/Scenes/NPCs/MarblePurification.as',
          (',"Go",marbleFamilyGo);', ',"Go",marbleFamilyGo)' + trip + ';'),
          (',"Stay",stayHereAndDontGoGetYerSisterShesABitch);',
           ',"Stay",stayHereAndDontGoGetYerSisterShesABitch).hint("暂缓探亲。之后可以在营地找 Marble 选择「回家探亲」。");'))

    # Below four, timeChange increments the same counter twice per hour
    # for purified Marble. Nursing and the milking stall reset it together.
    patch('classes/Scenes/NPCs/MarbleScene.as',
          # Both versions of the make-believe adventure are text only.
          # The same story can also roll when all the children are boys.
          ('if(flags[kFLAGS.MARBLE_KIDS] == 1 && flags[kFLAGS.MARBLE_BOYS] == 1)',
           'if(flags[kFLAGS.MARBLE_BOYS] > 0 && flags[kFLAGS.MARBLE_BOYS] == flags[kFLAGS.MARBLE_KIDS])'),
          (', marblePurification.marbleFamilyGo);', ', marblePurification.marbleFamilyGo)' + trip + ';'),
          (', marblePurification.nursingFromPureMarble);',
           ''', marblePurification.nursingFromPureMarble)
            .hint(flags[kFLAGS.MARBLE_TIME_SINCE_NURSED_IN_HOURS] < 4 ? marbleMilkWait()
                : "直接喝奶，耗时 1 小时。可恢复 20% 生命，减轻 30 点疲劳，欲望 +15。与「挤奶」共用 2 小时的恢复期。");'''),
          ('private function marbleTalkOverhaul():void {',
           '''private function marbleMilkWait():String {
    var left:int = Math.ceil((4 - flags[kFLAGS.MARBLE_TIME_SINCE_NURSED_IN_HOURS]) / 2);
    return "还得等 " + left + " 小时才有足够的奶。";
}

private function marbleTalkOverhaul():void {'''),
          (', milkMarble);',
           ''', milkMarble).hint("陪 Marble 去 Whitney 的农场挤奶。"
                + (flags[kFLAGS.MARBLE_PURIFICATION_STAGE] >= 5 ? "挤奶后得等她重新产奶，才能再选「喝奶」。" : ""));'''),
          ('"Visit her later... maybe when she\'s horny enough and not milked for some time?");',
           '''flags[kFLAGS.MARBLE_PURIFICATION_STAGE] >= 5 ? marbleMilkWait()
            : "Marble 的欲望须达到 20，当前为 " + Math.floor(flags[kFLAGS.MARBLE_LUST]) + "。");'''),
          (', gotMilk);', ', gotMilk).hint("取一瓶奶放进背包，不会重置「喝奶」和「挤奶」的等待时间。");'),
          (', marbleGathered)', ', marbleGathered).hint("领取 Marble 找到的物品，耗时 5 分钟。")'),
          ('"Marble doesn\'t have anything for you yet.");',
           '''"Marble doesn't have anything for you yet." +
                (player.hasStatusEffect(StatusEffects.MarbleItemCooldown)
                    ? "还需 " + player.statusEffectv1(StatusEffects.MarbleItemCooldown) + " 小时，之后才有机会找到新礼物。" : ""));'''),
          # approxHeight is also used by the next dialogue branch. Do
          # not translate that variable until it reaches the text window.
          ('outputText(approxHeight + " ");',
           '''outputText(({"very short":"个子很矮的", "short":"个子偏矮的", "average":"中等身材的",
                "tall":"身材高挑的", "very tall":"个子很高的"})[approxHeight]);'''),
          ('+ player.manWoman() + " for a few moments, unable to answer,',
           '+ (player.isGenderless() ? "人" : Han.tr(player.manWoman())) + " for a few moments, unable to answer,'),
          ('return "quad-nipple";', 'return "四联乳头";'),
          ('return "quad-nipples";', 'return "四联乳头";'),
          ('return "nipple";', 'return "乳头";'),
          ('return "nipples";', 'return "乳头";'),
          *((f'descript = "{word} ";', f'descript = "{zh}";')
            for word, zh in [('squat', '短小'), ('short', '短短'), ('average', '长度适中'),
                             ('long', '修长'), ('huge', '硕大'), ('massive', '巨大'),
                             ('enormous', '大得惊人'), ('towering', '高高耸立')]),
          *((f'descript += "{word} ";', f'descript += (descript ? "又" : "") + "{zh}";')
            for word, zh in [('narrow', '细'), ('ample', '饱满'), ('broad', '粗壮'),
                             ('fat', '肥硕'), ('distended', '胀得发亮')]),
          *((f'descript += "{word}";', f'descript += (descript ? "的" : "") + "{zh}";')
            for word, zh in [('cock', '阴茎'), ('prick', '鸡巴'), ('pecker', '小家伙'), ('shaft', '茎身')]))
