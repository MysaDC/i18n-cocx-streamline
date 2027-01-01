"""Localize transformation messages, body memories and ascension."""
import re

from index import lexer


# Transformation descriptions often continue on the next line or split
# a tag like "[cock " + index + "] changes ...". Translate each remaining
# text operand, but never a condition, a stored .desc or a body-type ID.
_DESCRIPTION = re.compile(lexer.pattern + r'''
    |(?P<start>(?<!\.)\bdesc\s*(?::\s*String\s*)?\+?=(?!=))
    |(?P<color>\b(?:color|options\.color2|player\.(?:hair|fur|scale|coat|chitin)Color[12]?)\b)
    |(?P<noun>\b(?:player\.skinDesc|player\.wings\.desc|word1)\b)
    |(?P<fn>\b(?:player\.)?(?:skin\.describe|skinFurScales|breastCup|breastSize|
        (?:cock|allBreasts|hair|nipple|breast)Descript|multiCockDescriptLight))
        \((?P<args>(?:[\w.\x20+\-]|\(\))*)\)
    |[;{}]''', re.X)


def _operand(m):
    if m['color']:
        return 'Han.color(' + m[0] + ',false)'
    if m['noun']:
        # SkinChangeColor asks for the material alone on an uncoated body.
        # A bare adjective such as "transparent" is not a noun in Chinese.
        if m[0] == 'player.skinDesc':
            return 'Han.phrase(player.skin.describe,"base",true,true)'
        return ('Han.wings(' if m[0] == 'player.wings.desc' else 'Han.tr(') + m[0] + ')'
    if m['fn']:
        args = ', ' + m['args'] if m['args'] else ''
        return 'Han.phrase(' + m['fn'] + args + ')'


def _narration(s, lookup='Han.tr'):
    start = None
    out = []
    pos = 0
    for match in _DESCRIPTION.finditer(s):
        value = match[0]
        if match['start']:
            start = match.end()
        elif value in (';', '{', '}'):
            start = None
        elif start is not None:
            before = s[start:match.start()].strip()
            direct = not before or before.endswith('+')
            replacement = None
            if value[0] in '"\'' and re.search('[A-Za-z]{2}', value):
                # Both choices are narration, including a garment-specific
                # phrase which is further concatenated before the call.
                choice = re.search(r'player\.(?:mf|clothedOrNakedLower)\((?:"[^"]*",\s*)?$', before)
                if direct or (lookup == 'Han.tr' and (choice or before.endswith(('?', ':')))):
                    replacement = lookup + '(' + value + ')'
            elif direct and lookup == 'Han.tr':
                replacement = _operand(match)
            if not replacement:
                continue
            out.extend((s[pos:match.start()], replacement))
            pos = match.end()
    return ''.join(out) + s[pos:]


def _skin_text(text):
    # desc is composed before growCoat/setBaseOnly, but tags are parsed
    # afterwards. Capture the old covering only where the prose describes
    # what is disappearing. The rest of the tags should see the new form.
    text = text.replace('Han.tr(" to ") + Han.color(color,false)', '"变成" + Han.color(color,false)')
    for material in ('fur', 'scale'):
        tag = f'[{material} color]'
        end = f'from {tag} to ")'
        text = text.replace(end, end + f'.replace("{tag}", Han.color(player.{material}Color,false))')
    # String.replace changes the first occurrence only: the second color
    # in the same sentence is the shade of the scales that remain.
    text = re.sub(r'Han\.tr\("(?:Sections of your|Your) \[scales color\][^"\n]+"\)',
                  lambda m: m[0] + '.replace("[scales color]", Han.color(player.scaleColor,false))', text)
    text = re.sub(r'Han\.tr\("You suddenly start sweating [^"\n]*\[skin\.type\][^"\n]*"\)',
                  lambda m: m[0] + '.replace("[skin.type]", "毛发")', text)
    text = re.sub(r'Han\.tr\("Your \[skin\] burns,[^"\n]+"\)',
                  lambda m: m[0] + '.split("[skin]").join(Han.phrase(player.skin.describe))', text)
    text = re.sub(r'Han\.tr\("Thick bark,[^"\n]+"\)',
                  lambda m: m[0] + '.replace("[skin color]", "[skin base.color]")', text)
    return text


def _changes(c, addhan):
    # The limb count is already present in the [legs] tag of a taur.
    folder = c / 'classes/Transformations/Transformations'
    for path in folder.glob('*Transformations.as'):
        old = path.read_text('utf-8-sig')
        text = old.replace('+adj+" "+color+', '+(color == "sable" ? "泛灰的浅沙色" : "奶白色")+')
        text = text.replace('player.mf("Oni", "Onna")', 'player.mf("鬼", "女鬼")')
        text = _narration(text)
        text = text.replace('Han.color(player.hairColor,false) + ".";', 'Han.color(player.hairColor,false) + "。";')
        text = text.replace('+(cock+1)+"]. " +', '+(cock+1)+"]。" +')
        text = text.replace('num2Text2(cock+1)', '"第 " + (cock + 1) + " 根"')
        text = text.replace('Utils.num2Text(player.legCount) + Han.tr(" [feet]',
                            'player.legCount + " 只" + Han.tr(" [feet]')
        text = text.replace('Utils.num2Text(player.legCount) + Han.tr(" [legs]', 'Han.tr(" [legs]')
        text = text.replace('Utils.num2Text(tailCount) + "!"', 'tailCount + " 条！"')
        text = re.sub(r'\b(?:Utils\.)?num2Text\((newTails|tailCount|player\.tailCount|player\.balls|player\.bRows\(\) \+ 1|player\.totalNipples\(\))\)',
                      r'String(\1)', text)
        if path.stem == 'CockTransformations':
            # Barometz builds a five-part description but never outputs it.
            # The item clears the old parts first; metamorphosis may instead
            # run into createCock's limit. Only report what actually grew.
            place = text.index('player.createCock(12, 1.6, CockTypesEnum.BAROMETZ);')
            end = text.index('transformations.UnlockCocks();', place)
            text = (text[:place] + 'var before:int = player.cockTotal();\n                    ' +
                    text[place:end] + r'''if (doOutput) {
                        var added:int = player.cockTotal() - before;
                        if (added == 5) outputText(desc);
                        else if (added == 0) outputText("[pg]已达到 10 根的上限，这次化形没能长出新的部位。");
                        else outputText("[pg]你长出了 1 根植物羊阴茎" +
                            (added > 1 ? "和 " + (added - 1) + " 根触手" : "") +
                            "。数量已达到 10 根的上限。");
                    }
                    ''' + text[end:])
        if path.stem == 'TailTransformations':
            # Fox, cinder fox and world tree share the same split/merge
            # phrases. The standalone dictionary entry for "both" is 两者.
            text = text.replace('(player.tailCount == 2 ? Han.tr("both") : Han.tr("all")) + Han.tr(" your tails")',
                                '(player.tailCount == 2 ? "两条尾巴" : "所有尾巴")')
        if path.stem == 'RaceTransformations':
            text = text.replace('+ name + "</b>', '+ Han.tr(name,"raceui") + "</b>')
        if path.stem == 'SkinTransformations':
            text = _skin_text(text)
        if path.stem == 'RearBodyTransformations':
            text = text.replace('import classes.BodyParts.*;', 'import classes.BodyData;\nimport classes.BodyParts.*;')
            text = text.replace('rear.name + " " + (rear.plural ? Han.tr("are") : Han.tr("is"))',
                                'BodyData.bodyPartTitle(rear)')
        if old != text:
            addhan(path, text)
    path = c / 'classes/BodyParts/Face.as'
    addhan(path, _narration(path.read_text('utf-8-sig'), 'Han.describe'))


# Memories use their own enum numbering. Join by symbolic part type, never
# by the numeric value, the localized button text or the shared save ID.
_PARTS = {
    'Antennae': ('antenna', {}),
    'Arms': ('arm', {'PLANT_2': 'PLANT2', 'ARIGEAN': 'ARMORED_FOREARMS'}),
    'Ears': ('ear', {'DRACONIC': 'DRAGON'}),
    'Eyes': ('eye', {}),
    'Face': ('face', {'ELF_FACE': 'ELF', 'RACCOONMASK': 'RACCOON_MASK', 'SPIDER': 'SPIDER_FANGS',
                      'WOLF_FACE': 'WOLF', 'YETI': 'YETI_FANGS', 'WERESPIDER': 'WERESPIDER_FANGS'}),
    'Gills': ('gill', {}),
    'Hair': ('hair', {'ELF': 'SILKEN', 'WIND': 'WINDSWEPT'}),
    'Horns': ('horn', {'ANTLER': 'ANTLERS', 'DRACONIC_X4': 'DRACONIC_X4_12_INCH_LONG',
                       'GHOSTLY_WISP': 'GHOSTLY_WISPS', 'JIANGSHI_SPELL_TAG': 'SPELL_TAG'}),
    'LowerBody': ('leg', {'ALRAUNE': 'PLANT_FLOWER', 'ARIGEAN': 'ARMORED_LEGS'}),
    'RearBody': ('rear', {'YETI': 'YETI_FUR'}),
    'Skin': ('skin', {}),
    'SkinPattern': ('pattern', {
        'MAGICAL': 'MAGICAL_TATTOO', 'PATTERN_VENOMOUS_MARKINGS': 'VENOMOUS_MARKINGS',
        'BATTLE': 'BATTLE_TATTOO', 'LIGHTNING_SHAPED': 'LIGHTNING_SHAPED_TATTOO',
        'SCAR_SHAPED': 'SCAR_SHAPED_TATTOO', 'SHARK_STRIPES': 'TIGER_STRIPES',
        'BLACK_WHITE_VEINS': 'WHITE_BLACK_VEINS', 'GLYPH': 'GLYPH_TATTOO',
        'BIOLUMINESCENCE': 'PATTERN_BIOLUMINESCENCE', 'RUNIC': 'RUNIC_TATTOO',
        'DEMONIC_PLEASURE_RUNE': 'PATTERN_DEMONIC_PLEASURE_RUNE',
        'ICEHEART': 'ICEHEART_TATOO', 'CHAMELEON_TATTOO': 'PATTERN_CHAMELEON'
    }),
    'Tail': ('tail', {'MANTICORE': 'MANTICORE_PUSSYTAIL', 'MOTH': 'MOTH_ABDOMEN', 'TWINKASKA': 'TWINKASHA'}),
    'Tongue': ('tongue', {}),
    'Wings': ('wing', {'DEMONIC_TINY': 'BAT_LIKE_TINY', 'DEMONIC_LARGE': 'BAT_LIKE_LARGE',
                       'YGGDRASIL_HUGE_X4': 'YGGDRASIL_HUGE_2', 'YGGDRASIL_HUGE_X6': 'YGGDRASIL_HUGE_3',
                       'YGGDRASIL_HUGE_X8': 'YGGDRASIL_HUGE_4'})
}


def _part_keys(c):
    # Add a display-only key to the static option record. Neither the
    # transformation nor its cost callback runs to obtain the name.
    entry = re.compile(r'(?m)^[ \t]*EnumValue\.add\(\s*Memories,\s*(\w+),\s*"\w+",\s*\{')
    for group, (prefix, aliases) in _PARTS.items():
        path = c / 'classes/GeneticMemories' / (group + 'Mem.as')
        def insert(match):
            key = prefix + '.' + aliases.get(match[1], match[1])
            return match[0] + ' zhPart: "' + key + '",'
        path.write_text(entry.sub(insert, path.read_text('utf-8-sig')), encoding='utf-8')


_COST = r'''public static function memoryLabel(mem:*, brief:Boolean = true):String {
            if (mem.zhPart) {
                var text:String = Han.tr(mem.zhPart, "bodyedit");
                if (text != mem.zhPart) return text;
            }
            if (mem.list == RaceMem.Memories) return Han.tr(mem.name, "raceui");
            // Use the same count phrasing in the picker and the unlock
            // message. The English titles are codes or ambiguous short forms.
            if (mem.list == CockCountMem.Memories || mem.list == VaginaCountMem.Memories ||
                mem.list == BallsMem.Memories || mem.list == BreastMem.Memories)
                return Han.tr(mem.name);
            return Han.tr(brief ? (mem.title || "") : (mem.name || mem.id));
        }

        public static function prerequisiteLabel(mem:*):String {
            for each (var other:* in mem.list) {
                if (other && other.id == mem.permReq) return memoryLabel(other);
            }
            return Han.tr(mem.permReq);
        }

        private function memoryHint(mem:*, cost:int, coverage:Boolean, blocked:Boolean):String {
            // doMetamorphSkin always spends soulforce. Only doMetamorph uses
            // the mana alternative; its charge is rounded to a whole number.
            var useMana:Boolean = !coverage && player.hasPerk(PerkLib.Soulless);
            var unit:String = useMana ? "法力" : "魂力";
            var amount:int = useMana ? Math.round(player.maxMana() / 10) : cost;
            var balance:Number = useMana ? player.mana : player.soulforce;
            var s:String = "消耗 " + amount + " 点" + unit + "，现有 " + balance + " 点。";
            if (amount > balance) s += "还差 " + (amount - balance) + " 点。";
            else if (blocked && useMana) s += "当前法力不足上限的 10%，无法化形。";
            if (coverage && player.hasPerk(PerkLib.Soulless)) s += "\n调整皮肤覆盖度仍消耗魂力，不能用法力代付。";
            if (!blocked && amount > balance) s += "\n虽然可以选择，实际扣除的" + unit + "会超过现有储量。";
            if (mem.info) s += "\n\n" + Han.tr(mem.info);
            return s;
        }

        '''


def _memory_menu(c, addhan):
    path = c / 'classes/Scenes/Metamorph.as'
    s = path.read_text('utf-8-sig')
    a = s.index('private function accessCompleteMenu(')
    b = s.index('private function openPaginatedMenu ', a)
    # Build the preview with the same localized descriptors as Appearance.
    # Never translate a form ID, the input to a lookup or the mutation itself.
    preview = re.sub(r'\b(\w+\.get(?:Skin(?:Pattern)?)?AppearanceDescription)\(player\)',
                     r'Han.phrase(\1,player)', s[a:b])
    preview = re.sub(r'(CoC\.instance\.playerAppearance\.describe\w+)\((\w*)\)',
                     lambda m: 'Han.phrase(' + m[1] + (',' + m[2] if m[2] else '') + ')', preview)
    preview = re.sub(r'\.hint\( player\.(cockDescript|vaginaDescript)\(i\)\)',
                     r'.hint(Han.phrase(player.\1,i))', preview)
    preview = preview.replace('"Cock "+(i+1)', '"阴茎 "+(i+1)').replace('"Vagina "+(i+1)', '"阴道 "+(i+1)')
    for part, count in [('Cock', 'totCock'), ('Vagina', 'totVag')]:
        preview = preview.replace(f'"You need to get a {part.lower()} first"',
                                  f'"尚未解锁基因记忆「" + memoryLabel({part}CountMem.Memories[{count}]) + "」。"')
    s = s[:a] + preview + _COST + s[b:]
    s = s.replace('genMem.id.split(" Skin")[0]', 'memoryLabel(genMem)')
    s = s.replace('genMem.title || ""', 'memoryLabel(genMem)')
    s = s.replace('Han.tr(genMem.name || genMem.id)', 'memoryLabel(genMem, false)')
    s = s.replace('+ genMem.unlockText +', '+ Han.tr(genMem.unlockText) +')
    s = s.replace(':genMem.hint));', ':Han.tr(genMem.hint)));')
    s = s.replace('"You haven\'t unlocked this metamorphosis yet!" + (genMem.lockedInfo ? "\\n\\n" + genMem.lockedInfo : "")',
                  r'''"尚未解锁这种化形。" + (genMem.lockedInfo ? "\n\n" + Han.tr(genMem.lockedInfo) : "")''')
    for old, label in [('Low', '局部覆盖'), ('Medium', '混合覆盖'), ('High', '全身不含脸'), ('Complete', '全身含脸')]:
        s = s.replace('name: "' + old + '",', 'name: "' + label + '",')

    def cost(m):
        prefix = m[1]
        coverage = 'coverage.name' in prefix
        disabled = 'addButtonDisabled' in prefix
        return prefix + 'memoryHint(genMem, cost, ' + str(coverage).lower() + ', ' + str(disabled).lower() + '));'

    s = re.sub(r'(?m)^([^\n]*\baddButton(?:Disabled)?\(currentButton[^\n]*?)"Cost: " \+ cost \+ " SF[^\n]*\);', cost, s)
    # Height and hair changes are stored as inches. Display the change in
    # the selected system, and report the resulting value after the cap.
    pattern = (r'if \(player.soulforce >= (?P<charge>\d+)\) addButton\((?P<pos>\d+), "(?P<field>Height|Hair) '
               r'(?P<sign>[+-])(?P<size>[12])", (?P<callback>metamorph\w+)\);\s*else addButtonDisabled\([^\n]+;')
    def label(m):
        field = '身高' if m['field'] == 'Height' else '发长'
        title = f'''"{field}{m['sign']}" + Han.units(Measurements.inchesOrCentimetres({m['size']}, 2))'''
        charge = m['charge']
        return (f'''if (player.soulforce >= {charge}) addButton({m['pos']}, {title}, {m['callback']}).hint("消耗 {charge} 点魂力。");\n'''
                f'''            else addButtonDisabled({m['pos']}, {title}, "魂力不足，需要 {charge} 点。");''')
    s = re.sub(pattern, label, s)
    def result(m):
        body = re.sub(r'\s*outputText\(Han\.tr\("[^\n]*?"\)\);', '', m[0])
        line = ('"你现在的身高是 " + Measurements.footInchOrMetres(player.tallness)'
                if m[1] == 'Height' else '"你现在的发长是 " + Han.units(Measurements.inchesOrCentimetres(player.hairLength))')
        return body.replace('doNext(', 'outputText(' + line + ' + "。");\n            doNext(')
    s = re.sub(r'private function metamorph(Height|Hair)[12][UD]\(\):void \{[^}]+}', result, s)
    addhan(path, s)


def _rare_perk_descriptions(c, addhan):
    # The v3 desc overrides read the owned rank, or return a single period
    # when called without a PerkClass. Use the supplied rank for both a
    # detached menu preview and the real entry on the character sheet.
    descriptions = {
        'AscensionOrganMutationX':
            '"每个器官可多容纳 " + rank + " 项突变，适应类可多容纳 " + (2 * rank) + " 项。"',
        'AscensionBuildPrestigeX':
            '"进阶职业名额 +" + rank + "。各职业的就职条件不变。"',
        'AscensionAdvancedTrainingX':
            '"升级时，基础属性点 +" + (4 * rank) + "。低等级的额外倍率在此基础上计算。"',
        'AscensionOneRaceToRuleThemX':
            '"角色每升一级，六项主要属性的倍率各增加 " + (2 * rank) + "%。种族典范的技能威力倍率 +" + (25 * rank) + "%。"',
        'AscensionHerosBirthrightX':
            'rank >= 6 ? "穿戴传说装备不再有等级要求。" : "传说装备的基础等级要求从 54 级降至 " + (54 - 9 * rank) + " 级。"',
        # genMemPatch recreates the capacity from the base rank each time
        # the ascension menu opens, without the Ex multiplier.
        'AscensionTrancendentGenMemX':
            '"解锁「永久化形」。返回飞升菜单后，最多可永久保留 " + (15 * rank * (rank + 1) / 2) + " 项化形。"',
        'AscensionTrancendentGenMemExX':
            '"扩展倍率为 " + (rank + 1) + " 倍。注意：返回飞升菜单时，永久化形上限会按基础阶位重算，不计此倍率。"',
    }
    for name, effect in descriptions.items():
        path = c / 'classes/Perks' / (name + '.as')
        s = path.read_text('utf-8-sig')
        start = s.index('{', s.index('override public function desc('))
        end = s.index('override public function name(', start)
        s = (s[:start] + '{\n        var rank:int = params ? int(params.value1) : 1;\n'
             '        return ' + effect + ';\n    }\n\n    ' + s[end:])
        addhan(path, s)


def _ascension(c, patch, addhan):
    path = c / 'classes/CharCreation.as'
    s = path.read_text('utf-8-sig')
    s = s.replace('genMem.title || ""', 'Metamorph.memoryLabel(genMem)')
    s = s.replace("You already permanentized this metamorphosis!", "已永久保留这种化形。")
    s = s.replace("You can't permanentize a metamorphosis you didn't unlock!", "先解锁这种化形，才能永久保留。")
    s = s.replace('"You have permed <b>"+player.statusEffectv2(StatusEffects.TranscendentalGeneticMemory)',
                  '"已永久保留 <b>"+player.statusEffectv2(StatusEffects.TranscendentalGeneticMemory)')
    s = s.replace('"</b> from TranscendentalGeneticMemory tier "', '"</b> 项化形。超凡基因记忆阶位："')
    s = s.replace('Spend Ascension Perk Points to make certain Metamorphs permanent.',
                  '花费飞升特质点，让已解锁的化形在后续周目中永久保留。')
    # The locked button contains both sentences in a single literal. Once
    # the first is translated, the English key for the pair no longer matches.
    s = s.replace('In order to be able to select Metamorphs to make permanent, you need to buy Transcendental Genetic Memory from Rare Perks 2 first!',
                  '先在「稀有特质(2)」中购买「超凡基因记忆」，即可选择要永久保留的化形。')
    s = s.replace('You already bought the maximum amount of Permanent Metamorphs allowed by your stage of Transcedental Genetic Memory!',
                  '已达到当前阶位的永久化形上限。')
    s = s.replace(' + title +Han.tr("</u></font>', ' + Han.tr(title) +Han.tr("</u></font>')
    s = s.replace(r'''"Cost: " + (genMem.permCost || 5) + " Ascension Perk Points" + (genMem.permInfo ? "\n\n" + genMem.permInfo : "")''',
                  r'''"永久保留需 " + (genMem.permCost || 5) + " 点飞升特质点。" + (genMem.permInfo ? "\n\n" + Han.tr(genMem.permInfo) : "")''')
    s = s.replace(r'''"Cost: " + (genMem.permCost || 5) + " Ascension Perk Points\n\n<b>Requirement</b>: Permanentize " + genMem.permReq''',
                  r'''"永久保留需 " + (genMem.permCost || 5) + " 点飞升特质点。\n还须先永久保留「" + Metamorph.prerequisiteLabel(genMem) + "」。"''')
    s = s.replace('''"Cost: " + (genMem.permCost || 5) + " Ascension Perk Points (You don't have enough Ascension Perk Points to permanentize this metamorphosis!)"''',
                  '''"飞升特质点不足。永久保留需 " + (genMem.permCost || 5) + " 点，现有 " + player.ascensionPerkPoints + " 点。"''')
    s = s.replace(r'"\n\nCurrent level: " + player.perkv1(', r'"\n\n当前等级：" + player.perkv1(')

    # Keep perk selection, rank caps, cost variables and callback arguments.
    for english, chinese in [
        (r'A\.O\.M\. (?:Rank|Tier)', '额外器官突变'),
        (r'B\. ?Prestige\.? Rank', '积累声望'),
        (r'Adv\. Training +Rank', '进阶训练'),
        ('ORTRTA Rank', '一族统御万族'),
        ('HBirthright R', '英雄天赋'),
        (r'T\.G\.M\.Ex (?:Rank|Tier)', '超凡记忆·扩展')
    ]:
        s = re.sub(r'"'+english+r' *"(?=\s*\+\s*\(?tier)', '"'+chinese+' "', s)
    # Five ordinary rank buttons pass the cost as a callback parameter;
    # the genetic memory buttons curry it and attach a separate tooltip.
    s = re.sub(r'(perkRPConfirm, tier, (PerkLib\.\w+), pCost,)\s*"Acquire [^;]+;',
               r'\1 rarePerkHint(\2, tier, pCost));', s)
    s = re.sub(r'(curry\(perkRPConfirm0?, (1|tier), (PerkLib\.\w+), pCost(?:, 2)?\)\)\s*\.hint\()[^;]+;',
               r'\1rarePerkHint(\3, \2, pCost));', s)
    s = s.replace('"You do not have a high enough chimera score."',
                  '"内在奇美拉评分需要 " + (10 * tier) + " 分，当前 " + player.internalChimeraScore() + " 分。"')
    s = s.replace('"You need to ascend a few more times."',
                  '"还需飞升 " + (NGPL[tier - 1] - whichNewGameAreYouOn()) + " 次。"')
    s = re.sub(r'(tier\.toString\(\),\s*)"You do not have enough points\."',
               r'\1"需要 " + (pCost * tier) + " 点飞升特质点，尚缺 " + (pCost * tier - player.ascensionPerkPoints) + " 点。"', s)
    s = s.replace('Gain free perks: Genetic Memory, Metamorph, MetamorphEx at the start of the game',
                  '开局即获得「基因记忆」「化形」和「化形（Ex）」。')
    s = s.replace('"Cost: 30 points."', '"消耗 30 点飞升特质点。"')
    addhan(path, s)
    anchor = 'private function perkRPConfirm('
    patch('classes/CharCreation.as',
          (anchor, r'''private function rarePerkHint(perk:PerkType, tier:int, price:int):String {
            var preview:PerkClass = new PerkClass(perk, tier);
            return Han.tr(perk.name(), "perk") + "　目标阶位：" + tier + "\n" + preview.perkDesc +
                "\n消耗 " + (price * tier) + " 点飞升特质点，购买后剩余 " + (player.ascensionPerkPoints - price * tier) + " 点。";
        }

        ''' + anchor),
          (r'outputText(Han.tr("You have acquired ","p0") + perk.name() + Han.tr("!\n\n","p0") + perk.desc());',
           r'''var acquired:PerkClass = player.getPerk(perk);
            outputText("已获得「" + acquired.displayPerkName + "」。\n" + acquired.perkDesc +
                "\n\n消耗 " + (pCost * tier) + " 点飞升特质点，剩余 " + player.ascensionPerkPoints + " 点。");'''))


def apply(c, patch, addhan):
    _part_keys(c)
    _memory_menu(c, addhan)
    _rare_perk_descriptions(c, addhan)
    _ascension(c, patch, addhan)
    _changes(c, addhan)
