"""Dynamic appearance text shared by the editor, character page and story tags."""
import re
from index import lexer


def _warnings(c, addhan):
    # These are returned to the story parser, in addition to the message
    # sent to CoC_Settings.error. Keep the indices and trace arguments raw.
    pattern = re.compile(r'\breturn\s*\(?"(?:<b>)?(?:error|gender error)[^;\n]*;', re.I)

    def render(match):
        return lexer.sub(lambda token: 'Han.tr(' + token[0] + ',"body")', match[0])

    for source in ('Appearance', 'Creature', 'BaseContent', 'BodyParts/Face', 'Scenes/Monsters/Imp'):
        path = c / 'classes' / (source + '.as')
        addhan(path, pattern.sub(render, path.read_text('utf-8-sig')))


def _tag_warnings(patch):
    # These messages are rendered inline, not sent to the normal error
    # screen. Keep the failing tag visible without parsing it as HTML.
    patch('classes/Appearance.as',
          ('return "<b>!Creature has no tails to describe!</b>";',
           'return "<b>（当前没有可描述的尾巴）</b>";'))
    patch('classes/Parser/Parser.as',
          (r'''return "<b>!Unknown tag \"" + arg + "\"!</b>";''',
           '''return "<b>（无法识别标签「" + Han.literal(arg) + "」）</b>";'''),
          *((r'''return "<b>!Unknown subject in \"" + ''' + var + r''' + "\"!</b>";''',
             '''return "<b>（找不到标签「" + Han.literal(''' + var + ''') + "」对应的对象）</b>";''')
            for var in ('arg', 'inputArg')),
          (r'''return "<b>!Not actually a two-word tag!\"" + inputArg + "\"!</b>"''',
           '''return "<b>（标签「" + Han.literal(inputArg) + "」应只含对象和属性两部分）</b>";'''),
          (r'''return "<b>!Unknown aspect in two-word tag \"" + inputArg + "\"! ASCII Aspect = \"" + aspectLower + "\"</b>";''',
           '''return "<b>（标签「" + Han.literal(inputArg) + "」中没有属性「" + Han.literal(aspectLower) + "」）</b>";'''),
          (r'''return "<b>Cannot use non-number as indice to Array \"" + inputArg + "\"! Subject = \"" + subject + ", Aspect = " + aspect + "\"</b>";''',
           '''return "<b>（标签「" + Han.literal(inputArg) + "」中的数组下标必须是数字）</b>";'''),
          (r'''return "<b>Object does not have aspect as a member \"" + inputArg + "\"! Subject = \"" + subject + ", Aspect = " + aspect + " or " + aspectLookup + "\"</b>";''',
           '''return "<b>（标签「" + Han.literal(inputArg) + "」中找不到属性「" + Han.literal(aspect) + "」或「" + Han.literal(aspectLookup) + "」）</b>";'''),
          (r'''return "<b>!Unknown subject in two-word tag \"" + inputArg + "\"! Subject = \"" + subject + ", Aspect = " + aspect + "\"</b>";''',
           '''return "<b>（标签「" + Han.literal(inputArg) + "」中找不到对象「" + Han.literal(subject) + "」）</b>";'''),
          ('<b>Error! Too many options in if statement!</b>', '<b>（条件标签的分支过多）</b>'),
          ('return "<b>Invalid IF Statement<b/>" + textCtnt;', 'return "<b>（条件标签无效：" + Han.literal(textCtnt) + "）</b>";'),
          (r'''retStr += "<b>!Unknown multi-word tag \"" + retStr + "\"!</b>";''',
           '''retStr += "<b>（无法识别复合标签「" + Han.literal(textCtnt) + "」）</b>";'''),
          (r'''retStr += "<b>!Cannot access: \""+tmpStr+"\"</b>";''',
           '''retStr += "<b>（无法读取标签「" + Han.literal(tmpStr) + "」）</b>";'''))


def _tags(c, addhan):
    path = c / 'classes/Parser/ParserTags.as'
    s = path.read_text('utf-8-sig')
    # Amily prints the evasion reason as a standalone tag. Three older
    # tags echo their English name, and the remaining aliases are missing.
    for name, label in [('Agility', '敏捷'), ('Evade', '闪避'), ('Misdirection', '误导')]:
        s = s.replace(f'return "[{name}]";', f'return Han.chineseText ? "【{label}】" : "[{name}]";')
    # The slash-separated alternatives are editorial placeholders in
    # Holli and Anzu's scenes. Match Holli's adjacent gender branch.
    anchor = 'internal static var singleArgConverters:Object = {'
    s = s.replace(anchor, anchor + '''
        "dodge"         : function ():* { return "【速度闪避】"; },
        "misdirect"     : function ():* { return "【误导】"; },
        "flexibility"   : function ():* { return "【柔韧】"; },
        "unhindered"    : function ():* { return "【畅行无阻】"; },
        "error"         : function ():* { return "【错误】"; },
        "woman/hermaphrodite": function ():* {
            return Han.scene(CoC.instance.player.gender == 2 ? "woman" : "hermaphrodite", "NPCs/HolliScene");
        },
        "nose/snout/beak": function ():* {
            if (CoC.instance.player.facePart.hasBeak()) return "鸟喙";
            return CoC.instance.player.facePart.hasMuzzle() ? "兽吻" : "鼻尖";
        },''')
    s = re.sub(r'\(Attempt to parse cock(?:head)? when none present\.\)', '（角色没有阴茎，无法显示对应描述）', s, flags=re.I)
    s = s.replace('(Attempt to parse vagina when none present.)', '（角色没有阴道，无法显示对应描述）')
    # The original numeric vagina callback uses the same error literal
    # as the cock callback. Resolve this only within that lookup table.
    start = s.index('internal static var twoWordNumericTagsLookup')
    end = s.index('internal static var skinLookups', start)
    numeric = s[start:end]
    for tag, term, count in [('cock', '阴茎', 'cockTotal()'), ('cockhead', '龟头', 'cockTotal()'),
                             ('vagina', '阴道', 'vaginas.length')]:
        start_tag = numeric.index('"' + tag + '"')
        old = re.search(r'return "<b>\(Attempt To Parse Cock(?:Head)?Descript for Invalid Cock\)</b>";',
                        numeric[start_tag:])[0]
        message = ('return "<b>（' + term + '编号 " + aspect + " 无效，可用编号：1～" + '
                   'CoC.instance.player.' + count + ' + "）</b>";')
        numeric = numeric[:start_tag] + numeric[start_tag:].replace(old, message, 1)
    s = s[:start] + numeric + s[end:]
    # Conditional keys are converted to lower case before lookup.
    s = s.replace('return Han.describe(CoC.instance.player.race());',
                  'return (Han.chineseText || Han.onSheet) ? Han.tr(CoC.instance.player.race(), "raceui") : CoC.instance.player.race();')
    s = s.replace('"hasTail" ', '"hastail" ')
    s = s.replace('"analLooseness" : function', '''"vaginalwetness": function ():* { return CoC.instance.player.wetness(); },
        "buttrating"    : function ():* { return CoC.instance.player.butt.type; },
        "anallooseness" : function''')
    # Material colors have both a two-tone form and individually addressable
    # components. Preserve raw colors in logic, including custom HSL strings.
    color = (r'CoC\.instance\.(?:player|monster)\.(?:(?:body|feather|hair|coat|skin|fur|scale|chitin)Color[12]?'
             r'|skin\.(?:(?:base|coat)\.)?color[12]?|eyes\.colour)')
    s = re.sub(r'return (' + color + r')(?=[;}])', r'return Han.partColor(\1)', s)
    s = re.sub(r'Han\.describe\((' + color + r')\)', r'Han.partColor(\1)', s)
    s = s.replace('"skin.noadj"            : function ():* { return CoC.instance.player.',
                  '''"skin.coat"             : function ():* { return CoC.instance.player.skin.describe("coat"); },
        "skin.noadj"            : function ():* { return CoC.instance.player.''')
    s = s.replace('internal static var scaleLookups:Object = {',
                  '''internal static var scaleLookups:Object = {
        "colour": function ():* { return Han.partColor(CoC.instance.player.scaleColor); },''')
    s = re.sub(r'return (CoC\.instance\.(?:player|monster)\.skin\.(?:(?:base|coat)\.)?isAre\(.*?\));',
               r'return Han.chineseText ? "" : \1;', s)
    for expression in ('CoC.instance.player.sheathDescription()', 'CoC.instance.monster.sheathDescription()',
                       'CoC.instance.monster.maleFemaleHerm()', 'CoC.instance.player.weaponOffhandName',
                       'SceneLib.combat.weaponRangeAmmo', 'Appearance.hairShortDescription(CoC.instance.player)',
                       'CoC.instance.flags[kFLAGS.CAMP_CABIN_FURNITURE_BED] > 0 ? "bed" : "bedroll"',
                       'CoC.instance.flags[kFLAGS.CAMP_CABIN_PROGRESS] >= 10 ? "cabin" : "tent"'):
        s = s.replace('return ' + expression + ';', 'return Han.describe(' + expression + ');')
    # Words like "staff" and "shield" can also be actions or characters.
    # Resolve equipment tags in the same scope as the inventory.
    s = re.sub(r'return Han\.describe\((CoC\.instance\.player\.(?:weapon(?:Range|Offhand)?|shield)Name)\);',
               r'return (Han.chineseText || Han.onSheet) ? Han.tr(\1,"item") : \1;', s)
    for kind in ('upper', 'lower'):
        prop = 'CoC.instance.monster.' + kind + 'GarmentName'
        s = s.replace('return ' + prop + ';',
                      'return (Han.chineseText || Han.onSheet) ? Han.tr(' + prop + ',"item") : ' + prop + ';')
    for word, term in [('cock', '阴茎'), ('dick', '肉棒'), ('prick', '肉棒'), ('head', '龟头')]:
        for subject in ('player', 'monster'):
            original = f'(CoC.instance.{subject}.cocks.length == 1) ? "{word}" : "{word}s"'
            s = s.replace('return ' + original + ';', f'return Han.chineseText ? "{term}" : ({original});')
    s = s.replace('return CoC.instance.monster.plural?"":"s";',
                  'return Han.chineseText || CoC.instance.monster.plural ? "" : "s";')
    s = re.sub(r'return Utils\.([nN]um2Text)\((CoC\.instance\.player\.(?:tailCount|legCount|statusEffectv1\(StatusEffects\.HydraTailsPlayer\)))\)',
               r'return Han.chineseText ? String(\2) : Utils.\1(\2)', s)
    addhan(path, s)


def _beard(c, patch, addhan):
    # Hair type contributes an optional texture, while the four styles are
    # indexed by beardStyle. Translate both before joining the color and length.
    path = c / 'classes/Appearance.as'
    s = path.read_text('utf-8-sig')
    start = s.index('public static function beardDescription(')
    end = s.index('public static function tongueDescription(', start)
    beard = s[start:end].replace('Han.describe(', 'Han.detail(')
    beard = beard.replace('description += i_creature.hairColor + " ";',
                          'description += Han.partColor(i_creature.hairColor) + (Han.chineseText || Han.onSheet ? "" : " ");')
    beard = beard.replace('description += hairObj.beardDesc || "";',
                          'description += Han.detail(hairObj.beardDesc || "");')
    beard = beard.replace('description += beardStyles[i_creature.beardStyle];',
                          'description += Han.detail(beardStyles[i_creature.beardStyle]);')
    addhan(path, s[:start] + beard + s[end:])
    # The alternate location used outputText, so it was printed before
    # the sentence and even when checking for the presence of a beard.
    patch('classes/PlayerAppearance.as',
          ('beardDesc += Han.tr("You have a ") + beardDescript() + " ";',
           'beardDesc += "你留着" + beardDescript();'),
          ('beardDesc += Han.tr("covering your ");', 'beardDesc += "，盖住了";'),
          ('else outputText(Han.tr("chin and cheeks"))', 'else beardDesc += "下巴和两颊";'),
          ('beardDesc += Han.tr("protruding from your chin");', 'beardDesc += "，从下巴向外翘起";'))


def _tails(c, addhan):
    # Keep the original no-tail warning, English plural forms and callbacks.
    # A tail may be an abdomen, a cable or feathers, not just "X 尾巴".
    path = c / 'classes/Appearance.as'
    s = path.read_text('utf-8-sig')
    for method, single in [('tailDescript', 'false'), ('oneTailDescript', 'true')]:
        start = s.index('public static function ' + method + '(')
        pos = s.index('var descript:String = "";', start)
        s = s[:pos] + ('if (Han.chineseText || Han.onSheet) return tailPhrase(i_creature, '
                       + single + ');\n\t\t\t') + s[pos:]
    pos = s.index('public static function tailDescript(')
    addhan(path, s[:pos] + '''private static function tailPhrase(owner:Creature, single:Boolean):String {
            var type:int = owner.tailType;
            var noun:String = BodyData.bodyPartTitle(Tail.Types[type]);
            if (type == Tail.NEKOMATA_FORKED_1_3 || type == Tail.NEKOMATA_FORKED_2_3) noun = "分叉猫尾";
            if (type == Tail.TWINKASHA) return single ? "你的一条火焰猫尾" : noun;
            var many:Boolean = owner.tailCount > 1 && (type == Tail.FOX || type == Tail.CAT ||
                    type == Tail.KITSHOO || type == Tail.YGGDRASIL);
            if (single) return (many ? "你的一条" : "你的") + noun;
            if (!many) return noun;
            var amount:Array = ["", "", "两", "三", "四", "五", "六", "七", "八", "九"];
            return (amount[owner.tailCount] || String(owner.tailCount)) + "条" + noun;
        }

        ''' + s[pos:])


def _limbs(patch):
    # The original chooses a prefix before requesting the limb. Preserve
    # that choice, even for shapes that need a different Chinese noun.
    anchor = 'public function legs():String {'
    patch('classes/BodyParts/LowerBody.as',
          (anchor, '''private function limbName(prefix:String, noun:String, footPart:Boolean):String {
            switch (type) {
                case SCYLLA:
                case KRAKEN:
                case MINDBREAKER: return "触手";
                case DRIDER:
                case ATLACH_NACHA: return footPart ? "蛛足" : "蛛腿";
                case CENTIPEDE: return footPart ? "蜈蚣足" : "蜈蚣般的下身";
                case FIRE_SNAIL: return "腹足";
                case GHOST_2:
                case SPECTRAL_SHROUD: return "虚化的下身";
                case FROSTWYRM: return "披着白毛的长尾";
                case HYDRA: return noun == "hydra-tail" ? "九头蛇尾" : Han.tr(noun);
                case PLANT_FLOWER:
                case FLOWER_LILIRAUNE: return "藤蔓状的花蕊";
            }
            if (!prefix || prefix == ", ") return Han.tr(noun);
            if (noun == "legs" && (type == BUNNY || type == FOX)) noun = "leg";
            var key:String = "limb." + prefix;
            var adjective:String = Han.tr(key, "body");
            return (adjective == key ? Han.tr(prefix) : adjective) + Han.tr(noun);
        }

        ''' + anchor),
          *((f'Han.tr(prefix)+Han.tr(Types[type].{part} || "{part}")',
             f'limbName(prefix, Types[type].{part} || "{part}", {str(part in ("foot", "feet")).lower()})')
            for part in ('legs', 'leg', 'feet', 'foot')))
    patch('classes/BodyParts/Arms.as',
          ('return Types[type].canPounce ? "paws" : "hands";',
           '''if ((Han.chineseText || Han.onSheet) && hasFourArms())
                return Types[type].canPounce ? "四只爪子" : "四只手";
            return Types[type].canPounce ? "paws" : "hands";'''))


def apply(c, patch, addhan):
    _tag_warnings(patch)
    _tags(c, addhan)
    _warnings(c, addhan)
    _beard(c, patch, addhan)
    _tails(c, addhan)
    _limbs(patch)
    # Early Chinese builds stored the translated noun. Canonicalize only
    # the legacy game accessor, leaving each layer's stored text intact.
    patch('classes/Creature.as',
          ('return Horns.Types[horns.type].name + " horns";',
           '''if (Han.chineseText || Han.onSheet)
                return horns.type == Horns.NONE ? "角" : BodyData.bodyPartTitle(Horns.Types[horns.type]);
            return Horns.Types[horns.type].name + " horns";'''),
          ('public function get skinDesc():String { return skin.desc; }',
           'public function get skinDesc():String { return skin.desc == "皮肤" ? "skin" : skin.desc; }'))
    # The numeric, largest, smallest and monster tags call this descriptor
    # directly. Localize the selected noun once, regardless of the caller.
    path = c / 'classes/Creature.as'
    s = path.read_text('utf-8-sig')
    start = s.index('public function cockHead(')
    end = s.index('public function cockDescriptShort(', start)
    tips = re.sub(r'return ("(?!ERROR)[^"\n]+");', r'return Han.detail(\1);', s[start:end])
    addhan(path, s[:start] + tips + s[end:])
    # The plural counterpart ("es are") already includes the adverb. Keep
    # the singular join local to the tail and tentacle descriptions.
    patch('classes/BodyParts/LowerBody.as',
          ('desc += Han.describe(" is ");',
           'desc += (Han.chineseText || Han.onSheet) ? "平时" : " is ";'))
    patch('classes/BodyParts/Skin.as',
          ('return s_base + " with patches of " + s_coat;',
           'return (Han.chineseText || Han.onSheet) ? "零星覆着" + s_coat + "的" + s_base : s_base + " with patches of " + s_coat;'),
          ('return s_base + " and " + s_coat;',
           'return s_base + ((Han.chineseText || Han.onSheet) ? "和" : " and ") + s_coat;'),
          ('return s_base + " under " + s_coat;',
           'return (Han.chineseText || Han.onSheet) ? s_coat + "下的" + s_base : s_base + " under " + s_coat;'))
    patch('classes/BodyParts/SkinLayer.as',
          ('return Han.describe(c_adj)+Han.describe(c_color)+Han.describe(desc);',
           '''var surface:String = Han.tr("surface." + desc, "body");
            if (surface == "surface." + desc) surface = Han.describe(desc);
            if (c_adj == "milky" && c_color == "white") return "奶白色" + surface;
            if (c_adj == "ashen" && c_color == "sable") return "泛灰的浅沙色" + surface;
            var texture:String = c_adj ? Han.skinTexture(c_adj) : "";
            if (texture && texture.charAt(texture.length - 1) != "的") texture += "的";
            return texture + Han.partColor(c_color) + surface;'''))
    patch('classes/BodyParts/Hair.as',
          ('Han.describe(creature.hairColor)', 'Han.partColor(creature.hairColor)'),
          ('Han.partColor(creature.hairColor) + " " + formatDescription(',
           'Han.partColor(creature.hairColor) + (Han.onSheet || Han.chineseText ? "" : " ") + formatDescription('),
          ('+creature.headjewelryName+', '+Han.describe(creature.headjewelryName)+'),
          ('return getHairLength(creature) + " head";',
           'return Han.describe(getHairLength(creature) + " head");'),
          ('return "You have a completely " + getHairLength(creature) + " head, showing only shiny [color] [skin.type].";',
           '''if (Han.onSheet || Han.chineseText) return "你的" + Han.tr(getHairLength(creature) + " head") + "上只见发亮的[color][skin.type]。";
                return "You have a completely " + getHairLength(creature) + " head, showing only shiny [color] [skin.type].";'''),
          ("(Styles[id].adjective + ' ' || '')", '(Han.describe(Styles[id].adjective) + (Han.onSheet || Han.chineseText ? "" : " "))'))
    patch('classes/BodyParts/Face.as',
          ('return a + nounPhrase();', 'return (Han.chineseText || Han.onSheet ? "" : a) + Han.describe(nounPhrase());'),
          ('desc += ".";', 'desc += Han.chineseText || Han.onSheet ? "。" : ".";'),
          ('return "beard";', 'return Han.describe("beard");'),
          ('(Han.onSheet?"，还留着":"and ")', '(Han.onSheet || Han.chineseText ? "，还留着" : "and ")'),
          ('''(Han.onSheet?"，相当英俊":"that's surely handsome")''',
           '''(Han.onSheet || Han.chineseText ? "，相当英俊" : "that's surely handsome")'''))
    patch('classes/BodyParts/Claws.as',
          ('import classes.Creature;', 'import classes.Creature;\nimport classes.BodyData;'),
          ('var toneText:String = tone == "" ? " " : (", " + tone + " ");',
           '''if (Han.chineseText || Han.onSheet) {
            var shade:String = tone ? Han.partColor(tone) : "";
            if (type == LIZARD) return shade + "短弯爪";
            if (type == DRAGON) return "粗壮的" + shade + "龙爪";
            if (type == NORMAL || !Types[type]) return shade + "指甲";
            return shade + BodyData.bodyPartTitle(Types[type]);
        }
        var toneText:String = tone == "" ? " " : (", " + tone + " ");'''))
    patch('classes/Appearance.as',
          ('if (type >= 1 && type < tongueTypes.length) {',
           '''if ((Han.chineseText || Han.onSheet) && type >= tongueTypes.length &&
                    Tongue.Types[type] && type != Tongue.MELKIE && type != Tongue.IMPISH)
                return BodyData.bodyPartTitle(Tongue.Types[type]);
            if (type >= 1 && type < tongueTypes.length) {'''),
          ('if (Han.chineseText || Han.onSheet) return Han.wings(i_creature.wings.desc);',
           '''if (Han.chineseText || Han.onSheet) {
                var part:* = Wings.Types[i_creature.wings.type];
                if (i_creature.wings.type != Wings.NONE && part && part.name == i_creature.wings.desc)
                    return BodyData.bodyPartTitle(part);
                return Han.wings(i_creature.wings.desc);
            }'''),
          ('description += i_creature.eyes.colour;',
           '''if (Han.chineseText || Han.onSheet) {
                var kind:String = BodyData.bodyPartTitle(Eyes.Types[i_creature.eyes.type]);
                if (i_creature.eyes.type == Eyes.HUMAN) kind = "眼睛";
                var glow:String = i_creature.eyes.type == Eyes.CAVE_WYRM ? "能在暗处发光的" : "";
                return glow + Han.partColor(i_creature.eyes.colour) + kind;
            }
            description += i_creature.eyes.colour;'''),
          ('return Ears.Types[i_creature.ears.type].name + " ears";',
           '''if (Han.chineseText || Han.onSheet) {
                if (i_creature.ears.type == Ears.HUMAN) return "耳朵";
                return BodyData.bodyPartTitle(Ears.Types[i_creature.ears.type]);
            }
            return Ears.Types[i_creature.ears.type].name + " ears";'''),
          ('return Antennae.Types[i_creature.antennae.type].name + " antennae";',
           '''if (Han.chineseText || Han.onSheet) {
                if (i_creature.antennae.type == Antennae.NONE) return "触角";
                return BodyData.bodyPartTitle(Antennae.Types[i_creature.antennae.type]);
            }
            return Antennae.Types[i_creature.antennae.type].name + " antennae";'''))
