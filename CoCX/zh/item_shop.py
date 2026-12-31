"""Localize shop displays after the scene and navigation passes.

Keep transaction callbacks, item names used for lookup, and currency math in v3.
Only display helpers and the arguments used for labels/hints are changed here.
"""
import re


def _merchant(patch):
    # All current callers use gems. Use the menu's own formatter so a merchant
    # supplying its own currency can also display the correct unit.
    patch('classes/Scenes/API/MerchantMenu.as',
          ('Han.scene("pearl storage","API/MerchantMenu")', 'Han.pearlLabel()'),
          ('label = Han.scene("(Inv)/Pearl","API/MerchantMenu");', 'label = "用" + Han.pearlLabel();'),
          ('label = Han.scene("Inv/(Pearl)","API/MerchantMenu");', 'label = "切回背包";'),
          ('Han.scene("Switch between trading to/from Inventory and Sky Poison Pearl","API/MerchantMenu")',
           '''"切换交易位置。当前从" + (storageMode == STORAGE_MODE_INVENTORY ? "背包" : Han.pearlLabel()) +
                    "出售，买入的物品也会优先放在这里。切换本身不会移动物品。"'''),
          ('public function merchantItemClick(mi:MerchantItem):void {',
           r'''public function coinText(amount:int):String {
        return displayCurrencyFn(amount).replace(/^\+/, "");
    }

    // Shift uses backpack room even when depositing in pearl storage.
    // The transaction can still charge for one item when space runs out.
    internal function purchaseHint(mi:MerchantItem):String {
        var room:int = player.roomForItem(mi._item);
        var count:int = Math.min(mi._item.stackSize, Math.max(1, room), Math.floor(getCurrencyFn()/mi._price));
        if (mi._amount >= 0) count = Math.min(count, mi._amount);
        var text:String = mi._item.stackSize > 1 ?
            "\n按住 Shift 点击：买入 " + count + " 件，共 " + coinText(count*mi._price) + "。" : "";
        if (storageMode == STORAGE_MODE_PEARL) {
            var capacity:int = 0;
            for each (var slot:ItemSlotClass in playerStorage) {
                if (slot.isEmpty()) capacity += mi._item.stackSize;
                else if (slot.itype == mi._item) capacity += slot.roomLeft();
            }
            if (capacity < count) text += "\n" + Han.pearlLabel() + "只能再放 " + capacity + " 件，放不下的会转到背包处理。";
            if (capacity == 0 && room == 0) text += "目前两处都已满，仍会先扣款。";
        } else if (room == 0) text += "\n背包已满。购买会先扣款，再处理放不下的物品。";
        return text;
    }

    public function merchantItemClick(mi:MerchantItem):void {'''),
          (r'''if (canSell(itemSlot.itype)) playerInvButtons[i].toolTipText += Han.scene("\nSell price: ","API/MerchantMenu") + sellPrice(itemSlot.itype);''',
           r'''if (canSell(itemSlot.itype)) {
                    var priceEach:int = sellPrice(itemSlot.itype);
                    var sale:String = Han.tr("Sell price per item: ","item") + coinText(priceEach);
                    if (itemSlot.quantity > 1)
                        sale += "　" + Han.tr("Whole stack: ","item") + coinText(priceEach * itemSlot.quantity);
                    playerInvButtons[i].toolTipText = sale + "\n" + playerInvButtons[i].toolTipText;
                }'''),
          ('public function sellAllClick():void {',
           r'''private function bulkSaleHint():String {
        var count:int = 0;
        var unpaid:int = 0;
        var total:int = 0;
        for each (var slot:ItemSlotClass in playerStorage) {
            if (slot.isEmpty() || !canSell(slot.itype)) continue;
            var price:int = sellPrice(slot.itype);
            count += slot.quantity;
            if (price == 0) unpaid += slot.quantity;
            total += price * slot.quantity;
        }
        var source:String = storageMode == STORAGE_MODE_PEARL ? Han.pearlLabel() : "背包";
        if (count == 0) return source + "里没有可出售的物品。";
        return source + "：共 " + count + " 件，卖出可得 " + coinText(total) + "。" +
            (unpaid ? "其中 " + unpaid + " 件收购价为零。" : "") +
            "\n" + Han.tr("Sell every eligible item in the selected storage, including other pages.","item");
    }

    public function sellAllClick():void {'''),
          ('sellAllClick);', 'sellAllClick).hint(bulkSaleHint());'),
          # show0 calls update before binding the new grid and its actions.
          ('if (merchantPagePrev) {', '''if (playerCanSell && mainView.getCustomElement() == grid) button(0).hint(bulkSaleHint());
        if (merchantPagePrev) {'''))

    # showForItem already translates the header and parses the full description.
    # Do not replace it with the unparsed source, or overwrite a base value with
    # a different sale price in the middle of an equipment report.
    patch('classes/Scenes/API/MerchantItem.as',
          (r'''this._hint   = item.description;
		if (_hint.match(/(?:Base value: |基础价值：\s*)\d+/)) _hint = _hint.replace(/(?:Base value: |基础价值：\s*)\d+/, Han.scene("Price: ","API/MerchantItem") + _price);
		else _hint = _hint += Han.scene("\nPrice: ","API/MerchantItem")+_price;''', ''),
          ('button.toolTipText = _hint;',
           r'''if (_hint) button.hint(Han.tr(_hint,"item"), button.toolTipHeader);
        var priceText:String = Han.tr("Buy price per item: ","item") + _menu.coinText(_price);
        if (_amount >= 0) priceText += "　" + Han.tr("Remaining stock: ","item") + _amount;
        if (!_disabled && _amount != 0 && _menu.getCurrencyFn() >= _price) priceText += _menu.purchaseHint(this);
        button.toolTipText = priceText + "\n" + button.toolTipText;'''))


# Quote the amount that this shop actually charges. The footer in description
# is the item's base value, not a merchant's mark-up, discount or stone rate.
_DETAILS = r'''
    public static function moneyText(amount:Number, stones:Boolean = false):String {
        return String(amount) + (stones ? " 块灵石" : " 颗宝石");
    }

    public static function offerText(goods:ItemType, price:Number, stones:Boolean = false):String {
        return "<b>" + Han.tr(goods.longName,"item") + "</b>\n" + offerBody(goods, price, stones);
    }

    public static function offerBody(goods:ItemType, price:Number, stones:Boolean = false):String {
        var funds:Number = stones ? flags[kFLAGS.SPIRIT_STONES] : player.gems;
        return Han.tr("Buy price per item: ","item") + moneyText(price, stones)
             + "　" + Han.tr("Funds available: ","item") + moneyText(funds, stones)
             + "\n" + goods.description;
    }

    public static function orderText(goods:ItemType, price:int, count:int, stones:Boolean):String {
        var funds:Number = stones ? flags[kFLAGS.SPIRIT_STONES] : player.gems;
        var total:int = price * count;
        return "\n<b>" + Han.itemLabel(goods) + " × " + count + "</b>\n"
             + Han.tr("Order total: ","item") + moneyText(total, stones)
             + "　" + Han.tr("Balance after purchase: ","item") + moneyText(funds - total, stones) + "\n";
    }
'''


def _quantities(c, addhan):
    for scope in ('API/MultiBuy', 'Places/TelAdre/Shop'):
        path = c / ('classes/Scenes/' + scope + '.as')
        text = path.read_text(encoding='utf-8-sig')
        # Both counters can fail to deposit part or all of the order.
        # Net payment is based on the accepted count after the refund.
        receipt = text.index('outputText(', text.index('var amountDeposited:int'))
        end = text.index('if(amountDeposited < currentQuantity)', receipt)
        text = text[:receipt] + r'''outputText("\n" + Han.itemLabel(itype) +
            (amountDeposited ? "：放入背包 " + amountDeposited + " 件" : "：背包放不下，未能放入") +
            "，背包内共 " + player.itemCount(itype) + " 件。实付 " +
            MultiBuy.moneyText(amountDeposited * costPerItem, useStones) + "。");

        ''' + text[end:]
        if scope == 'API/MultiBuy':
            pos = text.index('private static function debitItemMulti')
            text = text[:pos] + _DETAILS + '\n\t' + text[pos:]
            # Same integer conversion as the debit. Confirming must show the
            # charge again, after the quantity screen has been cleared.
            start = text.index('outputText(Han.scene("Are you sure you want to buy ')
            end = text.index('utils.doYesNo(', start)
            text = text[:start] + r'''var orderPrice:int = useStones ? itype.value / priceRate : itype.value * priceRate;
    outputText(orderText(itype, orderPrice, currentQuantity, useStones));
    outputText(Han.tr("Confirm this purchase?","item"));
    ''' + text[end:]
        else:
            text = _import_shop(text)
            # Jewelry Box has no ItemType. Its XML pitch disappears when
            # confirmation clears the screen. The duplicate-item message
            # needs the full storage key, not the English suffix.
            start = text.index('var i:int = keyItem.indexOf("-");')
            end = text.index('outputText(', start)
            text = text[:start] + text[end:].replace('+keyItem+', '+Han.tr(keyItem,"keyname")+', 1)
            pos = text.index('doYesNo(curry(debit, itype, priceOverride')
            text = text[:pos] + r'''var orderBase:int = priceOverride >= 0 ? priceOverride : itype.value;
        var orderPrice:int = useStones ? orderBase / priceRate : orderBase * priceRate;
        if (keyItem != "") {
            var total:int = orderPrice * currentQuantity;
            var funds:int = useStones ? flags[kFLAGS.SPIRIT_STONES] : player.gems;
            outputText("<b>" + Han.tr(keyItem,"keyname") + "</b>　" + MultiBuy.moneyText(total, useStones)
                + (funds < total ? "　还差 " + MultiBuy.moneyText(total - funds, useStones) :
                    "　购后剩 " + MultiBuy.moneyText(funds - total, useStones))
                + "\n" + Han.keyHint(keyItem));
        } else {
            outputText(MultiBuy.orderText(itype, orderPrice, currentQuantity, useStones));
        }
        ''' + text[pos:]
            text = text.replace('Han.scene(" more ","Places/TelAdre/Shop")',
                                '(useStones ? "块" : Han.scene(" more ","Places/TelAdre/Shop"))')

        start = text.index('outputText(Han.scene("Currently buying: ')
        end = text.index('menu();', start)
        # Keep quantity, total and cash visible together before long descriptions.
        text = text[:start] + r'''outputText("<b>正在购买：" + Han.itemLabel(itype) + "</b>　"
        + Han.tr("Buy price per item: ","item") + MultiBuy.moneyText(costPerItem, useStones) + "\n");
    outputText("购买数量：" + currentQuantity + "　最多可买：" + maxQuanity
        + "　总价：" + MultiBuy.moneyText(costPerItem * currentQuantity, useStones) + "\n");
    outputText(Han.tr("Funds available: ","item") + MultiBuy.moneyText(wallet, useStones));
    if (wallet < costPerItem) outputText("　还差 " + MultiBuy.moneyText(costPerItem - wallet, useStones));
    if (roomLeftInBag == 0) outputText("　背包已满");
    outputText("\n\n" + itype.description + "\n");

    ''' + text[end:]
        text = text.replace('debitFunction(-amountToRefund);',
                            r'''debitFunction(-amountToRefund);
                outputText("\n未能装入背包的部分已退款：" + MultiBuy.moneyText(amountToRefund, useStones) + "。");''')
        addhan(path, text)


def _import_shop(text):
    if 'import classes.Scenes.API.MultiBuy;' in text:
        return text
    return text.replace('import coc.Han;', 'import coc.Han;\nimport classes.Scenes.API.MultiBuy;', 1)


def _blueprint_offers(text):
    # The earlier checks on a line can name lower-tier plans. The final
    # missing blueprint is the one the purchase callback will award.
    def preview(m):
        offered = re.findall(r'hasKeyItem\("(Blueprint - [^"]+)"\) < 0', m[1])
        if not offered:
            return m[0]
        return m[1] + m[2] + r' + "\n" + Han.keyHint("' + offered[-1] + '"));'
    return re.sub(r'(?m)^([^\n]+addButton\([^\n]+BuyBlueprint[^\n]+\.hint\()(Han\.scene\([^\n]+\))\);',
                  preview, text)


def _golem_shop(text):
    # Only equipment and raw materials use spirit stones. The upgrade
    # manual is priced in gems, based on the earlier free-core decision.
    start = text.index('private function golemancershop1():void')
    end = text.index('private function golemancershopNotSoFreeCores()', start)
    menu = text[start:end]
    menu = menu.replace('menu();', r'''menu();
        var divisor:int = player.hasPerk(PerkLib.MasterGolemMaker) ? 10 : 5;
        var guidePrice:int = player.statusEffectv1(StatusEffects.GolemancerShop) == 1 ? 3000 : 500;
        function supplyText(base:int, have:int, count:int):String {
            var price:int = base * count / divisor;
            var funds:int = flags[kFLAGS.SPIRIT_STONES];
            return "\n本次 " + price + " 块灵石" + (divisor == 10 ? "（魔像大师半价）" : "") +
                (price > funds ? "，还差 " + (price-funds) + " 块。" : "，购后剩 " + (funds-price) + " 块。") +
                "\n营地库存：" + have + " / 200" +
                (have+count > 200 ? "，空间不足。" : "，购后 " + (have+count) + " / 200。");
        }''', 1)
    def supply(m):
        kind, count = m[2], m[3] or '1'
        price, resource = {'MetalPlates': (60, 'MetalPieces'),
                           'EnergyCore': (520, 'EnergyCoreResc'),
                           'Mechanism': (700, 'MechanismResc')}[kind]
        return m[1] + f' + supplyText({price}, CampStatsAndResources.{resource}, {count}));'
    menu = re.sub(r'(, buyItem(MetalPlates|EnergyCore|Mechanism)(?:, (\d+))?\)\.hint\(Han\.scene\([^\n]+?\))\);',
                  supply, menu)
    menu = re.sub(r'(, buyItem, (\w+\.\w+)\)\.hint\()(Han\.scene\([^\n]*?\))\);',
                  r'\1MultiBuy.offerBody(\2, int(\2.value / divisor), true), \3);', menu)
    menu = re.sub(r'(, golemancershopPermGolemsUpgradesGuide\)\.hint\(Han\.scene\([^\n]+?\))\);',
                  r'\1 + "\\n售价：" + guidePrice + " 颗宝石。现有：" + player.gems + '
                  r'" 颗。\\n" + Han.keyHint("Golems, Animations and You"));', menu)
    return text[:start] + menu + text[end:]


def _guild_counter(text):
    # The journal already accounts for the shorter gathering chains and
    # backpack-only payments. Use its current stage and reward on the board.
    text = text.replace('import classes.Scenes.ItemBag;', '''import classes.Scenes.ItemBag;
import classes.Scenes.API.AbstractQuest;
import classes.Scenes.Quests.SimpleGuildQuest;''')
    board = 'public function BoardkeeperYangQuest():void {'
    text = text.replace(board, r'''private function commissionHint(job:SimpleGuildQuest, note:String):String {
            var report:String = job.description;
            // The first imp turn-in checks for the entire shared status.
            // Starting another hunt may already have created it at v1 = 0.
            if (job == questLib.AGQ_Imps && player.hasStatusEffect(StatusEffects.AdventureGuildQuests1)
                    && player.statusEffectv1(StatusEffects.AdventureGuildQuests1) == 0) {
                var count:int = player.itemCount(job.item, true);
                report = report.replace("找 Yang 接取本阶委托。", "");
                return report + "\n已有 " + count + " 颗头骨。" +
                    (count >= job.tierQuantity(1) ? "点击会直接交付。" : "这一项无需接取，凑齐后直接交付。");
            }
            if (job.journalStatus == AbstractQuest.STATUS_COMPLETED) return report;
            if (job.journalStatus == AbstractQuest.STATUS_IN_PROGRESS) {
                var material:Array = job.objectives()[0];
                report += "\n" + material[1] + (material[0] == AbstractQuest.STATUS_COMPLETED ?
                    "　点击即交付。" : "　材料不足。");
            } else if (job.journalStatus == AbstractQuest.STATUS_UNKNOWN) {
                report += "点击接取。";
            }
            return report + "\n" + note;
        }
        ''' + board)
    jobs = {'Imps1': 'Imps', 'Ferals1': 'FeralTB', 'Ferals2': 'FeralImps',
            'Minotaurs': 'Minotaurs', 'Demons1': 'Demons', 'Gel': 'Gel', 'Chitin': 'Chitin'}
    text = re.sub(r'(, BoardkeeperYangQuest(' + '|'.join(jobs) + r')\)\.hint\()(Han\.scene\([^\n]+?\))\);',
                  lambda m: m[1] + 'commissionHint(questLib.AGQ_' + jobs[m[2]] + ', ' + m[3] + '));', text)

    # Only the backpack can feed storeItem. takeItem decrements the guild
    # slot before asking the player to make room, with no automatic return.
    text = text.replace(r'+lootBag.SlotCaps[i]+"\n"',
                        r'+lootBag.SlotCaps[i]+"　随身 " + player.itemCount(itemType) + "\n"')
    text = text.replace('curry(storeItem, i, itemType))', '''curry(storeItem, i, itemType),
                            "从随身背包存入 1 件。", Han.itemLabel(itemType))''')
    text = text.replace('|| lootBag.Slots[i] >= lootBag.SlotCaps[i]);',
                        '''|| lootBag.Slots[i] >= lootBag.SlotCaps[i],
                                lootBag.Slots[i] >= lootBag.SlotCaps[i] ? "任务袋里这一格已满。" : "随身背包里没有这种材料。");''')
    text = text.replace('curry(takeItem, i, itemType))', '''curry(takeItem, i, itemType),
                            player.roomForItem(itemType) > 0 ? "取出 1 件放进随身背包。" :
                            "背包已满。取出后需腾出位置，放弃物品不会退回任务袋。", Han.itemLabel(itemType))''')
    return text.replace('.disableIf(lootBag.Slots[i] == 0);',
                        '.disableIf(lootBag.Slots[i] == 0, "任务袋里这一格是空的。");')


def _counters(c, addhan):
    def edit(name, change):
        path = c / ('classes/Scenes/' + name + '.as')
        old = path.read_text(encoding='utf-8-sig')
        addhan(path, _import_shop(change(old)))

    # Keep the original sales dialogue. Put the item report in the same
    # screen as the quote, before the yes/no prompt, not in a new scene.
    def after_clear(text, method, item, price, stones=False):
        anchor = rf'(function (?:{method})\([^\n]*\):void\s*\{{\s*(?:spriteSelect\([^;]*\);\s*)?clearOutput\(\);)'
        suffix = ', true' if stones else ''
        report = f'outputText(MultiBuy.offerText({item}, {price}{suffix}) + "\\n\\n");'
        return re.sub(anchor, lambda m: m[1] + '\n        ' + report, text)

    def teladre(text):
        # Tripxi's third shelf shares the Fatbilly hint in v3, but the
        # double-barrelled gun is found in Ashlands, not Volcanic Crag.
        text = text.replace('addButtonDisabled(4, "???", Han.scene("Search the Volcanic Crag.","Places/TelAdre"))',
                            'addButtonDisabled(4, "???", "探索灰烬荒原，寻找双管龙枪零件。")')
        text = text.replace('Han.scene("Tripixi is busy. Come back later.","Places/TelAdre")',
                            '"Tripxi 正在修复枪械，还需 " + player.statusEffectv3(StatusEffects.TelAdreTripxi) + " 小时。"')
        text = text.replace('), tripxiShopMainMenu);',
                            '''), tripxiShopMainMenu).hint(player.statusEffectv2(StatusEffects.TelAdreTripxi) > 0
            ? "进店会交出所有待修的枪械零件。修复需 " + (model.time.hours >= 15 ? 16 : 8) + " 小时，完成后可购买成品。"
            : "向 Tripxi 购买枪械和图纸，或租用工坊。");''')
        text = text.replace('player.removeKeyItem(gun[0]);',
                            r'''outputText("交付：" + Han.tr(gun[0], "keyname") + "。\n");
                player.removeKeyItem(gun[0]);''')
        text = re.sub(r'(addButton(?:Disabled)?\(\d+, )"-(\d)-"(?=, (?:tripxiShopMainMenu2|Han\.scene\("Shelf ))',
                      r'\1"货架 \2"', text)
        return after_clear(_blueprint_offers(text), 'buyItem|buyItemT[123]', 'odd', 'odd.value')
    edit('Places/TelAdre', teladre)

    def library(text):
        # The staves remain on display when unaffordable. The three tomes
        # are hidden by the original shop, so include their prices in prose.
        def quote(m):
            price = m['price'] or '240'
            item = m['item']
            return (m[1] + f'.hint(MultiBuy.offerBody({item}, {price}) + '
                    f'((player.gems >= {price}) ? "\\n点击立即购买。" : ""), Han.tr({item}.longName,"item"));')
        text = re.sub(r'(, buy(?:StarterStaff|RestrainedTome), (?:(?P<price>\d+), )?'
                      r'(?P<item>weapons(?:range)?\.\w+)\))\.hint\([^;]+\);', quote, text)
        text = text.replace('button(i).disable(Han.scene("Not enough gems (240)!","Places/TelAdre/Library"));',
                            r'button(i).disableIf(true, "++\n还差 " + (240 - player.gems) + " 颗宝石。");')
        return text.replace('if (player.gems >= 100) {',
                            r'''outputText("\n\n封印魔典装在远程武器栏，无须研读。黑、白两册各 100 颗宝石，灰册 200 颗。宝石够用时才会列出相应的魔典。");
        if (player.gems >= 100) {''', 1)
    edit('Places/TelAdre/Library', library)
    edit('Dungeons/DeepCave', lambda t: after_clear(t, 'incubusBuy', 'itype', 'itype.value * 3'))
    edit('NPCs/BelisaFollower', lambda t: after_clear(t, 'belisaBuy', 'itype', 'cost'))

    def dinah(text):
        # Includes the discount in _extra. Capture the shop's own formula
        # rather than guessing which of the five shelves was selected.
        shelf = {(page, key): goods for key, page, goods in re.findall(
            r'(?m)^[ \t]*if \(item == (\d+)\) catChimeraBuy(\d)\((\w+\.\w+)\);', text)}
        rates = dict(re.findall(r'function catChimeraBuy(\d)\([^{]*\{[^}]*?if \(player.gems < \(itype.value \* (\(\d+ \+ _extra\)|_extra)\)\)', text))

        def hint(m):
            goods = shelf[(m[2], m[3])]
            quote = f'MultiBuy.offerBody({goods}, {goods}.value * {rates[m[2]]})'
            # The fifth shelf has a separate explanation of each unique effect.
            if m[2] == "5":
                quote = m[4] + r' + "\n" + ' + quote
            return m[1] + quote + ', Han.tr(' + goods + '.longName,"item"))'
        text = re.sub(r'(, buyItem(\d), (\d+)\)\.hint\()(Han\.scene\([^\n]*?\))\)', hint, text)
        entry = 'Han.scene("HB M&U","NPCs/DinahFollower"), buyHowlingBansheeMechAndUpgrades)'
        text = text.replace(entry, entry + '.hint("购买哀嚎女妖机甲或改装组件。机甲只出售一台。")')
        offer = 'Han.scene("Buy HB Mech - Increase armor by 15, magic resistance by 15.","NPCs/DinahFollower")'
        text = text.replace(offer, offer + r' + "\n" + MultiBuy.offerBody(vehicles.HB_MECH, 2000 * _extra)')
        # Only the live upgrade rows have a type argument after the cost.
        text = re.sub(r'(, buyHowlingBansheeMechUpgrade, "[^"]+", (\d+), \d+\)\.hint\(Han\.scene\([^\n]+?\))\);',
                      r'\1 + "\\n改装费：" + (\2 * _extra) + " 颗宝石，现有 " + player.gems + " 颗。");', text)
        return re.sub(r'(?m)^([ \t]*)if \(player.gems < \((itype.value \* (?:\(\d+ \+ _extra\)|_extra))\)\) \{',
                      r'\1outputText("\\n\\n" + MultiBuy.offerText(itype, \2) + "\\n");\n\g<0>', text)
    edit('NPCs/DinahFollower', dinah)

    edit('Places/HeXinDao/AdventurerGuild', _guild_counter)

    def east(text):
        text = after_clear(text, 'itemBuy', 'itype', 'itype.value / 10', True)
        text = re.sub(r'(, itemBuy, (\w+\.\w+)\)\.hint\()Han\.scene\("[^"]* spirit stones","Places/HeXinDao/JourneyToTheEast"\)\)',
                      r'\1MultiBuy.offerBody(\2, \2.value / 10, true), Han.tr(\2.longName,"item"))', text)
        return re.sub(r'(confirmBuyDrink, (consumables\.\w+), \d+\)\.hint\()(Han\.scene\([^\n]*?\))\);',
                      r'\1\3 + "\\n" + \2.description, Han.tr(\2.longName,"item"));', text)
    edit('Places/HeXinDao/JourneyToTheEast', east)

    def river(text):
        text = _golem_shop(text)
        # Incense on the front counter does not enter the quantity menu.
        # Its single-item confirmation originally shows only the sales pitch.
        text = text.replace('outputText(descString);\n        doYesNo(curry(debitItem1,',
                            r'''outputText(descString);
        outputText("\n\n" + MultiBuy.offerText(itype, int(itype.value * priceRate)));
        doYesNo(curry(debitItem1,''')
        text = text.replace('doNext(exchangeGemsToSpiritStonesorReverse);',
                            r'''outputText("\n\n兑换后持有：" + MultiBuy.moneyText(player.gems) + "、" +
            MultiBuy.moneyText(flags[kFLAGS.SPIRIT_STONES], true) + "。");
        doNext(exchangeGemsToSpiritStonesorReverse);''')
        # Qi's two training manuals have a fixed price; the ordinary
        # shelf (including Sunrise) uses MultiBuy's divisor instead.
        text = re.sub(r', ((?:weaponsflyingswords|consumables)\.\w+)\.shortName, flyingSwordBuy, \1, qimerchant\)',
                      r', Han.tr(\1.shortName,"item"), flyingSwordBuy, \1, qimerchant)'
                      r'.hint(MultiBuy.offerBody(\1, int(\1.value / 10), true), Han.tr(\1.longName,"item"))', text)
        text = text.replace('!player.hasPerk(PerkLib.FlyingSwordPath));',
                            '!player.hasPerk(PerkLib.FlyingSwordPath), "立即花费 50 块灵石，训练 2 小时 30 分钟，学会「飞剑之道」第 1 阶。");')
        text = text.replace('Han.scene("Req. Soul Sense perk & 50 spirit stones.","Places/HeXinDao")',
                            '''player.hasPerk(PerkLib.FlyingSwordPath) ? "已完成御剑入门。" :
                "需要「魂识」" + (player.hasPerk(PerkLib.SoulSense) ? "（已掌握）" : "（未掌握）") +
                "和 50 块灵石，现有 " + flags[kFLAGS.SPIRIT_STONES] + " 块。"''')
        text = re.sub(r'(qimerchantTraningMain(SoaringBlades|FirstAttackFlyingSword)Manual, [^\n;]+?'
                      r'player\.hasPerk\(PerkLib\.FlyingSwordPath\))\);',
                      lambda m: m[1] + ', MultiBuy.offerBody(consumables.' +
                      ('S_B_MAN' if m[2] == 'SoaringBlades' else 'FAFSMAN') + ', 50, true));', text)
        # Selling is immediate. Distinguish the payout for this batch from
        # the material's base value, and show other uses before the click.
        text = re.sub(r'(if \(player\.hasItem\((useables\.\w+), ([15])\)\) addButton\([^\n]*, sell(?:One|Five)\w+\)'
                      r'\.hint\(Han\.scene\("Sell [15] [^"]*","Places/HeXinDao"\))\);',
                      r'\1 + "\\n点击即出售，售后背包里还剩 " + (player.itemCount(\2) - \3) + " 份。" + Han.useHint(\2.id));', text)
        text = re.sub(r'(player\.hasKeyItem\("(Cultivation Manual: [^"]+)"\) < 0, Han\.scene\("Buy Cultivation Manual: [^"]+","Places/HeXinDao"\))\);',
                      r'\1 + "\\n" + Han.keyHint("\2"));', text)
        text = re.sub(r'(, dressBuy, (armors\.\w+)\));',
                      r'\1.hint("点击立即购买。\\n" + MultiBuy.offerBody(\2, 10, true), Han.tr(\2.longName,"item"));', text)
        text = text.replace('cost = String(item.value / 5) +', 'cost = String(int(item.value / 5)) +')
        text = text.replace(r'Han.scene(".\nCost: ","Places/HeXinDao") + cost);',
                            r'Han.scene(".\nCost: ","Places/HeXinDao") + cost + "\n" + item.description, Han.tr(item.longName,"item"));')
        # Drink, spell and equipment buttons often have a custom tooltip that
        # hides the normal item description. Keep its wording as the title.
        def golem(m):
            item = m[3]
            price = f'int({item}.value / 5), true' if m[2] == '2' else item + '.value'
            return m[1] + f'MultiBuy.offerText({item}, {price}), ' + m[4] + ')'
        text = re.sub(r'(curry\(buyItem([12]),\s*((?:consumables|useables)\.\w+)\),[^\n]+?\.hint\()(Han\.scene\([^\n]*?\))\)',
                      golem, text)
        # The purchase gate can exceed the study gate (Grandiose Hail of
        # Blades). Keep both conditions visible when the row is disabled.
        for flag, level in [('hasSoulCultivator', '魂修职业'), ('hasSoulPersonage', '魂士境界'), ('hasSoulSprite', '魂灵境界')]:
            text = text.replace(f'.disableIf(!{flag});', f'.disableIf(!{flag}, "++\\n购买需要{level}。");')
        start = text.index('private function buyItem(odd:ItemType)')
        quote = text.index('outputText(', start)
        return text[:quote] + 'outputText(MultiBuy.offerText(odd, cost, true) + "\\n\\n");\n\t\t' + text[quote:]
    edit('Places/HeXinDao', river)

    def trench(text):
        return re.sub(r'outputText\("<b>" \+ Han\.tr\(([\w.]+)\.shortName,"item"\) \+ "</b>　持有宝石 " \+ player\.gems \+ " 颗\\n\\n"\);',
                      r'outputText(MultiBuy.offerText(\1, \1.value) + "\\n\\n");', text)
    edit('Places/TheTrench', trench)

    def elder(text):
        text = text.replace(r'outputText(Han.scene("\nDo you buy it?\n\n","Places/TrollVillage/ElderStoreHut"));',
                            r'outputText("\n\n" + MultiBuy.offerText(item2, cost) + "\n");' + '\n            '
                            + r'outputText(Han.scene("\nDo you buy it?\n\n","Places/TrollVillage/ElderStoreHut"));')
        return re.sub(r'(, foodStoreTroll,\s*(consumables\.\w+)\));',
                      r'\1.hint(MultiBuy.offerBody(\2, 6), Han.tr(\2.longName,"item"));', text)
    edit('Places/TrollVillage/ElderStoreHut', elder)

    def lumi(text):
        text = _blueprint_offers(text)
        # The three generic installation receipts also handle gun scopes,
        # which need no mech. Avoid attaching them to the "nothing" slot.
        for hours, quick in ((4, 1), (8, 4), (12, 8)):
            start = text.index(f'function lumiWorkshopSharedPart{hours}Hours(')
            receipt = text.index('outputText(', start)
            end = text.index('player.createKeyItem(', receipt)
            text = text[:receipt] + rf'''var timeSpent:int = player.hasStatusEffect(StatusEffects.PCDaughtersWorkshop) ? {quick} : {hours};
        var partName:String = Han.tr(itemName, "keyname");
        var result:String = "你花了 " + timeSpent + " 小时，做好了" + partName;
        if (itemName.indexOf("Gun Scope") != 0) {{
            if (player.hasPerk(PerkLib.SelfImprovement)) result += "，并把它装到了自己身上";
            else if (!player.vehicles.isNothing) result += "，并把它装到了" + Han.tr(player.vehiclesName,"item") + "上";
        }}
        outputText(result + "。\n\n");
        ''' + text[end:]
        text = text.replace(r'''+"（100 颗宝石）");''',
                            r'''+"（100 颗宝石）\n" + improvables[i][1].description, "强化后的物品");''')
        text = text.replace('addButtonDisabled(i,improvables[i][0].shortName);',
                            r'''addButtonDisabled(i,improvables[i][0].shortName,
                        "还没有" + Han.tr(improvables[i][0].longName,"item") + "。\n强化后：" +
                        Han.tr(improvables[i][1].longName,"item") + "\n" + improvables[i][1].description);''')
        # Match the fixed prices in lumiPurchase without introducing a second
        # table of prices. The on-click method remains untouched.
        checkout = text[text.index('private function lumiPurchase('):]
        for item, price in re.findall(r'if \(itype == ([\w.]+)\)\s+cost = (\d+);', checkout):
            button = 'doYesNo(curry(lumiPurchase, ' + item + '), lumiShop);'
            text = text.replace(button, 'outputText("\\n\\n" + MultiBuy.offerText(' + item + ', '
                                + price + ') + "\\n");\n        ' + button)
        return text
    edit('Explore/Lumi', lumi)

    def rathazul(text):
        # The acquisition message runs before the game records the new
        # level. Reading the current tool here would print "no alembic".
        text = text.replace('SceneLib.crafting.alchemyExtraction.alembicName()',
                            'Han.scene(Crafting.ALEMBIC_LEVELS[Crafting.ALEMBIC_LEVEL_SIMPLE].name, "Crafting")')
        offer = 'menu();\n\t\t\taddButton(0,Han.scene("Buy","NPCs/Rathazul"), curry(getAlembic, cost))'
        text = text.replace(offer, r'outputText("\n售价：" + cost + " 颗宝石。你有 " + player.gems + " 颗。");'
                            + '\n\t\t\t' + offer)
        # At the oil and lotion shelves the 50 gems have already been paid.
        text = re.sub(r'(, buy(?:Oil|Lotion), (consumables\.\w+)\));', r'\1.itemHints(\2);', text)
        text = re.sub(r'(, buy(?:Oil|Lotion)Nevermind\));', r'\1.hint("取消选择，退回 50 颗宝石。");', text)
        for item, method in [('consumables.REDUCTO', 'buyReducto'), ('consumables.GROPLUS', 'buyGroPlus')]:
            price = 'flags[kFLAGS.AMILY_MET_RATHAZUL] >= 2 ? 50 : 100'
            text = text.replace(', '+method+');', ', '+method+').hint("点击立即购买。\\n" + MultiBuy.offerBody('
                                +item+', '+price+'), Han.tr('+item+'.longName,"item"));')
        prices = dict(re.findall(r'function (buyPuritySomething\d?)\(item:ItemType\):void\s*\{[^}]*?player.gems -= (\d+);', text))
        def sale(m):
            item = m[3]
            return m[1] + f'.hint("点击立即购买。\\n" + MultiBuy.offerBody({item}, {prices[m[2]]}), Han.tr({item}.longName,"item"));'
        text = re.sub(r'(, (buyPuritySomething\d?), (consumables\.\w+)\));', sale, text)
        return re.sub(r'(addButtonDisabled\(\d+, (consumables\.\w+)\.shortName, Han.scene\("You can[^"\n]*gems required\.","NPCs/Rathazul"\))\);',
                      r'\1 + "\\n" + \2.description, Han.tr(\2.longName,"item"));', text)
    edit('NPCs/Rathazul', rathazul)

    def benoit(text):
        text = text.replace('addButton(btn++, item.shortName, benoitTransactBuy, item)',
                            '''addButton(btn++, item.shortName, benoitTransactBuy, item)
            .hint(MultiBuy.offerBody(item, cost), Han.tr(item.longName,"item"))''')
        text = text.replace('addButton(13, "Next", benoitSellMenu,', 'addButton(13, "下一页", benoitSellMenu,')
        return text.replace('createCallBackFunction2(benoitSellTransact, slot, sellMod));',
                            r'''createCallBackFunction2(benoitSellTransact, slot, sellMod))
                    .hint("卖出单价：" + MultiBuy.moneyText(int(player.itemSlots[slot].itype.value / sellMod))
                        + "　整组：" + MultiBuy.moneyText(int(player.itemSlots[slot].itype.value / sellMod) * player.itemSlots[slot].quantity)
                        + "\n" + player.itemSlots[slot].itype.description, Han.tr(player.itemSlots[slot].itype.longName,"item"));''')
    edit('Places/Bazaar/Benoit', benoit)
    edit('Places/Bazaar/BlackCock', lambda t: t.replace(
        'addButton(button, item.shortName, orderFoodToGo, item, price);',
        'addButton(button, item.shortName, orderFoodToGo, item, price).hint(MultiBuy.offerBody(item, price), Han.tr(item.longName,"item"));'))

    def instant(text):
        # These buttons buy one item immediately. Pair each label with the
        # item and cost in its callback, not the item's nominal value.
        for m in re.finditer(r'function ((?:buy|Buy)\w+)\(\):void\s*\{(.*?)(?=\n\})', text, re.S):
            name, action = m.groups()
            price = re.search(r'player\.gems -= (\d+);', action)
            goods = re.search(r'inventory\.takeItem\(((?:consumables|useables)\.\w+),', action)
            if not price or not goods:
                continue
            item = goods[1]
            shift = '按住 Shift 点击会直接使用。' if name == 'buyRoot' else ''
            hint = (f'.hint("点击立即购买。{shift}\\n" + MultiBuy.offerBody({item}, {price[1]}), '
                    f'Han.tr({item}.longName,"item"));')
            text = re.sub(r'(addButton\(\d+,[^\n;]+,\s*' + name + r'\))(?:\.hint\([^\n;]*\))?;',
                          lambda b: b[1] + hint, text)
        return text
    edit('Places/TelAdre/BakeryScene', instant)
    edit('Places/RuinedTownRebuilt', instant)


def _hive(c, addhan):
    # Tifa's honey and amber counters reject exact change. Name the price
    # separately from this restriction; leave the stricter tests untouched.
    p = c / 'classes/Scenes/NPCs/TifaHive.as'
    text = p.read_text(encoding='utf-8-sig')
    text = text.replace('import classes.Items.Consumables.BeeHoney;',
                        'import classes.Items.Consumables.BeeHoney;\nimport classes.Scenes.API.MultiBuy;')
    text = re.sub(r'(curry\(beestSeller, (consumables\.\w+)\)\));',
                  r'\1.hint(MultiBuy.offerBody(\2, \2.value / 5) + "\\n也可用一瓶花妖蜜交换。", Han.tr(\2.longName,"item"));', text)
    text = text.replace('outputText("<i>Oh you thizzz one? Zzzure it\'ll only be " + honey.value/5 + " gemzzz. Or a bottle of nectar.</i>\\n\\n");',
                        r'''outputText(MultiBuy.offerText(honey, honey.value / 5) + "\n\n");
    outputText(Han.tr("Pay with gems or trade one bottle of Alraune nectar.","item") + "\n");''')
    text = text.replace(r'outputText("Will you buy " + honey.longName + "?\n\n\n");',
                        r'''outputText(Han.tr("Paying with gems requires more than the exact price.","item") + "\n\n");''')
    text = text.replace('"You need at least " +honey.value/5+" gems or a bottle of Alraune nectar"',
                        '"宝石余额须超过 " + honey.value / 5 + " 颗。也可用一瓶花妖蜜交换。"')
    text = text.replace('"You need a bottle of Alraune nectar"', '"需要一瓶花妖蜜。"')
    for label, item in (('Honey', 'BEEHONY'), ('PurHoney', 'PURHONY'), ('SpeHoney', 'SPHONEY')):
        text = text.replace(f'"{label}",', f'Han.tr(consumables.{item}.shortName, "item"),')
    text = text.replace('"Yes(Gems)"', '"付宝石"').replace('"Yes(Nectar)"', '"用花妖蜜换"')
    text = text.replace(r'"You pay with the gems and get " + honey.longName + " in return.\n\n"',
                        r'"你付了 " + honey.value / 5 + " 颗宝石，买下" + Han.tr(honey.longName,"item") + "。\n\n"')
    text = text.replace(r'"You give a bottle of Alraune nectar to the bee and get " + honey.longName + " in return.\n\n"',
                        r'"你用一瓶花妖蜜换到了" + Han.tr(honey.longName,"item") + "。\n\n"')
    text = text.replace(' + i[0].longName + ', ' + Han.tr(i[0].longName,"item") + ')
    text = text.replace(' + i.longName + ', ' + Han.tr(i.longName,"item") + ')
    for line in ('The bees get to work melting and hammering the amber. Within an hour at most a brand new',
                 'is tailor made just for you!', 'The bees get to work tempering and hammering the amber item into something stronger. Within an hour at most, your',
                 'is ready for use!'):
        text = re.sub(r'"((?:\\n)*\s*' + re.escape(line) + r'\s*(?:\\n)*)"', r'Han.tr("\1","item")', text)
    text = text.replace('var d:String = i[0].description', 'var d:String = ""')
    text = text.replace('var d:String = s.itype.description', 'var d:String = ""')
    text = text.replace('buttons.add(i[0].shortName, curry(forgeBeestStuff, i), d)',
                        r'buttons.add(i[0].shortName, curry(forgeBeestStuff, i), d + "\n" + i[0].description)')
    text = text.replace('buttons.add(s.itype.shortName, curry(upgradeBeestStuff, s.itype), d)',
                        r'buttons.add(s.itype.shortName, curry(upgradeBeestStuff, s.itype), d + "\n" + s.itype.description)')
    start = text.index('public function amberforgeCraft(')
    end = text.index('public function forgeBeestStuff(')
    hints = text[start:end]
    hints = hints.replace(r'"\n\nYou will spend "', '"消耗："').replace(r'"\n\nYou need "', '"需要："')
    hints = hints.replace(r'''\n\nIt couldn't be upgraded further!''', '已达强化上限。')
    hints = hints.replace('"and " + ', '').replace('" gems."', '" 颗宝石。"')
    for material, label in [('chitin', ' 块甲壳片'), ('honey', ' 瓶巨蜂蜜'), ('nectar', ' 瓶花妖蜜'), ('gems', ' 颗宝石')]:
        hints = hints.replace('"' + ' ' + material + ', "', '"' + label + '、"')
        hints = hints.replace('"' + ' ' + material + '"', '"' + label + '"')
    hints = hints.replace('+ ",  "', '+ "、"').replace('+ ", "', '+ "、"')
    hints = hints.replace('+ ".";', '+ "。";\n                if (!c) d += "宝石余额须高于标价。";')
    addhan(p, text[:start] + hints + text[end:])


def apply(c, patch, addhan):
    _merchant(patch)
    _quantities(c, addhan)
    _counters(c, addhan)
    _hive(c, addhan)
