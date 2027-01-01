"""Alchemy prompts and receipts. Keep v3's discovery rules and inventory actions."""
import re


def _materials(s):
    # The ore bag accepts one at a time, and only from ordinary inventory.
    # The old bag has no slots at all for ebon ingots and moonstones.
    for slot, name, item in [
        ('01', 'CopperOre', 'COP_ORE'), ('02', 'TinOre', 'TIN_ORE'),
        ('03', 'BronzeBar', 'BRONZEB'), ('04', 'IronOre', 'IRONORE'),
        ('06', 'EbonIngot', 'EBONING'), ('07', 'Moonstone', 'MOONSTO'),
    ]:
        count = 'BagSlot' + slot
        material = 'useables.' + item
        s = s.replace('+' + count + 'Cap+"\\n"',
                      '+' + count + 'Cap+"　背包："+player.itemCount(' + material + ')+"\\n"')
        deposit = count + ' += 1;\n\tdoNext(accessCraftingMaterialsBag);'
        s = s.replace(deposit, fr'''{count} += 1;
    outputText("\n已存入" + Han.itemLabel({material}) + " × 1，袋内现有 " + {count} + " / " + {count}Cap + "。");
    doNext(accessCraftingMaterialsBag);''')
        s = s.replace(', craftingMaterials' + name + '1Down);',
                      ', craftingMaterials' + name + '1Down).hint("从矿石袋取出 1 份，放回背包。");')
        if slot in ('06', '07'):
            s = re.sub(r'(addButtonDisabled\(\d+, "存"\+Han\.scene\("' + name +
                       r'","Crafting"\), )(Han\.scene\("You can\'t store [^\n]+)',
                       r'\1' + count + r'Cap == 0 ? "破旧矿石袋装不下这种材料，可找火蜥蜴矿商换新。" : \2', s)
    return s


def _stock(s):
    # Count the same two sources offered by the five-slot ingredient picker.
    # player.itemCount(item, true) would also count the guild's quest pouch.
    anchor = 'public function maxReagentCount():int {'
    s = s.replace(anchor, r'''public function reagentCount(type:int, id:*):int {
        switch (type) {
            case AlchemyLib.RT_SUBSTANCE: return int(substanceStock[id]);
            case AlchemyLib.RT_RESIDUE: return int(residueStock[id]);
            case AlchemyLib.RT_ESSENCE: return int(essenceStock[id]);
            case AlchemyLib.RT_PIGMENT: return int(pigmentStock[id]);
        }
        return 0;
    }

    public function availableIngredient(item:ItemType):int {
        var held:int = player.itemCount(item);
        for each (var slot:ItemSlotClass in inventory.pearlStorageSlice()) {
            if (slot.itype == item) held += slot.quantity;
        }
        return held;
    }

    ''' + anchor)
    # Replacing a selection returns the previous unit automatically.
    s = s.replace('if (list.length == 0) {', r'''if (current) {
            var chosen:AlchemyReagent = AlchemyReagent.getReagent(type, current);
            outputText("\n已选：" + chosen.displayName() + " × 1。改选会退回原来这一份。\n");
        }
        if (list.length == 0) {''')
    s = s.replace('element[2] + " (" + element[1] + ")"', 'element[2] + " × " + element[1]')
    s = s.replace('outputText("<li>"+a[1]+Han.scene(" x ","Crafting")+a[2]+"</li>");',
                  '''outputText("<li>" + a[2] + " × " + a[1] +
                    (a[1] >= maxReagentCount() ? "（已满）" : "") + "</li>");''')
    s = s.replace('selectedPigment?Han.tr(selectedPigment,"item"):',
                  '''selectedPigment ? Han.tr(selectedPigment,"item") + " × 1（库存还剩 " +
                reagentCount(AlchemyLib.RT_PIGMENT, selectedPigment) + " 份）" : ''')
    s = s.replace('Han.tr(selectedPigment,"item")', 'Han.color(selectedPigment,false)')
    return s.replace('if (keys(pigmentStock).length == 0) {',
                     'if (!selectedPigment && keys(pigmentStock).length == 0) {')


def _storage_page(s):
    # Page navigation in both scenes skips neither empty slots nor empty pages.
    anchor = 'var offset:int = inventoryPage * 5;'
    return s.replace(anchor, anchor + r'''
        outputText("\n<b>" + (usePearl ? Han.pearlLabel() : "背包") + "</b>　第 " +
            (inventoryPage + 1) + " / " + Math.max(1, Math.ceil(storage.length / 5)) + " 页\n");''')


def _delivery(s):
    # givePills calls the furnace menu synchronously when all items fit.
    # It clears the previous scene, so show the receipt in that new menu.
    # If a slot must be freed, only count items that have already fitted.
    anchor = 'protected function givePills('
    s = s.replace(anchor, r'''private var pillReceipt:String = "";

    protected function showPillReceipt():void {
        if (!pillReceipt) return;
        outputText(pillReceipt + "\n\n");
        pillReceipt = "";
    }

    ''' + anchor)
    s = s.replace('if (added >= n) {', r'''if (added >= n) {
            pillReceipt = "<b>已收入背包：" + Han.itemLabel(pill) + " × " + added + "</b>。";''')
    s = s.replace('inventory.takeItem(pill, curry(givePills,', r'''outputText("\n背包空间不足。这次放入了 " + added + " 枚，还有 " + (n-added) + " 枚待处理。\n");
            inventory.takeItem(pill, curry(givePills,''')
    s = s.replace('outputText(": " + floor(chances[i]) + "%");', 'outputText("：" + floor(chances[i]) + "%");')
    s = s.replace(' + stoneSafeLimit() + ". "', ' + stoneSafeLimit() + "。"')
    return s.replace(' + npills + (npills > 1 ?', ' + npills + " 枚" + (npills > 1 ?')


def _furnace(s):
    s = s.replace('clearOutput();', 'clearOutput();\n        showPillReceipt();', 1)
    # Each selected reagent has already been deducted from storage.
    for field, table, kind in [('furnaceSubstance', 'Substances', 'SUBSTANCE'),
                               ('furnaceEssence', 'Essences', 'ESSENCE'),
                               ('furnaceResidue', 'Residues', 'RESIDUE')]:
        display = f'? Han.tr(AlchemyLib.{table}[{field}].name,"item")'
        s = s.replace(display, display + ' + " × 1（库存还剩 " + '
                      f'crafting.reagentCount(AlchemyLib.RT_{kind}, {field}) + " 份）"')
    return s


def _extraction(s):
    # Stock and reagent knowledge have different keys. Read the real stock
    # only after checking whether this ingredient's output may be shown.
    start = s.index('private function reagentLabel(')
    end = s.index('private var inventoryPage:', start)
    s = s[:start] + r'''private function reagentLabel(ar:AlchemyReagent, yieldCount:int = 0):String {
        if (!SceneLib.crafting.canNameReagent(alembicItem, ar)) return "未鉴定的" +
            Han.tr(AlchemyLib.ReagentTypes[ar.type].name,"item");
        var current:int = SceneLib.crafting.reagentCount(ar.type, ar.key());
        var left:int = SceneLib.crafting.maxReagentCount() - current;
        var label:String = ar.displayName() + "　库存 " + current;
        if (yieldCount > left) return label + "（超出上限 " + (yieldCount-left) + " 份）";
        if (!left) return label + "（已满）";
        return label + "（可再存 " + left + " 份）";
    }

    private function extractionHint():String {
        if (!alembicItem) return "先选一种能提取的原料。";
        var mult:int = alembicMultiplier();
        var text:String = "消耗已放入的 " + alembicItemCount + " 份原料。";
        if (hasRolls()) text += "随机抽取 " + (alembicRolls() * alembicItemCount) + " 次，每次产出 " + mult + " 份。";
        return text + "\n每种试剂最多储存 " + SceneLib.crafting.maxReagentCount() +
            " 份，溢出部分会损失。炼金经验按器具增产前的数量计算。";
    }

    ''' + s[end:]
    s = s.replace('Han.scene(" x ","Crafting/AlchemyExtraction") + reagentLabel(ar)',
                  'Han.scene(" x ","Crafting/AlchemyExtraction") + reagentLabel(ar, n)')
    s = s.replace('+ ar.displayName() + ": " + (pct', '+ reagentLabel(ar) + "：" + (pct')
    s = s.replace('+ focusName() + "."', '+ focusName() + "。"')
    start = s.index('.hint(', s.index(', doExtract)'))
    s = s[:start] + '.hint(extractionHint())\n            ' + s[s.index('.disableIf(', start):]
    s = _storage_page(s)
    rolls = r'outputText(Han.scene("\n<b>Substance/residue rolls'
    s = s.replace(rolls, 'if (!alembicItem || hasRolls()) ' + rolls)
    anchor = 'var n:int = alembicItemCount * mult;'
    s = s.replace(anchor, anchor + r'''
            var held:int = player.itemCount(alembicItem);
            if (usePearl) held = SceneLib.crafting.availableIngredient(alembicItem) - held;
            outputText("\n" + (usePearl ? Han.pearlLabel() : "背包") + "还剩 " + held + " 份。");''')
    s = s.replace('} else if (isIngredient) {', r'''} else if (isIngredient) {
                var fit:int = Math.min(slot.quantity, alembicCapacity() - alembicItemCount);
                if (fit > 0 && (!alembicItem || alembicItem == slot.itype)) {
                    btn.toolTipText = "本格 " + slot.quantity + " 份。点击放入 1 份，按住 Shift 点击放入 " +
                        fit + " 份。\n" + btn.toolTipText;
                }''')
    # Show what actually fit. addAlchemyReagent returns the new stock, not
    # the number of units accepted. It must still run exactly once per item.
    start = s.index(r'outputText("\n　• "+qty+" × "+ac.displayName());')
    end = s.index('\n', s.index('if (n >= SceneLib.crafting.maxReagentCount())', start))
    return s[:start] + r'''var before:int = SceneLib.crafting.reagentCount(ac.type, ac.key());
                var n:int = SceneLib.crafting.addAlchemyReagent(ac, qty);
                var added:int = n - before;
                outputText("\n　• " + ac.displayName() + "　入库 " + added + " 份　现有 " +
                    n + "/" + SceneLib.crafting.maxReagentCount() +
                    (qty > added ? "（损失 " + (qty-added) + " 份）" : ""));''' + s[end:]


def _stat_pills(s):
    s = _storage_page(_furnace(s))
    for field in ('furnaceIngredient1', 'furnaceIngredient2'):
        display = f'? Han.tr({field}.longName,"item")'
        s = s.replace(display, f'? Han.tr({field}.shortName,"item") + " × 1（另有 " + crafting.availableIngredient(' +
                      field + ') + " 份）"')
    # The six book recipes share the first ingredient. Each count includes
    # the matching unit in the furnace as well as both accessible stores.
    for index, field in enumerate(('furnaceIngredient1', 'furnaceIngredient2')):
        item = f'PillRecipes[i][{index}]'
        s = s.replace(f'Han.tr({item}.longName,"item")',
                      f'Han.tr({item}.shortName,"item") + " × " + (crafting.availableIngredient({item}) + '
                      f'({field} == {item} ? 1 : 0))')
    s = s.replace('Han.scene(" residue: ","Crafting/StatPillCrafting") +',
                  '''Han.scene(" residue: ","Crafting/StatPillCrafting") +
                        (crafting.reagentCount(AlchemyLib.RT_RESIDUE, PillRecipes[i][2]) +
                        (furnaceResidue == PillRecipes[i][2] ? 1 : 0)) + " → " +''')
    # Label both slots from PillRecipes. The book unlocks the pairing,
    # while the base game always reveals a completed recipe's result.
    anchor = 'private function currentRecipe():String {'
    s = s.replace(anchor, r'''private function ingredientLabel(item:ItemType):String {
        var first:Boolean = item.id in ValidIngredients1;
        var old:ItemType = first ? furnaceIngredient1 : furnaceIngredient2;
        var text:String = first ? "稀释灵髓" : "药材";
        text += old ? "：换下" + Han.itemLabel(old) + "，退回背包。" : "：点击放入 1 份。";
        text += "可用 " + crafting.availableIngredient(item) + " 份。";
        if (crafting.hasRecipeBook() && !first) {
            for each (var recipe:Array in PillRecipes) {
                if (recipe[1] != item) continue;
                var typeName:String = Han.tr(AlchemyLib.Residues[recipe[2]].name,"item");
                var qty:int = crafting.reagentCount(AlchemyLib.RT_RESIDUE, recipe[2]);
                text += "\n搭配" + typeName + "残渣可炼成" + typeName + "属性丹。库存 " + qty + " 份。";
                if (furnaceResidue) text += furnaceResidue == recipe[2] ? "炉中已有 1 份。" : "炉中残渣不匹配。";
            }
        }
        return text;
    }

    ''' + anchor)
    s = re.sub(r'(\.disableIf\(!isIngredient, [^\n]+?;)', lambda m: m[1] +
               r'''
            if (isIngredient) btn.toolTipText = ingredientLabel(slot.itype) + "\n" + btn.toolTipText;''', s)
    s = s.replace('printRefinementChances();', r'''var complete:Boolean = furnaceIngredient1 != null && furnaceIngredient2 != null && furnaceResidue != 0;
        if (!complete || currentRecipe()) printRefinementChances();
        else outputText("\n<b>继续开炉会耗尽这批材料，还要花 1 小时收拾炉子。点「取消」可取回材料。</b>\n");''')
    return s.replace('.hint(Han.scene("Refine the pill.","Crafting/StatPillCrafting"))',
                     '''.hint(currentRecipe() ? "消耗稀释灵髓、药材和残渣各 1 份，炼成 " + pillCount() + " 枚辉耀属性丹。" :
                  "这炉不会成丹。可以更换原料或残渣，也可以点「取消」取回材料。")''')


def _mutagen_pills(s):
    s = _furnace(s)
    s = s.replace('outputText(tf.alchemyDisplayName);', 'outputText(tf.alchemyDisplayName + "变异丹");')
    s = s.replace(' + tf.alchemyDisplayName);',
                  ''' + (crafting.reagentCount(AlchemyLib.RT_SUBSTANCE, s) + (furnaceSubstance == s ? 1 : 0)) +
                    " → " + tf.alchemyDisplayName + "变异丹");''')
    s = s.replace('" essence</b><ul>","Crafting/MutagenPillCrafting") + lines.join("") + "</ul>");',
                  '''" essence</b><ul>","Crafting/MutagenPillCrafting").replace("<ul>", "") + " × " + (crafting.reagentCount(AlchemyLib.RT_ESSENCE, e) +
                (furnaceEssence == e ? 1 : 0)) + "<ul>" + lines.join("") + "</ul>");''')
    # An undiscovered combination is not a failed one. Do not run the
    # effect lookup before the player can consult the book or their notes.
    known = 'debug || crafting.hasRecipeBook() || crafting.isTfPillKnown(furnaceSubstance, furnaceEssence)'
    s = s.replace('if (!furnaceSubstance || !furnaceEssence) outputText("待放入基质和精华");',
                  'var known:Boolean = furnaceSubstance != 0 && furnaceEssence != 0 && (' + known + ''');
        if (!furnaceSubstance || !furnaceEssence) outputText("待放入基质和精华");''')
    s = s.replace('else if (' + known + ')', 'else if (known)')
    s = s.replace('outputText("???")', 'outputText("配方未知，尝试炼制后会记下结果。")')
    s = s.replace('printRefinementChances();', r'''if (!known || tf) printRefinementChances();
        else outputText("\n<b>继续开炉会损失这份基质和精华。点「取消」可取回材料。</b>\n");''')
    return s.replace('.hint(Han.scene("Refine the pill.","Crafting/MutagenPillCrafting"))',
                     '''.hint(!known ? "尝试炼制会消耗所选的基质和精华，药性不合就无法成丹。" :
                  tf ? "消耗基质和精华各 1 份，炼成 " + pillCount() + " 枚辉耀变异丹。" :
                  "这两种试剂无法成丹。可更换其中一种，或点「取消」取回材料。")''')


def apply(c, patch, addhan):
    # Show the same pigment on the reagent list, mixing screen and vial.
    # key() still supplies the original string to stock and dye recipes.
    patch('classes/Items/Alchemy/AlchemyReagent.as',
          ('public function displayName():String {',
           '''public function displayName():String {
        if (type == AlchemyLib.RT_PIGMENT) return "色素·" + Han.color(stringValue,false);'''))
    folder = c / 'classes/Scenes/Crafting'
    for file, translate in [('AlchemyExtraction', _extraction), ('StatPillCrafting', _stat_pills),
                            ('MutagenPillCrafting', _mutagen_pills)]:
        path = folder / (file + '.as')
        addhan(path, translate(path.read_text('utf-8-sig')))
    path = folder / 'AbstractPillCraftingContent.as'
    addhan(path, _delivery(path.read_text('utf-8-sig')))
    path = folder.parent / 'Crafting.as'
    addhan(path, _stock(_materials(path.read_text('utf-8-sig'))))
