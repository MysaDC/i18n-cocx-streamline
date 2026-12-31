"""Use one place glossary for UI labels and previously translated narrative."""
import re
from pathlib import Path
from index import lexer


def localize_places(dictionary, glossary):
    # Only touch authored translations, never a save value, a player name, a
    # quest ID, a markup attribute, or a string that the game compares.
    names = dict(glossary)
    names.update({
        'Owca 村': glossary['Owca'],
        'Owca村': glossary['Owca'],
        'He\'Xin\'Dao 村': glossary["He'Xin'Dao"],
        'Marae 湖': '玛蕾湖',
        '冰川裂谷': '冰川裂隙',
    })
    choices = '|'.join(map(re.escape, sorted(names, key=len, reverse=True)))
    word = r'(?<![A-Za-z0-9_/])(?:' + choices + r')(?![A-Za-z0-9_/])'
    find_name = re.compile(word)
    token = re.compile(r'https?://[^\s<]+|<[^>]*>|\[[^\[\]]*\]|'
                       r'(?:(?<=[\u3400-\u9fff，。！？：、（「“]) )?(?P<place>' + word +
                       r')(?: (?=[\u3400-\u9fff，。！？：、）」”]))?')

    def render(match):
        return names[match['place']] if match['place'] else match[0]

    for key, text in dictionary.items():
        if find_name.search(text):
            dictionary[key] = token.sub(render, text)


def _place_hints(menu, extras):
    # The same lookup ("Search the mountains.") is used for the salon,
    # Minerva and the quarry. Pick the clue while the destination is known;
    # leave the hidden button label and availability checks alone.
    salon = '在「低山」找到美发沙龙。'
    tower = '白天去「山地」找 Minerva。见过她 4 次后就能直达绿洲高塔。'
    grove = '白天去「森林深处」寻找木精灵。如果你没有灵魂，或身体无法变异，就不会遇见她们。'
    fair = '在「探索」菜单选择「探索」，有机会发现奇异集市。'
    owca = '白天去「平原」寻找奥卡村。'
    tree = '到「幽林」找 Aiko。见过她 4 次后就能直达巨树。'
    for before, original, clue in [
        ('!player.hasStatusEffect(StatusEffects.HairdresserMeeting)', 'Search the mountains.', salon),
        ('addButtonDisabled(3, "???"', 'Search the mountains.', salon),
        ('flags[kFLAGS.MET_MINERVA] < 4', 'Search the mountains.', tower),
        ('addButtonDisabled(6, "???"', 'Search the mountains.', tower),
        ('WoodElves.WoodElvesQuest < 5', 'Search the forest.', grove),
        ('addButtonDisabled(13, "???"', 'Search the forest.', grove),
        ('flags[kFLAGS.BAZAAR_ENTERED] <= 0', 'Explore the realm.', fair),
        ('addButtonDisabled(6, "???"', 'Search the plains.', fair),
        ('flags[kFLAGS.OWCA_UNLOCKED] != 1', 'Search the plains (at late afternoon to early evening hours).', owca),
        ('addButtonDisabled(7, "???"', 'Search the plains.', owca),
        ('addButtonDisabled(10, "???"', '???', tree),
    ]:
        menu = menu.replace(f'{before}, "{original}"', f'{before}, "{clue}"')

    menu = menu.replace(f'"{owca}"', f'(flags[kFLAGS.OWCA_UNLOCKED] < 0 ? "已无法再去奥卡村。" : "{owca}")')
    village = '让恶魔工厂停工，再回到「探索」菜单选择「探索」，寻找巨魔村。'
    chicken = '带上催卵灵药，白天去「低山」或「山地」找鸡身女妖。见过两次后即可直达。'
    trade = '至少带 1 瓶催卵灵药才能拜访。交换时要给她 2 瓶或 3 瓶。'
    for original, clue in [
        ('Explore the realm.', '在「探索」菜单选择「探索」，不必先到某个地区。'),
        ('Search the desert.', '在「探索」菜单选择「探索」，寻找特尔阿德雷。'),
        ('You have not visited this place yet.', village),
        ('Clear the factory first.', village),
        ('Search the lake.', '到「湖畔」寻找。'),
        ('Search the lake on the boat.', '先到「湖畔」找到船，再选择「小船」探索湖面。'),
        ('Search the battlefield. (After hearing an npc mention this place)', '和 Evangeline 聊聊她的父亲。听她提起破败神殿后，去「战场边缘」寻找。'),
        ('Search the low mountains with ovi elixir.', chicken),
        ('Search the high mountains with ovi elixir.', chicken),
        ('You need to have at least 1-2 ovi elixirs to have reason to go look for her.', trade),
        ('You need to have at least 1-2 ovi elixirs to have a reason to go look for her.', trade),
        ('Visit Chicken Harpy in the High Mountains.', trade),
        ('Visit Chicken Harpy in the Low Mountains.', trade),
        ('Great Tree in big big wood ^^', tree),
        ('Search the (outer) glacial rift.', '在「冰川裂隙外围」遇见 Yu 两次后，即可直达冬装店。'),
        ('Definitely not Elza winter palace ;)', '白天到「冰川裂隙外围」寻找鸟神宫殿。'),
    ]:
        menu = menu.replace(f'"{original}"', f'"{clue}"')

    # Only the resource-node slots still use these two generic hints.
    for area, index, clue in [
        ('forest', 1, '在森林外围、森林深处或幽林寻找伐木场。木材不能满仓，可带上木匠工具箱。'),
        ('mountains', 2, '在「低山」寻找采石场。'),
    ]:
        progress = f'"{clue}已发现 " + player.statusEffectv{index}(StatusEffects.ResourceNode1) + " / 5 次。"'
        menu = menu.replace(f'"Search the {area}."', progress)
        menu = menu.replace(f'"You need to explore the {area.title()} more to unlock this place."', progress)
    if not extras:
        menu = menu.replace('"Visit the mindbreaker lair."', '"前往摧心魔的巢穴。"')
    return menu


def _area_labels(c, addhan):
    # Only fully revealed nodes use label/hint. The same "New Area" can
    # lead to three different destinations on a single cave map.
    targets = {
        'Forest': {'innerforest': 'Forest (I)', 'deepwoods': 'Deepwoods'},
        'Mountain': {'lowmountains': 'Low Mountain', 'mountains': 'Mountain',
                     'highmountains': 'High Mountain'},
        'Caves': {'discoverashlands': 'Ashlands', 'discovertundra': 'Tundra',
                  'discovertunnels': 'Tunnels', 'discovercliffs': 'Cliffs',
                  'discoverlightlessreach': 'LightlessReach'},
    }

    def label(m):
        destination = targets[m[4]][m[2]]
        title = f'Han.scene("{destination}","Exploration")'
        if m[4] == 'Caves' and destination != 'Tunnels':
            travel = '本次探索到此结束，花 2 小时返回营地。'
        elif destination in ('Tunnels', 'High Mountain'):
            travel = '耗时 2 小时，之后可继续探索。'
        else:
            travel = '耗时 1 小时，之后可继续探索。'
        return m[1] + title + ', hint: ' + m[3] + ' + "：" + ' + title + f' + "。{travel}"'

    # Tripxi's two mountain routes share a label but collect different
    # weapons. Take the tooltip key from the encounter's own item check;
    # the inventory already describes the repair time and shelf.
    def parts(m):
        key = m[2]
        title = {'Lactoblasters': '"喷乳枪零件"', 'Derpnade Launcher': '"呆瓜榴弹炮零件"'}.get(key, m[1])
        return title + f', hint: Han.keyHint("{key}")'

    # Specific choices are visible only after full identification. Do not
    # expose them through the generic category or unrevealed node hints.
    notes = {
        'Boat': {'Row': '划船 1 小时，之后可继续探索。', 'Fishing': '花 15 分钟钓一条鲜鱼。'},
        'Lake': {'Boat': '发现小船后，本次探索结束。花 1 小时回营，之后从「探索 → 小船」出发。'},
        'Beach': {'New Area': '发现海船，解锁「近海」。耗时 2 小时，之后可继续探索。'},
        'Forest': {'Root': '你已看清露出地面的树根，可以直接跨过去，避免受伤。'},
        'Ocean': {'Fishing': '花 15 分钟钓一条鲜鱼。', 'Walk': '划船 30 分钟，有机会锻炼力量或速度。',
                  'New Area': '发现远洋航路。耗时 2 小时，之后可继续探索。'},
        'Desert': {'Chest': '把储物箱搬回营地，最多增加 6 格储物空间（上限 16 格）。本次探索到此结束。',
                   'Ruins': '搜寻埋在沙里的宝箱，可找到 150～199 颗宝石。'},
        'Bog': {'M. Chest': '取出箱里的宝石，把箱子搬回营地，最多增加 4 格储物空间（上限 16 格）。'},
        'GlacialRift': {'Chest': '首次找到华丽的箱子最多可增加 4 格储物空间（上限 16 格）。之后再来，能找到宝石或石料。'},
        'BattlefieldBoundary': {'Scrap': '回收 2～3 块金属片，直接存入营地。'},
        'BattlefieldOuter': {'Scrap': '回收 3～5 块金属片，直接存入营地。'},
    }
    root = c / 'classes/Scenes'
    for path in [*root.glob('Areas/*.as'), root / 'Places/Boat.as']:
        source = path.read_text('utf-8-sig')
        text = source
        if path.stem in targets:
            text = re.sub(r'(name\s*:\s*"([^"]+)",\s*label\s*:\s*)'
                          r'(Han\.scene\("New Area","Areas/(\w+)"\))', label, text)
        text = re.sub(r'(Han\.scene\("Gun Parts","Areas/\w+"\))'
                      r'(?=,[^}]*?player\.hasKeyItem\("([^"]+)"\))', parts, text)
        # The map can reveal a vein before the player commits to it.
        # Reuse the area's own prompt, including its specific gem.
        if path.stem in ('Beach', 'Ashlands', 'Caves', 'DefiledRavine', 'Tundra'):
            mine = f'Han.scene("Mine","Areas/{path.stem}")'
            prompt = f'Han.scene("Do you wish to mine it?","Areas/{path.stem}")'
            text = text.replace(mine + ',', mine + ', hint: ' + prompt + ',')
        for original, note in notes.get(path.stem, {}).items():
            field = rf'''(\blabel\s*:\s*Han\.scene\(["']{re.escape(original)}["'],"(?:Areas|Places)/\w+"\))'''
            text = re.sub(field, rf'\1, hint: "{note}"', text)
        if text != source:
            addhan(path, text)


def _travel_hints(c, patch, addhan):
    # explorer.done resumes a map when a place was found along a route;
    # the same callback from a direct visit falls back to a one-hour trip.
    anchor = 'public function get inEncounter():Boolean {'
    patch('classes/Scenes/API/ExplorationEngine.as',
          (anchor, '''public function exitHint(returnToCamp:Boolean = false):String {
        if (!isActive || (returnToCamp && !currentEntry)) return "花 1 小时返回营地。";
        if (!currentEntry) return "返回探索地图。";
        var minutes:int = ExplorationEntry.EncounterKinds[currentEntry.kind].time;
        return "结束这次遭遇，返回探索地图。耗时 " + minutes + " 分钟。";
    }

    ''' + anchor))

    root = c / 'classes/Scenes'
    for scope in (
        'Places/Bazaar', 'Places/DomsDomain', 'Places/Farm', 'Places/HeXinDao',
        'Places/Mindbreaker', 'Places/Owca', 'Places/RuinedTownRebuilt', 'Places/TelAdre',
        'Places/TempleOfTheDivine', 'Places/TheTrench', 'Places/TrollVillage', 'Places/WoodElves',
        'Areas/Forest', 'Areas/Ashlands', 'Dungeons/AnzuPalace', 'Dungeons/BeeHive',
        'Dungeons/DeepCave', 'Dungeons/DemonLab', 'Dungeons/DenOfDesire', 'Dungeons/DesertCave',
        'Dungeons/Factory', 'Dungeons/HelDungeon', 'Dungeons/HiddenCave', 'Dungeons/RiverDungeon',
        'Dungeons/TwilightGrove',
    ):
        path = root / (scope + '.as')
        source = path.read_text('utf-8-sig')
        source = re.sub(r'(addButton\(\d+,\s*"(?:Leave|Return)",\s*(?:camp\.returnToCampUseOneHour|'
                        r'MouseTownReturnToCamp|exitHelTower|room1Leave)\));',
                        r'\1.hint(explorer.exitHint(true));', source)
        source = re.sub(r'(addButton\(\d+,\s*"(?:Leave|Return|Yes)",\s*'
                        r'(?:explorer\.done|room1TG(?:Pure|Corrupt)Leave)\));',
                        r'\1.hint(explorer.exitHint());', source)
        # Other Leave buttons can return to a local shop or a previous room.
        if scope.startswith('Dungeons/'):
            hint = 'explorer.exitHint(true)' if scope in ('Dungeons/AnzuPalace', 'Dungeons/BeeHive') else 'explorer.exitHint()'
            source = re.sub(r'(addButton\(\d+,\s*"Leave",\s*exitDungeon\));', rf'\1.hint({hint});', source)
        if scope == 'Places/RuinedTownRebuilt':
            source = source.replace(', MouseWell);',
                                    ', MouseWell).hint("花 15 分钟喝水，再装满一只水囊。喝水能缓解饥饿，降低欲望和腐化。");')
        if scope == 'Places/Owca':
            source = source.replace('Han.scene("Leave Owca.","Places/Owca")',
                                    'Han.scene("Leave Owca.","Places/Owca") + explorer.exitHint()')
        if scope == 'Dungeons/Factory':
            source = source.replace(', checkExit);',
                                    ''', checkExit).hint(flags[kFLAGS.NEW_GAME_PLUS_LEVEL] >= 3 &&
                flags[kFLAGS.FACTORY_OMNIBUS_DEFEATED] <= 0 ? "出口已锁。先去二层的工头办公室击败监工。" : explorer.exitHint());''')
        if scope == 'Dungeons/RiverDungeon':
            source = source.replace(', exitDungeon);', ''', exitDungeon).hint(
                (flags[kFLAGS.NEISA_FOLLOWER] == 3 ? "Neisa 会在出口与你道别。你将学会「基础领导力」。" : "") +
                explorer.exitHint(true));''')
        if scope == 'Dungeons/DemonLab':
            source = source.replace(', LeaveDungeon);', ''', LeaveDungeon).hint(
                MainAreaComplete == 4 ? explorer.exitHint() : WayOutBlocked ?
                "出口被封住了。查看任务日志，确认还要处理哪些实验项目。" : "查看实验室出口。");''')
        addhan(path, source)


def _labyrinth(patch):
    # The shortcuts add to room (initially 1), not to the number of
    # defeated bosses. Only a landing at exactly 51 opens the fountain
    # immediately; the separate fountain button lands at 52 instead.
    patch('classes/Scenes/Dungeons/EbonLabyrinth.as',
          (', navigateToRoomELUpgradeFountain);',
           ', navigateToRoomELUpgradeFountain).hint("从第 1 间直达第 52 间，先遭遇首领。回到走廊后才能使用强化喷泉。");'),
          (', confirmExit);', ', confirmExit).hint("退出后花 1 小时返回营地。下次将从第 1 间重新出发。");'),
          (' + depth);',
           r''' + depth + "　　最远纪录：第 " + flags[kFLAGS.EBON_LABYRINTH_RECORD] +
            " 间\n每走一步都进入下一间，耗时 15 分钟。");'''))


def _dungeon_hints(menu, source, patch):
    # Each tooltip is assembled from several English literals. Translating
    # the joined lines loses the two-part laboratory and tower endings.
    awards = {}
    block = source[source.index('public function possibleToGainAscensionPointsDungeons()'):
                   source.index('public function possibleToGainAscensionPointsQuests()')]
    for check, score in re.findall(r'if \(SceneLib\.dungeons\.(check\w+Clear)\(\)\) '
                                    r'performancePointsPredictionDungeons(?:\+\+| \+= (\d+));', block):
        awards[check] = int(score or 1)

    def reward(check, title='飞升特质点'):
        amount = awards[check]
        return (f' + "\\n{title}：{amount} 点" + (SceneLib.dungeons.{check}() '
                '? "（已计入）" : "（尚未计入）")')

    def render(m):
        raw = m[1]
        check = re.search(r'SceneLib\.dungeons\.(check\w+Clear)\(\)', raw)
        if not check:
            return m[0]
        key = check[1]
        text = lexer.sub(lambda t: 'Han.tr('+t[0]+',"p0")'
                         if t[0].startswith('"') and t[0] != '""' else t[0], raw)
        if key == 'checkEbonLabyrinthClear':
            text += (r' + "\n最深探索至第 " + flags[kFLAGS.EBON_LABYRINTH_RECORD] + " 间，"'
                     r' + "达到第 " + SceneLib.dungeons.clearRoomEL() + " 间计分。"')
        if key == 'checkHiddenCaveClear':
            text += reward(key, '飞升特质点·主区') + reward('checkHiddenCaveHiddenStageClear', '隐藏区域')
        elif key in awards:
            text += reward(key)
        return '.hint(' + text + ')'

    # The overview uses multiline hints followed by .disableIf(), while
    # the paged menu ends each hint with a semicolon.
    menu = re.sub(r'\.hint\(([^;\n]*(?:\n[ \t]*\+[^;\n]*)*)\)(?=;|\s*\.disableIf\()', render, menu)
    entry = 'entranceToRiverDungeon);'
    patch('classes/Scenes/Places/HeXinDao.as',
          (entry, 'entranceToRiverDungeon).hint((flags[kFLAGS.NEISA_FOLLOWER] == 0 '
           '? "先去洞口和守卫交谈，了解组队要求。" : "与队友一起进入地下城。")'
           + reward('checkRiverDungeon1stFloorClear', '第一层·飞升特质点') + ');'))
    return menu


def _island_services(patch):
    # Meals share a single status. The first hour elapses when dining;
    # subsequent visits replace the previous course and its resistances.
    patch('classes/Scenes/Places/HeXinDao.as',
          ('Han.scene("Arena","Places/HeXinDao"), soularena);',
           'Han.scene("Arena","Places/HeXinDao"), soularena).hint("参加单挑、群战和挑战。每天 12:00～16:59 还可到「魂修讲堂」听课。");'),
          ('restaurantShiraOfTheEast);',
           '''restaurantShiraOfTheEast).hint("东方希拉餐馆。每餐 1 块灵石，耗时 1 小时。\\n现有灵石：" +
                flags[kFLAGS.SPIRIT_STONES] + " 块　已用餐：" + SceneLib.chichiScene.RestaurantMeals + " 次。");'''),
          ('chichiTalks);',
           '''chichiTalks).hint("和 Chi Chi 聊 5 分钟，不用点餐。\\n" +
                (SceneLib.chichiScene.RestaurantMeals < 5 ? "用餐满 5 次可以聊聊她的厨艺和出身。" :
                 SceneLib.chichiScene.RestaurantMeals < 10 || flags[kFLAGS.CHI_CHI_AFFECTION] < 5 ?
                 "新话题：用餐 " + SceneLib.chichiScene.RestaurantMeals + " / 10 次，好感 " +
                 flags[kFLAGS.CHI_CHI_AFFECTION] + " / 5。" : "她有话想主动跟你说。"));'''),
          ('addButton(0, Han.scene("Dumpling","Places/HeXinDao"), orderFood,',
           '''var previousMeal:Number = player.statusEffectv1(StatusEffects.ShiraOfTheEastFoodBuff1);
            if (previousMeal > 0) outputText("\\n\\n再次点餐会替换上次用餐的效果（还剩 " + previousMeal + " 小时）。");
            addButton(0, Han.scene("Dumpling","Places/HeXinDao"), orderFood,'''),
          *((f'restaurantSpicing,"{level}");',
             f'restaurantSpicing,"{level}").hint("{bonus}\\n用餐消耗 1 块灵石，耗时 1 小时，基础充饥量 100 点。");')
            for level, bonus in [('mild', '火焰抗性 +30%。'), ('spicy', '火焰抗性和冰霜抗性各 +15%。'),
                                 ('inferno', '冰霜抗性 +30%。')]))
    patch('classes/PlayerInfo.as',
          (r'''statEffects += Han.tr("Eating in 'Shira of the east' restaurant effect - ") + player.statusEffectv1(StatusEffects.ShiraOfTheEastFoodBuff1) + Han.tr(" hours remaining. (Increased stats and elemental resistance)\n");''',
           r'''{
            var fireMeal:Number = player.statusEffectv2(StatusEffects.ShiraOfTheEastFoodBuff1);
            var iceMeal:Number = player.statusEffectv3(StatusEffects.ShiraOfTheEastFoodBuff1);
            statEffects += "<b>东方希拉餐馆</b>　剩余 " + player.statusEffectv1(StatusEffects.ShiraOfTheEastFoodBuff1) +
                " 小时（属性加成" + (fireMeal ? "，火焰抗性 +" + fireMeal + "%" : "") +
                (iceMeal ? "，冰霜抗性 +" + iceMeal + "%" : "") + "）\n";
        }'''))


def _explore(s):
    # Both menu layouts use these ButtonData builders. In v3 most gates
    # read areaLevel, but the active events in Forest and Mountain have
    # their own thresholds (not the unused canDiscover methods).
    start = s.index('private function btnExploreForestOutskirts')
    end = s.index('private function canMeetXuviel', start)
    routes = s[start:end]

    def level(m):
        ref = m[1]
        if ref == 'SceneLib.lake.discoverLevel':
            return ''
        if ref == 'SceneLib.forest.areaLevelDeepwoods':
            return r' + "\n发现需要探索等级 7。幽林的区域等级为 " + ' + ref + ' + "。"'
        if ref == 'SceneLib.highMountains.areaLevel':
            return r' + "\n发现需要探索等级 55。高山的区域等级为 " + ' + ref + ' + "。"'
        message = r' + "\n发现需要探索等级 " + ' + ref + ' + "。"'
        if ref == 'SceneLib.cliffs.areaLevel':
            message += r' + "\n进入前还得设置开战时自动升空。"'
        if ref == 'SceneLib.lightlessReach.areaLevel':
            message += r' + "\n进入前还得备好火把，或具备夜视、黑暗亲和、火影亲和中的一项。"'
        return message

    routes = re.sub(r'\s*\+\s*Han\.scene\(" \(Lvl ","Exploration"\)\s*\+\s*(SceneLib\.\w+\.\w+)\s*\+\s*"\+）"', level, routes)
    # Use the original discovery predicates without calling the randomized
    # encounter picker. Flags and counts change only in discover/tryDiscover.
    summary = r'''private function worldExploreHint():String {
            var names:Array = [];
            if (SceneLib.lake.canDiscover()) names.push("湖畔");
            if (SceneLib.forest.canDiscoverOuter()) names.push("森林外围");
            if (SceneLib.desert.canDiscoverOuter()) names.push("沙漠外围");
            if (SceneLib.battlefiledboundary.canDiscover()) names.push("战场边缘");
            if (SceneLib.mountain.canDiscoverHills()) names.push("丘陵");
            if (SceneLib.plains.canDiscover()) names.push("平原");
            if (SceneLib.swamp.canDiscover()) names.push("沼泽");
            if (SceneLib.blightridge.canDiscover()) names.push("枯萎山脊");
            if (SceneLib.beach.canDiscover()) names.push("海滩");
            if (SceneLib.caves.canDiscover()) names.push("洞穴");
            if (names.length) return "\n当前可在这里发现：" + names.join("、") + "。";
            if (flags[kFLAGS.ALVINA_FOLLOWER] < 1) return "\n留意路上那位黑发、身穿长袍的女子。";
            return "\n将鼠标移到灰色的地区按钮上，可查看从哪里出发。";
        }

        private function underwaterHint():String {
            var tip:String = "\n进入水下战斗时，";
            if (player.canSwimUnderwater()) tip += "你能在水下呼吸。";
            else {
                tip += player.hasPerk(PerkLib.OperraticOperator) ?
                    "你能屏息 5 回合，此后每回合会因缺氧而受伤。" : "你每回合都会因缺氧而受伤。";
                tip += "可事先服用气息草，或戴上水下呼吸器、魔法珊瑚珍珠项链。";
            }
            if (player.hasPerk(PerkLib.AffinityIgnis)) tip += "\n亲和（火精灵）：每回合还会受到水属性伤害。";
            return tip;
        }

        '''
    s = s[:start] + summary + routes + s[end:]
    mark = 'if (settings.exploreMenuStyle == 1) {'
    s = s.replace(mark, r'''outputText("发现区域看探索等级：" + adjustedPlayerLevel() + "　　寻敌看角色等级：" + player.level + "\n");
            ''' + mark, 1)
    hint = 'Han.scene("Explore to find new regions or visit any discovered regions.","Exploration")'
    s = s.replace(hint, hint + ' + worldExploreHint()')
    # Higher hunts lead straight to combat, not to a map. Preserve the
    # disabled reason when the level check fails, even with a combat bonus.
    for n, phrase in [
        (31, "the weakest"), (51, "weaker"), (70, "below-average"),
        (95, "slightly above-average"), (125, "strong"),
    ]:
        hint = f'Han.scene("Explore to find {phrase} new enemies.","Exploration")'
        if n == 31:
            s = s.replace(hint, hint + ' + (flags[kFLAGS.ANGELIC_FRACTION_TOGGLE] == 0 ? "、低阶天使，各占 25%。" : "，各占三分之一。")')
        if n >= 70:
            s = s.replace(hint, hint + ' + underwaterHint()')
        req = f'Han.scene("Req. lvl {n}+","Exploration")'
        s = s.replace(req, req + ' + "当前角色等级：" + player.level + "。"')
    s = s.replace('pocketwatchdiscoveryYes, Han.scene("Req. something \'super\'.","Exploration"), player.superPerkPoints > 0);',
                  'pocketwatchdiscoveryYes, Han.scene("Req. something \'super\'.","Exploration"), player.superPerkPoints > 0, '
                  '"献出 1 点超级特质点，获得怀表。在营地可用它合并特质。\\n剩余点数：" + player.superPerkPoints + " → " + (player.superPerkPoints-1));')
    # The improved true golem reuses the basic golem's short label.
    s = re.sub(r'(label: Han\.scene\("Improved True Golem","Exploration"\),\s*shortLabel: )'
               r'Han\.scene\("Golem VI","Exploration"\)', r'\1"魔像Ⅶ"', s)
    return re.sub(r'"Next", (explorePage|goBackToPage)', r'"下一页", \1', s)


def _shrine(patch):
    anchor = 'public function meditateAtKitsuneShrine():int {'
    patch('classes/Scenes/Areas/Forest/KitsuneScene.as',
          (anchor, Path(__file__).with_name('KitsuneText.asinc').read_text('utf-8') + '\n        ' + anchor),
          (', meditateLikeAKitsuneEhQuestionMark);',
           ', meditateLikeAKitsuneEhQuestionMark).hint(shrineMeditationHint());'),
          (', offeringToTaoth);', ', offeringToTaoth).hint(starOfferingHint(SphereMastery));'),
          (', takeAKitsuneStatue);',
           ''', takeAKitsuneStatue).hint("拿走金雕像会增加欲望。在归还前，这座神社不能再冥想。" +
                  (player.hasPerk(PerkLib.StarSphereMastery) ? "营地神社的祭坛需要这尊金雕像。" : "建议先在这里凝成星珠。"));'''),
          (', putKitsuneStatueBack);',
           ', putKitsuneStatueBack).hint("交还一尊金雕像，便可再次在此冥想。");'))
    patch('classes/Scenes/Camp.as',
          ('"Meditate at the [camp] Kitsune Shrine."',
           '"在营地神社冥想 1 小时。\\n" + SceneLib.kitsuneScene.shrineMeditationHint()'))
    anchor = 'public function kitsuneshrine():void {'
    patch('classes/Scenes/Camp/CampUpgrades.as',
          (anchor, '''private function shrineBuildHint():String {
        var stage:int = flags[kFLAGS.CAMP_UPGRADES_KITSUNE_SHRINE];
        if (stage < 1) return "先花 1 小时选址，不需要材料。完工前还需金雕像和「星珠精通」。";
        if (stage == 3) {
            if (!player.hasPerk(PerkLib.StarSphereMastery)) return "先在幽林的妖狐神社凝成星珠，学会「星珠精通」。若已取走金雕像，先归还才能冥想。";
            if (!player.hasItem(useables.GLDSTAT)) return "还需要一尊金雕像。可去幽林的妖狐神社取走。";
            return "立即把金雕像放上祭坛。此后可在营地冥想，幽林的神社仍缺少雕像。";
        }
        var helpers:int = getHelpers().count;
        var time:int = (stage == 1 ? 2 : 1) * (helpers > 1 ? 1 : helpers == 1 ? 2 : 4);
        return (stage == 1 ? "建造神社：木材 500、钉子 200、石料 100。" : "搭建祭坛：木材 200、钉子 100。") +
            "\\n耗时 " + time + " 小时，开工前需预留 " + usedFatigue(stage == 1 ? 300 : 200) + " 点疲劳额度。";
    }

    ''' + anchor),
          ('Han.scene("Build a kitsune shrine at the camp. (Req. ","Camp/CampUpgrades")+usedFatigue(200)+"~"+usedFatigue(300)+Han.scene(" fatigue)","Camp/CampUpgrades")', 'shrineBuildHint()'),
          ('Han.scene("Finish the kitsune shrine at the camp.","Camp/CampUpgrades")', 'shrineBuildHint()'),
          ('Han.scene("You need to have Kitsune Statue and your own Star Sphere to finish the shrine!","Camp/CampUpgrades")', 'shrineBuildHint()'))


def _cave_hunt(exploration, patch):
    # Use the same raw level as both Explore menus. The displayed number
    # and enablement below come from the original hunt, not area discovery.
    level = re.search(r'if \(player\.level >= (\d+)\) addButton\(0, [^\n]*?, tryDiscoverLL\)', exploration)[1]
    anchor = 'public function CaveLayout2():void {'
    patch('classes/Scenes/Places/Mindbreaker.as',
          ('import classes.internals.SaveableState;', '''import classes.internals.SaveableState;
import classes.display.SpriteDb;
import classes.Scenes.Monsters.Goblin;
import classes.Scenes.Monsters.GoblinAdventurers;
import classes.Scenes.Monsters.GoblinAssassin;
import classes.Scenes.Monsters.GoblinQueen;
import classes.Scenes.Monsters.GoblinShaman;
import classes.Scenes.Monsters.GoblinWarrior;
import classes.Scenes.Monsters.GoblinWarriors;
import classes.Scenes.Areas.Lake.FetishCultist;
import classes.Scenes.Areas.Lake.FetishZealot;'''),
          (anchor, Path(__file__).with_name('CaveHunt.asinc').read_text('utf-8').replace('@LEVEL@', level) +
           '\n\t\t' + anchor + '\n\t\t\taddRecruitHunt();'))



def _quest_journal(c, patch, addhan):
    # Keep the journal's display status separate from the quest API used
    # elsewhere. In particular the gathering jobs do not share hunt codes.
    patch('classes/Scenes/API/AbstractQuest.as',
          ('public function statusName(colored:Boolean):String {',
           'public function get journalStatus():int { return status; }\n'
           '\tpublic function statusName(colored:Boolean):String {'),
          ('AllStatuses[status]', 'AllStatuses[journalStatus]'))
    patch('classes/Scenes/Questlog.as',
          ('import classes.Scenes.API.AbstractQuest;',
           'import classes.Scenes.API.AbstractQuest;\nimport classes.Scenes.Dungeons.DemonLab;'),
          ('public function printQuest(quest:AbstractQuest):void {',
           Path(__file__).with_name('MainQuestJournal.asinc').read_text('utf-8') +
           Path(__file__).with_name('SideQuestJournal.asinc').read_text('utf-8') +
           '\n\t\tpublic function printQuest(quest:AbstractQuest):void {'),
          ('if (flags[kFLAGS.DEMON_LABORATORY_DISCOVERED] == 1) outputText(Han.scene("In Progress","Questlog"));',
           'if (flags[kFLAGS.DEMON_LABORATORY_DISCOVERED] == 1) outputText(Han.scene("In Progress","Questlog") + labObjectives());'),
          ('the Basilisk Boss or the Mirror Demon)","Questlog"));',
           'the Basilisk Boss or the Mirror Demon)","Questlog") + keepObjectives());'),
          ('SceneLib.dungeons.nextAwardEL() + "。"',
           'SceneLib.dungeons.nextAwardEL() + " 间，当前最深到达第 " + flags[kFLAGS.EBON_LABYRINTH_RECORD] + " 间。"'),
          # The tower has no discovery flag. Its original journal jumps
          # directly from "not started" to "completed" even after accepting.
          ('checkPhoenixTowerClear()) outputText(Han.scene("Completed","Questlog"));\n'
           '\t\t\telse outputText(Han.scene("Not Started","Questlog"));',
           'checkPhoenixTowerClear()) outputText(Han.scene("Completed","Questlog"));\n'
           '\t\t\telse outputText(towerJournal());'),
          *((f'else if (SceneLib.dungeons.{check}()) outputText(Han.scene("Completed","Questlog"));',
             f'else if (SceneLib.dungeons.{check}()) outputText(Han.scene("Completed","Questlog") + "（待领奖）");')
            for check in ('checkDemonLaboratoryClear', 'checkLethiceStrongholdClear', 'checkSandCaveClear',
                          'checkPhoenixTowerClear', 'checkBeeHiveClear', 'checkTwilightGroveClear',
                          'checkHiddenCaveClear', 'checkHiddenCaveHiddenStageClear', 'checkDenOfDesireClear')),
          ('flags[kFLAGS.DISCOVERED_BEE_HIVE_DUNGEON] < 3) outputText(Han.scene("In Progress","Questlog"));',
           'flags[kFLAGS.DISCOVERED_BEE_HIVE_DUNGEON] < 3) outputText(Han.scene("In Progress","Questlog") + hiveObjectives());'),
          (r'outputText(Han.scene("\n\n<u><b>River Dungeon Exploration</b></u>","Questlog"));',
           r'outputText(Han.scene("\n\n<u><b>River Dungeon Exploration</b></u>","Questlog"));'
           '\n\t\t\tvar riverHint:String = riverObjectives();'
           '\n\t\t\tif (riverHint) outputText("\\n" + riverHint);'),
          ('outputText(Han.scene("\\n<b>End of Reign:</b> ","Questlog"));',
           '''if (flags[kFLAGS.DEMON_LABORATORY_DISCOVERED] == 0 && player.hasKeyItem("Zetaz's Map") >= 0)
                outputText("。带着 Zetaz 的地图探索「山地」。");
            outputText(Han.scene("\\n<b>End of Reign:</b> ","Questlog"));'''),
          ('outputText(Han.scene("\\n\\n<u><b>Side Quests</b></u>\\n","Questlog"));',
           '''if (flags[kFLAGS.D3_DISCOVERED] == 0 && player.hasKeyItem("Map to the Lethice’s Fortress") >= 0)
                outputText("。带着「Lethice 要塞地图」探索「高山」。");
            outputText(Han.scene("\\n\\n<u><b>Side Quests</b></u>\\n","Questlog"));'''),
          ('if (!quest.isKnown)', 'if (quest.journalStatus <= AbstractQuest.STATUS_UNKNOWN)'))
    anchor = 'override public function get description():String {'
    patch('classes/Scenes/Quests/SimpleGuildQuest.as',
          (anchor, Path(__file__).with_name('GuildJournal.asinc').read_text('utf-8') + '\n\t' + anchor +
           '\n\t\tvar stage:int = journalStage;'),
          ('var s:String = Han.scene("Bring "',
           'var s:String = "第 " + stage + " / " + _numbers.length + " 阶　" + Han.scene("Bring "'),
          ('+ quantity+"。"', '+ tierQuantity(stage) + "，报酬：" + journalReward(stage) + "。";'),
          ('if (status == STATUS_COMPLETED) s +=',
           '''if (journalStatus == STATUS_NOT_STARTED) s += "请到东游客栈找 Yang。";
        if (journalStatus == STATUS_COMPLETED) s +='''),
          ('var status:int = this.status;', 'var status:int = journalStatus;'),
          ('var pcount:int = player.itemCount(item, true);',
           '''var bagOnly:Boolean = item == useables.GREENGL || item == useables.B_CHITN;
        var pcount:int = player.itemCount(item, !bagOnly);'''),
          ('var need:int = quantity;', 'var need:int = tierQuantity(journalStage);'),
          (' + pcount + "/" + need;', ' + pcount + "/" + need + (bagOnly ? "（仅计随身背包）" : "");'))

    # Attach the missing requirements to the existing objective rather than
    # inventing new quest flags. Do not reveal the fork until the boss falls.
    patch('classes/Scenes/Quests/FactoryQuest.as',
          ('if (factoryFound) {', '''if (factoryFound) {
            var remaining:Array = [];
            if (flags[kFLAGS.FACTORY_SUCCUBUS_DEFEATED] <= 0) remaining.push("击败休息室的秘书魅魔");
            if (flags[kFLAGS.FACTORY_INCUBUS_DEFEATED] <= 0 && flags[kFLAGS.FACTORY_INCUBUS_BRIBED] <= 0)
                remaining.push("击败或收买炉房的梦魔机械师");
            if (remaining.length) obj3[1] += "还需" + remaining.join("、") + "。";
            if (bossDefeated && !factoryShutdownOrDestroyed && flags[kFLAGS.MARAE_QUEST_START] == 0.5)
                obj4a[1] += "（暂不可选：先把腐化降至 " + (66 + player.corruptionTolerance) + " 或以下，再到湖心岛拜访 Marae。）";'''),
          ('or be a corrupted race.","Quests/FactoryQuest")',
           '''or be a corrupted race.","Quests/FactoryQuest") + "接取时腐化不能超过 " + (66 + player.corruptionTolerance) + "。";'''))
    patch('classes/Scenes/Quests/ZetazQuest.as',
          ('if (dungeonFound) {', '''if (dungeonFound) {
            var remaining:Array = [];
            if (flags[kFLAGS.ZETAZ_IMP_HORDE_DEFEATED] <= 0) remaining.push("击败集会厅的小恶魔群");
            if (flags[kFLAGS.ZETAZ_FUNGUS_ROOM_DEFEATED] <= 0) remaining.push("去集会厅西侧的真菌洞厅取剑");
            if (player.hasKeyItem("Zetaz's Map") < 0) remaining.push("取得 Zetaz 的地图");
            if (remaining.length) obj3[1] += "还需" + remaining.join("、") + "。";'''),
          ('obj2,\n\t\t\t\tobj3\n', 'obj2,\n\t\t\t\tobj3,\n\t\t\t\tobj4\n'))

    p = c / 'classes/Scenes/Questlog.as'
    source = p.read_text('utf-8-sig')
    # The original journal drops Twilight Grove back to "Not Started"
    # after the satyr, and does not recognize the first room of the den.
    # Read the actual discovery flags only in the journal's display branch.
    for active, threshold, hint in [
        ('DISCOVERED_WITCH_DUNGEON', '> 0', 'sandCaveObjectives'),
        ('DISCOVERED_TWILIGHT_GROVE_DUNGEON', '> 0 && flags[kFLAGS.TWILIGHT_GROVE_PURIFICATION] < 3', 'groveObjectives'),
        ('HIDDEN_CAVE_FOUND', '> 0', 'hiddenCaveObjectives'),
        ('HIDDEN_CAVE_BOSSES', '>= 1', 'hiddenStageObjectives'),
        ('DEN_OF_DESIRE_BOSSES', '> 1', 'denObjectives'),
    ]:
        source = source.replace(
            f'else if (flags[kFLAGS.{active}] {threshold}) outputText(Han.scene("In Progress","Questlog"));',
            f'else if (flags[kFLAGS.{active}] > 0) outputText(Han.scene("In Progress","Questlog") + {hint}());')

    # Preserve the reward callback, button gating and each floor's own hint.
    rewards = {}
    for name, perks, stats, bonus in re.findall(
            r'public function (takeRewardFor\w+)\(\):void\s*\{[^{}]*?\breward\((\d+), (\d+)(?:, (\d+))?\);', source):
        text = f'特质点 +{perks}，属性点 +{stats}'
        if bonus:
            text += f'，超级特质点 +{bonus}'
        rewards[name] = text + '。'

    def preview(m):
        call, name, hint = m.groups()
        if hint:
            return call + '.hint(' + hint + ' + "\\n' + rewards[name] + '");'
        return call + '.hint("领取奖励：' + rewards[name] + '");'

    source = re.sub(r'(addButton\(\d+, [^\n;]*?, (takeRewardFor\w+)\))(?:\.hint\(([^;\n]+)\))?;', preview, source)
    source = source.replace('SceneLib.dungeons.checkEbonLabyrinthNotAwarded());',
                            'SceneLib.dungeons.checkEbonLabyrinthNotAwarded(), '
                            '"领取第 " + SceneLib.dungeons.nextAwardEL() + " 间的奖励：' +
                            rewards['takeRewardForEL'] + '");')
    addhan(p, source)


def _hidden_cave_map(root, patch):
    # These three links are drawn as open even when movement is disabled.
    # Read only the corresponding button conditions; no room callbacks run.
    cave = (root / 'HiddenCave.as').read_text('utf-8-sig')
    gates = {}
    for target, symbol, corridor in [('roomNTE', 'X', '—'), ('roomSStorage', 'Y', '|'),
                                     ('roomSStaircase', 'Z', '—')]:
        condition = re.search(r'if \((flags\[kFLAGS\.HIDDEN_CAVE_[^()\n]+)\) addButton\(\d+, [^\n;]+, '
                              + target + r'\);', cave)[1]
        gates[symbol] = f'{condition} ? "{corridor}" : "L"'

    maps = (root / 'DungeonMaps.as').read_text('utf-8-sig')
    marker = maps.index('DUNGEON_HIDDEN_CAVE_L_STORAGE_E')
    floor = maps[maps.rindex('new DungeonMap(', 0, marker):maps.index('new DungeonMap(', marker)]
    grid = floor.replace('[k]—[i]', '[k]X[i]').replace('         |           | ', '         Y           | ')
    grid = grid.replace('[S]—[g]', '[S]Z[g]')
    # The unused special-symbol entry on this floor points at the Sand
    # Witch throne. The real throne map is in a different DungeonMap.
    symbols = ',\n                    '.join(f"'{key}': {value}" for key, value in gates.items())
    grid = grid.replace('\'L\': flags[kFLAGS.SANDWITCH_THRONE_UNLOCKED] > 0 ? "|": "L"', symbols)
    patch('classes/Scenes/Dungeons/DungeonMaps.as', (floor, grid))


def _map_titles(c, patch):
    # Use the same translated heading as the room itself. Never call its
    # entry function while rendering the map: several of them start a fight.
    root = c / 'classes/Scenes/Dungeons'
    rooms = {}
    for scene in ('Factory', 'DeepCave', 'HelDungeon', 'DesertCave', 'HiddenCave',
                  'DenOfDesire', 'RiverDungeon', 'AnzuPalace', 'BeeHive', 'D3/D3'):
        source = (root / (scene + '.as')).read_text('utf-8-sig')
        for body in re.split(r'\bfunction\s+', source)[1:]:
            title = re.search(r'Han\.scene\(("(?:\\n)*(?:<b><u>|<u><b>)[^"\n]+?","Dungeons/[\w/]+")\)', body)
            if not title:
                continue
            if scene == 'D3/D3':
                # D3 alone uses string room names instead of dungeonLoc.
                func = body.partition('(')[0]
                name = func.removesuffix('RoomFunc').lower()
                if f'tRoom.RoomName = "{name}"' not in source:
                    continue
                key = '"' + name + '"'
            else:
                loc = re.search(r'dungeonLoc\s*=\s*(DUNGEON_\w+)\s*;', body[:title.start()])
                if not loc:
                    continue
                key = loc[1]
            rooms[key] = 'Han.scene(' + title[1] + ',false)'

    _hidden_cave_map(root, patch)
    for section, direction in enumerate(('东段', '中段', '西段')):
        rooms[f'DUNGEON_HIDDEN_CAVE_TUNNEL_0{section}'] = f'"隧道（{direction}）"'

    # The laboratory has no room headings. Its three ballroom sections
    # appear south to north on the main map.
    for room, title in {
        'ENTRANCE': '入口', 'BALLROOM_1': '舞厅南侧', 'BALLROOM_2': '舞厅中央',
        'BALLROOM_3': '舞厅北侧', 'INCEL': '无性者实验室', 'FSPREADER': '播火者实验室',
        'NIGHTWALKER_1': '夜行者实验室', 'NIGHTWALKER_2': '夜行者洞窟',
        'TYRANT_1': '暴君实验室', 'TYRANT_PRISON': '蛛人监牢', 'TYRANT_2': '暴君实验室内室',
        'PANIC_ROOM': '避难室',
    }.items():
        rooms['DUNGEON_LAB_' + room] = '"' + title + '"'

    # Group repeated titles (especially River Dungeon passages).
    cases = {}
    for key, title in rooms.items():
        cases.setdefault(title, []).append('case ' + key + ':')
    lines = ['private function mapRoomTitle(location:*):String {', '    switch (location) {']
    for title, labels in cases.items():
        lines.extend('        ' + label for label in labels)
        lines.append('            return ' + title + ';')
    lines.extend(['    }', '    return "";', '}', ''])
    anchor = 'public function chooseRoomToDisplay(location:*):void {'
    player = r'outputText(Han.scene("\n<font face=\"_typewriter\"><b>P</b></font> — Player Location","Dungeons/DungeonMaps"));'
    stairs = r'outputText(Han.scene("\n<font face=\"_typewriter\"><b>S,s</b></font> — Stairs","Dungeons/DungeonMaps"));'
    patch('classes/Scenes/Dungeons/DungeonMaps.as',
          (anchor, '\n\t\t'.join(lines) + '\n\t\t' + anchor),
          (player, player + '''
            var roomTitle:String = mapRoomTitle(inRoomedDungeon ? SceneLib.d3._currentRoom : dungeonLoc);
            if (roomTitle) rawOutputText("：" + roomTitle.replace(/<[^>]+>/g, ""));'''),
          (stairs, stairs + r'''
            if (!inRoomedDungeon && (dungeonLoc == DUNGEON_HEL_WINE_CELLAR || dungeonLoc == DUNGEON_HEL_DUNGEON))
                outputText("\n<font face=\"_typewriter\"><b>W</b></font> — 酒窖");'''))


def apply(c, patch, addhan, *, extras=True):
    _shrine(patch)
    _quest_journal(c, patch, addhan)
    _map_titles(c, patch)
    _area_labels(c, addhan)
    _travel_hints(c, patch, addhan)
    # Glacial Rift rolls two different rewards. On repeat visits the
    # second roll is credited, not the amount from the ornate chest.
    patch('classes/Scenes/Areas/GlacialRift.as',
          ('String(gemsFound) + Han.scene(" gems! ","Areas/GlacialRift")',
           'String(gemsFound2) + Han.scene(" gems! ","Areas/GlacialRift")'))
    patch('classes/Scenes/Areas/Desert.as',
          ('"Areas/Desert") + String(gemsFound) + ")"', '"Areas/Desert") + String(gemsFound) + " 颗宝石。"'))
    patch('classes/Scenes/Quests/UrtaQuest.as',
          ('"Quests/UrtaQuest") + damage + ")"', '"Quests/UrtaQuest") + damage + " 点伤害。"'))
    # Only the incomplete key at stage seven permits the special dark
    # elemental. The original hint uses OR even after the key is consumed.
    patch('classes/Scenes/Dungeons/RiverDungeon.as',
          ('if (player.hasKeyItem("Key Of Darkness") < 0 || flags[kFLAGS.RIVER_DUNGEON_FLOORS_PROGRESS] <= 7) outputText(',
           'if (player.hasKeyItem("Key Of Darkness") < 0 && flags[kFLAGS.RIVER_DUNGEON_FLOORS_PROGRESS] <= 7) outputText('))
    _labyrinth(patch)
    patch('classes/Scenes/Areas/Forest/WorldTree.as',
          (', AcceptTransform);', ', AcceptTransform).hint("聆听世界树的歌声，身体将向世界树形态转变。可重复选择，实际变化取决于当前形态。");'),
          (', DeclineWolrdTreeOffer);', ', DeclineWolrdTreeOffer).hint("这次先不变身。花 1 小时返回营地，日后仍可再来。");'),
          (', LeaveWorldTree);', ', LeaveWorldTree).hint("离开世界树，花 1 小时返回营地。");'))
    # Several destinations share the English name of a character or a common
    # item. Rename these buttons only where their callback is a journey.
    p = c / 'classes/Scenes/Camp.as'
    s = p.read_text('utf-8-sig')
    first = s.index('public function places():void')
    last = s.index('private function maraeIsland():void', first)
    menu = s[first:last]
    for name, label in [
        ('Marae', '湖心岛'), ('Shrine', '妖狐神社'), ('Mansion', '妖狐宅邸'),
        ('Stronghold', '魔后要塞'), ('Cathedral', '大教堂废墟'),
        ("Lumi's Lab", '炼金实验室'), ("Anzu's Palace", '鸟神宫殿'),
        ('Town Ruins', '鼠镇废墟'), ('Factory', '恶魔工厂'),
        ('Great Tree', '幽林巨树'), ('Next', '下一页'),
    ]:
        menu = menu.replace('"' + name + '",', '"' + label + '",')
    # Name the actual Explore buttons, not just a generic landscape.
    for key, text in [
        ("Visit the demonic factory in the mountains.", "前往丘陵的恶魔工厂。"),
        ("Visit the demon laboratory in the mountains.", "前往山地的恶魔实验室。"),
        ("Visit the cave you found in the desert.", "前往沙漠外围的沙漠洞窟。"),
        ("Visit the hidden cave in the hills.", "返回探索途中发现的隐秘洞窟。"),
        ("Visit the Ebon Labyrinth.", "前往隧道里的漆黑迷宫。"),
        ("Visit the den in blight ridge.", "前往枯萎山脊的欲望之巢。"),
    ]:
        menu = menu.replace('"' + key + '"', '"' + text + '"')
    split = menu.index('private function dungeons():void')
    menu = _place_hints(menu[:split], extras) + menu[split:]
    menu = _dungeon_hints(menu, s, patch)
    addhan(p, s[:first] + menu + s[last:])
    _island_services(patch)
    p = c / 'classes/Scenes/Exploration.as'
    exploration = p.read_text('utf-8-sig')
    if extras:
        _cave_hunt(exploration, patch)
    addhan(p, _explore(exploration))
    # The route buttons at the start had no hint. Reuse exactly what the
    # node has revealed so far, not the encounter hidden behind the node.
    patch('classes/Scenes/API/ExplorationEngine.as',
          ('curry(selectRoadAndExploreNext, i))',
           'curry(selectRoadAndExploreNext, i)).hint(roads[i][0].tooltipText, roads[i][0].tooltipHeader)'),
          ('"API/ExplorationEngine") + soulSenseCost())',
           r'''"API/ExplorationEngine") + soulSenseCost() +
                         "　现有：" + Math.floor(player.soulforce) +
                         (player.soulforce < soulSenseCost() ? "（还差 " + Math.ceil(soulSenseCost()-player.soulforce) + " 点）" : "") +
                         (areaTags.desertOuter ? "\n沙漠外围还能探查蚁巢。" : areaTags.hills ? "\n丘陵还能探查牛头人群。" : ""))'''))
    patch('classes/Scenes/API/SimpleEncounter.as',
          ('return String(label);', 'return Han.tr(Han.tr(String(label),"s/Exploration"),"map");'),
          ('return String(hint);', 'return Han.tr(Han.tr(String(hint),"s/Exploration"),"map");'))
    patch('classes/CharCreation.as',
          ('addButton(0, "Ingnam", goToIngnam);', 'addButton(0, "进入英格纳姆", goToIngnam);'))
