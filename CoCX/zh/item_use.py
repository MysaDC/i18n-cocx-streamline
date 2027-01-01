"""Localize consumable and material displays after the general UI pass.

Keep the original item names, perk and body-type keys, and callback arguments.
Only build Chinese names and descriptions at display boundaries.
"""
import re
from pathlib import Path
from index import lexer
from scenes import interpolate


def _lotion(s):
    s = re.sub(r'var description:String = "A small wooden flask[^\n]*;',
               'var description:String = "小木瓶里装着"+Han.tr(longAdj,"item")+"。正面的标签写着「"+Han.tr(shortName,"item")+"」。";', s)
    s = re.sub(r'game\.player\.clothedOrNaked\(("[^"]+"), ("[^"]+")\)',
               r'game.player.clothedOrNaked(Han.tr(\1,"item"), Han.tr(\2,"item"))', s)
    return s.replace('Han.tr(" the ","item") + liquidDesc()', 'Han.tr(liquidDesc(),"item")').replace(
        ' + liquidDesc() + ', ' + Han.tr(liquidDesc(),"item") + ')


def _pearl(s):
    s = re.sub(r'descr = ("A pearl formed [^"]+")', r'descr = Han.tr(\1,"item")', s)
    s = s.replace(r'descr += "\n\n<b>Effect: removes debuffs created by " + requiredPerk.name() + " perk.</b>";',
                  r'descr += "\n<b>用途：</b>抵消「"+requiredPerk.name()+"」对力量、体质和速度的减益。没有该特质或已经受益时会退回宝珠。";')
    return re.sub(r'\b(?:requiredPerk|itemPerk)\.name\(\)', r'Han.tr(\g<0>,"perk")', s)


def _book(s, book, lessons):
    # Read the threshold, learned flag and prerequisite from each choice.
    # The white and grey books both abbreviate different shields as M.Shie.
    def explain(m):
        name = m['name']
        lessons[m['flag']] = (name, book)
        label = f'Han.tr("{name}","combat")'
        args = f'"{name}", {m["minimum"]}, player.hasStatusEffect(StatusEffects.{m["flag"]})'
        if m['base']:
            base = name.removeprefix('(Soulforce infused) ')
            args += f', "{base}", player.hasStatusEffect(StatusEffects.{m["base"]})'
        hint = 'studyHint(' + args + ')'
        return m[0].replace(m['label'], label).replace(m['hint'], hint).replace(m['disabled'], hint)
    s = re.sub(
        r'if \(player\.(?:inte|wis) >= (?P<minimum>\d+) && !player\.hasStatusEffect\(StatusEffects\.(?P<flag>\w+)\)'
        r'(?: && player\.hasStatusEffect\(StatusEffects\.(?P<base>\w+)\))?\) EngineCore\.addButton\((?P<pos>\d+), '
        r'(?P<label>"[^"]+"), [^;\n]*?\.hint\((?P<hint>"Learn (?P<name>[^"]+) (?:spell|soulskill)\.")\);'
        r'\s*else EngineCore\.addButtonDisabled\((?P=pos), (?P=label), (?P<disabled>"[^"]+")', explain, s)
    # Keep each book's original curse-removal brackets, including the
    # higher intelligence thresholds in the grey book.
    stats = re.findall(r'if \(player\.(inte|wis) < (\d+)\)', s)
    powers = re.findall(r'player\.KnowledgeBonus\("(?:int|wis)", ([\d.]+)\)', s)
    preview = powers[-1]
    for (stat, limit), power in reversed(list(zip(stats, powers[:-1], strict=True))):
        preview = f'player.{stat} < {limit} ? {power} : ' + preview
    start = s.index('outputText(', s.index('override public function useItem()'))
    end = s.index('\n', start)
    s = s[:end] + '\n        outputText(readingText(' + preview + '));' + s[end:]
    return (s.replace('EngineCore.addButton(1, "Use",', 'EngineCore.addButton(1, "只研读",')
            .replace('EngineCore.addButton(14, "-2-",', 'EngineCore.addButton(14, "下一页",')
            .replace('EngineCore.addButton(0, "-1-",', 'EngineCore.addButton(0, "上一页",'))


def _teachers(c, addhan, lessons):
    # The status ID for Charge Weapon ends in "Charge", which is a
    # different action. Reuse the spell titles and schools from the books.
    town = c / 'classes/Scenes/Places/TelAdre'
    for name in ('Library', 'Dominika'):
        path = town / (name + '.as')
        s = path.read_text('utf-8-sig')
        start = s.index('var spells:Array = [')
        end = s.index('];', start) + 1
        data = s[s.index('[', start):end]
        if name == 'Library':
            data = re.sub(r'\[\d+, StatusEffects\.(Knows\w+)\]',
                          lambda m: m[0][:-1] + ', "' + lessons[m[1]][0] + '"]', data)
            s = s[:start] + 'var spells:Array = towerLessons()' + s[end:]
            anchor = 'private function studyInTA():void {'
            s = s.replace(anchor, '''private function towerLessons():Array {
    return ''' + data + r''';
}
public function towerHint():String {
    return quinnHere() ? "Quinn 在馆内。可以买法杖和封印魔典，18:00 后再来研读。"
                       : "现在可以研读藏书。想买装备，请在 06:00 至 17:59 找 Quinn。";
}
private function towerStudyHint():String {
    if (quinnHere()) return "Quinn 现在不让人用图书馆。18:00 至次日 05:59 可以研读。";
    var note:String = "研读 1 小时后回营。每次有 1/3 的机会找到魔法书，训练智力并尝试领悟一道法术。";
    note += "\n读到魔法书时，智力的" + Han.knowledgeHint(player,"int") + "。";
    for each (var lesson:Array in towerLessons()) {
        if (player.hasStatusEffect(lesson[1])) continue;
        note += "\n下一道：「" + Han.tr(lesson[2],"combat") + "」。研读后智力须达到 " + lesson[0] +
                "，当前为 " + Math.floor(player.inte) + "。";
        return note + "\n" + Han.tr(lesson[2],"study");
    }
    return note + "\n馆藏法术已全部掌握，仍可训练智力。";
}

''' + anchor)
            s = s.replace(',studyInTA);', ',studyInTA).hint(towerStudyHint());')
        else:
            # The second field is only used in the success message.
            def subject(m):
                title, book = lessons[m[1]]
                white = 'true' if book == 'WhiteBook' else 'false'
                return f'[StatusEffects.{m[1]}, {white}, "{title}"]'
            data = re.sub(r'\[StatusEffects\.(Knows\w+), (?:true|false)\]', subject, data)
            s = s[:start] + 'var spells:Array = ' + data + s[end:]
        s = re.sub(r'\(spell\[[01]\] as StatusEffectType\)\.id\.substr\(6\)', 'Han.tr(spell[2],"combat")', s)
        addhan(path, s)


def _reading(patch):
    patch('classes/Scenes/Places/TelAdre.as',
          (', library.visitZeMagesTower);', ', library.visitZeMagesTower).hint(library.towerHint());'))
    # dynStats on a positive primary stat lifts Drained. KnowledgeBonus
    # separately lifts Drained then Weakened and can raise the multiplier.
    cabin = [(', menuStudy);', ', menuStudy).hint("从书架上选一本书，花 1 小时研读。书可反复使用。");'),
             ('Han.scene("Libido--","Dungeons/YourCabin")',
              '"研读 1 小时。性欲受到耗竭，腐化降低，基础值各为 2 点。不会增加知识加成。"')]
    for key, stat, label in [('Toughness', 'tou', '体质'), ('Speed', 'spe', '速度'),
                             ('Intelligence', 'int', '智力'), ('Strength', 'str', '力量'),
                             ('Libido', 'lib', '性欲')]:
        extra = '同时增加欲望。' if stat == 'lib' else ''
        cabin.append((f'Han.scene("{key}++","Dungeons/YourCabin")',
                      f'"研读 1 小时，减轻{label}的耗竭与虚弱。{extra}\\n{label}的" + Han.knowledgeHint(player,"{stat}")'))
    patch('classes/Scenes/Dungeons/YourCabin.as', *cabin)
    patch('classes/Scenes/Areas/Forest/KitsuneScene.as',
          (', readKitsuneBooks);',
           ', readKitsuneBooks).hint("随机读到一种书，三种机会相同：增加智力和智慧的知识加成；降低腐化；或增加性欲的知识加成和欲望。");'))
    # Borrowing, reading together and taking the same book off the cabin
    # shelf have different effects. In particular, only the copy bought
    # for the cabin lets the reader choose a stat from the combat manual.
    loan = 'sharkgirlPronz, "", null, "Back", izmaFollowerMenu);'
    shared = 'stephenHawkingPorn, "", null, "Back", izmaFollowerMenu);'
    entry = 'public function IzmaCampBooks():void {'
    offers = []
    for fn, key in [('CombatManual', 'Combat Manual'), ('EtiquetteGuide', 'Etiquette Guide'), ('Porn', 'Porn')]:
        offers.append((f', buyBook{fn});',
                       f''', buyBook{fn}).hint(Han.keyHint("Izma's Book - {key}") + "\\n现有宝石：" + player.gems + " 颗。");'''))
    patch('classes/Scenes/NPCs/IzmaScene.as',
          (loan, loan + r'''
    button(0).hint("借阅一次 20 颗宝石。随机选中力量、体质、速度或智力，减轻该项耗竭与虚弱，提升知识倍率。");
    button(1).hint("借阅一次 25 颗宝石。降低腐化，基础值为 2 点。只有买回小屋读才会同时降低性欲。");
    button(2).hint("借阅一次 20 颗宝石。增加欲望，减轻性欲的耗竭与虚弱。\n性欲的" + Han.knowledgeHint(player,"lib"));'''),
          (shared, shared + r'''
    button(0).hint("随机选中力量、体质、速度或智力。减轻该项耗竭与虚弱，提升知识倍率。");
    button(1).hint("降低腐化，基础值为 2 点。不会降低性欲。");
    button(2).hint("增加欲望，减轻性欲的耗竭与虚弱。\n性欲的" + Han.knowledgeHint(player,"lib"));'''),
          (entry, '''public function sharedReadingHint():String {
    var hours:int = flags[kFLAGS.IZMA_TIME_TILL_NEW_BOOK_AVAILABLE];
    return hours > 0 ? "还要等 " + hours + " 小时才能一起读下一本。" : "一起读一本书，免费。每次选书后要等 11 小时才能再选。";
}
''' + entry),
          ('Han.scene("Engage in a book-reading session with Izma.","NPCs/IzmaScene")', 'sharedReadingHint()'),
          *offers)
    patch('classes/Scenes/NPCs/IzmaelScene.as',
          ('Han.scene("Ask Izmael if you can borrow his books.","NPCs/IzmaelScene")',
           'SceneLib.izmaScene.sharedReadingHint()'))


def _use_messages(s):
    # The base pass deliberately skips strings after an unmatched '['.
    # In these messages the bracket belongs to an indexed parser tag,
    # not an ActionScript subscript. Keep both ends and the numeric index.
    def fragment(m):
        value = m[0]
        if not value.startswith('"') or not re.search('[a-zA-Z]', value):
            return value
        line = s.rfind('\n', 0, m.start()) + 1
        before = s[line:m.start()].strip()
        if value.startswith('"]') and 'outputText(' in before and before.endswith('+'):
            return 'Han.tr('+value+',"item")'
        if before == '+' or (not before and s[:line].rstrip().endswith('+')):
            return 'Han.tr('+value+',"item")'
        return value

    s = lexer.sub(fragment, s)
    s = re.sub(r'Utils\.num2Text\((SS[12])\)', r'String(\1)', s)
    s = re.sub(r'\bnum2Text\((grown|player.balls - 1|Math.round\(player.hairLength\)|gain)\)', r'String(\1)', s)
    s = re.sub(r'num2Text2\((choice|k \+ 1|counter \+ 1)\)', r'("第"+(\1))', s)
    s = s.replace('Han.tr("  The change moves down to your ","item")', '"变化向下蔓延到"')
    s = s.replace(' + ("第"+(counter + 1))', ' + (counter + 1)')
    s = s.replace('Han.tr("...and y","item")', '"……而你的"')
    s = s.replace('outputText(Han.tr("our ","item") + ', 'outputText(')

    def display(m):
        # Limit these substitutions to text after outputText, not the same
        # member used in a dye ID, status check, or stored character value.
        text = m[0]
        # BodyMaterial.color can be "first and second", with an optional
        # rubber/latex prefix. A whole-string item lookup misses those.
        text = re.sub(r'(outputText\(\s*|\+\s*)((?:game\.)?player\.(?:hairColor|furColor|skinColor[12]?|coatColor|skin\.color2|eyes\.colour)|skinToBeChosen|color)(?=\s*[+)])',
                      r'\1Han.color(\2,false)', text)
        text = re.sub(r'(outputText\(\s*|\+\s*)((?:game\.)?player\.(?:skinDesc|weaponName)|itype\.longName|inkcolor|abyssalinkcolor|verb)(?=\s*[+)])',
                      r'\1Han.tr(\2,"item")', text)
        text = text.replace(' + " " + Han.tr(player.skinDesc,"item")', ' + "的" + Han.tr(player.skinDesc,"item")')
        text = re.sub(r'(\+\s*)Han\.tr\(("[.!?] *(?:\\n)+"),"item"\)', r'\1\2', text)
        text = re.sub(r'(\+\s*")([.!?]) *(?=(?:\\n)*"\))',
                      lambda m: m[1] + {'.': '。', '!': '！', '?': '？'}[m[2]], text)
        text = re.sub(r'(outputText\(\s*|\+\s*)((?:game\.)?player\.armorName)(?=\s*[+)])',
                      r'\1Han.armor(\2)', text)
        text = re.sub(r'(outputText\(\s*|\+\s*)(game\.player\.(?:\w+Descript|legs|skinFurScales))\(\)',
                      r'\1Han.phrase(\2)', text)
        text = re.sub(r'(outputText\(\s*|\+\s*)(game\.player\.\w+Descript)\((\d+)\)',
                      r'\1Han.phrase(\2,\3)', text)
        text = re.sub(r'(outputText\(\s*|\+\s*)((?:game\.)?player\.breastCup\([^()]+\))',
                      r'\1Han.tr(\2)', text)
        text = re.sub(r"""game\.monster\.(?:a|capitalA) \+ game\.monster\.short(?: \+ "'")?""",
                      'Han.enemy(game.monster,game.monster.short)', text)
        # Explosive pellets and the wingstick already name the target
        # immediately before the dodge. Elemental shots use a pronoun.
        if ' incredible speed allows ' in text:
            text = text.replace(' + game.monster.pronoun2 + ', ' + ')
        else:
            text = text.replace(' + game.monster.pronoun2 + ', ' + "对方" + ')
        if ' is hit with the ' in text:
            text = text.replace(' + "对方" + ". "', ' + "对方。"')
        return text

    s = re.sub(r'\boutputText\([^\n]*', display, s)
    return interpolate(s, None)


def _recovery_names(s, lib):
    # Several doses share their first sentence. Use the inventory's long
    # name for each callback, including the bottle versus single-pill forms.
    entries = re.findall(
        r'\bmk\("\w+",\s*"[^"]+",\s*("[^"]+"),[^\n]*?, m\.(\w*(?:gradesoulforcerecoverypill2?|arcaneregenconcotion))\);',
        lib)
    for title, method in entries:
        start = s.index('function ' + method + '(')
        pos = s.index('outputText(', start) + len('outputText(')
        s = s[:pos] + 'Han.tr(' + title + ',"item") + "：" + ' + s[pos:]
    return s


def _mutations(s, lib):
    s = _recovery_names(_use_messages(s), lib)
    s = s.replace('+(player.armor.name == "nothing" ? player.upperGarmentName : player.armor.name)+',
                  '+Han.tr(player.armor.name == "nothing" ? player.upperGarmentName : player.armor.name,"item")+')
    # Keep the raw selector strings in the sex and race checks.
    s = re.sub(r'(outputText\(\s*|\+\s*)(player\.(?:mf|clothedOrNakedLower)\("[^"]+"(?:, ?"[^"]+")?\))(?=\s*\+)',
               r'\1Han.tr(\2,"item")', s)
    s = s.replace(' + dryadDreams[rand(dryadDreams.length)] + ',
                  ' + Han.tr(dryadDreams[rand(dryadDreams.length)],"item") + ')
    s = s.replace('(player.hasPerk(PerkLib.Phylactery) ? "Phylactery":"chest") + " as your very soul begin shining.\\n\\n"',
                  r'(player.hasPerk(PerkLib.Phylactery) ? "命匣":"胸口") + "一同发光，连灵魂也亮了起来。\n\n"')
    s = re.sub(r'(\+\s*(?:\wapW|\w+graderestore[12]|\w*arcaneregen)\s*\+\s*)"\)"', r'\1"）"', s)
    # harv is the amount that fits, not the size of the pack.
    s = s.replace('outputText(Han.tr("You open the pack to find ","item") + harv + Han.tr(" demon bones inside.","item"));',
                  'outputText(player.hasPerk(PerkLib.JobHaruspex) ? "你拆开恶魔骨包，存入了 " + harv + " 根恶魔骨骼。"'
                  ' : "你拆开了恶魔骨包。你还不是占卜师，无法储存这些骨骼。");')
    # The original messages show the dose, even at full mana/soulforce.
    # Keep each call in place and report the controller's actual change.
    s = re.sub(r'pc\.SoulforceChange\(\w+graderestore[12]\);', r'var soulRestored:Number = \g<0>', s)
    s = re.sub(r'(\+\s*\w+graderestore[12]\s*\+\s*)"）"',
               r'\1"；实际恢复 " + Math.round(soulRestored * 100) / 100 + "）"', s)
    s = re.sub(r'pc\.ManaChange\(\w*arcaneregen\);',
               r'''var soulBeforePotion:Number = player.soulforce;
        var manaRestored:Number = \g<0>
        var soulRestored:Number = player.soulforce - soulBeforePotion;
        outputText("\\n实际恢复：法力 " + Math.round(manaRestored * 100) / 100 +
            (soulRestored > 0 ? "，魂力 " + Math.round(soulRestored * 100) / 100 : "") + "。");''', s)
    return s


def _body_feedback(c, addhan):
    p = c / 'classes/Character.as'
    s = p.read_text('utf-8-sig')
    start = s.index('public function modThickness(')
    end = s.index('public function hasBeard(', start)
    # Only the returned flavor text. Keep the empty-result checks and
    # the amount passed to modThickness and modTone unchanged.
    block = re.sub(r'return ("\\n\\n[^"]+") \+ strength \+ ("[^"]+");',
                   r'return Han.tr(\1) + strength + Han.tr(\2);', s[start:end])
    addhan(p, s[:start]+block+s[end:])


def _manuals(items):
    # Each entry points at its own use callback. Read the outer study gate
    # before the known check: a gated manual cannot refill SF if the reader
    # no longer has the prerequisite. Two manuals have no refill branch.
    lib = (items / 'ConsumableLib.as').read_text('utf-8-sig')
    actions = (items / 'Mutations.as').read_text('utf-8-sig')
    rows = re.findall(r'(?m)^[ \t]*public const \w+:\s*Consumable = mk\("(\w+)",[^\n]+?"This manual would teach [^"]+", m\.(\w+)\);', lib)
    cases = []
    for item_id, method in rows:
        start = actions.index('function ' + method + '(')
        code = actions[start:actions.index('public function ', start+1)]
        learned = re.search(r'player\.create(StatusEffect|Perk)\(([\w.]+),', code)
        known = f'player.has{learned[1]}({learned[2]})'
        gate = re.search(r'if \((player\.hasPerk\([^\n]+)\) \{', code[:learned.start()])
        recharge = re.search(r'pc\.SoulforceChange\((\d+)\)', code)
        cases.append(f'case "{item_id}": return manualResult({gate[1] if gate else "true"}, '
                     f'{known}, {recharge[1] if recharge else 0});')
    return '\n            '.join(cases)


def _food_preview(items, lib, actions, text):
    # These callbacks always reach the same meal, except for the three
    # metal bars (checked separately) and the two egg sizes. Other items
    # can transform the player or return early before the meal takes place.
    meals = set('''
        manUpBeer agilityElixir vixenTea coldFishSoup strawberryShortcake bigChocolateCake madmenKnowledge
        boxChocolate giantChocolateCupcake winterPudding frothyBeer isabellaMilk excelliaMilk useMarbleMilk neonPinkEgg
        godMead proMead zenjiHunt sheepMilk springWater eatEmberEgg fishFillet freshFish purityPeach
        hardBiscuits trailMix stomiidaeFillet calamariSteak coelacanthJerky
        softIronIngot lightBronzeBar ebonbloomAlloyIngot
        Ginseng HealingHerb MoonGrass SnakeFlower Ironweed BladeFerns AlrauneNectar
    '''.split())
    eggs = {'brownEgg', 'purpleEgg', 'pinkEgg', 'blueEgg', 'whiteEgg', 'blackRubberEgg'}
    doses = {}
    for item, method, large in re.findall(
            r'(?m)^\s*public const \w+:\s*Consumable\s*=\s*mk\s*\("([^"]+)",[^\n]+?\bm\.(\w+)(?:, (true|false))?', lib):
        if method not in meals and method not in eggs:
            continue
        start = actions.index('function ' + method + '(')
        end = actions.find('public function ', start + 1)
        body = actions[start:end] if end >= 0 else actions[start:]
        portions = re.findall(r'player\.refillHunger\((\d+)', body)
        dose = portions[1 if method in eggs and large == 'true' else 0]
        doses.setdefault((dose, body.count('player.slimeFeed();')), []).append(item)
    for kind in ('AkbalSaliva', 'Mint', 'ScholarsTea', 'VitalityTincture'):
        body = (items / 'Consumables' / (kind + '.as')).read_text('utf-8-sig')
        item = re.search(r'super\("([^"]+)"', body)[1]
        dose = re.search(r'player\.refillHunger\((\d+)', body)[1]
        doses.setdefault((dose, body.count('player.slimeFeed();')), []).append(item)
    # ElderStoreHut.itemsConsumed handles these two outside Mutations.
    doses.setdefault(('18', 0), []).append('AjidAji')
    doses.setdefault(('10', 0), []).append('D_Morad')
    cases = []
    for (dose, fluids), ids in doses.items():
        cases.extend('case "' + item + '":' for item in ids)
        cases.append(f'    return mealResult({dose}, {fluids});')
    text = text.replace('// FOOD_PORTIONS', '\n            '.join(cases))

    # Read only the overeating allowance. Reaching it retains the extra
    # hunger points; crossing it resets hunger to max and can add weight.
    player = (items.parent / 'Player.as').read_text('utf-8-sig')
    start = player.index('var overeatingLimit:int', player.index('public function refillHunger('))
    end = player.index('hunger += amnt;', start)
    rules = re.sub(r'/\*.*?\*/', '', player[start:end], flags=re.S)
    rules = re.sub(r'\b(hasPerk|perkv1|maxHunger|postConsumptionMlt)\(', r'player.\1(', rules)
    rules = '\n        '.join(line.strip() for line in rules.splitlines() if line.strip())
    return text.replace('// OVEREATING_ALLOWANCE', rules)


def _recovery(items):
    text = Path(__file__).with_name('RecoveryText.asinc').read_text('utf-8')
    controller = (items.parent / 'PlayerController.as').read_text('utf-8-sig')
    start = controller.index('if (player.hasPerk(PerkLib.HistoryHealer)')
    end = controller.index('var maximus:Number', start)
    healing = controller[start:end].strip().replace('changeNum', 'amount')
    text = text.replace('// HEALER_BONUSES', 'var healingFromHealer:Number = 1;\n        ' + healing)
    actions = (items / 'Mutations.as').read_text('utf-8-sig')
    lib = (items / 'ConsumableLib.as').read_text('utf-8-sig')
    rows = re.findall(r'(?m)^[ \t]*public const \w+:\s*Consumable = mk\("(\w+)",[^\n]+?, m\.(\w*(?:gradesoulforcerecoverypill2?|arcaneregenconcotion))\b', lib)
    cases = []
    for item_id, method in rows:
        start = actions.index('function ' + method + '(')
        code = actions[start:actions.index('public function ', start+1)]
        amount = re.search(r'var \w+:Number = ([^;]+);', code)[1]
        hunger = re.search(r'player\.refillGargoyleHunger\((\d+)\)', code)
        result = f'soulPillHint({amount}, {hunger[1]})' if hunger else f'manaPotionHint({amount})'
        cases.append(f'case "{item_id}": return {result};')
    text = _food_preview(items, lib, actions, text)
    return text.replace('// POTION_STRENGTHS', '\n            '.join(cases))


def _consumable_details(items, patch):
    # Resolve lengths at display time: changing the unit preference does not
    # reconstruct the pre-existing items in a character's backpack.
    patch('classes/Items/Consumable.as',
          ('import classes.EngineCore;', '''import classes.EngineCore;
import classes.Measurements;
import classes.GlobalFlags.kFLAGS;
import classes.PerkLib;
import classes.StatusEffects;
import classes.IMutations.IMutationsLib;
import classes.Races;'''),
          ('protected function get player():Player',
           Path(__file__).with_name('StudyText.asinc').read_text('utf-8').replace('// MANUALS', _manuals(items))
           + '\n' + _recovery(items) + '\n        protected function get player():Player'),
          ('var desc:String = Han.tr(_description,"item");',
           r'''return describeConsumable(Han.tr(_description,"item"));
        }

        protected function describeConsumable(desc:String):String {
            desc += Han.useHint(id) + manualState() + recoveryHint();
            if (id in SceneLib.crafting.statPillCrafting.ValidIngredients2)
                desc += SceneLib.crafting.statRecipeHint(this);
            if (id == "FoxJewl" || id == "MystJwl" || id == "RubyCry" || id == "DesertB")
                desc += "\n" + SceneLib.kitsuneScene.tailItemHint(id);
            if (id == "BChCake" || id == "StraSCa") {
                var growing:Boolean = id == "BChCake";
                var change:String = CoC.instance.settings.useMetrics == 1 ? "2.54～7.62 厘米" : "1～3 英寸";
                desc += "\n<b>用途：</b>吃下后身高" + (growing ? "增加 " : "减少 ") + change
                     + (growing ? "，最高长到 " : "，最低缩到 ") + Measurements.footInchOrMetres(growing ? 132 : 42)
                     + "。基础充饥 10 点。";
                if (growing ? player.tallness >= 132 : player.tallness <= 42)
                    desc += "当前身高不会改变，点心仍会消耗。";
            }
            desc += mealHint();'''),
          (r'desc += Han.tr("\nBase value: ","item") + String(value);',
           r'''if (isRefinable) desc += "\n" + SceneLib.crafting.ingredientHint(this);
            desc += Han.tr("\nBase value: ","item") + String(value);'''))
    # Reuse the discovery rule from the alembic. An unseen ingredient can
    # advertise its use without disclosing unknown reagents or recipe keys.
    anchor = 'public function isReagentKnown(itemId:String, reagentType:int, reagentKey:*):Boolean {'
    patch('classes/Scenes/Crafting.as',
          (anchor, '''public function canNameReagent(item:Consumable, ar:AlchemyReagent):Boolean {
            return debug || hasRecipeBook() || isReagentKnown(item.id, ar.type, ar.key());
        }

        // Do not reveal recipes until the furnace would display them.
        public function statRecipeHint(item:Consumable):String {
            if (!hasRecipeBook()) return "也可与稀释灵髓和残渣一起炼制属性丹。";
            for each (var recipe:Array in statPillCrafting.PillRecipes) {
                if (recipe[1] != item) continue;
                var stat:String = Han.tr(AlchemyLib.Residues[recipe[2]].name, "item");
                return "\\n<b>配方：</b>" + Han.tr(recipe[0].shortName, "item") + " + " +
                    Han.tr(item.shortName, "item") + " + " + stat + "残渣 → " + stat + "属性丹（各 1 份）。";
            }
            return "";
        }

        public function ingredientHint(item:Consumable):String {
            var found:Array = [];
            if (alembicLevel > 0) {
                for each (var ar:AlchemyReagent in item.getAllRefineReagents()) {
                    if (canNameReagent(item, ar) && found.indexOf(ar.displayName()) == -1) found.push(ar.displayName());
                }
            }
            return found.length ? "可提取（已知）：" + found.join("、") : "可用蒸馏器提取炼金材料。";
        }

        ''' + anchor))
    patch('classes/Scenes/Crafting/AlchemyExtraction.as',
          ('debug || SceneLib.crafting.hasRecipeBook() || SceneLib.crafting.isReagentKnown(alembicItem.id, ar.type, ar.key())',
           'SceneLib.crafting.canNameReagent(alembicItem, ar)'))


def apply(c, patch, addhan):
    items = c / 'classes/Items'
    _consumable_details(items, patch)
    _body_feedback(c, addhan)
    # The pronoun is selected after its neighbours have been translated.
    # The item getter and the use message choose different grammatical cases.
    patch('classes/Items/Consumables/EmberTF.as',
          ('SceneLib.emberScene.emberMF("him", "her")) + "; "',
           'SceneLib.emberScene.emberMF("他", "她")) + "；"'))
    m = items / 'Mutations.as'
    addhan(m, _mutations(m.read_text('utf-8-sig'), (items / 'ConsumableLib.as').read_text('utf-8-sig')))
    lessons = {}
    for path in (items / 'Consumables').glob('*.as'):
        if path.stem == "EmberTF":
            continue
        source = path.read_text('utf-8-sig')
        s = _use_messages(source)
        if path.stem == 'PotentVenom':
            # The Chinese of "our sheath..." already starts with 你的.
            s = s.replace('outputText(Han.tr("Y","item"))', 'outputText("")')
            s = s.replace('outputText(Han.tr("y","item"))', 'outputText("")')
        elif path.stem in ('WhiteBook', 'BlackBook', 'GreyBook', 'RedManuscript', 'CrimsonJade'):
            s = _book(s, path.stem, lessons)
        elif path.stem == 'BodyLotion':
            s = _lotion(s)
        elif path.stem in ('DeBimbo', 'MindUp'):
            # These getters bypass super.description on both branches.
            start = s.index('override public function get description()')
            end = s.index('override public function canUse()', start)
            text = s[start:end].replace(',"item");', ',"item") + Han.useHint(id);')
            s = s[:start]+text+s[end:]
        elif path.stem == 'OnikiriSake':
            label = r'desc += Han.tr("\n\nType: Consumable ","item");'
            s = s.replace(label, 'desc += Han.useHint(id);\n\t\t' + label)
        elif path.stem in ('LubeSpray', 'ShimmeringSponge'):
            # The inherited flavor text defaults to the long name, which
            # would otherwise be printed between the story and the use note.
            s = s.replace('return desc + super.description;', 'return describeConsumable(desc);')
            if path.stem == 'LubeSpray':
                s = s.replace('Han.tr("even more","item")', '"更多的"')
        elif path.stem == 'ElementalPearl':
            s = _pearl(s)
        elif path.stem == 'Lethite':
            s = re.sub(r'Utils\.capitalizeFirstLetter\(longName\) \+ ("\.[^"]+")',
                       r'Han.tr(longName,"item") + Han.tr(\1,"item")', s)
            s = s.replace('super(id, shortName, longName, value, descr);',
              r'''descr += "\n<b>用途：</b>拥有「噬魂者」「无魂」或「命匣」时，基础回复 "+demonGains+" 点恶魔能量。命匣使回复减半，魂晶鉴赏家使回复翻倍。"
                + "\n若无上述特质，但有「灵魂饥渴」：获得 "+hollowGains+" 点灵魂点数。";
            super(id, shortName, longName, value, descr);''')
            s = s.replace('" (+"+gains+', '"（+"+gains+')
        elif path.stem == 'KitsuneGift':
            s = s.replace('Utils.num2Text(gems)', 'String(gems)')
        elif path.stem == 'HairDye':
            s = s.replace('"), secondary ("', '"）、副色（"').replace('"), or both?"', '"），还是两种都染？"')
            s = s.replace('Han.color(player.bodyMaterialColor(type)) + " " + name + "。"',
                          'Han.color(player.bodyMaterialColor(type)).replace(/的$/, "") + "的" + name + "。"')
            s = re.sub(r'outputText\(Han\.tr\("You\'ll need "[^\n;]+;', 'outputText(hint);', s)
            s = s.replace('Han.color(bm.color)+Han.tr(bm.name)+"！"',
                          'Han.color(bm.color).replace(/的$/, "")+"的"+Han.tr(bm.name)+"！"')
        elif path.stem == 'SageMedicine':
            s = s.replace('outputText(item.longName +', 'outputText(Han.tr(item.longName,"item") +')
        elif path.stem in ('GroPlus', 'Reducto'):
            # Place the body part after the complete, indexed [cock n] tag.
            s = re.sub(r' \+ part \+ Han\.tr\(" of your \[cock ","item"\) \+ \(dick \+ 1\) \+ Han\.tr\(("\][^"]+"),"item"\)',
                       r' + "你的[cock " + (dick + 1) + "]的" + Han.tr(part,"item") + Han.tr(\1,"item").substr(1)', s)
        if path.stem in ('HairDye', 'EyeDye', 'SkinOil'):
            # Match the names on the palette, including distinct swatches
            # whose English names used to share a single item translation.
            s = re.sub(r'Han\.tr\((_color|bm\.color[12]),"item"\)', r'Han.color(\1,false)', s)
        if s != source:
            addhan(path, s)

    _teachers(c, addhan, lessons)
    _reading(patch)

    # SimpleUseable.canUse returns false; the wand overrides it and
    # catalyst crystals are ordinary Useables that actually get consumed.
    patch('classes/Items/Useable.as',
          ('import classes.Scenes.SceneLib;', '''import classes.Scenes.SceneLib;
import classes.Items.Other.SimpleUseable;
import classes.Items.Alchemy.AlembicCatalyst;'''),
          ('var desc:String = Han.tr(_description,"item");',
           r'''var desc:String = Han.tr(_description,"item") + Han.useHint(id);
            if (this is SimpleUseable && id != "DbgWand")
                desc += "\n在背包中查看不会消耗物品。";
            if (this is AlembicCatalyst && SceneLib.crafting.hasCatalystSet())
                desc += "\n<b>已有套装。再次使用会消耗晶体，不会强化套装。</b>";'''))
    patch('classes/Items/Other/SimpleUseable.as',
          ('outputText(canUseText);', 'outputText(Han.tr(canUseText,"item") + Han.useHint(id));'))
