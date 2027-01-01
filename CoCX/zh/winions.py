"""Display projections for the camp's monster, golem and elemental menus."""
import re


def tamed_names(s):
    # Raw monster names are also compared for eligibility and saved as flags.
    return re.sub(r'(outputText\((?:""\s*\+\s*)?)(flags\[kFLAGS\.TAMED_[0-9A]\d_NAME\])',
                  r'\1Han.enemy(this, \2)', s)


def _tamed_slots(s):
    # Occupied slots control admission. Working Together counts individuals,
    # including reserves and the extra members of groups 1–12.
    menu = 'public function accessTamedWinionsMainMenu(page:int = 1):void {'
    summary = r'''private function tamedHeadcount():String {
            var text:String = "主力栏 " + currentTamedMonstersCount() + " / " + currentTamingCap()
                + "　后备栏 " + currentTamedMonstersCount2() + " / " + currentTamingCap2()
                + "　合计 " + currentTamedMonstersIncludingGroupsCount() + " 只";
            if (player.hasStatusEffect(StatusEffects.TamedMonster19) || player.hasStatusEffect(StatusEffects.TamedMonster20))
                text += "\n旧存档中的 19、20 号位计入总数，但不能手动指挥。";
            return text;
        }

        '''
    s = s.replace(menu, summary + menu)
    opening = r'outputText("Check on your tamed monsters.\n\n");'
    s = s.replace(opening, opening + r'''
            outputText(tamedHeadcount() + "\n放生按钮：" + (page == 1 ? "主力 1～10 号" : page == 2 ? "主力 11～18 号" : "后备 A1～A9") + "\n");
            if (player.hasStatusEffect(StatusEffects.TamedMonster17) || player.hasStatusEffect(StatusEffects.TamedMonster18))
                outputText("17、18 号可以出战，但伤害计算不计入它们的力量和智力。\n");''')
    # Combat reads the weapon value directly, then scales strength and
    # intelligence. Only groups 1–10 receive the extra 1.5 multiplier.
    s = re.sub(r'Math\.round\((player\.statusEffectv1\(StatusEffects\.TamedMonster\d\d\))\*monsterBaseStatsMultiplier\(\d*\)\)',
               r'\1', s)
    s = re.sub(r'(player\.statusEffectv[123]\(StatusEffects\.TamedMonster(0[789]|10)[ab]\)\*monsterBaseStatsMultiplier)\(\)',
               lambda m: m[1] + '(' + str(int(m[2])) + ')', s)
    for slot in range(8, 13):
        name = f'Han.enemy(this, flags[kFLAGS.TAMED_{slot:02}_NAME])'
        count = f'player.statusEffectv4(StatusEffects.TamedMonster{slot:02})'
        s = s.replace(name + r' + "\n(Atk: "',
                      name + f' + ({count} > 0 ? "（" + ({count}+1) + "只）" : "")' + r' + "\n(Atk: "')

    s = s.replace('if (playerAlreadyHaveAnyTamedMonster()) tamingAttempt2(1);',
                  r'''if (playerAlreadyHaveAnyTamedMonster()) {
                outputText(tamedHeadcount() + "\n\n驯服[themonster]？你的智慧判定值必须高于对方。优先填入主力空栏，满后转入后备。");
                if (retrycount > 0) outputText("\n重试加成：随机提高你的判定值、降低对方的判定值各 " + retrycount + " 次。");
                outputText("\n选择「放生」会先清空整栏，再立即尝试驯服。即使失败，放走的驯兽也不会回来。");
                if (player.hasPerk(PerkLib.ThatsEnoughApes)) outputText("\n后备页没有「放弃驯服」按钮。要取消，请先切回主力页。");
                tamingAttempt2(1);
            }''')
    # Each successful branch sets the saved name before marking the slot.

    def assigned(m):
        label = '后备 A' + m[1][1] if m[1].startswith('A') else '主力 ' + str(int(m[1]))
        return m[0] + f'\n\t\t\t\t\toutputText("已编入{label} 号位。");'
    s = re.sub(r'flags\[kFLAGS\.TAMED_(\d\d|A\d)_NAME\] = monster\.short;[^{}]*?onlyOneTamingAtTime = true;',
               assigned, s)

    # A transfer retains just the name, so it cannot be undone. Show the
    # actual source, destination and group leader before committing a slot.
    s = s.replace('public function moveTamedMonsters2(page:Number, tameMonA:Number):void {',
                  r'''public function moveTamedMonsters2(page:Number, tameMonA:Number):void {
            outputText("\n主力 " + tameMonA + " 号 → 请选择空的后备栏位。");
            if (!player.hasPerk(PerkLib.MoreApes))
                outputText("\n尚未解锁后备容量。移入 A1、A2 仍占用驯服名额，且无法从放生菜单选中。");''')
    s = s.replace('outputText("You succeed to move monster to selected reserve roster slot.");',
                  'outputText("主力 " + tameMonB + " 号 → 后备 A" + tameMonA + "：" + "You succeed to move monster to selected reserve roster slot.");')
    s = s.replace('outputText("You succeed to add monster to form/expand group of monsters.");',
                  'outputText("第 " + tameMonA + " 组：" + "You succeed to add monster to form/expand group of monsters.");')
    s = s.replace(r'outputText("Which one tamed monsters you decide to group up?\n\n");',
                  r'''outputText("Which one tamed monsters you decide to group up?\n\n");
            outputText("可编 " + Math.min(12, currentGroupCountCap()) + " 组，每组最多 " + currentGroupSizeCap() + " 只（含领队）。\n");
            if (currentGroupCountCap() > 10) outputText("第 11、12 组可追加攻击，但没有前 10 组的属性倍率加成。\n");''')

    def slot_hint(m):
        key = m['slot']
        name = f'Han.enemy(this, flags[kFLAGS.TAMED_{key}_NAME])'
        leader = f'flags[kFLAGS.TAMED_{m["leader"]}_NAME]'
        return m['before'] + name + f' + "：" + ({leader} == flags[kFLAGS.TAMED_{key}_NAME] ? ' + m['hint'] + ' : "与领队不同种，无法合并。")'
    s = re.sub(r'(?P<before>curry\(groupUpTamedMonsters3, \d+, \d+, flags\[kFLAGS\.TAMED_(?P<leader>\d\d)_NAME\], '
               r'flags\[kFLAGS\.TAMED_(?P<slot>\d\d|A\d)_NAME\]\)[^;\n]+, )(?P<hint>"Add to Group [^"]+")',
               slot_hint, s)

    def destination(m):
        slot = m[1]
        return (f'(player.hasStatusEffect(StatusEffects.TamedMonster5{slot}) ? '
                f'"后备 A{slot} 已有" + Han.enemy(this, flags[kFLAGS.TAMED_A{slot}_NAME]) + "，无法移入。" : ' + m[0] + ')')
    s = re.sub(r'"Move monster to slot A(\d)\."', destination, s)
    s = re.sub(r'"-(\d+)-"(?=,\s*curry\((?:moveTamedMonsters2|groupUpTamedMonsters3),)', r'"\1号"', s)

    def named(m):
        slot = m['slot']
        key = slot if slot.startswith('A') else slot.zfill(2)
        name = f'Han.enemy(this, flags[kFLAGS.TAMED_{key}_NAME])'
        return name + ' + "：" + ' + m[0]
    s = re.sub(r'"(?:Release Monster No\.|Move monster from slot |Add monster to No\.)(?P<slot>A?\d+)(?:\.| tamed group\.)?"',
               named, s)
    return s


def winion_text(s):
    s = _tamed_slots(tamed_names(s))
    # Old saves can still switch the poison setting. The dispatch cost
    # checks it even though the upgrade is no longer sold in this menu.
    s = s.replace('var poison:String = "Inactive (not yet upgraded)";', 'var poison:String = "";')
    s = s.replace('poison = "Active";', 'poison = "已开启，派遣时额外消耗法力，本版不附加毒伤";')
    s = s.replace('poison = "Inactive";', 'poison = "已关闭";')
    s = s.replace(r'//outputText("\n-Poisoned Weaponry ("+poison+")");',
                  r'if (poison) outputText("\n·淬毒武装（" + poison + "）");')
    roster, separator, rest = s.partition('public function tamingAttempt():void')
    roster = roster.replace('" ("', '"（"').replace('", "', '"，"')
    roster = roster.replace(r'")\n"', r'"）\n"').replace('+ ")");', '+ "）");')
    s = roster + separator + rest
    # Two identically labelled buttons per group lead to different halves
    # of the main roster. The third button leads to reserves (A1–A9).
    def group_page(m):
        page = '前页' if int(m[2]) % 3 == 0 else '后页'
        return m[1] + '"' + m[3] + '组·' + page + '"'
    s = re.sub(r'(addButton(?:IfTrue|Disabled)\((\d+), )"-(\d+)-"'
               r'(?=,\s*(?:curry\(groupUpTamedMonsters2,|"Req\. one of perks allowing to have))',
               group_page, s)
    s = re.sub(r'(addButton\(\d+, )"Next"(?=, (?:groupUpTamedMonsters|tamingAttempt2|moveTamedMonsters|accessTamedWinionsMainMenu),)',
               r'\1"下一页"', s)

    def group_size(m):
        effect = m[2]
        name = f'Han.enemy(this, flags[kFLAGS.TAMED_{m[3]}_NAME])'
        return (m[1] + f'(player.hasStatusEffect({effect}) ? {name} + "　" + '
                f'(player.statusEffectv4({effect}) + 1) : "空　0")')
    s = re.sub(r'("Group \d+: "\+)\(player\.statusEffectv4\((StatusEffects\.TamedMonster(\d+))\)\+1\)',
               group_size, s)
    s = s.replace('addButtonIfTrue(0, "None", curry(selectGigachadElement, 0)',
                  'addButtonIfTrue(0, "无属性", curry(selectGigachadElement, 0)')
    # The fallback for a shortfall in soulforce is mana, even without Soulless.
    # Remember which pool the existing branch charged before printing its name.
    for size, minutes, types in [
        ('Normal', 10, ('Skeleton Warrior', 'Skeleton Archer', 'Skeleton Mage')),
        ('Large', 20, ('Skeleton Giant', 'Bone Ballista Skeleton', 'Gigachad Skeletal Mage')),
    ]:
        bones = 'bonesUsedToMake' + size + 'Skeleton()'
        points = 'resourcesUsedToMake' + size + 'Skeleton()'
        for name in types:
            hint = '.hint("Create ' + name + '."'
            s = s.replace(hint + ');', hint + r' + "\n恶魔骨骼×" + ' + bones +
                          ' + "；" + ' + points + ' + (player.hasPerk(PerkLib.Soulless) ? " 点法力" : " 点魂力（不足时改用法力）")' +
                          ' + "；耗时 ' + str(minutes) + ' 分钟。");')
        condition = 'player.hasPerk(PerkLib.Soulless) || (player.soulforce < ' + points + ' && player.mana >= ' + points + ')'
        s = s.replace('if (' + condition + ') player.mana -= ' + points,
                      'var usedMana:Boolean = ' + condition + ';\n\t\t\tif (usedMana) player.mana -= ' + points)
    s = s.replace('(player.hasPerk(PerkLib.Soulless)?"mana":"soulforce")', '(usedMana?"mana":"soulforce")')
    s = s.replace('") (-"', '"）（-"').replace('"+element+")"', '"+element+"）"')
    # Improved steel golems check the improved cost but charge the regular one.
    s = s.replace('permanentImprovedSteelGolemMakingCost() + " Mana");',
                  'permanentImprovedSteelGolemMakingCost() + " Mana" + "（实际扣除 " + permanentSteelGolemMakingCost() + " 点法力）。");')
    for rate in (100,150,25):
        extra = ' + "、元素碎片×" + counterOfPermanentGolems()' if rate == 25 else ''
        before = f'if (player.mana >= ({rate} * counterOfPermanentGolems())'
        s = s.replace(before, 'outputText("本次共需 " + (' + str(rate) +
                      r' * counterOfPermanentGolems()) + " 点法力"' + extra + r' + "。\n");' + '\n\t\t\t' + before)

    # Unique summons have no counter in v3. Show the real number of
    # occupied slots rather than the source's "? (?)" placeholder.
    s = s.replace(r'outputText("-Unique: ? (?)</i>\n\n");',
                  r'outputText("-Unique: ? (?)</i>" + currentSizeOfElementalsArmy() + " / " + maxSizeOfElementalsArmy() + "\n\n");')
    s = s.replace('outputText("<b>Currently summoned elementals:</b><i>");',
                  'outputText("<b>Currently summoned elementals:</b><i>");\n'
                  '\t\t\tif (currentSizeOfElementalsArmy() == 0) outputText("暂无");')
    s = s.replace('Utils.capitalizeFirstLetter(t.name)  +" "', 'Utils.capitalizeFirstLetter(t.name)')
    s = s.replace('Utils.capitalizeFirstLetter(t.name)', 'Han.scene(t.name,"Camp/CampMakeWinions")')
    s = s.replace('var btnName:String = Utils.capitalizeFirstLetter(name);', 'var btnName:String = Han.scene(name,"Camp/CampMakeWinions");')
    s = s.replace('"+ t.rname +" elemental!"', '"+ Han.scene(t.rname,"Camp/CampMakeWinions") +" elemental!"')
    s = s.replace('"+t.name+" elemental!"', '"+Han.scene(t.name,"Camp/CampMakeWinions")+" elemental!"')
    s = s.replace('(a_or_an?"an":"a") + name', 'name')
    s = s.replace('outputText("(" + NORMAL_ELEMENTAL_RANKS[idx] + ")");',
                  'outputText("元素（" + Han.scene(NORMAL_ELEMENTAL_RANKS[idx],"Camp/CampMakeWinions") + "）");')
    s = s.replace('outputText(ELITE_ELEMENTAL_RANKS[idx]);',
                  'outputText(Han.scene(ELITE_ELEMENTAL_RANKS[idx],"Camp/CampMakeWinions"));')
    s = re.sub(r'\+ (CombatAbilities\.EAspect\w+\.description) \+', r'+ Han.tr(\1,"combat") +', s)
    # Normal rank-up accumulates elecost across attempts in v3.
    s = s.replace('("+((rankUpElementalElementalEnergyCost()*elemLvl)/4)+") stored',
                  '("+(elecost + (rankUpElementalElementalEnergyCost()*elemLvl)/4)+") stored')
    risk = '"失败会损失当前生命值的 " + Math.round(failToRankUpHPCost()*100) + "%。"'
    prompt = ' + " fatigue. Are you sure you want to proceed?");'
    s = s.replace(prompt, prompt + '\n\t\t\toutputText(' + risk + ');')
    for element in ('Air', 'Earth', 'Fire', 'Water'):
        action = ', rankUpElemental' + element + 'Epic)'
        value = 'player.statusEffectv2(StatusEffects.SummonedElementals' + element + 'E)'
        s = s.replace(action + ';', action + '.hint("此次升阶耗时 45 分钟，消耗 " + (' + value +
                      ' * rankUpElementalElementalEnergyCost()) + " 点元素能量。" + ' + risk + ');')
    # All ten material choices were labelled "Yes", even when disabled.
    labels = ['碎片', '大碎片', '晶石', '大晶石', '核心']
    def material(m):
        i = int(m[2])
        return m[1] + '"' + labels[i % 5] + ('×1' if i < 5 else '×5') + '"'
    s = re.sub(r'(addButton(?:Disabled)?\((\d), )"Yes"(?=, (?:elementalShardsConversionGo|"(?:You don\'t have .*? to convert currently\.")\)))',
               material, s)
    s = s.replace('3, "大晶石×1", "You don\'t have any Elemental Cores to convert currently."',
                  '3, "大晶石×1", "你没有可供转化的大元素晶石。"')
    s = s.replace('8, "大晶石×5", "You don\'t have enough Elemental Cores to convert currently."',
                  '8, "大晶石×5", "需要 5 块大元素晶石。"')
    s = s.replace('private function elementalShardsConversion2():void {',
                  r'''private function elementalShardsConversion2():void {
            clearOutput();
            outputText("每 10 点魂力可转化为 1 点元素能量。请选择要获得的能量值，超出容量的部分会流失。\n\n当前魂力：" + player.soulforce + "\n");''')
    s = re.sub(r'(outputText\("每 10 点魂力可转化[^\n]*\);)',
               r'\1\n\t\t\toutputText("导管储能：" + player.statusEffectv1(StatusEffects.ElementalEnergyConduits) + " / " + player.statusEffectv2(StatusEffects.ElementalEnergyConduits));', s)
    for accepted, gross in [('convertedShard', 'shardEnergy'), ('converted', 'amount')]:
        deposit = f'player.addStatusValue(StatusEffects.ElementalEnergyConduits,1,{accepted});'
        s = s.replace(deposit, deposit + f"""
            outputText("实际存入 " + {accepted} + " 点元素能量。");
            if ({accepted} < {gross}) outputText("导管容量不足，流失 " + ({gross} - {accepted}) + " 点。");""")
    return s
