"""Display projections for the camp's monster, golem and elemental menus."""
import re


def tamed_names(s):
    # Raw monster names are also compared for eligibility and saved as flags.
    return re.sub(r'(outputText\((?:""\s*\+\s*)?)(flags\[kFLAGS\.TAMED_[0-9A]\d_NAME\])',
                  r'\1Han.enemy(this, \2)', s)


def winion_text(s):
    s = tamed_names(s)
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
    s = re.sub(r'("Group \d+: "\+)\(player.statusEffectv4\((StatusEffects\.TamedMonster\d+)\)\+1\)',
               r'\1(player.hasStatusEffect(\2) ? player.statusEffectv4(\2)+1 : 0)', s)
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
