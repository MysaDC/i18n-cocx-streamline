"""Scene translation stays at the point of display, never on the save or event ID."""
import json
import re
from xml.etree import ElementTree

from index import lexer, read
from bind import PREFIX, resolve
from domain import domain_text
from release_notes import notes_navigation
from winions import winion_text

SCENES = 'classes/classes/Scenes/'
SHOPS = 'content/coc/NPC/teladreshops.xml'
SHOP_SCOPE = 'XML/teladreshops'


def scope_of(path):
    if path == SHOPS:
        return SHOP_SCOPE
    if path.startswith(SCENES) and path.endswith('.as'):
        return path[len(SCENES):-3]
    return None


def read_table(path, filename=None, *, reserved=None):
    def unique(pairs):
        result = {}
        for raw, value in pairs:
            key = resolve(raw, filename)
            if key in result:
                raise ValueError(f'{path} 原文重复：{key[:80]}')
            if value is None:
                if not raw.startswith(PREFIX):
                    raise ValueError(f'{path} 仅 {PREFIX} 位置键可用 null 预留空位：{raw[:80]}')
                if reserved is not None:
                    reserved[path] += 1
            result[key] = value
        # Keep reserved keys through duplicate detection, never through lookup.
        return {key: value for key, value in result.items() if value is not None}

    return json.loads(path.read_text('utf-8-sig'), object_pairs_hook=unique)


def scene_tables(home, *, reserved=None):
    folder = home / 'scenes'
    for f in sorted(folder.rglob('*.json')):
        scope = f.relative_to(folder).with_suffix('').as_posix()
        filename = SHOPS if scope == SHOP_SCOPE else SCENES + scope + ".as"
        yield scope, read_table(f, filename, reserved=reserved)


def story_text(s):
    """Match StoryCompiler's text nodes, not <output> expressions or test attributes."""
    def visit(node):
        tag = node.tag.rsplit('}', 1)[-1]
        if tag == 'output' and node.text and node.text.strip().startswith('player.mf('):
            for value, _, _ in read(node.text):
                yield value
        if tag in ('output', 'set'):
            return
        if node.text:
            yield node.text
        for child in node:
            yield from visit(child)
            if child.tail:
                yield child.tail

    pos = 0
    line = 1
    for part in visit(ElementTree.fromstring(s)):
        key = ' '.join(part.split())
        if not key:
            continue
        start = s.find(part.strip(), pos)
        if start >= 0:
            line += s.count('\n', pos, start)
            pos = start + len(part.strip())
        yield key, line
        if start >= 0:
            line += s.count('\n', start, pos)


# Only the text parameters are display sites. In particular, addButton's callback
# arguments and the first argument of disableIf commonly contain inventory IDs.
DISPLAY_ARGS = {
    'outputText': (0,), 'outputTextOnly': (0,), 'outputTextNoParser': (0,),
    'rawOutputText': (0,), 'displayHeader': (0,), 'output': (0,),
    'addButton': (1, 6, 7), 'addButtonDisabled': (1, 2, 3),
    'addButtonIfTrue': (1, 3, 5, 6), 'addButtonIfFalse': (1, 3, 5, 6),
    'ButtonData': (0, 2, 3), 'add': (0, 2, 3), 'show': (0, 2, 3),
    'showDisabled': (0, 1, 2), 'hint': (0, 1), 'text': (0, 1, 2),
    'disable': (0, 1, 2), 'disableIf': (1, 2, 3), 'setButtonText': (1,),
    'choices': range(0, 30, 2), 'simpleChoices': range(0, 30, 2),
    'SimpleGuildQuest': (1,), 'anotherButton': (1,), 'DLCPrompt': (0, 1),
    'addRebuildButton': (1, 5),
    'addFoodPlate': (2, 3),
    'patchouliGift': (1,),
    'headerMain': (0,), 'headerSub': (0,),
    'withText': (0,), 'print': (0,), 'transferMenu': (4,),
    'printLazyWriting': (0,), 'printLazyWriting2': (0,),
    'selectGender': (2, 6), 'selectPureCor': (0, 1),
}
CHOICE_FUNCTIONS = {'mf', 'mfn', 'mfherm', 'maleFemaleHerm', 'genderText', 'randomChoice',
                    'choose', 'pickRandom', 'capitalizeFirstLetter', 'String', 'clothedOrNaked', 'numberOfThings',
                    'clothedOrNakedLower', 'clothedOrNakedUpper', 'catGirl', 'cockMultiple', 'fertileText',
                    'cockType', 'clothesChoice', 'clothesLowerChoice', 'phoukaNameText', 'joyHasCockText', 'ayaName',
                    'goblinClass', 'urtaKidsText'}
DISPLAY_HELPERS = {
    'Crafting/AlchemyExtraction': {'focusName'},
    'Areas/HighMountains/Izumi': {'oniname'},
    'Areas/HighMountains/IzumiScene': {'heightDesc'},
    'NPCs/ArianScene': {'arianChest', 'arianChestAdjective'},
    'NPCs/JoyScene': {'joySitLoc'},
    'NPCs/SidonieFollower': {'object'},
    'Areas/Lake/FetishCultistScene': {'cname'},
    'Areas/Lake/FetishZealotScene': {'cname'},
    'Places/TelAdre/Katherine': {'ballAdj', 'cockAdj', 'knotAdj', 'skirtDescription'},
    'Places/TelAdre/Rubi': {'rubiBreasts'},
    'Places/TelAdre/Niamh': {'boozeBoobsType'},
}
RESERVED = {'Yes', 'No', 'Back', 'Return', 'Leave', 'Next', 'Resume',
            'Never mind', 'Abandon', 'Game Over', 'Main Menu'}
TOKENS = re.compile(lexer.pattern + r'|[()\[\]{},;]', re.X)
FIELD = re.compile(r'\b(?:label|shortLabel|hint|prompt|tooltipHeader|tooltipText|toolTipHeader|toolTipText|'
                   r'htmlText|long|message|paymentMethod|rubiT|bdDesc|_hint|_disabledHint)\s*(?::\s*String\s*)?(?:\+?=|:)\s*$')
COMPARISON = re.compile(r'(?:[!=<>]=+|\bcase|\bin|\btypeof)\s*$')


def joined_output(s, group):
    """Finish unscoped UI narration whose operands span lines or choices.

    Follow the output argument, not the previous line: the + can be on
    either side of a line break. A lookup, index, or call other than a text
    selector takes its own raw arguments, including the keys inside Han.tr.
    """
    if 'outputText' not in s and 'rawOutputText' not in s:
        return s
    tail = ',"' + group + '")' if group else ')'
    stack = []
    chunks = []
    pos = 0
    for m in TOKENS.finditer(s):
        value = m[0]
        if value == '(':
            caller = re.search(r'(\w+)\s*$', s[max(0, m.start()-64):m.start()])
            name = caller[1] if caller else ''
            stack.append(name in ('outputText', 'rawOutputText') or
                         bool(stack and stack[-1] and (not name or name in CHOICE_FUNCTIONS)))
        elif value in ('[', '{'):
            stack.append(False)
        elif value in (')', ']', '}') and stack:
            stack.pop()
        elif stack and stack[-1] and value[0] in '"\'':
            if not re.search(r'[A-Za-z]{2}', value) or re.search(r'[\u3400-\u9fff]', value):
                continue
            # A computed [font-...] tag uses the unmodified damage category.
            if value[1:-1] in ('miss', 'damage', 'heal', 'lust'):
                continue
            if COMPARISON.search(s[max(0, m.start()-50):m.start()]) or re.match(r'\s*[!=]=', s[m.end():m.end()+18]):
                continue
            chunks.extend((s[pos:m.start()], 'Han.tr(' + value + tail))
            pos = m.end()
    return ''.join(chunks) + s[pos:]


def display_site(scope, key, prefix, suffix, stack):
    if COMPARISON.search(prefix) or re.match(r'\s*(?:[!=]=|:\s*\{)', suffix):
        return False
    if FIELD.search(prefix):
        return True
    if scope == 'API/ExplorationEngine' and re.search(r'\b_errors\s*\+=[^;]*$', prefix):
        return True
    if scope.startswith('NPCs/') and re.search(r'\breturn\b[^;]*$',prefix) and any(
            name.startswith('fn:get ') and name.lower().endswith('nofitmsg') for _,name,_ in stack):
        return True
    if scope=='Camp/CampUpgrades' and re.search(r'\b(?:helperArray\[helperArray\.length\]\s*=|return hrs > 1 \?)[^;]*$',prefix):
        return True
    if scope in ('Dungeons/DesertCave', 'Places/TelAdre/Brooke') and re.search(r'\b(?:fitMsg|tooBigMsg|nofitMsg):String\s*=\s*$',prefix):
        return True
    if scope == 'Dungeons/DesertCave' and re.search(r'\bareaStr:String\s*=\s*$',prefix):
        return True
    if scope == 'Areas/Mountain/MinotaurScene' and re.search(r'\bcockNotFitsMsg:String\s*=\s*$',prefix):
        return True
    if scope == 'Dungeons/D3/Lethice' and re.search(
            r'\b(?:numberWheel|printString|string)\s*\+?=(?!=)[^;]*$',prefix):
        return True
    if scope == 'Dungeons/DemonLab/UltimisFlamespreader' and re.search(r'\bdesc\s*(?::\s*String)?\s*\+?=\s*$', prefix):
        return True
    if scope in ('Areas/Plains/Kirin', 'Areas/Plains/KirinScene') and re.search(
            r'\b(?:string|milkString|kirin(?:Run|SuperCharged|Base)Desc)\s*(?::\s*String)?\s*\+?=(?!=)[^;]*$',prefix):
        return True
    if re.search(r'\bstatusArray\.push\(\s*$',prefix):
        return True
    if scope == 'NPCs/HelFollower' and re.search(r'\b(?:partArray|fluidArray|list)\.push\(\s*$',prefix):
        return True
    if scope == 'NPCs/Belisa' and re.search(r'\bslashes\s*(?::\s*String)?\s*=\s*$',prefix):
        return True
    if scope == 'NPCs/JojoScene' and re.search(r'\benlightenedBlurbs\.push\([^;]*$', prefix):
        return True
    if scope == 'NPCs/JoyScene' and any(name in (
            'fn:joyCockDescript', 'fn:joyBreastDescript', 'fn:joyBallsDescript',
            'fn:joyPussyDescript', 'fn:joyAssDescript') for _,name,_ in stack):
        return True
    if scope == 'NPCs/JojoScene' and any(name in ('fn:assholeOrDP','fn:vaginaOrDicksOrCrotch',
                                                  'fn:mouthMuzzle','fn:faceMuzzle') for _,name,_ in stack):
        return True
    if re.search(r'\bCoC_Settings\.error\([^;]*$',prefix):
        return True  # Shown on the debug screen.
    if scope == 'NPCs/CelessScene' and re.search(r'\b(?:warningStr|noteStr|hintStr):String\s*=\s*[^;]*$',prefix):
        return True
    if scope == 'NPCs/HelSpawnScene' and any(name in ('fn:championRef','fn:eyeColor') for _,name,_ in stack):
        return True
    if scope == 'Areas/HighMountains/MinervaPurification' and any(name == 'fn:playerParentDesc' for _,name,_ in stack):
        return True
    if scope == 'Pregnancy' and (re.search(r'\bpregText\s*\+?=(?!=)[^;]*$',prefix)
                                 or any(n == 'fn:eggDescript' for _,n,_ in stack)):
        return True
    if scope == 'UniqueSexScenes':
        # Each triple carries a label, a callback and its hover text. A
        # reservoir label also occurs as the inventory lookup key in this line.
        if re.search(r'\bbtnSet\.push\([^;]*$|\bbtnSet:Array\s*=\s*\[\s*$',prefix):
            return True
        if re.search(r'\bbtnSet:Array\s*=\s*\[.*[?:]\s*$', prefix):
            return True
    if scope == 'NPCs/AmilyScene':
        if re.search(r'\b(?:amilyKid|stopSayingNetherlipsFuck|what|onHerMuzzle|furDesc|feetDesc|dickDesc|hands|'
                     r'bText|bTooltip|izmaHint|footpaw|chosenPart)\s*(?::\s*String)?\s*\+?=(?!=)[^;]*$',prefix):
            return True
        if any(name in ('fn:get clothes', 'fn:amilyHips', 'fn:amilyButt', 'fn:amilyBalls',
                        'fn:amilyTits', 'fn:amilyCock', 'fn:amilyNipples') for _,name,_ in stack):
            return True
    if scope in ('Camp/HclassHeavenTribulation','Camp/GclassHeavenTribulation') and re.search(
            r'\bbody_choice:Array\s*=\s*\[[^;]*$',prefix):
        return True
    if scope == 'Camp/CampMakeWinions':
        if re.search(r'\b(?:eleShardCost|element|reason)\s*(?::\s*String)?\s*=\s*$',prefix):
            return True
        if any(name in ('fn:cond1','fn:cond2','fn:cond3') for _,name,_ in stack):
            return True
    if scope == 'NPCs/Helspawn' and (re.search(r'""\s*:\s*$',prefix) or re.search(r'\[\s*weapon\]\s*\+\s*$',prefix)):
        return True  # Weapon description values only; the keys come from the save.
    if scope == 'Crafting/MutagenPillCrafting' and re.search(r'\blines\.push\([^;]*$',prefix):
        return True
    if scope == 'Dungeons/DungeonMaps':
        # The room layout is executable map data, except for this one joke.
        if key.startswith('Did you <i>REALLY</i> expect') or re.search(r'new DungeonMap\(\s*$',prefix):
            return True
    if scope == 'Soulforce':
        # Local stage arrays have localized display names and labels. The
        # other columns are numeric requirements, item types and perk objects.
        if re.search(r'\b(?:stages:Array|cultStanding|timeS:String)\s*\+?=\s*[^;]*$',prefix):
            return True
        if re.search(r'\baddSSButton\([^,]*,\s*$',prefix):
            return True
    if (scope.startswith('Places/HeXinDao/') or scope in (
            'Areas/GlacialRift/YuWinterGearShop', 'Areas/Beach/PinchousWaterwearAndTools',
            'Areas/VolcanicCrag/SalamanderOreMerchants', 'Places/RuinedTownRebuilt','NPCs/AyaneFollower')) and re.search(
            r'\b(?:descString|onBuyString|onBuyStr)\s*(?::\s*String)?\s*=\s*[^;]*$',prefix):
        return True
    if scope == 'NPCs/DinahFollower' and re.search(
            r'\b(?:weather_choice:Array\s*=\s*\[[^;]*|(?:chosenPart|desc|descript)\s*\+?=\s*|return\s*)$',prefix):
        return True
    if scope == 'Places/HeXinDao':
        if re.search(r'\b(?:introText|costText|endText|onBuyString|cost|descString)\s*(?::\s*String\s*)?=\s*[^;]*$',prefix):
            return True
        if re.search(r'\[\s*consumables\.\w+\s*,\s*$',prefix):
            return True  # second item of the transformation merchant's [item, description] pairs
        if re.search(r'\bsayLine[12]\([^,]+,\s*$',prefix):
            return True
        if re.search(r'\bsayLine[12]\([^)]*\),\s*$', prefix):
            return True  # on-purchase message passed to MultiBuy via an addButton callback
    helpers = DISPLAY_HELPERS.get(scope)
    if helpers and re.search(r'\b(?:return|(?:ret|buffer)\s*(?::\s*String)?\s*\+?=)\s*$', prefix):
        fn = next((n for op, n, _ in reversed(stack) if op == '{' and n.startswith('fn:')), '')
        if fn[3:] in helpers:
            return True
    if scope == 'Places/TelAdre/YaraPiercingStudio' and re.search(r'(?:pDesc\s*=\s*\[[^;\n]*|bdArray\.push\(\[)$', prefix):
        return True
    if scope == 'Places/TelAdre/UmasShop' and re.search(r'\breturn\s*$',prefix):
        return True
    if scope == 'Places/TelAdre/Katherine' and re.search(r'\bsharingArray(?::Array\s*=\s*\[|\.push\()\s*$',prefix):
        return True
    if scope == 'NPCs/Vapula' and re.search(r'\b(?:haremT|threesomeT)\s*=\s*$',prefix):
        return True
    if scope == 'Places/TrollVillage' and re.search(r'\bzenjiPreCheck:String\s*=[^;]*$',prefix):
        return True
    if scope == 'Places/Mindbreaker' and re.search(r'\bvar race:String\s*=\s*randomChoice\([^)]*$',prefix):
        return True  # Local description of a prisoner, not a racial ID.
    if scope == 'Places/TrollVillage/DiningHalls' and re.search(r'\bmenuItems\.push\(\[[^;]*$',prefix):
        return stack[-1][0] == '[' and stack[-1][2] in (0,2)
    if scope == 'Places/Bazaar/BlackCock' and re.search(r'\bheader\s*=\s*$', prefix):
        return True
    if scope == 'Places/TelAdre/Cotton' and any(name in ('kidSel','manySel','spSel','oldSel') for _,name,_ in stack):
        return True
    if scope == 'Places/TelAdre/Rubi' and any(name == 'fn:getCloset' for _,name,_ in stack):
        return stack[-1][0] == '[' and stack[-1][2] in (0,1)  # outfit name and button label only
    if scope == 'NPCs/MarbleScene' and key.endswith(' cup') and re.search(r'\breturn\s*$',prefix):
        return True
    if scope == 'Areas/Forest/TamaniScene' and re.search(r'\b(?:descript\s*=|return descript \+)',prefix):
        return True
    if scope == 'Areas/Desert/NagaScene' and re.search(r'gorgonOrNaga(?:\s*:\s*String)?\s*=\s*$',prefix):
        return True
    if scope == 'Areas/Lake/GooGirl' and re.search(r'\breturn\s*$', prefix):
        return True
    if scope.startswith('Areas/') and re.search(
            r'\bsalamanderOreMerchants\.introOreMerchant\s*[(,]\s*$', prefix):
        return True  # area is used only in the peddler's opening line
    if scope == 'Areas/VolcanicCrag/LavaHotspring' and re.search(r'\btempstr\s*\+=[^;\n]*$',prefix):
        return True
    if scope == 'Areas/DefiledRavine/DemonSoldier' and re.search(r'\btxt\s*\+=[^;]*$',prefix):
        return True
    if scope == 'Places/Farm/FarmCorruption' and key=='Too Much' and re.search(r'\bnoT\s*=\s*$',prefix):
        return True
    if scope == 'Areas/Forest/Kitsune' and re.search(r'""\s*:\s*$',prefix):
        return True  # color -> hair description; leave the lookup keys untouched
    if re.search(r'\bpaymentMethod\s*:\s*String\s*=\s*[^;\n]*$', prefix):
        return True
    for opening, name, arg in reversed(stack):
        if opening == '{':
            break
        if opening == '[':
            if name:  # key in an indexed lookup
                return False
            if scope in ('Quests/FactoryQuest', 'Quests/ZetazQuest', 'API/AbstractQuest') and arg == 1:
                return True
            continue
        if not name or name in CHOICE_FUNCTIONS or name.endswith('MF') or (
                name == 'humanCow' and scope == 'NPCs/ExcelliaFollower'):
            continue
        if name == 'super' and scope in ('Quests/FactoryQuest', 'Quests/ZetazQuest'):
            return arg == 2
        if name == 'replace' and scope == 'API/MerchantItem':
            return arg == 1
        if name == 'confirmBuyMulti':
            return arg in (1,4,5)
        if name == 'addButton' and arg in (3,4) and 'SceneLib.holidays.DLCPrompt,' in prefix:
            return True  # Helia's April Fools button passes the title and pitch through its callback.
        if name == 'selectLossMenu':
            # [slot, label, callback, locked hint, availability, hint, header]
            return arg == 1 or (arg == 0 and stack[-1][0] == '[' and stack[-1][2] in (1,3,5,6))
        if name in DISPLAY_ARGS:
            return arg in DISPLAY_ARGS[name] and not (key in RESERVED and name not in ('outputText', 'rawOutputText'))
        return False
    if re.search(r'\b(?:return\b|str\s*:\s*String\s*=|_long\s*\+?=)', prefix) and any(n == 'fn:get long' for _,n,_ in stack):
        return True
    if re.search(r'\b(?:long|str)\s*\+?=\s*[^;]*$', prefix):
        return True
    if scope.startswith('Quests/') and re.search(r'\breturn\s*$', prefix):
        return True
    if scope == 'Quests/SimpleGuildQuest':
        return re.search(r'\b(?:s|obj2)\s*(?::String\s*)?\+?=\s*[^;]*$', prefix) or key == 'rank'
    if scope == 'API/MerchantMenu':
        return key in ('g', 'inventory', 'pearl storage', '<i>(Click to sell, Shift+click to sell all)</i>')
    if scope == 'API/SimpleEncounter' and key == 'Trigger this encounter.':
        return True
    if scope == 'Exploration' and key == 'Gob. Elder':
        return True
    return False


# Displayed through separate lookups. Do not translate the name field, an enum,
# or the pastry argument passed to the callback which later checks its value.
def indirect_site(scope, key, prefix):
    if scope == 'NPCs/ExcelliaFollower' and key in ('cow-morph', 'cowgirl', 'girl', 'demon-morph') and re.search(r'\breturn\b[^;]*$', prefix):
        return True  # The [exc race] tag translates the result of girlRacial().
    if scope == 'Monsters/Werefox' and re.search(r'\btype\s*=\s*$',prefix):
        return True  # Element identifiers select the damage handler.
    if scope == 'Monsters/GoblinScene' and re.search(r'\bgoblinClass\([^;{}]*:String\s*=\s*$',prefix):
        return True  # The default class strings are also compared in the script.
    if scope == 'Camp/CampMakeWinions' and re.search(
            r'\b(?:r?name\s*:\s*|(?:NORMAL|ELITE)_ELEMENTAL_RANKS:Array\s*=\s*\[[^;]*)$', prefix):
        return True  # Tiers are shared with PerkLib. Keep raw array indices and summoning keys.
    if scope == 'Camp/ImpGang' and key == 'gang of imps':
        return True  # capitalA is also printed in the combat log.
    if scope == 'NPCs/ArianScene' and re.search(r'\bpickAnEggArian,\s*$', prefix):
        return True  # Egg color is saved, then inserted into two later scenes.
    if scope == 'NPCs/AetherTwinsFollowers' and re.search(
            r'\baethertwinsFollowersMorphMainHumanTier(?:Medium|Large)WeaponAndShield,\s*$',prefix):
        return True  # Weapon names are used to construct the saved shape.
    if scope == 'NPCs/Aiko' and re.search(
            r'\b(?:reportABug\(\s*|this\.(?:weaponName|weaponVerb|armorName)\s*=\s*\([^;]*[?:]\s*)$',prefix):
        return True
    if scope == 'Camp/Garden' and re.search(r'\bHerbalismCraftItem,\s*\d+,\s*$',prefix):
        return True  # Recipe identifiers double as names in the confirmation.
    if scope == 'NPCs/Helspawn' and (re.search(r'HELSPAWN_WEAPON\]\s*==\s*$',prefix) or
                                    key in ('blunted arrow', 'slash') and re.search(r'""\s*:\s*$',prefix)):
        return True  # weaponName and weaponVerb are translated by Han.enemy.
    if scope == 'Places/SlaveDen' and re.search(r'\bcurry\(browseSlavesYes,\s*\d+,\s*\d+,\s*$',prefix):
        return True  # The purchase callback passes the race and name separately.
    if scope == 'Places/WoodElves' and re.search(r'\bFletchingCraftArrows2,\s*$', prefix):
        return True  # The callback carries the material label; translate its use in the result.
    if scope in ('Areas/Bog/ChameleonGirl','Areas/Bog/LizanRogue') and re.search(r'\bSKIN_VARIATIONS:Array\s*=\s*\[[^;]*$',prefix):
        return True  # Some color values also describe the actual skin layer.
    if scope == 'Areas/Bog/PhoukaScene' and re.search(r'\breturn phoukaNameText\([^;]*$',prefix):
        return True  # Returned by phoukaName() for both the enemy ID and prose.
    if scope == 'Areas/Swamp/CorruptedDrider' and re.search(r'\b(?:skinTone|hairColor):String\s*=\s*randomChoice\([^;]*$',prefix):
        return True  # Color fields remain in English; look up their display forms.
    if key == 'x' and scope in ('Places/TelAdre','Places/Bazaar/Benoit') and re.search(r'\.shortName\s*\+\s*$',prefix):
        return True  # EngineCore needs the raw ' x' for the header lookup; Han.button formats the count.
    if scope == 'Places/TelAdre/Katherine' and re.search(r'\b(?:dogText|catText):String\s*=\s*$',prefix):
        return True  # Default arguments are constants; translate the result.
    if scope == 'Places/Bazaar/BlackCock' and re.search(r'\baddFoodPlate\(\s*$',prefix):
        return True  # Food names drive both item effects and header selection.
    if scope == 'NPCs/DinahFollower' and re.search(r'\bbuyHowlingBansheeMechUpgrade,\s*$',prefix):
        return True  # English upgrade IDs are also callback arguments.
    if scope == 'Dungeons/RiverDungeon' and re.search(r'\b(?:mainitem|splititems)\s*(?::\s*String)?\s*=\s*$',prefix):
        return True  # Key item and disassembly results remain in English for subsequent checks.
    if scope == 'Codex' and (key in {'Races', 'Factions', 'Other', 'DemonProjects'} or
                             re.search(r'\[\s*kFLAGS\.CODEX_ENTRY_\w+,\s*$',prefix)):
        return True  # Page keys and names are kept as authored; they are shown on unlock and in the index.
    if scope == 'NPCs/Forgefather' and re.search(r'\bmaterial\s*=\s*$',prefix):
        return True  # material is saved and used by combat; localize its displayed form only
    if scope == 'Areas/DeepSea/JuvenileAbyssalShark' and re.search(r'\btype\s*=\s*$',prefix):
        return True
    if scope == 'Soulforce' and re.search(r'\bdaos(?:not)?\s*:\s*Array\s*=\s*[^;]*$',prefix):
        return True  # switch(daoname) uses the original value to select affinity bonuses
    if scope == 'Places/HeXinDao/AdventurerGuild' and re.search(r'\bname\s*:\s*$',prefix):
        return True  # names projected in SimpleGuildQuest; rank and keyItem stay unchanged
    if scope == 'Crafting' and re.search(r'\bname\s*:\s*$',prefix):
        return True  # EnumValue names shared by tool shops and the crafting menus
    if scope == 'Places/HeXinDao' and re.search(r'\bzodiacName:Array\s*=\s*\[[^;]*$',prefix):
        return True  # preserved in flags; localized only when the animal is mentioned
    if scope == 'Places/Farm/Kelly' and re.search(r'flags\[kFLAGS\.KELLY_HAIR_COLOR\]\s*=\s*$',prefix):
        return True
    if scope == 'Places/Farm/FarmCorruption' and re.search(r'\b(?:slotNames:Array\s*=\s*\[[^;]*|flags\[tatooFlags\.\w+\[slot\]\]\s*=\s*)$',prefix):
        return True
    if re.search(r'\b(?:short|weaponName|weaponVerb|weaponRangeName|weaponRangeVerb|armorName|shieldName|this\.a)\s*=\s*$', prefix):
        return True
    if scope in ('Exploration', 'API/AbstractQuest') and re.search(r'\bname\s*:\s*$', prefix):
        return True
    if scope == 'Places/TelAdre/BakeryScene' and 'TEMP_STORAGE_PASTRY_NAME] ==' in prefix:
        return True
    if scope == 'Places/TelAdre/UmasShop' and re.search(r'_(?:BONUS_TEXT|PERK_DESC):String\s*=\s*$',prefix):
        return True
    if scope == 'Areas/Forest/AlrauneScene' and re.search(r'\b(?:AlrauneVSAlraune|beeHandmaidens)\([^()]*$',prefix):
        return True
    if scope == 'Areas/Lake/GooGirl' and 'tone:String = randomChoice(' in prefix:
        return True
    if scope == 'Areas/Lake/GooGirlScene' and re.search(r'\bGooLocation\s*=\s*$', prefix):
        return True
    if scope in ('Areas/Lake/FetishCultist', 'Areas/Lake/FetishZealot') and re.search(r'const \w+:String\s*=\s*$',prefix):
        return True  # armorName is compared against these constants before display.
    if scope in ('Areas/Lake/FetishCultistScene', 'Areas/Lake/FetishZealotScene') and re.search(r'\bplayer\.modArmorName\s*=\s*$', prefix):
        return True  # Han.armor() resolves the saved English name.
    return False


def localize(s, scope, table, buff_scopes=None):
    """Wrap selected literals; keep a list of strings not wired to any display site."""
    selected = {i: k for k, i, j in read(s) if k in table}
    used = set()
    stack = []
    chunks = []
    pos = last = 0
    syntax = ''
    outer = []
    for m in TOKENS.finditer(s):
        value = m[0]
        i = m.start()
        # Do not mistake punctuation or code-like prose inside a previous
        # literal for the syntax of the current expression.
        before = syntax + s[last:i]
        last = m.end()
        if value == '{':
            outer.append(before if before.rstrip().endswith(('(', '=', '[')) else '')
            syntax = ''
        elif value == '}' and outer:
            syntax = outer.pop() + '{}'
        elif value == ';':
            syntax = ''
        elif value.startswith('/'):
            syntax = before
        elif value[0] in '"\'':
            syntax = before + '""'
        else:
            syntax = before + value
        if value in ('(', '[', '{'):
            name = re.search(r'(\w+)\s*$', before)
            label = name[1] if name else ''
            if value == '{' and (fn := re.search(r'\bfunction\s+((?:get )?\w+)\s*\(',before)):
                label = 'fn:' + fn[1]
            stack.append([value, label, 0])
        elif value in (')', ']', '}') and stack:
            stack.pop()
        elif value == ',' and stack:
            stack[-1][2] += 1
        elif i in selected:
            k = selected[i]
            if (re.search(r'\.withText\s*\(\s*$',before) or
                (scope == 'UniqueSexScenes' and k in ('Brain melt','Convert') and re.search(r'\bplayer\.buff\($',before)) or
                (stack and stack[-1]==['(', 'addCombatBuff', 2]) or
                re.search(r'\btext\s*:\s*$',before) and any(name in ('replaceBuffObject','addBuff','addBuffObject') for _,name,_ in stack)):
                # Buff.text is serialized. Store the original and localize the
                # stat explanation for both existing and newly applied effects.
                if buff_scopes is not None:
                    buff_scopes.setdefault(k,scope)
                used.add(k)
                continue
            if indirect_site(scope, k, before):
                used.add(k)
                continue
            if not display_site(scope, k, before, s[m.end():m.end() + 40], stack):
                continue
            space = ' ' if i and s[i-1].isalnum() else ''
            chunks.extend((s[pos:i], space + 'Han.scene(' + value + ',' + json.dumps(scope) + ')'))
            if re.match(r'\s*\+\s*(?:player\.)?[sSoO]MultiCockDesc\(', s[m.end():m.end()+64]):
                # Those two helpers already include the possessive for the player.
                chunks.append('.replace(/(?:你|自己)的$/,"")')
            if scope=='Areas/Forest/KitsuneScene' and k.endswith(r'undulating tentacles!\n\n') and not table[k].endswith('\n\n'):
                chunks.append(r'+"\n\n"')
            if scope == 'Dungeons/EbonLabyrinth/DraculinaScene' and k == '. Y' and r'\n\n' in value:
                chunks.append(r'.replace("。","。\n\n")')
            used.add(k)
            pos = m.end()
    chunks.append(s[pos:])
    return ''.join(chunks), set(selected.values()) - used


# Only intercept simple display expressions. The English operands are still used
# for lookup, comparison, storage, stat calculations and callbacks.
DESCRIPTION_FUNCTIONS = {
    'BreastStore': {'breastDescript'},
    'Creature': {'oMultiCockDesc', 'OMultiCockDesc', 'sMultiCockDesc', 'SMultiCockDesc',
                 'cockMultiLDescriptionShort'},
    'Appearance': {
        'nippleDescription', 'hipDescription', 'cockAdjective', 'cockAdjectives',
        'cockNoun', 'cockMultiNoun', 'ballsDescription', 'sackDescript',
        'vaginaCockDescript', 'vaginaDescript', 'clitDescription', 'buttDescription',
        'buttDescriptionShort', 'assholeDescript', 'allBreastsDescript',
        'biggestBreastSizeDescript', 'breastSize',
        'multiCockDescriptLight', 'multiCockDescript',
    },
}


def description_parts(s, owner):
    """Translate the parts chosen in display helpers, never the stored anatomy."""
    functions = DESCRIPTION_FUNCTIONS[owner]
    def project(fn):
        if fn[2] not in functions:
            return fn[0]
        block = fn[0]
        def part(m):
            literal = m[0]
            if literal[0] not in '"\'' or len(literal) == 2:
                return literal
            before = block[block.rfind('\n', 0, m.start()) + 1:m.start()]
            if re.search(r'(?:[!=]=+|Han\.(?:tr|describe|detail)\(|\bcase)\s*$',before):
                return literal
            if re.search(r'error|warning|trace\(|no tails to describe',before+literal,re.I):
                return literal
            gap = ' ' if before and before[-1].isalnum() else ''
            return gap + 'Han.detail(' + literal + ')'
        block = lexer.sub(part,block)
        if fn[2] in ('multiCockDescriptLight', 'multiCockDescript'):
            # The same numbers take 颗 in ballsDescription, but 根 here.
            # Keep the English words in unlocalized passages.
            for word, count in (('two', '两根'), ('three', '三根')):
                block = block.replace(f'Han.detail("{word} ")',
                                      f'((Han.chineseText || Han.onSheet) ? "{count}" : "{word} ")')
            block = block.replace('num2Text(currCock-1)',
                                  '((Han.chineseText || Han.onSheet) ? String(currCock-1) : num2Text(currCock-1))')
        if fn[2] in ('vaginaDescript','assholeDescript','hipDescription'):
            block = block.replace('return description;',f'return Han.anatomy(description,"{fn[2]}");')
        return block
    return re.sub(r'^([ \t]*)(?:public|private) (?:static )?function (\w+)\([^{}]*?\)\s*:\s*String\s*\{.*?^\1\}',
                  project, s, flags=re.M|re.S)


# Inline choices are evaluated before outputText switches the parser to
# Chinese. Project each branch, not the test (armorDescript() != "gear").
DESCRIPTOR = re.compile(
    r'(?P<start>[+?:]\s*|outputText\(\s*)'
    r'(?P<fn>(?:(?:Appearance|(?:(?:CoC\.instance|game)\.)?player2?|monster)\.)?(?:\w*Descript(?:ion(?:Short)?|Light|Article|Short)?|'
    r'\w*MultiCockDesc(?:Light)?|cockNoun|cockHead|foot|feet|legs?|hipDescription|breastCup|'
    r'chestDesc|allChestDesc|skinFurScales|hairOrFur|face|faceDesc(?:Article)?|assholeOrPussy|bodyType|'
    r'assholeOrDP|vaginaOrDicksOrCrotch))'
    # Some scenes select the next body part with a modulo or a ternary.
    r'[ \t]*\((?P<args>(?:[\w\[\]., +%\-?:]|==|\([\w\[\]., +\-]*\))*)\)(?=\s*[+:),])')
ITEM = re.compile(r'(\+\s*|outputText\(\s*)((?:\w+(?:\[\w+\])?\.)+(?:longName(?:Base)?|shortName)|'
                  r'player\.(?:itemSlot\(\w+\)\.itype\.longName|weaponName|weaponRangeName|shieldName))(?=\s*[+)])')
COLOR = re.compile(r'(\+\s*|outputText\(\s*)(player\.(?:bodyColor|hairColor|skinColor[12]?)|monster\.hairColor)(?=\s*[+,)])')
PUNCTUATION = str.maketrans('.!?,;', '。！？，；', ' \t')
DISPLAY_VALUES = {
    'Monsters/GoblinScene': (r'goblinClass\(\)',),
    'Monsters/Werefox': ('type',),
    'Camp/CampMakeWinions': ('name',),
    'NPCs/AetherTwinsFollowers': ('type',),
    'Camp/Garden': (r'GardenSlot\d\d', r'PotionsBagSlot\d\dPotion', 'IngrediantName', 'Ingredient', 'CraftingResult'),
    'NPCs/ArianScene': ('color',),
    'Places/SlaveDen': ('slaveRace',),
    'Places/WoodElves': ('itype',),
    'NPCs/DinahFollower': ('upgrade',),
    'Dungeons/RiverDungeon': ('mainitem', 'splititems'),
    'Soulforce': (r'dao\[0\]', r'daon\[0\]', 'daoname', 'daoType'),
    'Areas/Forest/AlrauneScene': ('Location', 'location', 'type'),
    'Areas/DeepSea/JuvenileAbyssalShark': ('type',),
    'Areas/Lake/FetishCultistScene': ('genderTag',),
    'Areas/Lake/GooGirl': ('bodyColor',),
    'Areas/Lake/GooGirlScene': ('GooLocation',),
    'Areas/Bog/PhoukaScene': (r'phoukaName\(\)',),
    'Places/TelAdre': ('itemName','sizeDesc'),
    'Places/Bazaar/Benoit': ('sizeDesc',),
    'Places/HeXinDao': (r'flags\[kFLAGS\.LUNAR_NEW_YEAR_ANIMAL\]',),
    'Places/Farm/Kelly': (r'flags\[kFLAGS\.KELLY_HAIR_COLOR\]',),
    'Places/Farm/FarmCorruption': (r'slotNames\[slot\]',),
}


def interpolate(s, scope):
    def descriptor(m):
        if m['fn'] == 'player.faceDesc' and scope:
            # Joy's next fragment supplies the cheek itself.
            return m['start'] + ('Han.storyFace(player,false)' if scope == 'NPCs/JoyScene' else 'Han.storyFace(player)')
        params = ', ' + m['args'] if m['args'] else ''
        return m['start'] + 'Han.phrase(' + m['fn'] + params + ')'

    def convert(code):
        code = DESCRIPTOR.sub(descriptor, code)
        if scope is None:
            return code  # P0/P1 has its own handling of numbers, items and combat names.
        code = ITEM.sub(r'\1Han.tr(\2,"item")', code)
        # BodyMaterial joins its two stored colors with " and ". The next
        # scene fragment supplies any grammatical particle after the color.
        code = COLOR.sub(r'\1Han.color(\2,false)', code)
        # A clothing description can contain several items. Leave comparisons
        # with the "gear" sentinel untouched.
        code = re.sub(r'\bplayer\.armorDescript\(\)(?=\s*[+,)])', 'Han.phrase(player.armorDescript)', code)
        code = code.replace('player.clothedOrNaked(Han.phrase(player.armorDescript), player.skinDescript())',
                            'player.clothedOrNaked(Han.phrase(player.armorDescript), Han.phrase(player.skinDescript))')
        code = re.sub(r'(\+\s*|outputText\(\s*)(camp\.(?:home|bed)Desc\(\))(?=\s*[+)])',
                      r'\1Han.tr(\2,"p0")', code)
        code = re.sub(r'(\+\s*|outputText\(\s*)(?:monster\.(?:a|capitalA)\s*\+\s*)?monster\.short(?=\s*[+)])',
                      r'\1Han.enemy(monster,monster.short)', code)
        code = re.sub(r'(\+\s*|outputText\(\s*)player\.wings\.desc(?=\s*[+)])', r'\1Han.wings(player.wings.desc)', code)
        code = re.sub(r'player\.cockVsClitCockLenght\((player,\s*(?:\w+|player\.\w+\(\d*\)))\)',
                      r'Math.round(player.cockVsClitCockLenghtNumber(\1))',code)
        code = re.sub(r'(\+\s*|outputText\(\s*)(player2?\.armorName)(?=\s*[+,)])', r'\1Han.armor(\2)', code)
        if scope == 'Quests/UrtaQuest':
            weapon = 'ItemType.lookupItem(flags[kFLAGS.ANEMONE_WEAPON_ID]).longName'
            code = code.replace(weapon, 'Han.tr(' + weapon + ',"item")')
        if scope == 'Areas/Battlefield/DilapidatedShrine':
            code = code.replace('+ wType[1] +','+ Han.tr(wType[1],"combat") +')
        if scope == 'Places/TempleOfTheDivine/Onyx':
            code = code.replace('(Forgefather.material)', 'Han.scene(Forgefather.material,"NPCs/Forgefather")')
        if scope in ('NPCs/Forgefather', 'Dungeons/AnzuPalace/AnzuScene'):
            code = code.replace('player.skin.desc', 'Han.tr(player.skin.desc)')
        if scope in ('Areas/Lake/GooGirlScene', 'NPCs/LatexGirl'):
            code = code.replace('monster.bodyColor','Han.scene(monster.bodyColor,"Areas/Lake/GooGirl")')
        if scope in ('NPCs/IzmaScene', 'NPCs/LatexGirl'):
            code = code.replace('flags[kFLAGS.GOO_EYES]', 'Han.scene(flags[kFLAGS.GOO_EYES],"Areas/Lake/GooGirl")')
        if scope == 'NPCs/PatchouliScene':
            code = code.replace('flags[kFLAGS.PATCHOULI_COCK_TYPE]',
                                '(flags[kFLAGS.PATCHOULI_COCK_TYPE] == "feline" ? "猫" : "人类")')
        if scope == 'Holidays':
            code = code.replace('+ player.skinAdj +', '+ Han.tr(player.skinAdj) +')
        if scope == 'NPCs/LilyFollower':
            code = re.sub(r'(\+\s*)(LilySkinTone|LilyHairColor)(?=\s*[+)])', r'\1Han.color(\2)', code)
        if scope in ('Monsters/Goblin', 'Monsters/GoblinAdventurers', 'Monsters/GoblinAssassin', 'Monsters/GoblinWarriors'):
            code = code.replace(' + color + ', ' + Han.tr(color,"item") + ')
        for name in DISPLAY_VALUES.get(scope, ()):
            code = re.sub(r'(\+\s*|outputText\(\s*)(' + name + r')(?=\s*[+)])',
                          rf'\1Han.scene(\2,"{scope}")', code)
        code = re.sub(r'(outputText\(\s*|\+\s*)(?:(?:this\.)?(?:capitalA|a)\s*\+\s*)?((?:this\.)?(?:short|weaponName|armorName|weaponVerb|weaponRangeName|weaponRangeVerb|shieldName))(?=\s*[+)])',
                      r'\1Han.enemy(this,\2)', code)
        if scope == 'Places/TelAdre/UmasShop':
            code = re.sub(r'(\+\s*)((?:MASSAGE|NEEDLEWORK)_\w+_(?:BONUS_TEXT|PERK_DESC))\b',
                          r'\1Han.scene(\2,"Places/TelAdre/UmasShop")',code)
        if scope == 'Places/TelAdre/Katherine':
            code = re.sub(r'(\+\s*|outputText\(\s*)(hairColor|dyeColor)(?=\s*[+)])',
                          r'\1Han.color(\2,false)',code)
        if scope in ('Places/TelAdre/Katherine', 'Places/TelAdre/KatherineThreesome'):
            code = code.replace('+ katherine.hairColor +', '+ Han.color(katherine.hairColor) +')
            code = re.sub(r'\b((?:katherine\.)?breasts\.(?:adj|cup)\(\))',r'Han.tr(\1,"body")',code)
        return re.sub(r'(\+\s*|outputText\(\s*)(?:Utils\.)?[Nn]um2Text\(((?:[^(),\n]|\((?:[^()\n]|\([^()\n]*\))*\))*)\)(?=\s*[+)])', r'\1String(\2)', code)

    def isolated_description(line):
        # Some scenes put only a space or a full stop on either side of a
        # descriptor. Never switch language for untranslated English prose.
        return DESCRIPTOR.search(line) and all(
            m[0][0] == '/' or re.fullmatch(r'(?:[ \t.!?,;]|\\[nrt])*', m[0][1:-1])
            for m in lexer.finditer(line))

    def expression(line):
        if scope is None:
            if not DESCRIPTOR.search(line):
                return line
        elif ('Han.scene(' not in line and not (scope == 'Places/TelAdre/UmasShop' and '_PERK_DESC' in line)
              and line != 'outputText(monster.hairColor)' and not DESCRIPTOR.match(line)
              and not isolated_description(line)
              and not (scope == 'Areas/Bog/PhoukaScene' and 'phoukaName()' in line)
              and not re.match(r'outputText\(\s*(?:Utils\.)?[Nn]um2Text\(',line)
              and not (scope == 'Places/TelAdre/Katherine' and line.startswith('outputText(hairColor +'))):
            return line
        out = []
        pos = 0
        for m in lexer.finditer(line):
            literal = m[0]
            if scope is None and literal[0] in ('"', "'") and literal[-2:-1] == ' ':
                # Keep intentional English spacing elsewhere, but don't insert
                # it between Chinese prefixes and composed anatomy descriptions.
                rest = re.match(r'(?:,"(?:combat|p0)")?\)\s*',line[m.end():])
                if rest and DESCRIPTOR.match(line,m.end()+rest.end()):
                    literal = literal[:-1].rstrip(' ') + literal[-1]
            # Some split plural endings also carry the space before the
            # next English word. Only drop them in translated expressions.
            if scope is not None and re.fullmatch(r'"e?s[ \t]*"', literal) and (
                    line[:m.start()].rstrip().endswith(('+', '?', ':')) or
                    re.search(r'cockMultiple\(\s*(?:"[ \t]*"\s*,\s*)?$', line[:m.start()])):
                literal = '""'
            elif scope is not None and re.fullmatch(r'"\]?[.!?,;]+[ \t]*(?:\\[rn])*"',literal):
                # The closing bracket of a numbered tag is part of the
                # suffix, e.g. "[cock " + n + "].  ". Keep it and line breaks.
                literal = re.sub(r'\.{3,}', '……', literal).translate(PUNCTUATION)
            out.extend((convert(line[pos:m.start()]), literal))
            pos = m.end()
        return ''.join(out) + convert(line[pos:])

    # Restrict rewriting to outputText's arguments, even on lines containing
    # conditions, callbacks, several statements or multi-line narration.
    start = None
    pos = depth = 0
    out = []
    for m in TOKENS.finditer(s):
        if m[0] == '(':
            if start is not None:
                depth += 1
            elif s[max(0, m.start()-10):m.start()] == 'outputText':
                start = m.start()-10
        elif m[0] == ')' and start is not None:
            if depth:
                depth -= 1
                continue
            end = m.end()
            out.extend((s[pos:start], expression(s[start:end])))
            pos = end
            start = None
    return ''.join(out) + s[pos:]


def legendary_choices(s):
    # Several different bases can produce the same legendary equipment.
    # Label the item that will disappear. Keep the result's full description
    # in the hint even if the original button is disabled.
    s = s.replace('import coc.view.ButtonDataList;', 'import coc.view.ButtonDataList;\nimport coc.view.ButtonData;')
    s = s.replace('var selectMenu:ButtonDataList = new ButtonDataList();',
                  r'''outputText("\n持有宝石：" + player.gems + " 颗。选择一件底材，立即消耗该装备、3 枚辉光碎片和 20,000 颗宝石。");
            var selectMenu:ButtonDataList = new ButtonDataList();''')
    s = s.replace('selectMenu.add(item.id, curry(improveItem',
                  'var upgradeChoice:ButtonData = selectMenu.add(Han.tr(from.shortName,"item"), curry(improveItem')
    s = s.replace('"You need "+from.longName+', '"You need "+Han.tr(from.longName,"item")+')
    s = re.sub(r'(\.disableIf\(player\.gems < 20000,"You need at least 20 000 gems in order to create this item\.?"\);)',
               r'''\1
                upgradeChoice.toolTipHeader = Han.tr(from.longName,"item") + " → " + Han.tr(item.longName,"item");
                upgradeChoice.toolTipText = (upgradeChoice.enabled ? "消耗底材、3 枚辉光碎片和 20,000 颗宝石。" :
                    upgradeChoice.toolTipText) + "\\n" + item.description;''', s)
    return s


def apply_scenes(home, classes, save, *, extras=True):
    buff_scopes = {}
    missing_sites = []
    for scope, table in scene_tables(home):
        if scope == SHOP_SCOPE or not table:
            continue
        p = classes / 'classes/Scenes' / (scope + '.as')
        if not p.is_file():
            continue  # Kept for the next upstream comparison.
        s = p.read_text('utf-8-sig')
        if scope == 'Areas/HighMountains/CockatriceScene':
            s = s.replace('(num2Text(kids))', 'String(kids)')
        if scope == 'NPCs/Lily':
            # These palette values are persisted by LilyFollower.
            s = re.sub(r'\+ (LilyFollower\.Lily(?:SkinTone|HairColor)) \+', r'+ Han.color(\1) +', s)
        if scope in ('NPCs/LatexGirl', 'NPCs/ValeriaScene'):
            # These English endings are separate output calls, not part of
            # a translated phrase. Keep words starting with s/es intact.
            s = re.sub(r'if\(player\.(?:cockTotal\(\) (?:>|==) [12]|hasFuckableNipples\(\)|hasVagina\(\))\) outputText\("e?s"\);', '', s)
            s = s.replace('outputText(".");', 'outputText("。");')
        if scope == 'NPCs/ValeriaScene':
            s = s.replace('formatStringArray(list)', 'list.join("、")')
            s = s.replace('outputText("s");', '')  # An extra, unconditional suffix after "urethra".
            s = s.replace('outputText(" " + (monster as GooGirl).gooColor6());',
                          'outputText("和" + (monster as GooGirl).gooColor6());')
        if scope == 'NPCs/SheilaScene':
            # Both the encounter and the monster use this label. Fractional
            # corruption steps use the same cup as the appearance screen.
            s = s.replace('return Appearance.BREAST_CUP_NAMES[flags[kFLAGS.SHEILA_CORRUPTION] / 5];',
                          'return Han.tr(Appearance.breastCup(flags[kFLAGS.SHEILA_CORRUPTION] / 5)).replace("-cup"," 杯");')
            s = s.replace('player.cockVsClitCockLenght(player, player.cockThatFits(32))',
                          'Han.dimension(Math.round(player.cockVsClitCockLenghtNumber(player, player.cockThatFits(32))))')
            # The following speech also continues on the taur branch,
            # which omits the physical action and the opening quotation.
            s = s.replace('as wooden as you in the sack");',
                          'as wooden as you in the sack");\n\t\telse outputText("“<i>你在床上可真像块木头");')
            s = s.replace('if(player.cockTotal() == 2) outputText("  Both");',
                          'outputText("“<i>");\n\t\t\tif(player.cockTotal() == 2) outputText("  Both");')
            s = s.replace('if (player.cockTotal() > 1) outputText("s");', '')
            s = s.replace('addButton(1,"WormsSuitYou",sheilaAnalHateFuckAGoGoGETYOUSOMEWORMS);',
                          'addButton(1,"WormsSuitYou",sheilaAnalHateFuckAGoGoGETYOUSOMEWORMS).hint("移除你身上的寄生虫，腐化 +10。之后不再在平原遇到 Sheila。");')
            s = s.replace('addButton(1,"Ruin Them",jojoRuinsTheAnalHateFuck,true);',
                          'addButton(1,"Ruin Them",jojoRuinsTheAnalHateFuck,true).hint("Jojo 将离开，你也不再在平原遇到 Sheila。腐化 +10，欲望升至上限。");')
        if scope == 'NPCs/Sheila':
            s = s.replace('+ player.skinFurScales() +', '+ Han.phrase(player.skinFurScales) +')
        if scope == 'NPCs/Shouldra':
            s = s.replace('+ weaponVerb + " " + a + short +', '+ weaponVerb + "，" + a + short +')
            s = s.replace('+ Appearance.hipDescription(player) +', '+ Han.phrase(Appearance.hipDescription, player) +')
        if scope == 'NPCs/Tyrantia':
            s = s.replace('what " + pronoun1 + " sees.', 'what " + "自己" + " sees.')
        if scope == 'Places/Boat/SharkGirlScene' and 'Defeated, you pathetically try to swim back to the boat but the' in table:
            # In this one encounter the upstream adjective has lost its noun.
            # The previous sentence already identifies the shark in Chinese.
            s = re.sub(r'(?<=but the "\);)\s*if \(flags\[kFLAGS.SHARK_OR_TIGERSHARK_GIRL\] == 2\) outputText\("tiger "\);','',s)
        if scope == 'Dungeons/DeepCave/EncapsulationPod':
            s = s.replace('+ game.player.legs() +', '+ Han.phrase(game.player.legs) +')
            s = s.replace('+ game.player.armorName +', '+ Han.armor(game.player.armorName) +')
        if scope == 'Dungeons/DeepCave':
            s = s.replace('outputText("and " + sMultiCockDesc() + " unloads,', 'outputText(sMultiCockDesc() + " unloads,')
        if scope == 'Dungeons/BeeHive':
            s = s.replace('+(first ? "a":"the")+', '+')
        if scope == 'Dungeons/DesertCave' and any(k.endswith('agonizingly sweet puss') for k in table):
            # Both English inflections complete the noun in the preceding call.
            s = re.sub(r'if\s*\(y < 0\) outputText\("y"\);\s*else outputText\("ies"\);', '', s)
        if scope == 'Areas/Bog/ChameleonGirl':
            # Keep the palette picked for the combat description for the later
            # narrative as well. This enemy does not store it in the skin layer.
            s = s.replace('public function ChameleonGirl()', 'public var patternColors:Array;\n\t\tpublic function ChameleonGirl()')
            s = s.replace('var skinToneAdj:Array = randomChoice(SKIN_VARIATIONS);',
                          'var skinToneAdj:Array = randomChoice(SKIN_VARIATIONS);\n\t\t\tpatternColors = skinToneAdj;')
            s = re.sub(r'\+ (skinToneAdj\[[01]\]) \+', r'+ Han.scene(\1,"Areas/Bog/ChameleonGirl") +',s)
        if scope == 'Areas/Bog/ChameleonGirlScene':
            # The original intro reads the *previous* encounter's creature.
            s = s.replace('if (flags[kFLAGS.TIMES_MET_CHAMELEON] == 0) {',
                          'var chameleon:ChameleonGirl = new ChameleonGirl();\n\t\t\tif (flags[kFLAGS.TIMES_MET_CHAMELEON] == 0) {')
            intro, start, battle = s.partition('startCombat(new ChameleonGirl());')
            if not start:
                raise ValueError('ChameleonGirlScene: 未找到战斗起点')
            intro = intro.replace('monster.bodyColor','chameleon.patternColors[0]').replace('monster.skinAdj','chameleon.patternColors[1]')
            battle = battle.replace('monster.bodyColor','ChameleonGirl(monster).patternColors[0]')
            s = re.sub(r'\+ ((?:chameleon|ChameleonGirl\(monster\))\.patternColors\[[01]\]) \+',
                       r'+ Han.scene(\1,"Areas/Bog/ChameleonGirl") +',intro + 'startCombat(chameleon);' + battle)
        if scope == 'Areas/Bog/LizanRogue':
            s = s.replace('+ bodyColor +', '+ Han.scene(skinToneAdj,"Areas/Bog/LizanRogue") +')
        if scope == 'Areas/Bog/LizanRogueScene':
            # The non-combat path never spawns an enemy. Don't borrow the
            # previous monster's skin tone when no lizan has been constructed.
            s = s.replace('+ monster.bodyColor +',
                          '+ (monster is LizanRogue ? Han.scene(monster.bodyColor,"Areas/Bog/LizanRogue") : "") +')
        if scope in ('Areas/Bog/Phouka', 'Areas/Bog/PhoukaScene'):
            s = re.sub(r'"((?:\\n)*)\s*The " \+ (?=(?:this\.short|phoukaName\(\)))',r'"\1" + ',s)
            s = s.replace('this.long = "" + this.short +', 'this.long = Han.enemy(this,this.short) +')
        if scope == 'Areas/Swamp/CorruptedDrider':
            # The local eye color in the description isn't copied to bodyColor.
            # Reuse the same roll in the introduction and subsequent narration.
            s = s.replace('public function CorruptedDrider()', 'public var eyeDescription:String;\n\t\tpublic function CorruptedDrider()')
            s = s.replace('var pierced:Boolean =', 'eyeDescription = Han.scene(skinTone,"Areas/Swamp/CorruptedDrider");\n\t\t\tvar pierced:Boolean =')
            s = s.replace('+ skinTone +', '+ eyeDescription +')
            s = s.replace('+ hairColor +', '+ Han.scene(hairColor,"Areas/Swamp/CorruptedDrider") +')
        if scope == 'Areas/Swamp/CorruptedDriderScene':
            s = s.replace('drider.bodyColor', 'drider.eyeDescription')
            s = s.replace('monster.bodyColor', 'CorruptedDrider(monster).eyeDescription')
            s = s.replace('+ monster.hairColor +', '+ Han.scene(monster.hairColor,"Areas/Swamp/CorruptedDrider") +')
        if scope == 'Dungeons/Factory':
            # The second branch prints the variant without the optional organ.
            s = s.replace('else if (player.hasBalls()) outputText(multiCockDescriptLight() + " and " + vaginaDescript(0));',
                          'else outputText(multiCockDescriptLight() + " and " + vaginaDescript(0));')
        if scope == 'Areas/Swamp/MaleSpiderMorphScene':
            # Frot checks the lower bound instead of the capacity ceiling.
            s = re.sub(r'"Req\. dick with area smaller than "(?= \+ monster\.analCapacity\(\),\s*player\.findCock\(1, monster\.analCapacity\(\), -1\))',
                       '"需要阴茎面积不小于"',s)
        if scope == 'Dungeons/AnzuPalace/AnzuScene':
            s = s.replace('friends that you’ve made in Tel’Adre." + camp.hasCompanions() ?',
                          'friends that you’ve made in Tel’Adre." + (camp.hasCompanions() ?')
            s = s.replace('camp come to mind as you talk about them." : "");',
                          'camp come to mind as you talk about them." : ""));')
        if 'You deflect and block every' in table:
            s = s.replace(' + weaponVerb + " " + a + short + " throws at you."',
                          ' + weaponVerb + "，" + a + short + " throws at you."')
        if scope in ('Dungeons/DenOfDesire/HeroslayerOmnibus', 'Areas/Swamp/SpiderMorphMob', 'NPCs/Ceraph'):
            s = s.replace(' + pronoun3 + " " + weaponVerb', ' + weaponVerb')
            s = s.replace(' + pronoun3 + " powerful "', ' + " powerful "')
            if scope == 'Areas/Swamp/SpiderMorphMob':
                s = s.replace(' + weaponVerb + ', ' + "爪击" + ')
        if scope == 'Places/Bazaar/Cinnabar':
            s = s.replace('player.cockHead(x) + " of your " + cockDescript(x)',
                          'cockDescript(x) + " of your " + player.cockHead(x)')
        if scope == 'NPCs/Vapula':
            # Joy explicitly stays. Only announce departures for Amily and Jojo.
            s = s.replace('else outputText(" has ");\n\t\t\t\toutputText("moved out.");',
                          'else if (amily || flags[kFLAGS.JOJO_BIMBO_STATE] != 3) outputText(" has ");\n'
                          '\t\t\t\tif (amily || flags[kFLAGS.JOJO_BIMBO_STATE] != 3) outputText("moved out.");')
        if scope == 'NPCs/HelFollower':
            # Only the non-pregnant branch later describes drinking alcohol.
            s = s.replace('if(helSpawnScene.helPregnant()) outputText("beer ");',
                          'if(!helSpawnScene.helPregnant()) outputText("beer ");')
            s = re.sub(r'formatStringArray\((partArray|fluidArray|list)\)', r'\1.join("、")', s)
        if scope == 'NPCs/HelSpawnScene':
            # As in the birth epilogue, the player's daughter uses parent ID 0.
            s = s.replace('if(flags[kFLAGS.HELSPAWN_DADDY] == 1) outputText("your ");',
                          'if(flags[kFLAGS.HELSPAWN_DADDY] == 0) outputText("your ");')
        if scope == 'Monsters/PriscillaScene':
            s = s.replace('", "+player.mf("stud","slut")', '"，"+player.mf("stud","slut")')
            s = s.replace(r'+ ".\n\n");', r'+ "。\n\n");')
        if scope == 'Quests/UrtaQuest':
            # During the quest player is Urta; the embrace describes her
            # partner's lower body, just like the taur and naga branches.
            s = s.replace('else if(player.isGoo()) outputText("  " + player2.mf("His","Her") + " soft, squishy goo-body',
                          'else if(player2.isGoo()) outputText("  " + player2.mf("His","Her") + " soft, squishy goo-body')
            s = s.replace('player2.mf("guy","girl") + ", " + player2.short',
                          'player2.mf("guy","girl") + "，" + player2.short')
            # Only the pre-departure visit describes the Champion while
            # player is Urta. Later scenes have already switched back.
            a = s.index('private function urtaPutsHerDickInPCsWithDicks(')
            b = s.index('private function snuggleWithUrta(', a)
            visit = s[a:b]
            visit = visit.replace('if(player2.cockTotal() > 1) outputText("s");', '')
            visit = visit.replace('player2.mf("his","her") + " " + player2.', 'player2.mf("his","her") + "的" + player2.')
            visit = visit.replace('player2.mf("his","her") + " ");', 'player2.mf("his","her") + "的");')
            visit = visit.replace('outputText(", " + player2.mf', 'outputText("，" + player2.mf')
            visit = visit.replace('+ ".  " + player2.mf', '+ "。" + player2.mf')
            visit = visit.replace('pleasure of being filled by " + player.mf', 'pleasure of being filled by " + player2.mf')
            visit = visit.replace('if(player.vaginaType() != 5)', 'if(player2.vaginaType() != 5)')
            visit = re.sub(r'player2\.pregnancyIncubation > 0 && player2?\.pregnancyIncubation < sceneHunter\.adjustPregEventTimer\(150, player\.buttPregnancyType\)',
                           'player2.pregnancyIncubation > 0 && player2.pregnancyIncubation < sceneHunter.adjustPregEventTimer(150, player2.pregnancyType)', visit)
            s = s[:a] + visit + s[b:]
            # The final choice follows resetToPC(). Address the active
            # character and describe the same pregnancy as the timer.
            a = s.index('public function urtaArrivesAtCampForFukks(')
            b = s.index('private function finishQuest(', a)
            ending = s[a:b].replace('player2.short', 'player.short')
            ending = ending.replace('if(player.cockTotal() > 1) outputText("s");', '')
            ending = ending.replace('player.pregnancyIncubation < sceneHunter.adjustPregEventTimer(150, player.buttPregnancyType)',
                                    'player.pregnancyIncubation < sceneHunter.adjustPregEventTimer(150, player.pregnancyType)')
            s = s[:a] + ending + s[b:]
            s = s.replace('outputText(".");', 'outputText("。");')
        if scope == 'Dungeons/TwilightGrove':
            s = s.replace('playerIsAlraune()?"your":"the"', 'playerIsAlraune()?"your":""')
            s = s.replace('+(player.gender == 3 ? "s":"")+" slither"+(player.gender == 3 ? "s":"")', '+" slither"')
            # The two variations describe mutually exclusive outcomes, and
            # only those outcomes need the opening possessive.
            s = s.replace('outputText("Your "+(player.hasCock()?"[cock] tingles as it slowly',
                          'outputText((player.hasCock()?"Your ":"")+(player.hasCock() && player.gender != 3?"[cock] tingles as it slowly')
        if scope in ('Dungeons/HelDungeon', 'Places/TelAdre/Scylla'):
            s = s.replace('if(player.cockTotal() > 1) outputText("s");', '')
        if scope == 'NPCs/SophieBimbo':
            # Other branches still use this suffix in English.
            a = s.index('function beNice():void')
            b = s.index('function beRough():void', a)
            s = s[:a] + s[a:b].replace('if(player.cockTotal() > 1) outputText("s");', '') + s[b:]
        if scope == 'Monsters/ImpScene':
            # The use and removal of the toy are two optional sentences,
            # not inventory operations. Describe it only when actually owned.
            s = s.replace('if (player.hasKeyItem("Dildo") < 0 && player.hasKeyItem("Deluxe Dildo") < 0) outputText(',
                          'if (player.hasKeyItem("Dildo") >= 0 || player.hasKeyItem("Deluxe Dildo") >= 0) outputText(')
            s = s.replace(' + (player.cocks.length == 1 ? "s" : "")', '')
            s = s.replace('if (player.isLiliraune()) outputText("s");', '')
            s = s.replace('if(player.totalNipples() > 2) outputText("s");', '')
            # Both possessives refer to the same character in this paragraph.
            s = s.replace('if (player.isLiliraune()) outputText(" your");\n            else outputText(" her");',
                          'if (player.isLiliraune()) outputText(" her");\n            else outputText(" your");')
            s = s.replace('if(player.totalNipples() == 2) outputText("both");',
                          'if(player.totalNipples() == 2) outputText("两个");')
            s = s.replace('completely engulfed in your " + biggestBreastSizeDescript() + "."',
                          'completely engulfed in your " + biggestBreastSizeDescript() + "。"')
            # In v3 both body variants clear the screen just after the item
            # was used. Print its confirmation after that clear, not before.
            notice = re.search(r'outputText\("You first unwrap the condom wrapper [^\n]*?\);',s)
            if notice:
                s = s.replace(notice[0], '')
                s = s.replace('outputText("With a demonic smile you grab the insensible imp',
                              'if (condomed) ' + notice[0] + '\n\t\t\t\toutputText("With a demonic smile you grab the insensible imp')
            s = s.replace('cockDescript(x) + ", ");', 'cockDescript(x) + "，");')
            s = s.replace('cockDescript(toMouth) + " makes it a little bit deeper', 'cockDescript(toAss) + " makes it a little bit deeper')
            s = s.replace('"You groan in pleasure and slide your " + cockDescript(toAss)',
                          '"You groan in pleasure and slide your " + cockDescript(toMouth)')
            s = s.replace('eAssholeDescript() + ".  ");','eAssholeDescript() + "。");')
            s = s.replace('else outputText(".  ");','else outputText("。");')
            s = s.replace('outputText(monster.capitalA + " swarms', 'outputText(Han.enemy(monster,monster.capitalA) + " swarms')
            s = s.replace(' + (player.hasBreasts() ? "and [allbreasts] " : ""));',
                          ' + (player.hasBreasts() ? "and [allbreasts] " : "") + "。");')
        if scope == 'Monsters/WerefoxScene':
            s = s.replace('(isFemale?"fe":"")', '(isFemale?"fe":"男性")')
        if scope == 'Monsters/WerewolfFemaleScene':
            s = s.replace(r'outputText("!\"\n\n");',r'outputText("！”\n\n");')
            s = s.replace(r'outputText(".\n\n")',r'outputText("。\n\n")')
        if scope == 'Monsters/GoblinScene':
            # Default = class name. In prose the elder uses her own fourth
            # variant, or the caster variant if the story only supplies three.
            s = s.replace(': monster is Priscilla ? "elder"',
                          ': monster is Priscilla ? (elder == "elder" && shaman != "shaman" ? shaman : elder)')
            s = s.replace('goblinClass() != "shaman" ?', '!(monster is GoblinShaman || monster is Priscilla) ?')
            s = re.sub(r'if \(player\.(?:cocks\.length > 1|cockTotal\(\) (?:>|==|>=) \d|isLiliraune\(\))\) outputText\("s"\);', '', s)
            # The Liliraune option repeats the same line after the question.
            s = s.replace(r'outputText(".\"\n\n" +',r'outputText("。”\n\n" +')
            s = s.replace('"You");\n        if (player.isLiliraune()) outputText("<i>even for a triple girl party</i>");', '"You");')
            s = s.replace('outputText("the base of your " + cockDescript(0));',
                          'outputText("the base of your " + cockDescript(0) + "的根部");')
            s = s.replace('"one of your " + player.multiCockDescriptLight() + " comes to rest',
                          '"one of your " + player.multiCockDescriptLight() + "中有一根" + " comes to rest')
            s = s.replace('outputText(".  ");','outputText("。");').replace(r'outputText(".\n\n");',r'outputText("。\n\n");')
            s = s.replace('player.mf("slut", "stud")','player.mf("stud", "slut")')
            s = s.replace('player.cockHead(x) + " of your " + player.cockDescript(x)',
                          'player.cockDescript(x) + " of your " + player.cockHead(x)')
            s = s.replace('outputText(" of your " + player.cockDescript(x) + " visibly pulses',
                          'outputText(" visibly pulses')
            s = s.replace('outputText(".  The ");', 'outputText(".  The " + player.cockDescript(x) + " of your ");')
            s = s.replace('if (player.biggestLactation() < 3) outputText("weep',
                          'else if (player.biggestLactation() < 3) outputText("weep')
            s = s.replace(r'+ ".  ");', r'+ "。");')
        if scope == 'UniqueSexScenes':
            # These two identical tests choose only the disabled hint.
            s = s.replace('if (monster.hasPerk(PerkLib.EmptyVessel) || player.hasPerk(PerkLib.SpiritualHunger)) btnSet.push(false,',
                          'if (!player.hasPerk(PerkLib.EmptyVessel) && !player.hasPerk(PerkLib.SpiritualHunger)) btnSet.push(false,')
            s = s.replace(' + monster.pronoun3);', ' + "[monster his]");')
            s = s.replace('if (player.hasCock()) outputText(player.cockDescriptShort());',
                          'if (player.hasVagina() && player.hasCock()) outputText("和");\n'
                          '\t\t\tif (player.hasCock()) outputText(player.cockDescriptShort());')
            s = s.replace('if (monster.hasVagina()) outputText("girlcum");',
                          'if (monster.hasVagina() && monster.hasCock()) outputText("和");\n'
                          '\t\t\tif (monster.hasVagina()) outputText("girlcum");\n'
                          '\t\t\tif (monster.isGenderless()) outputText("体液");')
            s = s.replace('if (monster.hasCock()) outputText(" [monster cock] hardening',
                          'if (monster.isGenderless()) outputText("身子不住发抖");\n'
                          '\t\t\tif (monster.hasCock()) outputText(" [monster cock] hardening')
            s = s.replace('monster.cockDescriptShort()+","', 'monster.cockDescriptShort()+"，"')
            s = s.replace('monster.breastDescript(0)+","', 'monster.breastDescript(0)+"，"')
            s = s.replace('monster.vaginaDescript()+""', 'monster.vaginaDescript()+"，"')
            s = s.replace(r'+".\n\n");',r'+"。\n\n");').replace(r'+ ".\n\n");', r'+ "。\n\n");')
            s = s.replace(' + ". ");',' + "。");')
        if scope == 'Pregnancy':
            s = re.sub(r'(?<!\.)\b((?:player\.)?vaginaDescript)\(womb\["womb"\]\)',
                       r'Han.phrase(\1,womb["womb"])',s)
            s = s.replace(' + " " + emberScene.emberMF("he", "she")', ' + "，" + emberScene.emberMF("he", "she")')
            s = s.replace(r'+ ".\n");', r'+ "。\n");')
            s = s.replace(' + ".");', ' + "。");')
            s = s.replace('num2Text(player.statusEffectv3(StatusEffects.Eggs)) + " "',
                          'String(player.statusEffectv3(StatusEffects.Eggs)) + " 枚"')
        if scope == 'FollowerInteractions':
            s = s.replace('outputText(" her " + amilyScene.amilyCock()', 'outputText("她自己的" + amilyScene.amilyCock()')
            s = s.replace(r'amilyScene.amilyTits() + ".\n\n"', r'amilyScene.amilyTits() + "之间。\n\n"')
        if scope == 'NPCs/Aiko':
            s = s.replace(' + bugId);',' + Han.scene(bugId,"NPCs/Aiko") + "（" + bugId + "）");')
        if scope == 'NPCs/DriderTown':
            # Display only clutches that hatch on this visit, not the first slot.
            now = ' + '.join(f'(BelisaKidsEggsHatching{i} == 1 ? BelisaKidsEggs{i} : 0)' for i in ('','1','2'))
            s = s.replace('", with "+BelisaKidsEggs+', '", with "+(' + now + ')+')
            s = s.replace('"This Pod had "+TyrantiaKidsEggs+', '"This Pod had "+kidsHatched+')
        if scope == 'NPCs/CeaniScene':
            s = s.replace('", "+flags[kFLAGS.FOLLOWER_AT_FISHERY_', '"、"+flags[kFLAGS.FOLLOWER_AT_FISHERY_')
            s = s.replace('if (camp.FisheryWorkersCount() > 1) outputText("es");','')
        if scope in ('NPCs/CelessScene','NPCs/TyrantiaFollower','Places/DemonLair'):
            s = legendary_choices(s)
        if scope == 'NPCs/CelessScene':
            s = s.replace('noteStr : warningStr + hintStr)', 'noteStr : warningStr)')
        if scope == 'NPCs/UrtaPregs':
            s = s.replace('num2Text(urtaKids()) + " kids"', 'String(urtaKids()) + " 个孩子"')
            s = s.replace('if(flags[kFLAGS.URTA_KIDS_MALES] == 1) outputText("son");',
                          'if(flags[kFLAGS.URTA_LATESTBORN_GENDER] == 1) outputText("son");')
            s = s.replace('if(urtaKids() == 1) outputText("him");',
                          'if(flags[kFLAGS.URTA_LATESTBORN_GENDER] == 1) outputText("him");')
            s = s.replace('urtaKidsText("s","s","")','""').replace('urtaKidsText("","","s")','""')
            s = s.replace('"sel" + urtaKidsText("f","f","ves")','"自己"')
        if scope == 'NPCs/IzmaelScene':
            s = s.replace('toggleIzmaelVirility).hint(flags[kFLAGS.IZMA_PREGNANCY_ENABLED]',
                          'toggleIzmaelVirility).hint(flags[kFLAGS.IZMA_PREGNANCY_DISCUSSED] == 0 ? '
                          '"先和 Izmael 谈谈草药。即使服药，和他交合后仍可能怀孕。" : flags[kFLAGS.IZMA_PREGNANCY_ENABLED]')
        if scope in ('NPCs/JojoScene', 'NPCs/CeraphScene'):
            s = s.replace('if (player.cockTotal() > 1) outputText("s");', '')
        if scope == 'NPCs/JojoScene':
            s = s.replace('"HotDog", joJoyHotDog);',
                          '"HotDog", joJoyHotDog).hint(player.hasCock() ? "从身后靠近 Joy。" : "此段按有阴茎的角色描写。当前形态建议换一种互动。");')
            s = s.replace('outputText("The ");','')
        if scope == 'NPCs/CeraphFollowerScene':
            s = s.replace('.disableIf(!player.isGenderless(), "Not for genderless!")',
                          '.disableIf(!player.isGenderless(), "此选项在当前版本中仅无性别角色可用。")')
            s = s.replace('"Urta Play", ceraphUrtaRoleplay)',
                          '"Urta Play", ceraphUrtaRoleplay).hint("本版只允许无性别角色选择，但后续剧情仍会读取生殖器信息，可能报错。建议先另存一档。")')
        if scope == 'NPCs/AikoScene':
            s = s.replace(r'Yes, that’s a good slut…":"") +"\n\n]"', r'Yes, that’s a good slut…":"") +"\n\n"')
            s = s.replace('+((player.cumQ() <= 150))? "You let out a loud moan',
                          '+((player.cumQ() <= 150)? "You let out a loud moan')
            s = s.replace(r'with your musky man-butter.")+"\n\n")', r'with your musky man-butter.")+"\n\n"))')
        if scope == 'NPCs/IsabellaFollowerScene':
            s = s.replace(r'if (flags[kFLAGS.SCENEHUNTER_PRINT_CHECKS]) outputText("\n<b>Isabella is pregnant!',
                          r'if (flags[kFLAGS.SCENEHUNTER_PRINT_CHECKS] && isabellaScene.pregnancy.isPregnant) outputText("\n<b>Isabella is pregnant!')
            s = s.replace('if (player.shortestCockLength() > 9)', 'if (player.shortestCockLength() >= 9)')
        if scope == 'NPCs/AyaneFollower':
            s = s.replace('ayaName("Ayane ", "By the way, my name', 'ayaName("", "By the way, my name')
        if scope == 'NPCs/AetherTwinsFollowers':
            s = s.replace(r'+type+"s.\n\n"', r'+type+"。\n\n"')
        if scope in ('Areas/DeepSea/Kraken', 'Areas/DeepSea/JuvenileAbyssalShark', 'NPCs/Grayda'):
            s = re.sub(r'outputText\("The "\s*\+\s*this\.short\s*\+', 'outputText(this.short +', s)
        if scope == 'Areas/Desert/NagaScene':
            s = s.replace(' + monster.a + " [monster name]."', ' + " [monster name]."')
        if scope == 'Areas/Lake/FetishZealot':
            # The outfit changes happen in the middle of combat. The new
            # long description uses the actual rank, not the base enemy type.
            s = s.replace('long = "The "+this.short+', 'long = "The "+Han.enemy(this,this.short)+')
        if scope == 'NPCs/Jeniffer':
            s = s.replace('outputText("The "+short+', 'outputText(short+')
        if scope == 'NPCs/ArianScene':
            s = s.replace('buffer += arianChestAdjective() + " ";', 'buffer += arianChestAdjective();')
            s = s.replace(' + spell + ', ' + Han.tr(spell,"status") + ')
        if scope == 'NPCs/AmilyScene':
            # The original clothes flag is the string "rags" until the player
            # gifts an outfit. Use the same test as the gift menu.
            s = s.replace('return flags[kFLAGS.AMILY_CLOTHING] ? "clothes"',
                          'return flags[kFLAGS.AMILY_CLOTHING] == 1 ? "clothes"')
            s = s.replace('outputText(amilyKid + ".', 'outputText(amilyKid + "。')
            s = s.replace('if (!izmaScene.pregnancy.isPregnant) outputText("cum-");',
                          'if (!pregnancy.isPregnant) outputText("cum-");')
            s = s.replace('if (!pregnancy.isPregnant) outputText("jizz-bloated");',
                          'if (!izmaScene.pregnancy.isPregnant) outputText("jizz-bloated");')
            s = s.replace('if(player.hasBalls()) outputText(" and ");','if(player.hasBalls()) outputText("，");')
            s = s.replace('else if(player.hasBalls()) outputText("; ");','else if(player.hasBalls()) outputText("；");')
            s = s.replace('if(player.hasVagina() && player.hasCock()) outputText(" and ");',
                          'if(player.hasVagina() && player.hasCock()) outputText("，");')
            s = s.replace('if(player.hasVagina()) outputText("and ");','if(player.hasVagina()) outputText("，");')
            s = s.replace('? "lumps begin forming" :"fuzzy lumps begin forming"',
                          '? "fuzzy lumps begin forming" :"lumps begin forming"')
            s = s.replace(' + chosenPart + ', ' + (part == 3 ? "阴茎" : part == 4 ? "臀部" : chosenPart) + ')
            s = s.replace('return addButton(num, item.shortName, fun)', 'return addButton(num, Han.tr(item.shortName,"item"), fun)')
            s = s.replace(r'Appearance.breastCup(flags[kFLAGS.AMILY_CUP_SIZE]) + "s.\n\n"',
                          r'Appearance.breastCup(flags[kFLAGS.AMILY_CUP_SIZE]) + "。\n\n"')
        if scope == 'Areas/HighMountains/MinervaCorruption':
            # Only the two lines of dialogue in the shared scene use loss.
            s = s.replace('suckMinervaShared();', 'suckMinervaShared(true);')
            s = s.replace('if (!player.canGetPregnant()) outputText("Spreading her thick fertile thighs apart Minerva',
                          'if (player.canGetPregnant()) outputText("Spreading her thick fertile thighs apart Minerva')
            s = s.replace(' + isLover ? "take that bath now." : "get started on your new romance.");',
                          ' + (isLover ? "take that bath now." : "get started on your new romance."));')
            s = s.replace(' + (player.cockTotal() > 1 ? "s" : "") + ', ' + ')
        if scope == 'Areas/HighMountains/MinervaPurification':
            s = s.replace('if (player.hasVagina()) outputText("mother");\n\t\t\toutputText(" of a whole new race',
                          'if (player.hasVagina()) outputText("mother");\n\t\t\telse if (!player.hasCock()) outputText("始祖");\n'
                          '\t\t\toutputText(" of a whole new race')
        if scope == 'Camp/HclassHeavenTribulation':
            s = s.replace('randomChoice(body_choice)+". "', 'randomChoice(body_choice)+"。"')
        if scope == 'Camp/CampMakeWinions':
            s = winion_text(s)
        if scope == 'Camp/UniqueCampScenes':
            s = s.replace('in defiance of flesh") + ". ");', 'in defiance of flesh") + "。");')
        if scope in ('Monsters/AbstractFleshGargoyle','Monsters/AbstractGargoyle'):
            s = s.replace(' + pronoun1 + ', ' + ')
            for attack in ('hammers','flaps'):
                pattern = r'(outputText\(capitalA \+ short \+ " ' + attack + r' [^\n]*\);\s*player\.takePhysDamage\(damage, true\);)'
                s = re.sub(pattern, r'\1' + '\n\t\toutputText(" 点。");',s)
            s = s.replace('if (!player.hasPerk(PerkLib.Resolute)) player.createStatusEffect(StatusEffects.Stunned, 1, 0, 0, 0);',
                          'if (!player.hasPerk(PerkLib.Resolute)) { outputText("你被掀翻在地，陷入眩晕。"); player.createStatusEffect(StatusEffects.Stunned, 1, 0, 0, 0); }')
        if scope == 'Monsters/AbstractSuccubus':
            s = s.replace('outputText("The ");','').replace(' + pronoun2 + ', ' + ')
        if scope == 'Monsters/HollowScene':
            s = s.replace('addButtonIfTrue(0, "Souleater",',
                          r'outputText("对手已经倒下。噬魂会杀死对手，恢复最多 30% 的饱腹度、魂力和生命值，腐化 +10。");'
                          '\n\t\t\taddButtonIfTrue(0, "Souleater",')
        if scope == 'Monsters/LightElfScene':
            s = s.replace('addButtonIfTrue(3, "Tame It",',
                          'outputText("你击败了光明精灵。要尝试驯服她吗？");\n\t\t\taddButtonIfTrue(3, "Tame It",')
        if scope == 'Monsters/IvorySuccubusScene':
            s = s.replace(r'+ ".\n\n");', r'+ "。\n\n");')
        if scope == 'Monsters/MimicScene':
            # The encounter numbers its disguises from 1, but Mimic's
            # constructor, portraits and combat properties start at 0. Only
            # align the narration, not the roll, fight or post-combat effects.
            story, end, result = s.partition('public function mimicTentacleEnd()')
            story = re.sub(r'(mimicAppearance [!=]= )([123])', lambda m: m[1]+str(int(m[2])-1), story)
            story = story.replace('player.totalBreasts() + " "', 'player.totalBreasts() + " 只"')
            story = story.replace('Descript() + "s")','Descript())').replace('Descript() + ". ")','Descript() + "。")')
            # A genderless character has no vaginal data for the optional
            # nipple-description adjectives.
            a, b = story.index('if (player.gender == 0)'), story.index('if (player.gender == 1)')
            neutral = re.sub(r'if \(player\.vaginas\[0\]\.vaginalLooseness < 2\) outputText\("small openings "\);.*?'
                             r'if \(player\.vaginas\[0\]\.vaginalWetness >= 4\) outputText\("spurting "\);',
                             'outputText("小口缓缓张开，开始渗出");',story[a:b],flags=re.S)
            s = story[:a] + neutral + story[b:] + end + result
        if scope == 'Camp/CampScenes':
            if extras:
                s = s.replace('mainView.nameBox.text = "Eldest";', 'mainView.nameBox.text = "长女";')
            # Shared punctuation at the end of optional clauses.
            s = s.replace(r'".\n\n"', r'"。\n\n"').replace(r'".</i>\"\n\n"', r'"。</i>\"\n\n"')
            s = s.replace('outputText(", "+player.statusEffectv', 'outputText("、"+player.statusEffectv')
            s = s.replace('+(daughtersCount > 1 ? "s":"")+". "', '+"。"')
            s = s.replace('if (flags[kFLAGS.ZENJI_PROGRESS] == 8 || flags[kFLAGS.ZENJI_PROGRESS] == 9) outputText("Zenji rests',
                          'if (!ZenjiScenes.isLover() && (flags[kFLAGS.ZENJI_PROGRESS] == 8 || flags[kFLAGS.ZENJI_PROGRESS] == 9)) outputText("Zenji rests')
            s = s.replace('if (flags[kFLAGS.FUCK_FLOWER_LEVEL] >= 4 || flags[kFLAGS.FLOWER_LEVEL] >= 4) outputText("At some point during the orgy,',
                          'if (amilyScene.amilyFollower() && !amilyScene.amilyCorrupt() && (flags[kFLAGS.FUCK_FLOWER_LEVEL] >= 4 || flags[kFLAGS.FLOWER_LEVEL] >= 4)) outputText("At some point during the orgy,')
            # Both E-class success texts close a heading commented out in v3.
            s = s.replace('//outputText("<b>You\'re now an Early Soul Ancestor.\\nYou can now create three additional clones.\\n");',
                          r'outputText("<b>你已突破至魂祖初期！\n");')
        if scope == 'Camp/Garden':
            # Use the original English names as recipe, combat and storage IDs.
            # The v3 battle menu reads only slots 1–6; slots 8–10 share a
            # single save key. Warn before storage rather than changing saves.
            s = re.sub(r'(addButton\(\d+, )""\+(PotionsBagSlot\d\dPotion)\+""(, PotionMenuUse, )',
                       r'\1Han.scene(\2,"Camp/Garden")\3', s)
            s = re.sub(r'-(\d\d)-: ', r'地块 \1　', s)
            s = re.sub(r'(\+GardenSlot(\d\d))\+" \(Time until harvest: "\+GardenSlot\2Time\+" hours\)"',
                       r'\1+(GardenSlot\2Time > 0 ? " (Time until harvest: "+GardenSlot\2Time+" hours)" : "（可收获）")',s)
            s = s.replace('outputText("In which slot do you want to store the crafted potion?");',
                          r'''outputText("In which slot do you want to store the crafted potion?");
        if (PotionsBagSlot07Cap > 0) outputText("\n\n<b>建议选第 1 至 6 格。</b>战斗中只能取用这六格的药剂。");
        if (PotionsBagSlot08Cap > 0) outputText("\n本版保存时第 8 至 10 格会共用一个药名，读档后可能错配或丢失药名。");''')
            s = s.replace('CraftingResult+"?"', 'CraftingResult+"？"').replace('CraftingResult+"."', 'CraftingResult+"。"')
            s = s.replace('if (plot > 0) {', 'if (plot > 0) {\n\t\t\toutputText("收获：" + Han.scene(IngredientName,"Camp/Garden") + " ×5。");')
            s = s.replace('count *= 3;\n\t\tswitch (Item2) {',
                          r'''count *= 3;
        outputText("\n\n本次存入药剂袋第 " + Item2 + " 格：" + Han.scene(resultName,"Camp/Garden") + " ×" + count + "。");
        switch (Item2) {''')
        if scope == 'Areas/HighMountains/MinervaScene':
            # These two lines are marked "If balls" and "If dick" in v3.
            s = s.replace(r'''if(player.balls == 0) outputText("\n\nThe siren's tongue proceeds''',
                          r'''if(player.hasBalls()) outputText("\n\nThe siren's tongue proceeds''')
            s = s.replace('if(player.hasVagina()) outputText("Thanks to her handy stimulation,',
                          'if(player.hasCock()) outputText("Thanks to her handy stimulation,')
        if scope == 'Places/TrollVillage/ElderStoreHut':
            s = s.replace('+ item2.name +', '+ item2.longName +')
        if scope == 'Places/DomsDomain':
            s = domain_text(s, extras=extras)
        if scope == 'Places/DemonLair':
            s = s.replace('"You\'re pernamently transformed!!!", !player.blockingBodyTransformations());',
                          '"You\'re pernamently transformed!!!", !player.blockingBodyTransformations(), '
                          '"突袭会使你变成魅魔并获得「无魂」特质。部分同伴可能离开。");')
            # The spoken promise says a month. The timer is actually decremented
            # once per day, so show the remaining time from the save itself.
            s = s.replace('addButtonDisabled(1, "Gift of wealth", "Gift of wealth");',
                          r'outputText("下次可领取礼物还需 " + player.statusEffectv1(StatusEffects.MeetXuviel2) + " 天。");'
                          '\n\t\t\t\taddButtonDisabled(1, "Gift of wealth", "Gift of wealth");')
            s = s.replace('player.keyItemvX("Radiant shard", 1)',
                          '(player.hasKeyItem("Radiant shard") < 0 ? 0 : player.keyItemvX("Radiant shard", 1))')
        if scope == 'Places/TheTrench':
            # The isolated "Y" also starts the naked version of a different
            # scene. In this one it only belongs to the clause about a vagina.
            s = s.replace('player.gender == 3?" and looking under y":"Y"',
                          'player.gender == 3?" and looking under y":player.hasVagina()?"Y":""')
            # A long first visit pushes the price below the fold, leaving
            # only Yes/No in view. Start the quote on its own page and name
            # the item that the actual purchase callback would deliver.
            s = re.sub(r'(private function theTrench(?:EquipmentShop|FoodStand)\w+\(\):void \{\s*)'
                       r'(?=outputText\([^\n]*\);\s*doYesNo\(Utils\.curry\(theTrench\w+Buy,(\w+\.\w+)\))',
                       r'\1clearOutput();\n\toutputText("<b>" + Han.tr(\2.shortName,"item") + "</b>　持有宝石 " + player.gems + " 颗\\n\\n");\n\t', s)
            # This stand, unlike the equipment shop, can overdraw gems.
            s = re.sub(r'doYesNo\(Utils\.curry\(theTrenchFoodStandBuy,(consumables\.\w+)\), theTrenchFoodStand\);',
                       r'if (player.gems < \1.value) outputText("\\n\\n<b>宝石不足，确认购买仍会扣款。购买后余额：" + (player.gems - \1.value) + " 颗。</b>");\n\t\g<0>', s)
            # In v3 the final callback consumes the items immediately, and the
            # key-item index can be truthy even when the diamond is missing.
            # Explain the actual button being offered without changing the gate.
            s = re.sub(r'addButton\(10, "Coronation", (theTrenchGraydaQuestNPCMissionsCoronationFinalPart1\)\.hint\("[^"]*"\);)',
                       r'''{
            outputText("\\n\\n<b>选择「永久加冕」会立刻消耗材料，永久变为阿里基公主。</b>");
            if (player.hasKeyItem("Liquid Diamond") < 0) outputText("\\n你还没有液态钻石，但本版已开放加冕。想先完成找材料的剧情，请暂时返回。");
            addButton(10, "永久加冕", \1
        }''', s)
        if scope == 'Places/Mindbreaker':
            # In v3 a missing cultist can be consumed by the opposite branch.
            # Warn before the player uses a charge; leave progression untouched.
            s = s.replace('.hint("Make one of your female pets into a new Mindbreaker.");',
                          '.hint((MindBreakerFetishMaleConvert == 0 || MindBreakerFetishFemaleConvert == 0) ? '
                          '"本版缺少男教徒或女教徒时，转化可能把人数扣成负数。建议两者都有后再用。" : '
                          '"Make one of your female pets into a new Mindbreaker.");')
        if scope == 'Places/WoodElves':
            s = s.replace('digging your [cock "+x+1+"]', 'digging your [cock "+(x+1)+"]')
            s = s.replace('outputText("Is this realy the name you heard?");',
                          'outputText("「[name]」\\n\\n" + "Is this realy the name you heard?");')
            s = s.replace(r'outputText("\"" +', 'outputText("”" +')
            s = s.replace('addButton(0, "Submit", YouAreAlreadyElfSubmit);',
                          'addButton(0, "Submit", YouAreAlreadyElfSubmit).hint("接受圣树的改造，身体会变为女性精灵。");')
            s = s.replace('addButton(8, "Keep name", KeepName);',
                          'addButton(8, "Keep name", KeepName).hint("不参加命名仪式，保留原名。日后仍可返回精灵林地。");')
        if scope == 'Places/RuinedTownRebuilt':
            # The tower's unfinished interior prints the same notice four times.
            s = re.sub(r'(?:outputText\("NYI"\);\s*){4}', 'outputText("NYI");\n\t', s)
            s = s.replace('player.mf("mom", "dad")', 'player.mf("dad", "mom")')
            s = s.replace('addButtonDisabled(2, "N/A", "You Must build the training grounds first.");',
                          'addButtonDisabled(2, "训练", TrainingGroundsBuilt ? "本版尚未开放训练。" : "You Must build the training grounds first.");')
            s = s.replace('addButtonDisabled(3, "TrainGrounds", "Mousetown already have this built.");',
                          'addButtonDisabled(3, "TrainGrounds", TrainingGroundsBuilt ? "Mousetown already have this built." : "需要先建好铁匠铺。");')
            s = s.replace('addButton(2, "Shop", BuildShop);', 'addButton(2, "店铺", BuildShop);')
            s = s.replace('addButtonDisabled(2, "Shop",', 'addButtonDisabled(2, "店铺",')
            # Show the values used by the building and shop requirements.
            s = re.sub(r'(function MouseTownBuild\(\):void \{\s*clearOutput\(\);)',
                       r'\1\n\toutputText("鼠镇　人口 " + MousetownPopulation + "/" + MouseTownPopCap + "　繁荣度 " + prosperityvar + "\\n住宅 " + HouseNumber + "/" + housesUpperLimit() + "　城墙 " + WallNumber + " 段　店铺 " + ShopBuilt + "/7\\n\\n");', s)
            s = re.sub(r'(function MouseTown(?:Mining|RareGoods)\(\):void \{\s*clearOutput\(\);)',
                       r'\1\n\toutputText("繁荣度 " + prosperityvar + "　持有宝石 " + player.gems + " 颗\\n\\n");', s)
            # These buttons buy immediately. Take the price from the same handler
            # that charges the player, leaving all callbacks and item IDs intact.
            prices = dict(re.findall(r'function (Buy\w+)\(\):void \{\s*clearOutput\(\);\s*if\s*\(player.gems < (\d+)\)', s))
            s = re.sub(r'(addButton\(\d+, "[^"]+", (Buy\w+)\));',
                       lambda m: m[1]+'.hint("花费 '+prices[m[2]]+' 颗宝石，立即购买一份。");', s)
        if scope == 'Places/TrollVillage/DiningHalls':
            s = s.replace('"Talk to " + TrollVillage.KuruUnlocked?"Kuru":"the Waitress"',
                          '"Talk to " + (TrollVillage.KuruUnlocked?" Kuru ":"the Waitress") + "聊聊。"')
        if scope == 'Places/TrollVillage/Jabala':
            s = s.replace(r'outputText("\"\n\n" +',r'outputText("”\n\n" +')
        if scope == 'Places/TrollVillage/Yenza':
            s = s.replace('"Berate", YenzaBeratePart1);',
                          '"Berate", YenzaBeratePart1).hint("责骂 Zenji。他将永久离开。");')
            s = s.replace('"Submit", YenzaSubmit);',
                          '"Submit", YenzaSubmit).hint(ZenjiScenes.ZenjiMarried ? "屈服于 Yenza 的气味。" : "屈服于 Yenza。这会结束游戏。");')
        if scope == 'Places/Owca':
            # Rebecc's bath joins clauses, unlike the earlier pair of nouns.
            s = re.sub(r'if\(player\.hasVagina\(\) && player\.hasCock\(\)\) outputText\(" and "\);\s*else if\(player\.hasVagina\(\)\) outputText\("; "\);',
                       'if(player.hasVagina()) outputText("，");',s)
            s = s.replace('outputText(".");', 'outputText("。");')
        if scope in ('Places/TelAdre','Places/Bazaar/Benoit'):
            # A quoted key inside the numeric expression crosses lexer tokens.
            s = s.replace('num2Text(size - player.keyItemvX("Backpack", 1))',
                          'String(size - player.keyItemvX("Backpack", 1))')
            # The base game returns zero, but prints a diagnostic for every
            # size on new characters who do not own a single key item yet.
            s = s.replace('if (player.keyItemvX("Backpack", 1) < ',
                          'if (player.hasKeyItem("Backpack") < 0 || player.keyItemvX("Backpack", 1) < ')
        if scope == 'Places/Bazaar/Benoit':
            # Shop entries are composed entirely from variables and punctuation.
            s = s.replace('item.longName + ": " + cost', 'Han.tr(item.longName,"item") + "：" + cost + " 颗宝石"')
            s = s.replace('outputText(item.shortName + ", ");', 'outputText(Han.tr(item.shortName,"item") + "、");')
            s = s.replace('benoitSellAllTransact, totalItems, sellMod));',
                          'benoitSellAllTransact, totalItems, sellMod)).hint("立即卖掉所有页面中收购价至少为 1 颗宝石的物品。");')
        if scope == 'Places/TelAdre/YaraPiercingStudio':
            s = s.replace('doYesNo(curry(normalPierceAssemble, loc, type, mat), piercingStudio);',
                          'outputText(Han.piercingQuote(loc,type,mat,player.gems));\n'
                          '        doYesNo(curry(normalPierceAssemble, loc, type, mat), piercingStudio);')
        if scope == 'Places/TelAdre/Katherine':
            s = s.replace('else outputText("them");', 'else outputText("他们");')
            s = s.replace('doneSubmissive(KBIT_SUB_START_LACTATION), "Let Kath suckle from your breasts."',
                          'doneSubmissive(KBIT_SUB_START_LACTATION), "吮吸 Kath 的乳汁。"')
            s = s.replace('formatStringArray(sharingArray)', 'sharingArray.join("、")')
            s = s.replace('return (flags[kFLAGS.KATHERINE_DICK_FORM] == 0 ? dogText : catText);',
                          'return Han.scene((flags[kFLAGS.KATHERINE_DICK_FORM] == 0 ? dogText : catText),"Places/TelAdre/Katherine");')
        if scope == 'Places/Bazaar/BlackCock':
            s = s.replace('capitalizeFirstLetter(item.longName)', 'Han.tr(item.longName,"item")')
            s = s.replace('header != "" ? header : foodName', 'header != "" ? header : Han.scene(foodName,"Places/Bazaar/BlackCock")')
            s = s.replace('addButton(button, foodName, orderFoodPlate,', 'addButton(button, Han.scene(foodName,"Places/Bazaar/BlackCock"), orderFoodPlate,')
        if scope == 'Areas/DefiledRavine/DemonSoldier':
            # The title's variant still controls which form of the noun is used.
            s = re.sub(r'if \(variant == [12]\) txt \+= [^;]+;', '', s)
            s = s.replace('this.mf("his", "her") + ', '')
        if scope == 'Areas/Plains/KirinScene':
            s = s.replace('+ playerPants +', '+ Han.tr(playerPants,"item") +')
            s = s.replace('+ player.cockDescript() +', '+ Han.phrase(player.cockDescript) +')
        if scope == 'Areas/Plains/Kirin':
            s = s.replace('string += ". "', 'string += "。"')
        if scope == 'Areas/GlacialRift/YuWinterGearShop':
            s = s.replace('+ itype.longName +', '+ Han.tr(itype.longName,"item") +')
        if scope == 'Areas/Mountain/Minotaur':
            s = s.replace('+ hairColor +', '+ Han.color(hairColor,false) +')
            s = s.replace('Appearance.ballsDescription(true, true, this)', 'Han.phrase(Appearance.ballsDescription, true, true, this)')
        if scope == 'Areas/HighMountains/MinotaurMob':
            s = s.replace('this.long = Num2Text(game.flags[kFLAGS.MINOTAUR_SONS_TRIBE_SIZE])',
                          'this.long = String(game.flags[kFLAGS.MINOTAUR_SONS_TRIBE_SIZE])')
        if scope == 'Areas/HighMountains/MinotaurMobScene':
            # Both oral choices share this lead-in. Describe only the organs
            # actually present; the player may have either one or both.
            s = s.replace('lower portions of your [armor] to expose your " + vaginaDescript());\n'
                          '\tif(player.hasCock()) outputText(" and " + multiCockDescriptLight());',
                          'lower portions of your [armor] to expose your ");\n'
                          '\tif (player.hasVagina()) outputText(vaginaDescript());\n'
                          '\tif (player.hasCock()) {\n'
                          '\t\tif (player.hasVagina()) outputText("和");\n'
                          '\t\toutputText(multiCockDescriptLight());\n\t}')
        if scope == 'Areas/HighMountains/PhoenixScene':
            # findCockNotIn returns -1 on failure. The local y1 has
            # already been shifted to the parser's one-based numbering.
            s = s.replace('y1 < 0 ?', 'y1 < 1 ?')
            # The group paragraph already includes this first sentence.
            s = s.replace('outputText("You collapse to the rocky ground, far too "',
                          'if (!many) outputText("You collapse to the rocky ground, far too "', 1)
        if scope == 'Areas/Mountain/Salon':
            s = s.replace('num2Text(growth) + " more "+Measurements.inchesOrCentimetres(growth)',
                          '" more " + Han.units(Measurements.inchesOrCentimetres(growth))')
        if scope == 'Areas/Desert/SandTrapScene':
            # Both versions of this scene address x1[3] on the four-or-more
            # branch. The array contains ordinals for the parser only.
            s = s.replace('for (var i:int = 0; i < 3; ++i)\n            x1[i] = player.findCock(',
                          'for (var i:int = 0; i < 4; ++i)\n            x1[i] = player.findCock(')
        if scope == 'Areas/Forest/TamaniScene':
            # This sentence resumes the primary description after the
            # optional second one. With a single organ y1 would be zero.
            s = s.replace('Swelling wider inside the wet hole, your [cock "+y1+',
                          'Swelling wider inside the wet hole, your [cock "+x1+')
            # The second counter is Reducto; the first counts dye bottles.
            s = s.replace('''keyItemvX("Tamani's Satchel", 1) == 1 ? "is a container"''',
                          '''keyItemvX("Tamani's Satchel", 2) == 1 ? "is a container"''')
            s = re.sub(r'(, satchelTakeItem, (consumables\.\w+), \d\));', r'\1.itemHints(\2);', s)
        if scope == 'Areas/VolcanicCrag/SalamanderOreMerchants':
            s = s.replace('+item.shortName+', '+Han.tr(item.shortName,"item")+')
        if scope == 'Areas/VolcanicCrag/BehemothScene':
            s = s.replace('(flags[kFLAGS.BEHEMOTH_CHILDREN] == 1 ? "" : "s") + "."',
                          '(flags[kFLAGS.BEHEMOTH_CHILDREN] == 1 ? "。" : "们。")')
        if scope == 'Areas/VolcanicCrag/LavaHotspring':
            s = s.replace('(tempstr == "" ? "" : "&")', '(tempstr == "" ? "" : "和")')
        if scope == 'Areas/GlacialRift/WendigoScene':
            # Only the middle clause depends on length, not the entire output.
            s = s.replace('"+(player.biggestCockLength() >= 30) ? " Just how',
                          '"+((player.biggestCockLength() >= 30) ? " Just how')
            s = s.replace('not natural!":""+" Your member', 'not natural!" : "")+" Your member')
        if scope == 'Dungeons/D3/LethiceScenes' and 'You’re already hard as a rock, your' in table:
            # The next line already contains the number-aware [cocks] tag.
            s = re.sub(r'if \(player\.cocks\.length == 1\) outputText\(" \[cock\]"\);\s*else outputText\(" cocks"\);(?=\s*outputText\(" \[cocks\] pushing)', '', s)
        if scope == 'Places/Farm/FarmCorruption':
            # Whitney's auto-selected index is already one-based. Manual
            # selection is zero-based. Only correct the numbered tags:
            # x itself still controls the original outcome and rewards.
            start = s.index('var cockAuto:int = player.cockThatFits(whitneyVagCapacity() * 1.33) + 1;')
            pos = s.index('var x1:int = x + 1;', start)
            end = s.index('\n', pos)
            s = s[:pos] + ('var x1:int = sceneHunter.dickSelect ? x + 1 : '
                           '(x > 0 ? x : player.smallestCockIndex() + 1);') + s[end:]
        s, unused = localize(s, scope, table, buff_scopes)
        if unused:
            missing_sites.append(f'{scope} 有未接入显示层的译文：{sorted(unused)[:8]}')
        if scope == 'Changelog':
            s = notes_navigation(s, extras=extras)
        if scope == 'Quests/UrtaQuest':
            phrase = 'Han.scene(" [vagina] like your life depended on it.","Quests/UrtaQuest")'
            s = s.replace(phrase, phrase + '.replace("[vagina]",Han.phrase(player2.vaginaDescript,0))')
        if scope == 'NPCs/DriderTown':
            # The v3 draft repeats the formatted ending as a single plain-text output.
            if s.count("The four of you sink into a frantic pace") == 2:
                s = re.sub(r'//not quite finished yet\.\s*outputText\(Han\.scene\("The four of you sink into a frantic pace[^\n]*\n'
                           r'(?:[ \t]*\+ [^\n]*\n)+(?=\s*player\.sexReward\("vaginalFluids", "Vaginal"\);)', '', s)
        save(p, interpolate(s,scope))
    if missing_sites:
        raise ValueError('\n'.join(missing_sites))
    p = classes / 'classes/Stats/StatUtils.as'
    s = p.read_text('utf-8-sig')
    fields = json.dumps(buff_scopes, ensure_ascii=True)
    # Stat adjustments keep their source tags, even when the v3 label is
    # blank. Match the curse tiers used by Creature.addCurse and the temple.
    s = s.replace('public function StatUtils()', 'private static const BUFF_SCOPES:Object = ' + fields + ''';
    private static function buffTitle(buff:Buff):String {
        // Equipped items share their name with the inventory; the same
        // English word can also name an unrelated action or status.
        if (buff.tag.indexOf("item_") == 0) return Han.tr(buff.text, "item");
        switch (buff.tag) {
            case "PregGoblinoid": return "哥布林卵巢·孕期加成";
            case "Weakened": return "虚弱（一级诅咒）";
            case "Drained": return "耗竭（二级诅咒）";
            case "Damaged": return "受损（三级诅咒）";
        }
        var scope:* = BUFF_SCOPES[buff.text];
        return scope is String ? Han.scene(buff.text, scope) : Han.tr(buff.text, "status");
    }
    public function StatUtils()''')
    s = s.replace('+ buff.text +', '+ buffTitle(buff) +')
    save(p,s)
