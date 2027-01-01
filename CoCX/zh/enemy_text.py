"""Chinese narration for incoming attacks. Keep the combat calculations upstream."""
import re

from bind import resolve
from index import read


# weaponVerb also holds weapon names, plural verbs and the occasional body
# part. These phrases fit “对手的…”; weaponVerb itself is used in AI checks.
# The final rows cover additional melee verbs copied by the doppelganger.
_MOVES = '''private static const INCOMING_MOVE_NAMES:Object = {
            "slash":"劈砍", "slashing blade":"刀斩", "cleave":"重劈", "cleaves":"重劈",
            "double cleave":"双斧重劈", "fiery cleave":"烈焰斩", "swing":"挥击",
            "claw":"爪击", "claws":"爪击", "claw-slash":"撕抓", "paw-slash":"挥爪横扫",
            "slashing talons":"利爪猛击", "swipe":"横扫", "pincer":"巨钳夹击",
            "punch":"拳击", "punches":"连拳", "tiny punch":"轻拳", "spiked punch":"尖刺拳",
            "armored punch":"铁甲拳", "clawed punches":"利爪拳", "wrathful punch":"怒拳",
            "slap":"掌掴", "smack":"拍击", "pummel":"连击", "kick":"踢击", "hit":"攻击",
            "smash":"猛砸", "slam":"撞击", "hammer-blow":"锤击", "bam":"重锤猛击",
            "bludgeon":"钝击", "thwack":"抽打", "branchy thwack":"树枝抽打",
            "stab":"刺击", "piercing stab":"穿刺", "burning stab":"烈焰突刺",
            "stabbing needles":"飞针", "shoot":"射击", "shot":"射击", "blunted arrow":"钝头箭",
            "whip":"鞭击", "whipping":"鞭打", "whip-crack":"甩鞭", "lash":"抽击",
            "flame-whip":"烈焰鞭击", "chain-whip":"链鞭抽击", "sexy whipping":"挑逗鞭击",
            "tongue-slap":"长舌抽击", "thorny tendril":"棘藤鞭击", "tentacle":"触手抽击",
            "strike down":"劫雷轰击", "lunge":"猛扑", "swoop":"俯冲", "bite":"撕咬",
            "pod":"撞击", "caresses":"抚弄", "weapons":"爪击",
            "cleaving sword-slash":"重剑劈斩", "bonk":"敲击", "whip-like slash":"鞭斩",
            "rend":"撕扯", "thrust":"突刺", "pierce":"穿刺", "keen cut":"斩击",
            "clawing punch":"利爪拳", "slashes":"连斩", "stabs":"连刺", "whip-slash":"鞭斩"
        };

        public final function incomingMoveName(ranged:Boolean = false):String {
            var verb:String = ranged ? weaponRangeVerb : weaponVerb;
            var weapon:String = ranged ? weaponRangeName : weaponName;
            if (verb == "slash") {
                if (weapon == "claws" || weapon == "black claws") return "挥爪撕抓";
                if (weapon == "tentacle" || weapon == "large tentacle") return "触手横扫";
            }
            if (verb == "slap") {
                if (weapon == "tentacles" || weapon == "back tendrils") return "触手抽击";
                if (weapon == "worm") return "拍击";
            }
            if (verb == "hit" && weapon == "warhammer") return "战锤重击";
            if (verb == "lunge" && weapon.indexOf("spear") == 0) return "长矛突刺";
            if (verb == "shoot" && weapon == "energy blast") return "能量轰击";
            if (verb == "smash" && weapon == "giant shield") return "盾击";
            if (verb == "smack" && weapon.indexOf("staff") >= 0) return "杖击";
            var phrase:String = INCOMING_MOVE_NAMES[verb] as String;
            return phrase ? phrase : (ranged ? "射击" : "攻击");
        }

        public final function encounterDescription():String {
            // Inherited descriptions still claim a seven-foot basic
            // construct. Use the final size and the concrete squad type.
            if (short == "corrupted basic flesh golem" || short == "corrupted basic flesh golems") {
                var tier:Array = /^classes[.]Scenes[.]Monsters::CorruptedFleshGolem(s?)(Advanced|Superior)$/.exec(getQualifiedClassName(this));
                if (tier) {
                    var height:String = Measurements.footInchOrMetres(tallness);
                    return Han.enemy(this, short) + (tier[1] ?
                        "拦住了你的去路。每具魔像都有" + height + "高，身上覆盖着破碎的白色甲片。她们手持双剑，从几个方向围了上来。" :
                        "挡在你面前。她身高" + height + "，破损的白色甲片仍护着要害。她张着大嘴，双手各握一把剑，始终正对着你。");
                }
            }
            return long;
        }

        '''


def _lines(text, first, following, replacements):
    """Replace only output arguments, keyed by the original opening literal."""
    start = text.index(first)
    end = text.index(following, start)

    def render(match):
        value = replacements.get(match[1])
        return 'outputText(' + value + ')' if value is not None else match[0]

    section = re.sub(r'outputText\((?:Han\.tr\()?"((?:[^"\\]|\\.)*)"[^;\n]*\)(?=;?[ \t]*$)',
                     render, text[start:end], flags=re.M)
    return text[:start] + section + text[end:]


def _monster(text):
    attack = 'public function outputAttack(damage:int):void'
    text = text.replace(attack, _MOVES + attack)
    # Both formic acid branches retain the English article ("The").
    text = text.replace('outputText(capitalA + Han.enemy(this,short) +',
                        'outputText(Han.enemy(this,short) +')
    text = _lines(text, attack, 'protected function handleBlind(', {
        'You absorb and deflect every ':
            '"你靠" + Han.armor(!player.armor.isNothing ? player.armor.name : player.armorName) + '
            '"挡住了这次" + incomingMoveName() + "。"',
        'You deflect and block every ':
            '"你挡下了[themonster]的" + incomingMoveName() + "。"',
        'You are struck a glancing blow by [themonster]! ':
            '"[themonster]的" + incomingMoveName() + "只擦伤了你。"',
        '[Themonster] wound': '"[Themonster]的" + incomingMoveName()',
        ' you! ': '"击伤了你！"',
        '[Themonster] stagger': '"[Themonster]的" + incomingMoveName()',
        ' you with the force of ': '"打得你踉跄后退！"',
        '[Themonster] <b>mutilate': '"[Themonster]的" + incomingMoveName() + "<b>重创了你"',
        '</b> you with ': '"</b>！"',
        '<b>Critical hit! </b>': '"<b>暴击！</b>"',
        '<b>([font-miss]': '"<b>（[font-miss]" + damage + "[/font]）</b>"',
    })
    text = _lines(text, 'protected function handleBlind(', 'public function handleTease(', {
        '[Themonster] completely misses you with a thrust from ':
            r'"[Themonster]甩出长舌，却抽了个空！\n"',
        r'[Themonster] completely misses you with an attack!\n':
            r'"[Themonster]的" + incomingMoveName() + "落空了。\n"',
        r'[Themonster] completely misses you with a blind attack!\n':
            r'"[Themonster]胡乱出手，没能打中你。\n"',
    })
    # Speed dodges 1 and 2 print a lead-in and still enter the default
    # case. Finish one sentence there instead of reporting a second dodge.
    text = _lines(text, 'protected function outputPlayerDodged(', 'public function isHPDefeatable(', {
        "You narrowly avoid [themonster]'s ": '"你险险躲过了[themonster]的"',
        "You dodge [themonster]'s ": '"你抢先一步，闪开了[themonster]的"',
        "Using your skills at evading attacks, you anticipate and sidestep [themonster]'":
            '"你看穿了[themonster]的攻势，"',
        r' attack.\n': r'"侧身避开了" + incomingMoveName() + "。\n"',
        r"Using Raphael's teachings, you anticipate and sidestep [themonster]' attacks.\n":
            r'"你使出 Raphael 教的步法，错身避开了[themonster]的" + incomingMoveName() + "。\n"',
        'With your incredible flexibility, you squeeze out of the way of [themonster]':
            '"你灵巧地一扭身，躲过了[themonster]的" + incomingMoveName()',
        r"' attacks.\n": r'"，没让任何一击碰到你。\n"',
        r"'s attack.\n": r'"。\n"',
        r'Using your superior combat skills you manage to avoid attack completely.\n':
            r'"凭着过人的身手，你轻松避开了这一击。\n"',
        'You deftly avoid ': 'dodge == 1 || dodge == 2 ? "" : "你轻松避开了" + Han.enemy(this,short) + "的"',
        "'": '"连番"',
        "'s": '"这次"',
        ' slow ': r'incomingMoveName() + "。\n"',
    })
    text = _lines(text, 'public function playerPreDodged(', 'public function playerDodged(', {
        'Unable to determine the real one from the fake': '"对手分不清真假"',
        ', your opponent': '"，"',
        ' targets': '"击中了"',
        ' one of your many illusions': '"你的一个幻象"',
        ' your remaining illusion': '"你的最后一个幻象"',
        ' instead causing the fake to vanish.': '"。幻象应声消散。"',
        ' You now have ': '"你还剩 " + player.statusEffectv1(StatusEffects.MirrorImage) + " 个幻象。"',
        ' Your last illusion now destroyed, you will now have to be cautious of your opponent attacks.':
            '"现在再没有幻象替你挡招了。"',
    })
    return _lines(text, 'public function playerParry(', 'public function monsterIsStunned(', {
        'You manage to block [themonster]': '"你用[weapon]架开了[themonster]的"',
        "' attacks ": '"连番"',
        "'s attack ": '"这次"',
        r'with your [weapon].\n': r'incomingMoveName() + "。\n"',
        'You block [themonster]\'s ': '"你举起[shield]，挡下了[themonster]的" + incomingMoveName() + "！"',
    })


def _reactions(text):
    # The construct branch prints the zero-delta reaction and the 0..9
    # reaction together. Only translate the second message for a positive hit.
    first = 'protected function outputDefaultTeaseReaction('
    end = 'protected function applyTease('
    text = _lines(text, first, end, {
        r'\n\nYour actions causes visible cracks over [themonster] rigid body. It would seem lust is a form of energy highly incompatible with this magical construct':
            r'lustDelta == 0 ? "" : "\n\n[themonster]坚硬的躯壳上裂开了几道缝。看来欲望这种能量与维系构装体的魔力格格不入。"',
        r'\n\nYour action causes the already visible crack in [themonster] structure to expend as lust clash with whatever magic is making the golem':
            r'"\n\n欲望与驱动魔像的魔力相冲，从内部撕扯着[themonster]的躯体，原有的裂缝又扩大了。"',
        r'\n\nYour action causes visible chunks of [themonster] to fall apart as lust ravage its magical structure just a little more and the construct':
            r'"\n\n欲望冲击着[themonster]体内的魔法结构，大块碎片接连剥落。再来一下，恐怕就要散架了！"',
        'At time the construct': '"构装体的动作时断时续，仿佛随时都会卡死。"',
        r'\n[Themonster] look intrigued by what ': r'"\n[Themonster]似乎有了点兴趣。"',
        r'\n[Themonster] looks intrigued by what ': r'"\n[Themonster]似乎有了点兴趣。"',
        r'\n[Themonster] openly stroke ': r'"\n[Themonster]一边看你表演，一边毫不避讳地抚摸起各自的身体。"',
        r'\n[Themonster] openly strokes ': r'"\n[Themonster]一边看你表演，一边毫不避讳地抚摸起自己的身体。"',
        r'\n[Themonster] flush hotly with desire, ': r'"\n[Themonster]满脸潮红，眼中尽是渴望。"',
        r'\n[Themonster] flushes hotly with desire, ': r'"\n[Themonster]满脸潮红，眼中尽是渴望。"',
        r'\n[Themonster] lick ': r'"\n[Themonster]满怀期待地舔着嘴唇，双手不由自主地在身上游走。"',
        r'\n[Themonster] licks ': r'"\n[Themonster]满怀期待地舔着嘴唇，双手不由自主地在身上游走。"',
    })
    # Don't splice a second possessive between the target and its armor.
    text = re.sub(
        r'outputText\(Han\.tr\("<b>Tail (?:whip|slam) is currently reducing your foe"\)\);\s*'
        r'if\(plural\) outputText\([^\n]+\s*else outputText\([^\n]+\s*'
        r'outputText\(Han\.tr\(" armor (by |to 0\.)[^\n]+',
        lambda m: (r'outputText("<b>尾鞭使[themonster]的物防降低了 " + statusEffectv1(StatusEffects.CoonWhip) + " 点。</b>\n\n");'
                   if m[1] == 'by ' else r'outputText("<b>甩尾重击使[themonster]的物防降为 0。</b>\n\n");'),
        text)
    return text.replace(
        r'outputText(Han.tr("<b>[Themonster] is now temporarily resistant to being stunned!</b>\n\n"));',
        r'outputText("<b>[Themonster]暂时获得「坚毅」，可以抵抗眩晕。</b>\n\n");').replace(
        r'outputText(Han.tr("<b>[Themonster] is no longer resistant to being stunned!</b>\n\n"));',
        r'outputText("<b>[Themonster]的临时「坚毅」已消失。</b>\n\n");')


def _pack(text):
    text = text.replace('outputText(monster.long +', 'outputText(monster.encounterDescription() +')
    return _lines(text, 'public function packAttack()', 'public function lustAttack()', {
        'You duck, weave, and dodge.  Despite their best efforts, the throng of demons only hit the air and each other.':
            '"你在恶魔群中闪转腾挪。它们不是扑了个空，就是打中了自己人。"',
        "Using your skills at evading attacks, you anticipate and sidestep [themonster]' attacks.":
            '"你看穿了[themonster]的攻势，侧身躲开了接连袭来的利爪。"',
        "Using Raphael's teachings, you anticipate and sidestep [themonster]' attacks.":
            '"你用 Raphael 教的步法，避开了[themonster]的围攻。"',
        "With your incredible flexibility, you squeeze out of the way of [themonster]' attacks.":
            '"你灵巧地扭转身体，从[themonster]的夹击中脱身。"',
        'You deflect and block every ': '"你挡住了[themonster]的" + monster.incomingMoveName() + "。"',
        'You deflect [themonster] ': '"你把[themonster]的" + monster.incomingMoveName() + "一一挡下。"',
        'You are struck a glancing blow by [themonster]! ': '"[themonster]只在你身上留下了一道擦伤。"',
        '[Themonster] wounds you! ': '"[Themonster]的" + monster.incomingMoveName() + "击伤了你！"',
        '[Themonster] staggers you with the force of [monster his] ':
            '"[Themonster]猛扑上来，[monster his]" + monster.incomingMoveName() + "打得你踉跄后退！"',
        '[Themonster] <b>mutilates</b> you with powerful fists and ':
            '"[Themonster]的重拳和" + monster.incomingMoveName() + "接连命中，<b>重创了你</b>！"',
    })


def _hit_reports(c, patch):
    """The hit lands either way; immunity only prevents its secondary effect."""
    blind = 'player.isImmuneToBlind()'
    bleed = 'player.immuneToBleed()'
    acid = 'player.immuneToAcid()'
    resolute = 'player.hasPerk(PerkLib.Resolute)'
    sting = '尾针里的催情剂让你浑身一颤。好在有「坚毅」，你没有陷入眩晕。'
    ink = '张开触手，从正中喷出一团浓墨。墨汁在你四周散开，却没能蒙住你的双眼。'
    hits = (
        ('Areas/Bog/LizanRogue', '59.1', blind, '粉光一闪，蜥蜴人的长舌击中了你的眼睛。双眼火辣辣地疼，好在你免疫失明！'),
        ('Areas/DeepSea/Kraken', '24.1', blind, '北海巨妖' + ink),
        ('Areas/Ocean/Scylla', '26.1', blind, ink),
        ('Dungeons/DeepCave/Zetaz', '48.1', blind, '。尘土直扑双眼，好在你免疫失明！'),
        ('Dungeons/D3/Lethice', '656.1', blind, '浓烟扑面，呛得你连声咳嗽。好在你免疫失明，依然看得清对手。'),
        ('Dungeons/D3/DriderIncubus', '436.1', blind, '他攻破了你的心防，旋转的粉雾中浮现出一幕幕露骨的剪影。好在你免疫失明，仍能看清眼前的景象。'),
        ('Areas/Forest/Barometz', '40.1', bleed, '举起法杖，草木顿时生出尖利的毒刺，撕开你的皮肉！好在你免疫流血。'),
        ('Areas/Ocean/UnderwaterSharkGirl', '33.1', bleed, '鲨鱼娘猛地转身，疾冲过来，张口狠狠咬住了你！好在你免疫流血。'),
        ('Areas/Ocean/UnderwaterTigersharkGirl', '33.1', bleed, '虎鲨娘猛地转身，疾冲过来，张口狠狠咬住了你！好在你免疫流血。'),
        ('Areas/Ocean/UnderwaterSharkGirlsPack', '33.1', bleed, '鲨鱼娘们猛地调头，从四面八方冲上来撕咬你！好在你免疫流血。'),
        ('Dungeons/DemonLab/MutantIncubus', '102.1', bleed, '变异梦魔咬紧牙关，双剑一闪，穿过你的防线。你虽免疫流血，剑刃划过的地方却使不上劲了。'),
        ('Monsters/Hollow', '75.1', bleed, '它咆哮着纵身扑来，利爪接连挥下，恨不得把你撕成碎片。好在你免疫流血。'),
        ('Areas/Desert/SandWorm', '21.1', acid, '长矛般的尾针狠狠扎中了你！毒液灌入伤口，好在你免疫持续酸蚀。'),
        ('Areas/Desert/SandWorm', '38.1', acid, '沙虫一口咬住了你。酸液渗进伤口，好在你免疫持续酸蚀。'),
        ('Areas/GlacialRift/YukiOnna', '40.1', 'player.immuneToFrostBurn()', '雪女的冰枪刺穿了你。寒气透骨，好在你免疫冻伤。'),
        ('Areas/Plains/Kirin', '71.1', resolute, '，踢了个正着。多亏有「坚毅」，你没被踢晕'),
        ('Dungeons/BeeHive/BeeGuards', '26.1', resolute, sting),
        ('Dungeons/BeeHive/DemonicBee', '25.1', resolute, sting),
        ('Dungeons/BeeHive/TheCorruptedHandmaidens', '25.1', resolute, sting),
    )
    # Resolve the local v3 key, retaining the literal's original spacing and
    # escapes. Only the scene expression changes, never the status roll.
    for scope, key, condition, alternate in hits:
        filename = 'classes/Scenes/' + scope + '.as'
        original = resolve('@v3:' + key, 'classes/' + filename)
        source = (c / filename).read_text('utf-8-sig')
        literal = next(source[i:j] for text, i, j in read(source) if text == original)
        site = f'Han.scene({literal},"{scope}")'
        patch(filename, (site, f'({condition} ? "{alternate}" : {site})'))


def _attack_endings(patch):
    # In these two custom attack routines the Chinese verb follows the
    # interpolated attacker or move, right before the damage number.
    for scope, move in (
            ('Dungeons/DenOfDesire/HeroslayerOmnibus', 'Han.enemy(this,weaponVerb)'),
            ('Areas/Swamp/SpiderMorphMob', '"爪击"')):
        graze = f'Han.scene("You are struck a glancing blow by ","{scope}") + Han.enemy(this,short)'
        heavy = f'Han.scene(" powerful ","{scope}") + {move}'
        stagger = f'Han.scene(" staggers you with the force of ","{scope}") + {move}'
        patch(f'classes/Scenes/{scope}.as',
              (graze + ' + "！"', graze + ' + "擦伤了！"'),
              (heavy + ' + "！"', heavy + ' + "打得你皮开肉绽！"'),
              (stagger + ' + "！"', stagger + ' + "打得你踉跄后退！"'))


def _dungeon_hits(c, addhan, patch):
    # Some v3 bosses print the raw roll, others the returned damage. Neither
    # accounts for every shield or the HP floor. Read the loss around the
    # existing call, without rerolling an attack or changing its return value.
    loss = 'Math.max(0, hpBeforeHit - player.HP)'
    for boss in ('DriderIncubus', 'MinotaurKing', 'Lethice'):
        path = c / f'classes/Scenes/Dungeons/D3/{boss}.as'
        text = path.read_text('utf-8-sig')
        text = re.sub(r'(?m)^([ \t]*)((?:damage = )?player\.takePhysDamage\((?:damage|1)\);)',
                      r'\1var hpBeforeHit:Number = player.HP;\n\1\2', text)
        text = text.replace('outputText(" (1)");', f'outputText("（生命损失：" + {loss} + "）");')
        text = text.replace('outputText(" (" + damage + ")");',
                            f'outputText("（生命损失：" + {loss} + "）");')
        text = re.sub(r'(,"Dungeons/D3/' + boss + r'"\))\s*\+\s*damage\s*\+\s*"\)"',
                      r'\1 + ' + loss + ' + "）"', text)
        if boss == 'DriderIncubus':
            # The block narration after stunningSpear is unconditional in v3,
            # so even a direct hit plays both wood-on-bone effects.
            start = text.index('private function stunningSpear()')
            end = text.index('private function doubleStrike()', start)
            section = text[start:end].replace('outputText(".");', 'outputText("。");')
            echo = section.index('outputText(', section.index('（生命损失：'))
            last = section.rindex(');') + 2
            section = section[:echo] + 'else {\n\t\t\t\t' + section[echo:last] + '\n\t\t\t}' + section[last:]
            text = text[:start] + section + text[end:]
        addhan(path, text)
    patch('classes/Scenes/Dungeons/D3/SuccubusGardener.as',
          (' + sL + ")");', ' + sL + "）");'))
    patch('classes/Scenes/Dungeons/D3/Lethice.as',
          (' + dmgText + "[/font])</b>"', ''' + (dict == "physical" ? "物理" :
                    dict == "magic" ? "魔法" : dict == "true" ? "真实" : dict == "lust" ? "欲望" :
                    dict == "companion" ? "同伴" : Han.tr(dict, "battleui")) +
                    "伤害：" + dmgText + "[/font])</b>"'''))
    # The winter wolf can land two hits, but prints only the final roll.
    patch('classes/Scenes/Areas/GlacialRift/WinterWolf.as',
          ('var dmgtaken:Number = 0;', 'var hpBeforeHit:Number = player.HP;\n\t\t\tvar dmgtaken:Number = 0;'),
          ('" (<b>[font-damage]" + damage + "[/font]</b>)"',
           f'"（生命损失：<b>[font-damage]" + {loss} + "[/font]</b>）"'))
    patch('classes/Scenes/Areas/HighMountains/Izumi.as',
          ('"<b>([font-damage]" + damage + "[/font])</b>"',
           '"（反击造成 <b>[font-damage]" + damage + "[/font]</b> 点伤害）"'))


def _field_rewards(c, addhan, patch):
    # Phouka used to report raw XP only when an item dropped. Print it in
    # the normal capped receipt and leave the hollow discovery for the loot.
    path = c / 'classes/Scenes/Areas/Bog/Phouka.as'
    text = path.read_text('utf-8-sig')
    start = text.index('override public function handleAwardItemText(')
    end = text.index('public function Phouka(', start)
    block = text[start:end].replace(' + this.XP + ', ' + ')
    block = block.replace('Han.tr(itype.longName,"item")', 'Han.itemLabel(itype)')
    block = re.sub(r'(override public function handleAwardText\(\):void\s*\{)\s*//[^\n]+',
                   r'\1\n\t\t\tsuper.handleAwardText();', block)
    block = block.replace('if (player.gems > 1)', 'if (gemsLost > 0 && player.gems > 1)')
    block = block.replace('if (player.gems == 1)', 'if (gemsLost > 0 && player.gems == 1)')
    addhan(path, text[:start] + block + text[end:])
    patch('classes/Scenes/Areas/VolcanicCrag/BehemothScene.as',
          ('monster.gems += gemsBonus;', 'monster.gems += gemsBonus;\n'
           '                outputText("他从先前赢走的宝石中拿出 " + gemsBonus + " 颗，添进这场的战利品。");'))


def _gnoll_pack(text):
    # All three dodges interpolate the same club verb, even for thrown spears.
    for name, move in (('baseAttack', '夹击'), ('SpearRush', '长矛突刺'), ('Javelins', '标枪')):
        start = text.index(f'public function {name}():void')
        end = text.index('else {', start)
        dodge = text[start:end].replace('Han.enemy(this,weaponVerb)', f'"{move}"')
        text = text[:start] + dodge + text[end:]
    return text


def apply(c, patch, addhan):
    _hit_reports(c, patch)
    _attack_endings(patch)
    _dungeon_hits(c, addhan, patch)
    _field_rewards(c, addhan, patch)
    gnolls = c / 'classes/Scenes/Areas/Plains/GnollPack.as'
    addhan(gnolls, _gnoll_pack(gnolls.read_text('utf-8-sig')))
    monster = c / 'classes/Monster.as'
    addhan(monster, _reactions(_monster(monster.read_text('utf-8-sig'))))
    # The axe-tail narration always claims bleeding, even when the
    # immediately following status application is skipped for immunity.
    for family in ('AbstractGargoyle', 'AbstractFleshGargoyle'):
        line = f'Han.scene(" damage! The attack leaves you bleeding from deep wounds!","Monsters/{family}")'
        patch(f'classes/Scenes/Monsters/{family}.as',
              (line, 'player.immuneToBleed() ? "点物理伤害！你免疫流血。" : ' + line))
    combat = c / 'classes/Scenes/Combat/Combat.as'
    addhan(combat, _pack(combat.read_text('utf-8-sig')))
