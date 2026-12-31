"""Read-only labels for visible achievements and the codex index."""
import re


def _checklists(source):
    # Only copy comparisons with the read-only ingredients of a checklist.
    # A set requires the matching ring in any slot, not necessarily slot one.
    attributes = {'str': '力量', 'tou': '体质', 'spe': '速度', 'inte': '智力',
                  'wis': '智慧', 'lib': '性欲', 'sens': '敏感度'}
    furniture = {'BED': '床', 'NIGHTSTAND': '床头柜', 'DRESSER': '五斗柜',
                 'TABLE': '桌子', 'CHAIR1': '第一把椅子', 'CHAIR2': '第二把椅子',
                 'BOOKSHELF': '书架', 'DESK': '书桌', 'DESKCHAIR': '书桌椅'}
    for key, condition in re.findall(r'^\s*\["[^"]+", kACHIEVEMENTS\.(\w+), (.+?)\],', source, re.M):
        if key.startswith('GENERAL_STATS_'):
            parts = [(attributes[stat], f'player.{stat} >= {value}')
                     for stat, value in re.findall(r'player\.(\w+) >= (\d+)', condition)]
        elif key == 'GENERAL_HOME_SWEET_HOME':
            parts = [(furniture[item], f'flags[kFLAGS.CAMP_CABIN_FURNITURE_{item}] >= 1')
                     for item in re.findall(r'CAMP_CABIN_FURNITURE_(\w+)\] >= 1', condition)]
        elif key.startswith('FASHION_') and condition.startswith('player.headJewelry == headjewelries.'):
            match = re.fullmatch(r'(player\.headJewelry == headjewelries\.\w+) && '
                                 r'(player\.necklace == necklaces\.\w+) && '
                                 r'(player\.countRings\(jewelries\.\w+\) > 0)', condition)
            if not match:
                continue
            parts = list(zip(('头饰', '项链', '戒指'), match.groups()))
        elif key == 'FASHION_WANNABE_WIZARD':
            parts = [('巫师袍', 'player.armor == armors.W_ROBES'), ('巫师法杖', 'player.weapon == weapons.W_STAFF')]
        else:
            continue
        yield f'        case kACHIEVEMENTS.{key}:'
        for name, check in parts:
            yield f'            if (!({check})) missing.push("{name}");'
        # Avoid repeating the entire equipment/stat list if none qualify.
        if key != 'GENERAL_HOME_SWEET_HOME':
            yield f'            if (missing.length == {len(parts)}) return progressText(0, {len(parts)});'
        yield f'            return missingText(missing, {len(parts)});'


def _progress(source, codex, maze, combat):
    # SaveUpdater also evaluates story branches and rolls for other systems.
    # Project only these counters; never call the award pass from the menu.
    counter = (r'player\.(?:level|gems|previouslyWornClothes\.length|(?:jewelry1|necklace|headJewelry)\.value)|model\.time\.days|'
               r'camp\.(?:placesCount|getCampPopulation|getCampUndergroundPopulation|followersCount|loversCount|slavesCount)\(\)|'
               r'camp\.followersCount\(\) \+ camp\.loversCount\(\) \+ camp\.slavesCount\(\)|'
               r'player\.internalChimeraScore\(\)|player\.perks\.length \+ player\.perksCountForMergedOnes\(\) - player\.hasMutationCount\(true\)|'
               r'SceneLib\.exploration\.counters\.explore|'
               r'SceneLib\.\w+\.timesExplored\w*\(\)(?:\+SceneLib\.\w+\.timesExplored\w*\(\))?|'
               r'flags\[kFLAGS\.(?:SPIRIT_STONES|SPELLS_CAST|AMILY_VILLAGE_EXPLORED|MANSION_VISITED|TIMES_TRANSFORMED|TIMES_MASTURBATED|'
               r'(?:THIEFS|IMPS|GOBLINS|HELLHOUNDS|MINOTAURS)_KILLED|'
               r'ACHIEVEMENT_PROGRESS_(?:DEFORESTER|HAMMER_TIME|IM_NO_LUMBERJACK|YABBA_DABBA_DOO|SCAVENGER|ANTWORKS))\]|'
               r'player\.statusEffectv1\(StatusEffects\.MetWhitney\)|dungeonsCleared|totalKillCount|NPCsBadEnds')
    lines = ['private function achievementProgress(id:*):String {', '    var missing:Array = [];', '    switch (id) {']
    for key, value, need in re.findall(
            r'^\s*\["[^"]+", kACHIEVEMENTS\.(\w+), (' + counter + r') >= (\d+)\],', source, re.M):
        if value == 'dungeonsCleared':
            value = 'clearedDungeons()'
        elif value == 'totalKillCount':
            value = 'countedKills()'
        elif value == 'NPCsBadEnds':
            value = 'countedEndings()'
        lines.append(f'        case kACHIEVEMENTS.{key}: return progressText({value}, {need});')

    lines.extend(_checklists(source))
    for key, count, days in re.findall(
            r'kACHIEVEMENTS\.(GENERAL_PORTAL_DEFENDER\w*), flags\[kFLAGS\.DEMONS_DEFEATED\] >= (\d+) && model.time.days >= (\d+)', source):
        lines.append(f'        case kACHIEVEMENTS.{key}: return "　（本档：恶魔 " + flags[kFLAGS.DEMONS_DEFEATED] + '
                     f'" / {count}，天数 " + model.time.days + " / {days}）";')
    # Only the active thresholds above the commented-out "Re:" variants.
    damage = combat.split('function checkAchievementDamage(', 1)[1].split('/*', 1)[0]
    for target, key in re.findall(r'TOTAL_DAMAGE\] >= (\d+)\) EngineCore.awardAchievement\("[^"]+", kACHIEVEMENTS\.(\w+)', damage):
        lines.append(f'        case kACHIEVEMENTS.{key}: return progressText(Math.floor(flags[kFLAGS.ACHIEVEMENT_PROGRESS_TOTAL_DAMAGE]), {target});')
    for key in re.findall(r'kACHIEVEMENTS\.(REALISTIC_\w+), player\.maxHunger\(\) > \d+\]', source):
        lines.append(f'        case kACHIEVEMENTS.{key}: return "　（本档上限：" + player.maxHunger() + "）";')
    for key, hours in re.findall(r'kACHIEVEMENTS\.(REALISTIC_\w+), flags\[kFLAGS\.ACHIEVEMENT_PROGRESS_FASTING\] >= (\d+)', source):
        lines.append(f'        case kACHIEVEMENTS.{key}: return flags[kFLAGS.HUNGER_ENABLED] > 0'
                     f' ? "　（本档 " + flags[kFLAGS.ACHIEVEMENT_PROGRESS_FASTING] + " / {hours} 小时）" : "　需开启饥饿模式。";')
    lines.extend(['        case kACHIEVEMENTS.GENERAL_UP_TO_11: return "　（当前身高：" + Measurements.footInchOrMetres(player.tallness) + "）";',
                  '        case kACHIEVEMENTS.GENERAL_SCHIZO: return progressText(flags[kFLAGS.ACHIEVEMENT_PROGRESS_SCHIZOPHRENIA], 4);',
                  '        case kACHIEVEMENTS.GENERAL_CLEAN_SLATE: return progressText(flags[kFLAGS.ACHIEVEMENT_PROGRESS_CLEAN_SLATE], 2);'])
    for need, key in re.findall(r'if \(unlocked >= (\d+)\) awardAchievement\("[^"]+", kACHIEVEMENTS\.(GENERAL_SCHOLAR\w*)\)', codex):
        lines.append(f'        case kACHIEVEMENTS.{key}: return progressText(camp.codex.checkUnlocked(), {need});')
    for need, key in re.findall(r'case (\d+):\s*awardAchievement\("[^"]+", kACHIEVEMENTS\.(DUNGEON_\w+)\)', maze):
        lines.append(f'        case kACHIEVEMENTS.{key}: return progressText(flags[kFLAGS.EBON_LABYRINTH_RECORD], {need});')
    lines.extend(['        case kACHIEVEMENTS.ZONE_EXPLORER: return regionProgress();',
                  '        case kACHIEVEMENTS.COMBAT_GANDALF: return spellProgress(true, false);',
                  '        case kACHIEVEMENTS.COMBAT_SAURON: return spellProgress(false, true);',
                  '        case kACHIEVEMENTS.COMBAT_WIZARD: return spellProgress(true, true);',
                  '    }', '    return "";', '}', '',
                  'private function progressText(value:Number, target:int):String {',
                  '    return "　（本档 " + value + " / " + target + "）";',
                  '}', '', 'private function clearedDungeons():int {', '    var n:int = 0;'])
    checks = source.split('var dungeonsList:Array = [', 1)[1].split('];', 1)[0]
    for fn in re.findall(r'SceneLib\.dungeons\.(check\w+Clear)\(\)', checks):
        lines.append(f'    if (SceneLib.dungeons.{fn}()) ++n;')
    lines.extend(['    return n;', '}', '', 'private function countedKills():int {', '    var n:int = 0;'])
    for key in re.findall(r'totalKillCount \+= flags\[kFLAGS\.(\w+_KILLED)\];', source):
        lines.append(f'    if (flags[kFLAGS.{key}] > 0) n += flags[kFLAGS.{key}];')
    lines.extend(['    return n;', '}', '', 'private function countedEndings():int {', '    var n:int = 0;'])
    endings = source.split('var badEndList:Array = [', 1)[1].split('];', 1)[0]
    for check in endings.split(','):
        if check.strip():
            lines.append(f'    if ({check.strip()}) ++n;')
    lines.extend(['    return n;', '}', '', 'private function regionProgress():String {', '    var missing:Array = [];'])
    areas = {
        'forest.timesExploredOuter': '森林外围', 'forest.timesExploredInner': '森林深处',
        'forest.timesExploredDeepwoods': '幽林', 'lake.timesExplored': '湖畔',
        'desert.timesExploredOuter': '沙漠外围', 'mountain.timesExploredMid': '山地',
        'plains.timesExplored': '平原', 'swamp.timesExplored': '沼泽',
        'blightridge.timesExplored': '枯萎山脊', 'battlefiledouter.timesExplored': '战场外围',
        'caves.timesExplored': '洞穴', 'highMountains.timesExplored': '高山',
        'bog.timesExplored': '泥沼', 'tundra.timesExplored': '冻原',
        'glacialRift.timesExplored': '冰川裂隙外围', 'ashlands.timesExplored': '灰烬荒原',
        'volcanicCrag.timesExplored': '火山峭壁外围',
    }
    group = source.split('kACHIEVEMENTS.ZONE_EXPLORER,', 1)[1].split('],', 1)[0]
    regions = re.findall(r'SceneLib\.(\w+\.timesExplored\w*)\(\) > 0', group)
    for ref in regions:
        lines.append(f'    if (SceneLib.{ref}() <= 0) missing.push("{areas[ref]}");')
    lines.extend([f'    return missingText(missing, {len(regions)});', '}', '',
                  'private function missingText(missing:Array, target:int):String {',
                  '    var text:String = progressText(target - missing.length, target);',
                  '    return missing.length ? text + "　还缺：" + missing.join("、") + "。" : text;',
                  '}', '', 'private function spellProgress(white:Boolean, black:Boolean):String {',
                  '    var target:int = 0;', '    var missing:Array = [];'])
    spells = {
        'Charge': '武器充能', 'ChargeA': '护甲充能', 'Blind': '致盲', 'Heal': '治疗',
        'Whitefire': '白焰', 'Blizzard': '暴风雪', 'LightningBolt': '闪电箭',
        'ChainLighting': '连锁闪电', 'PyreBurst': '焰爆', 'Arouse': '催情',
        'Regenerate': '再生', 'Might': '神力', 'Blink': '闪现', 'IceSpike': '冰刺',
        'DarknessShard': '暗影碎片', 'DuskWave': '暮色波', 'ArcticGale': '极寒烈风',
    }
    # Merlin uses exactly the union of the other two lists in v3.
    for key, color in [('COMBAT_GANDALF', 'white'), ('COMBAT_SAURON', 'black')]:
        row = source.split('kACHIEVEMENTS.' + key + ',', 1)[1].split('],', 1)[0]
        names = re.findall(r'StatusEffects\.Knows(\w+)', row)
        lines.extend([f'    if ({color}) {{', f'        target += {len(names)};'])
        for name in names:
            lines.append(f'        if (!player.hasStatusEffect(StatusEffects.Knows{name})) missing.push("{spells[name]}");')
        lines.append('    }')
    lines.extend(['    return missingText(missing, target);', '}', ''])
    return '\n\t\t'.join(lines)


def apply(c, patch, addhan):
    root = c / 'classes'
    scene = root / 'Scenes'
    awards = (root / 'SaveUpdater.as').read_text('utf-8-sig')
    progress = _progress(awards,
                         (scene / 'Codex.as').read_text('utf-8-sig'),
                         (scene / 'Dungeons/EbonLabyrinth.as').read_text('utf-8-sig'),
                         (scene / 'Combat/Combat.as').read_text('utf-8-sig'))
    anchor = 'public function achievementsScreen():void {'
    # The list repeats Delver's ID for the apprentice and xXx 10 for 11–15.
    # Use SaveUpdater's award IDs on screen only. Its silent totals feed
    # other achievements and must continue to use the original records.
    display_ids = []
    for title, key in re.findall(r'\["(xXx 1[1-5]: [^"]+)", kACHIEVEMENTS\.(EPIC_XXX\w+),', awards):
        old = 'kACHIEVEMENTS.EPIC_XXX10_THE_PHANTOM_DEMON_MENACE'
        display_ids.append((f'addAchievement("{title}", {old},',
                            f'addAchievement("{title}", silent ? {old} : kACHIEVEMENTS.{key},'))
    patch('classes/Scenes/Achievements.as',
          ('import classes.GlobalFlags.kACHIEVEMENTS;',
           'import classes.GlobalFlags.kACHIEVEMENTS;\nimport classes.GlobalFlags.kFLAGS;'),
          (anchor, progress + '\n\t\t' + anchor),
          *display_ids,
          ('addAchievement("Delver Apprentice", kACHIEVEMENTS.DUNGEON_DELVER,',
           'addAchievement("Delver Apprentice", silent ? kACHIEVEMENTS.DUNGEON_DELVER : kACHIEVEMENTS.DUNGEON_DELVER_APPRENTICE,'),
          ('Han.tr(title,"achievement") + ":</b> "', 'Han.tr(title,"achievement") + "：</b>"'),
          ('Han.tr(descLocked,"achievement"));', 'Han.tr(descLocked,"achievement") + achievementProgress(achievement));'),
          ('提示：部分成就互斥，可能需要多周目才能全部解锁。', '解锁记录由各存档共享。未解锁项目旁的进度来自当前存档。部分成就互斥，需分周目完成。'),
          ('addButton(5, "" + achievementsShadowEarned + " 项隐藏", EngineCore.doNothing);',
           'addButton(5, "常规成就", EngineCore.doNothing);'),
          ('addButton(6, "成就", EngineCore.doNothing);', 'addButton(6, "已解锁", EngineCore.doNothing);'),
          ('addButton(7, "已解锁", EngineCore.doNothing);',
           'addButton(7, (achievementsEarned - achievementsShadowEarned) + " / " + (achievementsTotal - achievementsShadowEarned), EngineCore.doNothing);'),
          ('addButton(10, "" + achievementsEarned + " / " + achievementsTotal + "", EngineCore.doNothing);',
           'addButton(10, "隐藏成就", EngineCore.doNothing);'),
          ('addButton(11, "成就", EngineCore.doNothing);', 'addButton(11, "已解锁", EngineCore.doNothing);'),
          ('addButton(12, "已解锁", EngineCore.doNothing);',
           'addButton(12, achievementsShadowEarned + " 项", EngineCore.doNothing);'))

    anchor = 'public function accessCodexMenu():void {'
    patch('classes/Scenes/Codex.as',
          (anchor, r'''private function categoryTitle(page:String):String {
            var count:int = 0;
            for each (var row:Array in pages[page]) if (flags[row[0]]) ++count;
            return Han.scene(page,"Codex") + " " + count + "/" + pages[page].length;
        }

        private function scholarHint():String {
            var count:int = checkUnlocked();
            if (!achievements[kACHIEVEMENTS.GENERAL_SCHOLAR] && count < 20)
                return "\n再解锁 " + (20 - count) + " 条，即可达成「学者（1）」。";
            if (!achievements[kACHIEVEMENTS.GENERAL_SCHOLAR_2] && count < 30)
                return "\n再解锁 " + (30 - count) + " 条，即可达成「学者（2）」。";
            if (!achievements[kACHIEVEMENTS.GENERAL_SCHOLAR_3] && count < 40)
                return "\n再解锁 " + (40 - count) + " 条，即可达成「学者（3）」。";
            return "";
        }

        ''' + anchor),
          ('checkUnlocked() + "/" + totalEntries());', 'checkUnlocked() + " / " + totalEntries() + scholarHint());'),
          ('addButton(btn++, Han.scene(page,"Codex"), openPage, page);',
           'addButton(btn++, categoryTitle(page), openPage, page);'),
          ('currentPage = page;', 'var reading:Boolean = currentPage == page;\n\t\t\tcurrentPage = page;'),
          ('currentEntry == i ? "(" + Han.scene(entry[1],"Codex") + ")"',
           'reading && currentEntry == i ? "（" + Han.scene(entry[1],"Codex") + "）"'))
