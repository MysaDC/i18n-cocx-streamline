"""Show the v3 ordinary volley in ranged settings and on the attack button."""
import re
from pathlib import Path


def _plan(source):
    # Use the same branches as fireBow, without touching the counters.
    # Stop before the accuracy reset, which belongs only to live attacks.
    anchor = 'public function fireBow():void {'
    start = source.index('var maxRangedAttacks:int =', source.index(anchor))
    end = source.index('if (flags[kFLAGS.ARROWS_ACCURACY] > 0)', start)
    count = source[start:end].strip()
    count = count.replace('flags[kFLAGS.MULTIPLE_ARROWS_STYLE]', 'shots')
    count = count.replace('flags[kFLAGS.MULTISHOT_STYLE]', 'mode')
    template = Path(__file__).with_name('RangeText.asinc').read_text('utf-8')
    return source.replace(anchor, template.replace('// VOLLEY_COUNT', count) + '\n    ' + anchor)


def _options(source):
    # The stored value is zero-based. Twin Shot multiplies the actual
    # arrow count after capping, not the selected index before adding 1.
    start = source.index('outputText(', source.index('private function pickMultishot()'))
    end = source.index('menu();', start)
    source = source[:start] + r'''outputText("<b>多重射击</b>\n已选基础次数：" + (currentProj + 1) +
            "　当前武器可选上限：" + maxProj + "\n" + combat.rangedPlan(currentProj));
        var nba:int = player.nextBonusAttack(false);
        if (nba > 0) outputText("\n武器精通达到 " + nba + " 级后，可再增加 1 次基础攻击。");
        else outputText("\n当前武器没有下一档精通次数奖励。");
        outputText("\n\n选择基础次数。悬停可查看当前装备下的连射次数，额外追击另计。");
        ''' + source[end:]
    source = source.replace('addButton(atk, String(atk + 1), multiShotStyle, atk)',
                            '''var preview:String = combat.rangedPlan(atk);
            addButton(atk, (atk + 1) + " 次", multiShotStyle, atk).hint(preview)''')
    source = source.replace('.disableIf(currentProj == atk, "Already selected");',
                            r'.disableIf(currentProj == atk, "已选中。\n" + preview);')
    start = source.index('currentProj *=', source.index('public function rangedOptions()'))
    end = source.index('if (player.hasPerk(PerkLib.ELFThornShot))', start)
    source = source[:start] + r'''clearOutput();
        outputText("<b>远程设置</b>\n已选基础次数：" + (currentProj + 1) + "　当前武器可选上限：" +
            combat.maxCurrentRangeAttacks() + "\n" + combat.rangedPlan(currentProj));
        bd.add("多重射击", pickMultishot).hint("选择普通远程攻击的基础次数。武器、特质和机甲会改变连射次数。");
        ''' + source[end:]
    source = source.replace('bd.add("Venom", curry(toggleFlagRanged, kFLAGS.ENVENOMED_BOLTS))',
                            'bd.add("淬毒箭", curry(toggleFlagRanged, kFLAGS.ENVENOMED_BOLTS))')
    source = source.replace('bd.add("Elemental", curry(selectElemental, rangedOptions,',
                            'bd.add("元素箭", curry(selectElemental, rangedOptions,')
    source = source.replace('addButton(id, scItem[0], elementalFun, id)',
                            '''var elementName:String = Han.tr(scItem[0], "combat");
            var spell:String = Han.tr(scItem[1], "combat");
            var arrow:Boolean = flag == kFLAGS.ELEMENTAL_ARROWS;
            var choice:String = id == 0 ? "关闭" : (arrow ? elementName : spell);
            var detail:String = arrow ? "用「" + spell + "」对应的元素替换弓弩的伤害类型。伤害受智力加成，不会另施放一次法术。" :
                combat.meleeCastingHint(id, spell);
            if (id == 0) detail = arrow ? "取消箭矢附带的元素效果。" : "取消近战后的追加施法。";
            addButton(id, choice, elementalFun, id).hint(detail)''')
    return source


def _accuracy(text):
    # The original table stops after three to six rolls even when the
    # selected weapon fires more. Keep all weapon baselines on the sheet.
    start = text.index('combatStats += Han.tr("<b>Bow Accuracy (1st range attack)')
    end = text.index('if (player.hasPerk(PerkLib.FlyingSwordPath))', start)
    return text[:start] + r'''combatStats += "\n<b>远程普通攻击</b>\n" + combat.rangedPlan(flags[kFLAGS.MULTISHOT_STYLE], false, true) + "\n";
        combatStats += "<b>各类武器命中值</b>（首发／每次连射递减）\n";
        combatStats += "弓弩：" + (bAcc / 2) + " / " + bAccPen +
            "　投掷：" + (combat.throwingAccuracy() / 2) + " / 15　火器：" + (fAcc / 2) + " / " + fAccPen + "\n";
        combatStats += "<i>已计入精通和当前装备的修正。命中值超过 100 的部分能抵消后续连射惩罚。必中效果另算，目标仍可能闪避或格挡。</i>\n\n";
        ''' + text[end:]


def apply(c, addhan):
    path = c / 'classes/PlayerInfo.as'
    addhan(path, _accuracy(path.read_text('utf-8-sig')))
    path = c / 'classes/Scenes/Combat/Combat.as'
    addhan(path, _plan(path.read_text('utf-8-sig')))
    path = c / 'classes/display/PerkMenu.as'
    addhan(path, _options(path.read_text('utf-8-sig')))
    # Bow, crossbow, thrown, firearm and both kinds of mech use fireBow.
    # Moon waves, elemental throws and reloading have separate callbacks.
    path = c / 'classes/Scenes/Combat/CombatUI.as'
    text = re.sub(r'(btnRanged\.show\("[^"]+", combat\.fireBow, [^\n]+?)(\)\.icon\("A_Ranged"\))',
                  r'\1 + "\\n" + combat.rangedPlan(flags[kFLAGS.MULTISHOT_STYLE], true)\2',
                  path.read_text('utf-8-sig'))
    addhan(path, text)
