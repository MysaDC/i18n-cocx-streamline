"""Shared inventory, tooltip and enchantment text. Never translate an item ID."""
import re
from pathlib import Path


def _inventory(patch, extras):
    # Describe the actual item instance, not a lookup by its abbreviated name.
    # Different rolls of the same weapon can have the same button caption.
    notes = Path(__file__).with_name('KeyItemHelp.asinc').read_text(encoding='utf-8')
    discard = 'addButton(1, player.itemSlots[slotNum].quantity > 1 ? "丢弃整组" : "丢弃", deleteItemPrompt, item, slotNum);'
    links = '装备'
    if extras:
        links += '或关键物品'
        discard += '\n                    addButton(14, "返回", inventoryMenu, int(slotNum / 10) + 1);'
        patch('classes/Scenes/Inventory.as',
              ('mainView.linkHandler = showItemTooltipLinkHandler;\n\t\t\tEngineCore.displayHeader(',
               'mainView.linkHandler = showInventoryLink;\n\t\t\tEngineCore.displayHeader('),
              (r'''if (player.keyItems.length > 0) outputText(Han.tr("\n<b><u>Key Items:</u></b>\n","item"));
			for (x = 0; x < player.keyItems.length; x++) outputText(player.keyItems[x].keyName + Han.tr("\n","item"));''',
               'showKeyItems();'),
              ('addButton(1, "No", inventoryMenu);', 'addButton(1, "No", inventoryMenu, int(slotNum / 10) + 1);'))
    else:
        # Keep the original list and equipment links. Storage hints use
        # the two capacity helpers even without the key-item link handler.
        notes = notes[notes.index('private function storageUse('):]
        patch('classes/Scenes/Inventory.as',
              ('outputText(player.keyItems[x].keyName +', 'outputText(Han.tr(player.keyItems[x].keyName,"keyname") +'))
    patch('classes/Scenes/Inventory.as',
          ('import classes.Items.Useable;', 'import classes.Items.Useable;\nimport classes.Items.Other.SimpleUseable;'),
          ('public function inventoryMenu(page:int = 1):void {',
           notes + '\n\t\tpublic function inventoryMenu(page:int = 1):void {'),
          (r'outputText(Han.tr("\nWhich item will you use? (To discard unwanted items, hold Shift then click the item.)","item"));',
           rf'''outputText("\n悬停查看物品说明，点击带下划线的{links}名称查看详情。\n");
            outputText(settings.invtMgmgType == 0
                ? "点击使用，按住 Shift 点击可丢弃整组。"
                : "点击物品查看详情，再选择使用或丢弃。");'''),
          (r'''outputText(Han.tr("You grab ","playerui") + Han.tr(player.itemSlots[slotNum].itype.longName,"item") + Han.tr(" and consider what you will do with it.\n\n","item")
							+ Han.tr("Do you use it, or destroy it?\n\n","item"));''',
           r'''outputText("<b>" + Han.tr(item.longName,"item") + " × " + player.itemSlots[slotNum].quantity
                        + "</b>\n\n" + item.description + "\n\n");'''),
          ('addButton(0, "Use it", handleItemInInventory, 0, item, slotNum);',
           '''var inspect:Boolean = item is SimpleUseable && item.id != "DbgWand";
                    addButton(0, item is Equipable ? "装备" : inspect ? "查看" : "使用", handleItemInInventory, 0, item, slotNum);'''),
          ('addButton(1, "Discard it", deleteItemPrompt,  item, slotNum);', discard),
          ('addButton(13, "下一页", inventoryMenu, page -', 'addButton(13, "回到首页", inventoryMenu, page -'),
          ('outputText("背包已满，放不下"+mkLink(itype.longName, itype.id)+"。可以替换背包中的一组物品，或放弃新物品。");',
           r'''outputText("背包已满，放不下" + mkLink(itype.longName, itype.id)
                + "。可以替换背包中的一组物品，或放弃新物品。\n\n" + itype.description + "\n");'''),
          ('addButton(11, "Use Now", createCallBackFunction2(useItemNow, itype as Useable, source));',
           'addButton(11, "Use Now", createCallBackFunction2(useItemNow, itype as Useable, source)).itemHints(itype);'))


def _equipment_menu(patch):
    # Inventory prints Player totals, while the item in the next slot or
    # on a shop shelf shows just its own stats. Keep the two distinguishable
    # without equipping anything. The extra gauntlet line repeats the main
    # weapon, not the contents of the independent off-hand slot.
    patch('classes/Scenes/Inventory.as',
          ('public function inventoryMenu(page:int = 1):void {',
           '''private function gearRating(label:String, value:Number, total:Number):String {
            return "（" + label + "：" + total + (value == total ? "" : "，装备自身 " + value);
        }

        public function inventoryMenu(page:int = 1):void {'''),
          ('Han.tr("<b>Weapon (Melee off hand):</b> ","item")+mkLink(player.weapon.name, player.weapon.id)',
           '"<b>配对拳套（同主手）：</b>"+mkLink(player.weapon.name, player.weapon.id)'),
          *((f'Han.tr(" (Attack: ","item") + player.{stat}',
             f'gearRating("当前攻击", player.{item}.attack, player.{stat})')
            for item, stat in [('weapon', 'weaponAttack'), ('weaponOff', 'weaponOffhandAttack'),
                               ('weaponRange', 'weaponRangeAttack')]),
          ('Han.tr(" (Block Rating: ","item") + player.shieldBlock',
           'gearRating("当前格挡", player.shield.block, player.shieldBlock)'),
          ('Han.tr(" (Physical / Magical Defense: ","item") + player.armorDef + " / " + player.armorMDef',
           '"（总物防／魔防：" + player.armorDef + " / " + player.armorMDef + '
           '"，护甲自身 " + player.armor.def + " / " + player.armor.mdef'))
    # v3 uses one disabled message for both an empty slot and Rigidity.
    # Preserve the button's condition and the equipped item's own tooltip.
    reasons = []
    for slot in ('weapon', 'weaponOff', 'weaponRange', 'shield', 'upperGarment', 'lowerGarment', 'vehicles'):
        empty = 'player.vehicles == VehiclesLib.NOTHING' if slot == 'vehicles' else f'player.{slot}.isNothing'
        disabled = f'.disableIf({empty} || player.hasPerk(PerkLib.Rigidity), '
        action = '离开载具' if slot == 'vehicles' else '卸下这件装备'
        reasons.append((disabled, disabled + f'!({empty}) ? "++\\n受「刚性」影响，你暂时无法{action}。" : '))
    patch('classes/Scenes/Inventory.as',
          *reasons,
          ('addButton(13, "-2-", manageEquipment,', 'addButton(13, "饰品与头饰", manageEquipment,'),
          ('addButton(13, "-1-", manageEquipment,', 'addButton(13, "武器与防具", manageEquipment,'))


def _storage(patch):
    patch('classes/Scenes/Inventory.as',
          (', SkyPoisonPearlMenuv2);', ', SkyPoisonPearlMenuv2).hint(pearlHint() + "\\n物品可带入下一周目。");'),
          (', DimensionalPocketMenuv2);', ', DimensionalPocketMenuv2).hint(pearlHint() + "\\n赎回灵魂前请先取出需要的物品。");'),
          (', BagOfCosmosMenuv2);',
           ', BagOfCosmosMenuv2).hint(storageUse(gearStorage, GEAR_BOC_FROM, GEAR_BOC_TO) + "。转生时会清空。");'),
          ('outputText(Han.tr("Inventory: ","item"));',
           '''outputText("背包" + (playerPageMax > 1 ? " " + (playerPage+1) + "/" + playerPageMax + " 页" : "") +
                    "　　" + Han.tr(storageName,"playerui") + "　" + storageUse(storage, startInclusive, endExclusive) +
                    (storagePageMax > 1 ? "　" + (storagePage+1) + "/" + storagePageMax + " 页" : ""));'''),
          ('"Move all items from your inventory to the storage"',
           '''itemTypeFilter == null ? "按背包格位顺序存入，包含其他页。放不下的物品留在背包。" :
                    "按背包格位顺序存入。遇到不符合收纳条件的格子就会停止，后面的物品可以单独存入。"'''),
          ('"Take all items from the storage to your inventory"', '"取出这里所有页的物品，背包装不下的留在原处。"'),
          ('"Sort and compact the storage"', '"按物品原文短名排序，合并能叠放的物品，整理范围包括其他页。"'),
          ('"Move from your inventory items of types that are already in storage"',
           '"只存入这里已有的同种物品，能存多少就存多少。不会丢弃物品。"'),
          ('"Refill items in your inventory from the storage to max. stack size"',
           '"用这里的同种物品补满背包中已有的每一组，不占用新的背包格。"'))
    for name in ('StatPillCrafting', 'AlchemyExtraction'):
        scope = 'Crafting/' + name
        patch('classes/Scenes/' + scope + '.as',
              ('Han.scene("Inv/Pearl","' + scope + '")', 'usePearl ? "切回背包" : "用" + Han.pearlLabel()'))
    patch('classes/Scenes/Soulforce.as',
          (', accessDemonicEnergyMenuReSoul);',
           ', accessDemonicEnergyMenuReSoul).hint("花 2,100 点恶魔能量解除「无魂」。赎回后次元口袋会消失。");'),
          ('addButtonIfTrue(1, "Yes", accessDemonicEnergyMenuReSoulYes,',
           r'''outputText("\n<b>赎回灵魂</b>　需要 2,100 点恶魔能量，现有 " + Math.floor(player.demonicenergy) + " 点。\n");
        if (player.hasKeyItem("Dimensional Pocket") >= 0)
            outputText("次元口袋会消失。" + (player.hasKeyItem("Sky Poison Pearl") >= 0 ?
                "仍可通过天毒珠取用物品。\n" : "没有天毒珠就无法取用其中的物品。建议先取出需要的物品。\n"));
        if (player.hasPerk(PerkLib.LethiciteConnoisseur)) outputText("失去「魂晶鉴赏家」，返还 1 点特质点。\n");
            if (player.statusEffectv1(StatusEffects.SoulCohesion) > 0) outputText("灵魂损伤将清零，灵魂凝聚度恢复至 100%。\n");
        addButtonIfTrue(1, "确认赎回", accessDemonicEnergyMenuReSoulYes,'''))


def _tooltips(patch):
    # The original 350 px panel is sufficient for short hints. Reflow only
    # tall reports, before positioning them beside the hovered control.
    patch('coc/view/ToolTipView.as',
          ('autosize: TextFieldAutoSize.LEFT', 'autoSize: TextFieldAutoSize.LEFT'),
          ('size:15', 'size:15, font:CoCButton.ButtonLabelFontName'),
          ('this.x = bx;', '''var room:Number = Math.max(by, MainView.SCREEN_H - by - bh);
            fitWidth(WIDTH);
            if (bg.height > room) fitWidth(540);
            this.x = bx;'''),
          ('mainView.width', 'MainView.SCREEN_W'),
          ('if (by+bh < mainView.height/2)', 'if (by + bh < MainView.SCREEN_H - by)'),
          ('this.visible = true;', '''this.y = Math.max(0, Math.min(this.y, MainView.SCREEN_H - this.height));
            this.visible = true;'''),
          ('private function autosize():void {',
           '''private function fitWidth(w:Number):void {
            bg.width = w;
            hd.width = tf.width = w - 34;
            ln.width = w - 30;
            autosize();
        }
        private function autosize():void {'''),
          ('this.hd.x + this.hd.textHeight', 'this.hd.y + this.hd.textHeight + 4'))


def _equip_limits(c, patch):
    # Reuse the bound in each comparison, including corruption tolerance.
    # Keep the item's own rejection text (including the special knife scene).
    path = 'classes/Items/Equipable.as'
    source = (c / path).read_text('utf-8-sig')
    for reason, sign, label in [('too_corrupt', '>', '不超过'), ('too_pure', '<', '至少为')]:
        comparison = 'if (game.player.cor ' + sign + ' '
        limit = source.split(comparison, 1)[1].split(') {', 1)[0]
        patch(path, (
            f'outputText(getItemText("{reason}"))',
            f'outputText(Han.tr(getItemText("{reason}"),"item") + "\\n装备条件：腐化值{label} " + '
            f'({limit}) + "，当前为 " + game.player.cor + "。");'
        ))
    # The four relics reject the boundary itself before reaching canEquip.
    for part in ('Shields/AncientConduit', 'Shields/BeautifulShield', 'WeaponsRange/BeautifulBow', 'WeaponsRange/Failnaught'):
        relic = 'classes/Items/' + part + '.as'
        lines = (c / relic).read_text('utf-8-sig').splitlines()
        refusal = next(line.strip() for line in lines if 'if(doOutput) outputText(Han.tr("You grab hold' in line)
        patch(relic, (refusal, refusal[:-2] + r' + "\n装备条件：腐化值须低于 " + (-33 + game.player.corruptionTolerance) + "，当前为 " + game.player.cor + "。");'))
    patch(path, ('outputText(getItemText("legendary_fail"));',
                 r'outputText(getItemText("legendary_fail") + "\n装备条件：至少 " + getLegendaryEquipLevel() + " 级，当前 " + game.player.level + " 级。");'))


def _enchantments(patch):
    patch('classes/Items/DynamicItems.as',
          *((f'[{n},"{text}"]', f'[{n},Han.tr("{text}","item")]')
            for n, text in [('0', 'Curse: Unknown.'), ('0', '<b>Cursed!</b>'), ('80+i', 'Effect: (Unknown effect)')]))
    # The four relics use < before calling Equipable.canEquip, which uses
    # <=. Only Failnaught also declares a Require_CorBelow item effect.
    # Never run canEquip on hover: some items start a scene there.
    patch('classes/Items/Equipable.as',
          ('var ipdesc:String = ie.description(this);',
           '''if (strictPurity && ie.type == IELib.Require_CorBelow) continue;
            var ipdesc:String = ie.description(this);
            if (ie.type == IELib.Require_Cor || ie.type == IELib.Require_CorBelow) {
                var allowance:int = game.player.corruptionTolerance;
                if (allowance > 0) {
                    var allowed:Number = ie.type == IELib.Require_Cor ? ie.power - allowance : ie.power + allowance;
                    ipdesc += "（计入腐化耐受后：" + (ie.type == IELib.Require_Cor ? "至少 " : "至多 ") + allowed + "）";
                }
            }'''),
          ('for each (var ie:ItemEffect in itemEffects) {',
           '''if (hasTag(I_LEGENDARY)) {
            var requiredLevel:int = getLegendaryEquipLevel();
            if (requiredLevel > 0) list.push([55, "装备等级：" + requiredLevel + " 级及以上"]);
        }
        var strictPurity:Boolean = id == "AConduit" || id == "BShield" || id == "B.Bow" || id == "Failnau";
        if (strictPurity) {
            var ceiling:int = -33 + game.player.corruptionTolerance;
            list.push([56, "装备条件：腐化值低于 " + ceiling
                + (ceiling != -33 ? "（已计入腐化耐受）" : "") + "。当前：" + game.player.cor + "。"]);
        }
        for each (var ie:ItemEffect in itemEffects) {'''))
    patch('classes/Items/Dynamic/Effects/StatEnchantmentType.as',
          ('+ statPerPower + ";+d}%"', '+ statPerPower + ";+d}"'))
    patch('classes/Items/Effects/RaceTfItemEffect.as',
          ('"每隔 " + effect.power + " 小时向" + Han.tr((effect.value1 as Race).name) + "变异。"',
           '"装备后每隔 " + effect.power + " 小时，身体就会逐渐向" + Han.tr((effect.value1 as Race).name,"raceui") + "转化。"'),
          ('+race.name+Han.tr(', '+Han.tr(race.name,"raceui")+Han.tr('),
          ('+(e.value1 as Race).name+Han.tr(', '+Han.tr((e.value1 as Race).name,"raceui")+Han.tr('),
          ('+ items[0].longName +', '+ Han.tr(items[0].longName,"item") +'))
    patch('classes/Items/Dynamic/Effects/RaceTfEnchantmentType.as',
          ('+ race.nameFor(game.player.bodyData())', '+ Han.tr(race.nameFor(game.player.bodyData()),"raceui")'),
          ('+ i.longName + Han.tr(" turns into ","item") + i2.longName + "!"',
           '+ Han.tr(i.longName,"item") + "变成了" + Han.tr(i2.longName,"item") + "！"'))


def _services(patch):
    # Picking up the bow equips it immediately; the necklace is sold first.
    patch('classes/Scenes/Areas/Plains.as',
          (', findSagittariusBanefulGreatBowTake);',
           ', findSagittariusBanefulGreatBowTake).hint("拿起后立即替换当前远程武器，无法自行卸下。可能逐渐变为半人马。", "射手座灾厄巨弓");'))
    patch('classes/Scenes/Explore/Giacomo.as',
          ('pitchSilverCrossNecklace).hint(Han.scene("Silver cross necklace","Explore/Giacomo"));',
           'pitchSilverCrossNecklace).hint(necklaces.SILCNEC.description, Han.scene("Silver cross necklace","Explore/Giacomo"));'))
    patch('classes/Scenes/NPCs/ArianScene.as',
          (', removeCursedItem2Bow);',
           ', removeCursedItem2Bow).hint("花 500 颗宝石卸下灾厄巨弓。重新装备仍会中咒。");'),
          (', removeCursedItem2Necklace);',
           ', removeCursedItem2Necklace).hint("花 500 颗宝石摘下银十字项链。重新佩戴仍会中咒。");'))
    patch('classes/Scenes/NPCs/Michiko.as',
          ('Han.scene(" for 100 gems","NPCs/Michiko"));',
           r'''Han.scene(" for 100 gems","NPCs/Michiko") + "\n" + slot.itype.description);'''),
          ('player.gems -= 100;\n\t\t\tstatScreenRefresh();',
           r'''outputText("\n\n" + newItem.description);
            player.gems -= 100;
            outputText("\n\n鉴定费：100 颗宝石。还剩 " + player.gems + " 颗。");
            statScreenRefresh();'''))
    patch('classes/Scenes/NPCs/NadiaFollower.as',
          (', uncurseItemsMenu2);',
           ', uncurseItemsMenu2).hint("卸下灾厄巨弓不收费，摘下银十字项链要花 500 颗宝石。");'),
          (', uncurseItemsMenuBow);',
           ', uncurseItemsMenuBow).hint("卸下灾厄巨弓，不收宝石。重新装备仍会中咒。");'),
          (', uncurseItemsMenuNecklace);',
           ', uncurseItemsMenuNecklace).hint("花 500 颗宝石摘下银十字项链。重新佩戴仍会中咒。" + (player.gems < 500 ? "当前宝石不足，继续仍会扣款。" : ""));'),
          ('outputText("Uncurse which item?");', 'outputText("要为哪件物品解咒？你有 " + player.gems + " 颗宝石。\\n已装备的物品要求持有的宝石数翻倍。解咒只检查余额，不扣除宝石。");'),
          ('"Not enough gems ("+cost+")"', '"宝石不足，还差 " + (cost - player.gems) + " 颗。"'),
          ('"The curse is lifted from "+slot.itype.longName', 'Han.tr(slot.itype.longName,"item") + "的诅咒已解除。"'),
          ('"The curse is lifted from "+newItem.longName+". You can unequip it now."',
           'Han.tr(newItem.longName,"item") + "的诅咒已解除，现在可以卸下了。"'),
          *((f'"Lift the curse from "+{item}.longName+" ("+cost+" gems)"',
             f'"{where}　解咒需持有 " + cost + " 颗宝石\\n" + {item}.description, Han.tr({item}.longName,"item")')
            for item, where in [('slot.itype', '背包'), ('item', '已装备')]))


def _spawn_pages(text):
    # V3's legacy captions can name an entirely different item. Trace the
    # actual grant and its continuations; one takeItem call gives one item.
    handlers = re.compile(r'public function (Add\w+)\(\):void \{([^{}]*)\}')
    grants = {}
    stock = {}
    for name, body in handlers.findall(text):
        take = re.search(r'inventory\.takeItem\((\w+\.\w+), (\w+)', body)
        if take:
            grants[name] = take.groups()
        supply = re.search(r'CampStatsAndResources\.(\w+) \+= (\d+);', body)
        if supply:
            stock[name] = supply.groups()

    groups = {
        'AddTheBBS': '兽王剑圣套装', 'AddTheStaffs': '升天杖材料',
        'AddYukiOnnaStuff': '雪女装备', 'AddSpikedShields': '刺盾组合',
        'AddTheSeerHairpinAndCo': '军械十件套', 'AddDragonShit': '龙心花组合',
        'AddGorgonOil': '三种蛇油', 'AddVoltageTopaz': '雷电黄玉组合',
        'AddDarkSlimeJelly': '史莱姆冻组合', 'AddThePearls': '元素宝珠组',
        'AddCooperTinIronOre': '铜锡铁矿石',
    }
    resources = {'WoodResc': '木材', 'NailsResc': '钉子', 'StonesResc': '石料',
                 'MetalPieces': '金属片', 'EnergyCoreResc': '能量核心', 'MechanismResc': '机械装置'}
    receipts = {}

    def bundle(items):
        lines = [f'"\\n{i}. " + Han.itemLabel({item}) + " ×1"' for i, item in enumerate(items, 1)]
        return '"按顺序生成：" + ' + ' + '.join(lines)

    def button(m):
        slot, action, consumable = m.groups()
        if action == 'AddLethicite':
            return f'addButton({slot}, "选择魂晶", {action}).hint("按品质选择一种魂晶。");'
        if action in stock:
            field, amount = stock[action]
            title = resources[field]
            # The old page stays open after adding stock. Evaluate the
            # running total at the click, immediately before the increment.
            receipts[action] = f'"营地库存：{title} +{amount}，合计 " + (CampStatsAndResources.{field} + {amount})'
            return (f'addButton({slot}, "{title} +{amount}", {action})'
                    f'.hint("直接向营地库存添加{title} ×{amount}，不检查储量上限。");')
        if action in groups:
            chain = []
            current = action
            while current in grants:
                chain.append(current)
                current = grants[current][1]
            for position, step in enumerate(chain, 1):
                receipts[step] = f'"生成（{position}/{len(chain)}）：" + Han.itemLabel({grants[step][0]}) + " ×1"'
            hint = bundle([grants[step][0] for step in chain])
            return f'addButton({slot}, "{groups[action]}", {action}).hint({hint});'
        item = consumable or grants[action][0]
        title = f'Han.tr(Han.itemLabel({item}, true), "item")'
        tip = f'{item}.description'
        call = f'{action}, {item}' if consumable else action
        if action == 'AddRapPerk':
            title += ' + "＋训练"'
            tip = r'"同时获得「刺剑训练」特质并将 Raphael 的训练进度设为 4。请勿重复使用。\n" + ' + tip
            receipts[action] = f'"获得特质：刺剑训练\\n生成：" + Han.itemLabel({item}) + " ×1"'
        return (f'addButton({slot}, {title}, {call}).itemIcon({item})'
                f'.hint({tip}, Han.itemLabel({item}) + " ×1");')

    start = text.index('public function EquipmentMenu(')
    end = text.index('public function enemiesMenu(', start)
    pages = re.sub(r'addButton\((\d+), (?:"[^"\n]+"|consumables\.\w+\.shortName), '
                   r'(Add\w+|addConsumable)(?:, (consumables\.\w+))?\)(?:\.(?:hint|itemHints)\([^\n;]*\))?;',
                   button, text[start:end])
    pages = re.sub(r'"-(\d)-", ((?:NonEquipment|Equipment|Material)Menu), page',
                   r'"第 \1 页", \2, page', pages)
    text = text[:start] + pages + text[end:]

    def receipt(m):
        action = m[1]
        if action in receipts:
            note = receipts[action]
        elif action in grants:
            note = f'"生成：" + Han.itemLabel({grants[action][0]}) + " ×1"'
        else:
            return m[0]
        return re.sub(r'outputText\([^\n]+?\);',
                      lambda _: r'outputText("\n\n<b>" + ' + note + r' + "</b>\n\n");', m[0], count=1)

    text = handlers.sub(receipt, text)
    # The Neko shortcut makes six immediate calls instead of chaining them.
    start = text.index('public function giveNekoItems()')
    end = text.index('\n\t}', start)
    items = re.findall(r'inventory\.takeItem\((\w+\.\w+),', text[start:end])
    order = bundle(items)
    first = text.index('outputText(', start)
    grants_start = text.index('inventory.takeItem(', first)
    text = text[:first] + f'outputText("\\n\\n" + {order} + "\\n\\n");\n\t\t' + text[grants_start:]
    return text.replace('"Gives all new neko items from the Nekobake Inn doc."', order)


def _generator(c, patch, addhan, extras):
    patch('classes/Scenes/TestMenu.as',
          ('Han.tr(it.shortName,"item") + " " + Han.tr(it.longName,"item")).toLowerCase();',
           'Han.tr(Han.itemLabel(it,true),"item") + " " + Han.itemLabel(it)).toLowerCase();'),
          ('Han.tr(item.longName,"item") + Han.tr(")</b>', 'Han.itemLabel(item) + " ×1" + Han.tr(")</b>'),
          (' + monster.short + Han.tr("! Enjoy ^^")', ' + Han.enemy(monster, monster.short) + Han.tr("! Enjoy ^^")'),
          ('"Convert one mask fragment (useable) into its consumable form. One at a time."',
           '''player.hasItem(useables.MMASKFRAG, 1) ? "将 1 片冥主面具碎片从材料转为可吞食的消耗品。优先转换冥主面具碎片。" :
                player.hasItem(useables.HMASKFRAG, 1) ? "将 1 片虚面碎片从材料转为可吞食的消耗品。" :
                    "背包里没有材料类的虚面碎片或冥主面具碎片。"'''),
          (r'outputText(Han.tr("\n\n<b>(Gained 1 ") + consumable.longName + Han.tr("!)</b>\n\n"));',
           r'outputText("\n\n<b>生成：" + Han.itemLabel(consumable) + " ×1</b>\n\n");'),
          *((f'+{item}.longName);', f'+Han.tr({item}.longName,"item"));')
            for item in ('player.weapon', 'item.itype')))
    menu = c / 'classes/Scenes/TestMenu.as'
    addhan(menu, _spawn_pages(menu.read_text('utf-8-sig')))
    # Preserve the original item key and diagnostic trace. Translate the
    # reason only when the item description is assembled for the player.
    for kind in ('Armor', 'HeadJewlery', 'Necklace', 'Ring', 'Shield', 'Weapon', 'WeaponRange'):
        patch('classes/Items/Dynamic/Dynamic' + kind + '.as',
              (r'+ parsedParams.error + Han.tr("\n","item") + desc;',
               r'''+ Han.tr(parsedParams.error,"item").replace(/^Invalid enchantment type /,"无效的附魔类型：") + "\n" + Han.tr(desc,"item");'''))
    # The enchantment editor is the only consumer of Block.addComboBox.
    # Its entries carry the raw subtype, enum value or effect ID in data.
    patch('coc/view/Block.as',
          ('if (entry.data == selectedValue) selectedIndex = i;',
           '''entry.label = Han.tr(entry.label, "item");
            if (entry.data == selectedValue) selectedIndex = i;'''))
    if extras:
        # Restore the initial selection before binding SELECT to the model.
        patch('coc/view/Block.as',
              ('e.items = items;', 'e.items = items;\n\t\te.selectedIndex = selectedIndex;'))
    patch('com/bit101/components/Style.as',
          ('fontName:String = "Arial";', 'fontName:String = "CoCXHan";'),
          ('fontSize:Number = 10;', 'fontSize:Number = 12;'))
    patch('classes/Scenes/DebugMenu.as',
          ('import classes.Items.EnchantmentType;',
           'import classes.Items.EnchantmentType;\nimport classes.Items.EnchantmentLib;'),
          (r'outputText(template.name + Han.tr(" parameters:\n"));',
           r'outputText(Han.tr(template.name, "item") + "参数：\n");'),
          ('row.addTextField({text: def.label || def.name});',
           '''row.addTextField({text: def.name == "color" ? "颜色（英文）" :
                        def.name == "rarity" ? "稀有度（1 至 4）" : def.label || def.name});'''),
          ('typesAndSubtypes.push("weapon/"+k);',
           'typesAndSubtypes.push({label:"武器 · " + Han.tr(DynamicWeapon.Subtypes[k].name, "playerui"), data:"weapon/"+k});'),
          ('typesAndSubtypes.push("armor/"+k);',
           'typesAndSubtypes.push({label:"护甲 · " + Han.tr(DynamicArmor.Subtypes[k].name, "playerui"), data:"armor/"+k});'),
          ('effectGrid.addTextField("Identified");',
           '''var effectChoices:Array = [{name:"（无）", id:0}];
            for each (var effectType:EnchantmentType in values(EnchantmentType.ENCHANTMENT_TYPES)) {
                // In v3 both darkness effects have the name of their ice counterpart.
                var caption:String = effectType == EnchantmentLib.ResistDarkness ? "ResistDarkness"
                    : effectType == EnchantmentLib.WeaknessDarkness ? "WeaknessDarkness" : effectType.name;
                effectChoices.push({name:Han.tr(caption, "playerui"), id:effectType.id});
            }
            effectGrid.addTextField("鉴定状态");'''),
          ('items: [{name:"(none)", id:0}].concat(values(EnchantmentType.ENCHANTMENT_TYPES)),',
           'items: effectChoices,'),
          ('effectGrid.addTextField("Enchantment power/params");',
           'effectGrid.addTextField("强度 或 强度,种族ID");'),
          (r'outputText(item.shortName+Han.tr("\n")+item.longName+Han.tr("\n")+item.description);',
           r'outputText(Han.tr(Han.itemLabel(item,true),"item") + "\n" + Han.itemLabel(item) + "\n" + item.description);'),
          ('addButton(buttonPos, itemType.shortName, inventory.takeItem, itemType, curry(displayItemPage, array, page)).itemIcon(itemType);',
           'addButton(buttonPos, Han.itemLabel(itemType,true), inventory.takeItem, itemType, curry(displayItemPage, array, page)).itemIcon(itemType).itemHints(itemType);'))


def _item_labels(patch):
    # Use the actual slot when the same caption can be a consumable or
    # material. Leave the short names used for sorting and lookup alone.
    patch('classes/Scenes/Inventory.as',
          *((f'Han.tr({x}.longName,"item")', f'Han.itemLabel({x})')
            for x in ('item', 'itype', 'player.itemSlots[slotNum].itype')),
          ('Han.tr(item.shortName,"item")', 'Han.tr(Han.itemLabel(item,true),"item")'),
          # Urta's armor and its ordinary unequip result share a name.
          ('mkLink(player.armor.name, player.armor.id)',
           'mkLink(player.armor == armors.URTALTA || player.armor == armors.LEATHRA ? '
           'player.armor.shortName : player.armor.name, player.armor.id)'),
          ('mkLink(itype.longName, itype.id)', 'mkLink(Han.itemLabel(itype), itype.id)'),
          ('(player.itemSlots[x].itype.shortName + " x"', '(Han.itemLabel(player.itemSlots[x].itype,true) + " x"'))
    for shop in ('Ingnam', 'TelAdre', 'Bazaar/Benoit'):
        patch(f'classes/Scenes/Places/{shop}.as',
              ('Han.tr(player.itemSlots[slot].itype.longName,"item")', 'Han.itemLabel(player.itemSlots[slot].itype)'),
              ('(player.itemSlots[slot].itype.shortName + " x"', '(Han.itemLabel(player.itemSlots[slot].itype,true) + " x"'))
    patch('classes/Scenes/Places/TelAdre.as',
          ('Han.tr(player.itemSlots[slot].itype.shortName,"item")',
           'Han.tr(Han.itemLabel(player.itemSlots[slot].itype, true), "item")'))
    patch('classes/Scenes/NPCs/KidAScene.as',
          ('player.itemSlots[x].itype.shortName + " x" + player.itemSlots[x].quantity',
           'Han.itemLabel(player.itemSlots[x].itype, true) + " x" + player.itemSlots[x].quantity'))
    patch('classes/Scenes/Areas/BattlefieldBoundary.as',
          ('outputText(item.longName);', 'outputText(Han.itemLabel(item));'))


def _ingnam_sales(text):
    # Ingnam uses different rules for one item, Shift-click and Sell All.
    # Greedy compounds per item in a stack. The outfit only affects the
    # other two paths. Keep the actual inventory and payment loops intact.
    helper = r'''private function tradingPostOffer(slot:int):String {
            var value:Number = player.itemSlots[slot].itype.value;
            var left:int = player.itemSlots[slot].quantity;
            var greedy:Boolean = player.hasPerk(PerkLib.Greedy);
            var eachPrice:int = int(value / 3);
            var single:int = eachPrice;
            if (greedy) single *= 2;
            if (player.hasPerk(PerkLib.TravelingMerchantOutfit)) single *= 2;
            single = Math.min(value, single);
            var total:Number = 0;
            while (greedy && left > 0 && eachPrice > 0 && eachPrice < int(value)) {
                eachPrice = Math.min(value, eachPrice * 2);
                total += eachPrice;
                left--;
            }
            total += left * eachPrice;
            return "\n" + Han.itemLabel(player.itemSlots[slot].itype) + " × " + player.itemSlots[slot].quantity +
                "　单卖 " + single + " 颗　整组 " + total + " 颗";
        }

        private function tradingPostBulkOffer():String {
            var count:int = 0;
            var total:int = 0;
            for (var slot:int = 0; slot < 50; slot++) {
                if (player.itemSlots[slot].quantity > 0 && player.itemSlots[slot].itype.value >= 1) {
                    count += player.itemSlots[slot].quantity;
                    total += player.itemSlots[slot].quantity * int(player.itemSlots[slot].itype.value / 2);
                }
            }
            if (player.hasPerk(PerkLib.Greedy) || player.hasPerk(PerkLib.TravelingMerchantOutfit)) total *= 2;
            return "立即出售背包前 50 格中所有基础价值至少为 1 的物品，共 " + count +
                " 件。整批另行计价，共得 " + total + " 颗宝石。";
        }

        '''
    start = text.index('private function sellAtTradingPost(')
    sale = text.index('private function shopTradingPostSell(', start)
    menu = text[start:sale]
    listing = next(line.strip() for line in menu.splitlines()
                   if 'outputText(' in line and 'itype.value / 3' in line)
    menu = menu.replace(listing, 'outputText(tradingPostOffer(slot));')
    menu = menu.replace('menu();', r'''outputText("点击出售 1 件，按住 Shift 点击出售整组。以下为实际收购价，单位为宝石。\n");
            menu();''', 1)
    menu = menu.replace(', shopTradingPostSellAll);', ', shopTradingPostSellAll).hint(tradingPostBulkOffer());')

    # Preserve the item name and count before the last item clears the slot.
    message = text.index('if (itemValue == 0)', text.index('if (shiftKeyDown)', sale))
    loop = text.index('while (player.itemSlots[slot].quantity > 0)', message)
    after = text.index('}', text.index('player.gems += itemValue;', loop)) + 1
    snapshot = '''var soldLabel:String = Han.itemLabel(player.itemSlots[slot].itype);
                var soldCount:int = player.itemSlots[slot].quantity;
                var beforeSale:Number = player.gems;
                '''
    receipt = '''
                outputText("你把" + soldLabel + " × " + soldCount + " 交给商人，收到 " +
                    (player.gems - beforeSale) + " 颗宝石。");'''
    return (text[:start] + helper + menu + text[sale:message] + snapshot +
            text[loop:after] + receipt + text[after:])


def apply(c, patch, addhan, *, extras=True):
    _inventory(patch, extras)
    _equipment_menu(patch)
    _storage(patch)
    _tooltips(patch)
    _enchantments(patch)
    _equip_limits(c, patch)
    _services(patch)
    _generator(c, patch, addhan, extras)
    _item_labels(patch)
    path = c / 'classes/Scenes/Places/Ingnam.as'
    addhan(path, _ingnam_sales(path.read_text('utf-8-sig')))
