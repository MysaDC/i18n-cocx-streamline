"""CoCX 简中词典与版本更新工具，Python 3.10+"""
import argparse,hashlib,os,sys,re,json,collections,csv,subprocess,tempfile,shutil,mimetypes,zlib,struct,base64
from pathlib import Path as P
from index import read,group
from compiler import compile_as3
from geography import localize_places
from measures import display_rows
from scenes import SHOPS, scope_of, scene_tables, story_text, read_table
here=P(__file__).resolve().parent
browser=here.parent/'engine'
EDITIONS={'pure':'纯汉化', 'extras':'汉化＋附加修改'}

def copy_shell(game, runtime, current, variant):
 # Accept either the self-hosted player or the same player bundled for file://.
 target=game/'engine'
 target.mkdir(parents=True)
 shutil.copy2(runtime/'ruffle.js',target/'ruffle.js')
 if (runtime/'engine.js').is_file():
  shutil.copy2(runtime/'engine.js',target/'engine.js')
 else:
  bundle(target/'engine.js',{p.name:('application/wasm',p.read_bytes()) for p in sorted(runtime.glob('*.wasm'))})
 for name in ('LICENSE_APACHE','LICENSE_MIT','OFL.txt','run.js'):
  shutil.copy2(browser/name,target/name)
 for name in ('Start.html','engine/stream.html'):
  html=(browser.parent/name).read_text(encoding='utf8')
  if EDITIONS[current] not in html:
   raise ValueError(f'{name} 与当前版本标识不符，请核对 zh/edition.txt。')
  (game/name).write_text(html.replace(EDITIONS[current],EDITIONS[variant]),encoding='utf8')
 # README.txt always describes the installed edition. Keep the other guide
 # available so either package can be rebuilt into the other edition.
 for key in EDITIONS:
  src='README.txt' if key==current else f'README-{key}.txt'
  dst='README.txt' if key==variant else f'README-{key}.txt'
  shutil.copy2(browser.parent/src,game/dst)
 shutil.copy2(browser.parent/'EXTRAS.txt',game/'EXTRAS.txt')

def phase(path):
 if path==SHOPS:return '03'
 p=path.split('/')
 if len(p)<3 or p[0]!='classes' or p[1] not in ('classes','coc','com'):return None
 k=p[2].split('.')[0]
 if p[1]!='classes' or k in ('CharCreation','MainMenu','MainViewManager','GameSettings','Saves') or path=='classes/classes/Scenes/Camp.as':return '01'
 if path=='classes/classes/Scenes/Achievements.as':return '01'
 if k!='Scenes' or p[3] in ('Combat','Inventory.as','ItemBag.as','Metamorph.as','DebugMenu.as','TestMenu.as'):return '02'
 if p[3]=='Changelog.as':return '05'
 if p[3] in ('NPCs','Holidays.as','Dreams.as','Masturbation.as','Pregnancy.as','UniqueSexScenes.as','FollowerInteractions.as'):return '04'
 return '03'
def scan(root):
 if not (root/'classes/classes/CoC.as').is_file():raise ValueError('请选择含 classes 文件夹的源码根目录')
 seen={}
 for f in sorted((root/'classes').rglob('*.as')):
  path=f.relative_to(root).as_posix()
  if not phase(path):continue
  s=f.read_text('utf-8-sig')
  pos=0;line=1;byfile={}
  for t,i,j in read(s):
   line+=s.count('\n',pos,i);pos=i
   if t not in byfile:byfile[t]=line
  seen[path]=byfile
 if (root/SHOPS).is_file():
  byfile={}
  for t,line in story_text((root/SHOPS).read_text('utf-8-sig')):byfile.setdefault(t,line)
  seen[SHOPS]=byfile
 return seen
def fingerprint(t):
 return hashlib.sha256(t.encode()).hexdigest()[:32]
def snapshot(a):
 return {p:{fingerprint(t):line for t,line in v.items()} for p,v in a.items()}
# v3 has a few one-off spellings that the text parser cannot resolve.
# Check them against the working tag in the translation. The numbers in
# two-word tags are one-based. The remaining bracketed nouns are literal
# words or editorial placeholders, not runtime fields.
_V3_TAGS = {
 '[cock1]':'[cock 1]', '[cock2]':'[cock 2]',
 '[cock1 head]':'[cockhead 1]', '[cock2 head]':'[cockhead 2]',
 '[enemy]':'[themonster]', '[enemy his]':'[monster his]', '[enemy him]':'[monster him]',
 '[hip]':'[hips]', '[breast]':'[breasts]', '[tits]':'[breasts]', '[sir]':'[master]',
 '[pussydesc]':'[vagina]',
 '[player armor]':'[armor]', '[player.feet]':'[feet]', '[furcolor]':'[fur color]',
 '[skincolor]':'[skin.color]', '[player.skin.coat.color]':'[color]',
 '[body]':'身体', '[fingers]':'手指', '[hand]':'手', '[puppy]':'小狗', '[beak]':'鸟喙',
 '[if (isSquiter = true)':'[if (issquirter = true)',
}
_V3_TAG_PATTERN = re.compile('|'.join(re.escape(k) for k in _V3_TAGS))
def corrected_tags(t):
 if '[' not in t:return t
 if t.startswith('“I summon [monstername]” The pharaoh roars.'):
  t=t.replace('“I summon [monstername]”','“I summon you!”',1)
 return _V3_TAG_PATTERN.sub(lambda m:_V3_TAGS[m[0]],t)
def checks(t):
 t=corrected_tags(t)
 # The speed perks contain a stray closing tag in both descriptions.
 if t.startswith(('[if(player.spe>=60)Increases the attack damage for normal sized melee weapons.</b>',
                  '[if(player.spe>=60)Increases the attack damage for small weapons.</b>',
                  "You've chosen the 'Lightning Strikes' perk, increasing the attack damage for normal sized melee weapons.</b>",
                  "You've chosen the 'Starlight Strikes' perk, increasing the attack damage for small weapons.</b>")):
  t=t.replace('</b>','',1)
 if t.endswith('!</b>') and re.match(r"^You've chosen the '(Peerless|Superior) (Endurance|Self-Control|Spirituality|Tranquilness)' perk\. Thanks to your ",t):
  t=t[:-4]  # These eight v3 training messages have no opening bold tag.
 # Brutal Blows: unlike the unlock requirement, all three combat hits
 # require strength strictly greater than 75 to damage the target's armor.
 if t.startswith('[if(player.str>=75)Reduces enemy physical resistance with each hit.'):
  t=t.replace('[if(player.str>=75)','[if(player.str>75)',1)
 # The two fur-covered arm transformations spell this slot as an
 # editorial placeholder. The live parser uses [scale color].
 t=t.replace('-scale color- scales then with white fur', '[scale color] scales then with white fur')
 lex=re.compile(r'\[if\s*\((?:[^()\[\]]|\([^()\[\]]*\))*\)|\[[A-Za-z/][^\[\]]*\]|</?[a-zA-Z][^<>]*?>|[\]|]|\{\w+\}|%[sd]|\$\d+',re.I)
 depth=0;frames=[];attrs=[]
 for m in lex.finditer(t.replace(chr(92)+'[','（').replace(chr(92)+']','）')):
  key=m[0]
  if key.lower().startswith('[if') and key.endswith(')'):depth+=1;frames.append(key)
  elif key in (']','|'):
   if depth:
    frames.append(key)
    if key==']':depth-=1
  elif key.startswith(('<','[/','[font','[else','[pg','[br')):frames.append(key)
  else:attrs.append((len(frames),key))
 return frames,sorted(attrs)
def scene_checks(t):
 # Sand Trap already checks the condition in AS3. Drop only the extra
 # closing bracket, not the one finishing the previous numbered tag.
 if t.startswith('It grins up at you shyly and, with its final hand, cups your [balls]. ]'):
  t=t.replace('[balls]. ]', '[balls]. ', 1)
 if t.startswith('], picking up a warm smooth rhythm as it gently cups your [balls] with its free hand.]'):
  t=t.replace('free hand.]', 'free hand.', 1)
 # The parser splits alternatives only at a bar. Kiha's second branch
 # continues on the other side of an interpolated description.
 if (t.startswith('[if (isTaur = true) "throwing your hooves onto the rock,') or
     '[if (hasCock = true) "across your pre-greased prostate.' in t):
  t=t.replace('" else "', '|', 1)
 if t.startswith('"<i>Really? Well I guess I should congratulate you on your new family,'):
  t=t.replace('not really a new family,<i>"', 'not really a new family,</i>"')
 if t.startswith('"<i>Huh? Just \'okay\'?</i>" she asks. "</i>You don\'t care?'):
  t=t.replace('she asks. "</i>', 'she asks. "<i>', 1)
 # Two v3 AS3 strings contain story-XML markup. The scene parser accepts
 # bracket conditions; the isolated closing tag in Celess has no opener.
 if t=='surprises you.</if>':
  t='surprises you.'
 if t.startswith('You shrug and just help her carry the heavy thing back to camp <if test="player.str lt 40">'):
  t=t.replace('<if test="player.str lt 40">','[if (strength < 40)').replace('</if>',']')
 # A tag may be split around a runtime number. A leading ++ appends a hint.
 # In v3 this exact phrase contains a typo, not a parser tag.
 t=t.replace('your [ock with ease.', 'your cock with ease.')
 if t=='[DATA EXPUNGED]':
  t='DATA EXPUNGED'  # Printed with rawOutputText, not a replacement tag.
 # Cockatrice: close the cliffside conditional on either flight branch;
 # the later departure line ends with an unrelated stray bracket.
 if t in ('even though you could use your [wings] to ensure your safety.',
          'especially at such dizzying heights.'):
  t+=']'
 if t=='spreading his wings and taking off].':
  t=t.replace('].','.')
 if t.startswith('"<i>Why, silly girl, I\'m taking you home, of course!') and t.endswith('Merisiel.</i></b>"'):
  t=t.replace('</b>', '')
 if t.startswith('Chelsea comments as you both redress') and t.endswith('</i></i>"[pg]'):
  t=t.replace('</i></i>', '</i>')
 if t.startswith(('Pregnant with another brother for us, and you\'re already back for another fix?',
                  'Huh... you couldn\'t keep your legs closed, eh, mom? Looks like you\'re all knocked up')):
  t+='</i>'
 if t.startswith('Kaerb-Dnim laughs. You laugh, yet again as she kisses you,'):
  t=t.replace('your breasts],', 'your breasts,')
 # Izumi's shared closing tag follows both alternative clauses.
 if t=='. Or at least, ones without the temperament to match the... physique, if you follow?</i>"':
  t=t.replace('</i>', '')
 if t.startswith('Izumi can clearly tell that you have no intentions of running away on her... again.'):
  t=t.replace('Where would be the fun in that?"', 'Where would be the fun in that?</i>"')
 # Zenji's first closing italic tag is missing its opening angle bracket.
 if t.startswith('"<i>Back to my big tusks again!/i>"'):
  t=t.replace('again!/i>', 'again!</i>', 1)
 # Restore the v3 wedding dialogue's missing opening tags. Kiha's clothing
 # check refers to the lower slot, whose parser tag is lowergarment.
 if t.endswith(('"Mi corazón... someting wrong?</i>"',
                '"Get motha out here, I have some important news ta share.</i>"',
                '"No! I was… just… gardening!</i>"',
                '"Wait… uh… I didn’t tink dis through…</i>"',
                '"Don’t worry, I’ll pay for the dress, consider it my wedding gift.</i>"')):
  t=t.replace('"', '"<i>', 1)
 if t.startswith('Zenji snickers before returning to her, "Whuteva…</i>"'):
  t=t.replace('"Whuteva…', '"<i>Whuteva…', 1)
 t=t.replace('"</i>Only the finest silk is used for dresses here', '"<i>Only the finest silk is used for dresses here')
 if t=='your [undergarment] displaced,':
  t=t.replace('[undergarment]','[lowergarment]')
 if t.startswith('“<i>That’s right, little champion. Now you just lie there.'):
  t=t.replace('[“<i>Name], no!', '“<i>[Name], no!')
 if t.startswith('“<i>Oh. Were you looking for someone?</i>” He asks,'):
  t=t.replace('she’s already started hers. Confused,', 'she’s already started hers.</i>” Confused,')
  t=t.replace('on your shoulder. “You’ll see, my [name].', 'on your shoulder. “<i>You’ll see, my [name].')
 if t.startswith("You see tears streaming down Luna's face as she looks up at you with shining eyes."):
  t=t.replace('with shining eyes. [Master],', 'with shining eyes. "<i>[Master],', 1)
 if t.startswith('"Damn, this is too hot, [name]</i>" Konstantin'):
  t=t.replace('"Damn,', '"<i>Damn,', 1)
 if t.startswith('"[name]... that was, like, the bestest! Can we go again?</i>"'):
  t='"<i>'+t[1:]
 # Two ordinary Samirah choices are open to characters without a tail.
 # The parallel naga-only scenes use shorter versions of the same lines.
 if (t.startswith(('Your snake lover lets out a soft moan', 'As you entangle with Samirah,',
                   'No longer is she slowly bringing you inside her,'))
     or 'Samirah slowly unwraps her tail from your own' in t
     or (t.startswith('The kiss continues') and t.endswith('at your [cock].'))):
  for clause in ('the tips of your tails wrapping around one another',
                 'your tails continuing to wrap around one another',
                 'Your tails tighten around each other as you reach climax',
                 'Samirah slowly unwraps her tail from your own'):
   t=t.replace(clause, '[if (hastailornaga = true) '+clause+'|her tail]')
 if t.startswith('suddenly disappears as Izumi grips your chin with her free hand,'):
  t=t.replace('</i >', '</i>')
 if t.startswith('"<i>Well now, let’s see..."<i> She murmurs, softly.'):
  t=t.replace('see..."<i>', 'see..."</i>',1)
 if t.startswith('You sigh and pick Sophie up, slinging the harpy over your shoulders.'):
  t=t.replace('she cheers. </i>', 'she cheers. <i>')
 # Exgartuan: the armor thickness is a measurement, not italic text.
 # Restore paired italics around the speakers' lines in these v3 fragments.
 if t.startswith('your [armor] feels as if it were made from 6</i>'):
  t=t.replace('6</i>"', '6"', 1)
 if t.startswith('</i>"ARE YOU DENSE, CHAMPION?'):
  t=t.replace('</i>"', '"<i>', 1)
 if t.startswith('Just how the hell does Exgartuan manage to-'):
  t=t.replace('champion,"', 'champion,</i>"').replace('"I wouldn', '"<i>I wouldn').replace('chance to."', 'chance to.</i>"')
 if t.startswith('"<i>You can\'t measure up to treatment of this magnitude, champion,'):
  t=t.replace('champion,"', 'champion,</i>"').replace('"But don', '"<i>But don').replace('get close."', 'get close.</i>"')
 if t.startswith('"<i>Isn\'t this great, [name]?'):
  t=t.replace('downtime."', 'downtime.</i>"')
 if t.startswith("As you approach Ember's den, you notice that something is amiss..."):
  t=t.replace(']could [ember ey]', 'could [ember ey]')
 if t.startswith("As you approach Ember's den, you discover the dragon is home,"):
  t=t.replace('[his] makeshift cave', '[ember eir] makeshift cave')
 if t.startswith('She looks (if less than 5’6) down (if 5’6) across (if taller) up into your eyes,'):
  t=t.replace('(if less than 5’6) down (if 5’6) across (if taller) up',
              '[if (tallness < 66) down|[if (tallness = 66) across|up]]')
 if t.startswith('"<i>Wait,</i>" you call out to the ebony woman,'):
  t=t.replace('"I want a drink.</i>', '"<i>I want a drink.</i>')
 # PhyllaScene omits the closing tag. AntsScene's "sorry [name]" closes it on the next line.
 if t == """Phylla ponders for a moment and shakes her head. "<i>I'm sorry, [name], I'm not comfortable with that right now.""":
  t+='</i>'
 if t.startswith('After a moment, Hel adds, <i>"Sorry, lover. I just... get carried away with stories.'):
  t=t.replace('"</I.', '"</i>')
 # DomsDomain leaves writer's directions inside display text. Use the
 # same corruption bands as CeraphScene and check the translated conditions.
 t=t.replace('(If corrupt) satisfaction (If neutral) curiosity (If pure) revulsion',
             '[if (corruption < 33) revulsion|[if (corruption < 66) curiosity|satisfaction]]')
 if t.startswith('“Thank you so much, [Master.] Not that I have much to offer you now'):
  t=t.replace('[Master.]','[Master].')
 if t.startswith('As Meila’s body staggers in,'):
  t=t.replace('(if clothing) take off your [clothing], (if you have undergarments) pull down your (undergarments)',
              '[if (hasarmor = true) take off your [armor],][if (haslowergarment = true) pull down your [lowergarment]]')
 if t.startswith('In the back room, there’s a folding chair,'):
  t=t.replace('(If clothed) You pull down your [armor],', '[if (hasarmor = true) You pull down your [armor],]')
 if t.startswith('Turning your attention to her head, you(Pure or moderately corrupt)'):
  t=t.replace('(Pure or moderately corrupt)', '[if (corruption < 66) ').replace('(Corrupt)', '|')+']'
 if t.startswith('“H-hey…I know you just…came a lot…” Meila says'):
  t=t.replace('(If Ceraph is in charge)', '[if (meilaincharge = false) ').replace('(If she’s in charge)', '|').replace('body.” You put','body.”] You put')
 if t.startswith('Jabba orders one of his drones to escort you into a changing stall,'):
  t=t.replace('(if breasts aren’t flats)', '[if (hasbreasts = true) ').replace('(split end)', ']')
 if t.startswith('Your vision blurs around the edges…You feel your hands moving…'):
  t=t.replace('(if not flats)', '[if (hasbreasts = true) ').replace('(split end)', ']')
 if t.startswith('“Very good.” Those words send a sudden burst of pleasure through you. (If pussy)'):
  t=t.replace('(If pussy)', '[if (hasvagina = true) ').replace('(If both) and (If dick)', '][if (hascock = true) ')+']'
 if t.startswith('Nolan strokes his chin in deep thought.') and t.endswith('‘Akbal’ character.”]'):
  t=t[:-1]
 if t.startswith('Inside is a small needle in a tube, likely a blowdart.'):
  t=t.replace('[{if player is not a cat/cat-like race}', '[if (catlike = false)').replace('] [{if player is a cat/cat-like race}', '|')
 if t.startswith('You pick the little gamer-goblin up,'):
  t=t.replace('(cock/Strap-On)', '[if (hascock = true) [cock]|strap-on]')
 if t.startswith('"<i>I guess I\'m a typical Lizan herm--or maleherm now?<i>"'):
  t=t.replace('now?<i>', 'now?</i>')
 if t.startswith('Looking at the monstrous mass of your mammoth member, Minerva blushes hard'):
  t=t.replace('</i>big</i>', '</i>big<i>')
 if t.startswith(("as long as you don't try and knock me up, of course. You have to prove yourself",
                  "Perhaps you have come to be blessed with my delightful progeny. You would make a fine mother for my")):
  t+='</i>'
 if t.startswith('The three of you lay there in your own love for a moment,'):
  t=t.replace('That was lovely, [name],“','That was lovely, [name],</i>“')
 if t.startswith('“<i>It’s a shame you’re already pregnant.') and t.endswith('babies.“<i>'):
  t=t[:-3]+'</i>'
 if t.startswith('“<i>Mmmm....anyway... since the food inland seemed,'):
  t=t.replace('in emphasis.</i>“ They were stronger', 'in emphasis.“<i> They were stronger')
 if t.startswith('Upon asking if Minerva could continue her tale'):
  t=t.replace('.</i>“What really?', '.“<i>What really?')
 if t.startswith('Pressing her body close to yours pushing her breasts against your face and her cocks'):
  t=t.replace('(if pc is under 5’5feet: ', '[if (tallness < 65) ').replace('she hold you.)', 'she hold you.]')
 if t.startswith('Pouting at your rejection of the offer to bathe together, Minerva’s mood'):
  t+='</i>'
 if t.startswith('You tell Minerva that you’d like to have sex with her, this time.') and t.endswith('How do you want it?'):
  t=t.replace('your leg.</i>“', 'your leg.“<i>')+'</i>'
 if t.startswith(('You can ride my ass all you want, or would you rather play with my pets?',
                  'Want me to stuff your cunt and ass, or ride you and ruin your hot body for anyone else?')):
  t='<i>'+t
 if t.startswith('Your suddenly increased pace and new brutal thrusts cause the siren'):
  t=t.replace('giving her. Fuck yes!', 'giving her. “<i>Fuck yes!')
 if t.startswith(('You gush into her until you are totally spent, her innards swallowing your load',
                  'her already-distended belly is starting to scrape against the ground,',
                  'her stomach is visibly bulging, swollen from the cum you have filled her with]',
                  'is so hugely distended she’s practically wallowing on it, the cum-bloated,')):
  t=t.replace('with]</i>', 'with</i>').replace('</i>','<i>',1)
 if t.startswith('Panting from the rough ass fucking she just received the corrupted herm'):
  t=t.replace('impregnate me “<i>', 'impregnate me “</i>')
 if t.startswith('As her song winds down, her golden amber eyes flutter open and look up at you.'):
  t=t.replace('toned body. Darling!', 'toned body. "<i>Darling!')
 if t.startswith('The red-headed siren began her story again, picking up where she left off.'):
  t=t.replace('inland. "<i> She chuckles', 'inland.</i>" She chuckles')
 if t.startswith('"<i>A-anyway... since the food inland seemed to be a worse option'):
  t=t.replace('ended up. "<i>She said', 'ended up.</i>" She said')
 if t.startswith('Minerva seemed to smile, though a little sadly at the memory.'):
  t=t.replace('ing it away.</i>" I miss her', 'ing it away."<i> I miss her')
 if t.startswith(',</i>" she says with a genuine smile. "<i>You\'re a wonderful lover'):
  t=t.replace('</i >', '</i>')
 if t.startswith('"<i>It\'s my own fault for not doing enough, for not being strong enough'):
  t=t.replace('gh her hair.</i>"With how needy', 'gh her hair."<i>With how needy')
 if t.startswith(('I do wish that one day I could have kids like that, Have a great big loving family',
                  'But I no longer envy them now that I have a great big loving family to call my own, thanks to you.')):
  t='<i>'+t
 if t.startswith('You really are trying to get me pregnant all over again, aren\'t you? My little babies'):
  t='<i>'+t
 if t.startswith('the base of your [cock]], stinging you again and again'):
  t=t.replace('[cock]]','[cock]')
 if t.startswith(('You cry out and shake with the effort as your body dredges up a second violent eruption',
                  '"<i>I don\'t think I\'ll ever get used to this... my babies, our daughters')):
  t=re.sub(r'</i>(?="?$)', '', t)
 if t=='"Awesome. I was hoping you\'d choose that one, lover mine.</i>"':
  t=t.replace('"Awesome.', '"<i>Awesome.')
 if t.startswith('You look at her and smile telling her that your name is [PC name]'):
  t=t.replace('[PC name]', '[name]')
 if t.startswith("You smile and can't resist stroking your fingers across the lizan's still naked ass,"):
  t=t.replace("[arian ey]'ll] react.", "[arian ey]'ll react.")
 if t.startswith('"<i>Not like that, [player].</i>" [arian ey]'):
  t=t.replace('[player]', '[name]')
 # [arian eir] follows Arian's gender, not Boon's. The Chinese uses it
 # for Arian's face in the narration immediately after the quotation.
 if t.startswith('Arian shudders at your touch.') and 'ask Boon for one of [arian eir].' in t:
  t=t.replace('ask Boon for one of [arian eir].', 'borrow one from Boon.').replace('Arian blushes.', '[arian eir] face reddens.')
 if t.startswith('Yesssss…Right there.</i>" Arian wriggles,'):
  t='<i>'+t
 if t.startswith('You flick her clit, running a finger along her lower lips. Arian flinches,'):
  t=t.replace('voice…</i>"Right there.', 'voice…"<i>Right there.')
 if t.startswith('Forcing Ceraph to her knees,'):
  t=t.replace('(if Pussy) and [Pussy]', '[if (hasvagina = true) and [Pussy]]')
 if t.startswith('“O-okay…I-I…” He sighs. “Look, if you’re from Her Fucking Majesty,'):
  t=t.replace('(If you haven’t beaten her yet)', '[if (lethicedefeated = false) ').replace('(If you have)', '|').replace('(If you killed her)', '][if (lethicekilled = true) ')+']'
 if t.startswith('“B-But…This place is run by Ceraph.”'):
  t=t.replace('(If you didn’t get her totem pierced)', '[if (ceraphpierced = false) ').replace('(If you did)', '|')+']'
 if t.startswith('Then he shafts you, embedding his entire length into your [asshole]'):
  t=t.replace('split [ass].[cock] At your instance', 'split [ass]. At your instance')
 if t.startswith('The smell hits you first, warm and sweet as apple pie'):
  t=t.replace('</i>wrong<i>', '<i>wrong</i>')
 if t.startswith('"<i>Let me help you with that,</i>" the robed beauty whispers') and t.endswith('"Such a lovely'):
  t=t.replace('"Such a lovely', '"<i>Such a lovely')
 if t.startswith('"So very relaxed,</i>" the witch whispers,'):
  t='<i>'+t
 if t.startswith('The dark-skinned woman (who seems INCREDIBLY familiar) calmly approaches you as she apologizes, "Oh dear,'):
  t=t.replace('"Oh dear,','"<i>Oh dear,')
 t=t.replace('The Demon plunges face-first into your [mutiCockDescriptLight()]',
             'The Demon plunges face-first into your [multiCockDescriptLight]')
 if t.startswith('The next thing you know his face is buried in your sac,') and (
    '[if (balls > 1) “He spits one orb out' in t or '[if (balls > 1) “With a grin he takes your [balls]' in t):
  t+=']'
 if t.startswith('You bite back a moan as, [if (corruption < 50) much to your horror, ]'):
  t=t.replace('[if (corruption => 50)', '[if (corruption >= 50)')
 # This line also occurs with a closing </i> in the other Whitney branch.
 t=t.replace('I hope you feel suitably relaxed, [master]," she says.',
             'I hope you feel suitably relaxed, [master],</i>" she says.')
 if t.startswith(('"<i>Might as well give those vixens what they want.', '"<i>Yea I agree with you there.')) and t.endswith('<i>"'):
  t=t[:-4]+'</i>"'
 if t.startswith('To her delight, a spray of warm milk jets') and t.endswith('massaging more and more from you.</i>"'):
  t=t[:-5]  # HelDungeon: the quotation closes in the middle of the original.
 if t.startswith('Ohhh! Ahhh... Y-Yessss... Vala’s big strong hero, oh you feel so good inside me!</i>'):
  t='<i>'+t
 if t.startswith('A nearby imp with a limp dick and a bored-but-tired look') and t.endswith('"Heh heh, your'):
  t=t.replace('"Heh heh, your','"<i>Heh heh, your')
 if t.startswith('"<i><i>Fine. Go fuck off then, I don') and t.endswith('sweet pussy, though.</i>"'):
  t=t.replace('<i><i>','<i>',1)
 if t.startswith(". I drink here whenever I'm not werkin' out or on a job.") and "I'll be waitin' for you.</i>" in t:
  t='<i>'+t
 if t.startswith('</i>"I know ya probably ain') and t.endswith('the company tonight.</i>"'):
  t=t.replace('</i>','<i>',1)
 if t.startswith('</i>"<i>You\'re so good to me [name].'):
  t=t[4:]
 if t.startswith('"Yes, mistress.</i>" Amily says solemnly'):
  t='<i>'+t
 if t.startswith('"[name]!</i>" Amily shrieks, stepping around Izma'):
  t='<i>'+t
 if t=='“<i>First lets get all this junk off you so the fun can begin.“<i>':
  t=t[:-3]+'</i>'
 if t.startswith('Seeing you now with your mouth wrapped around one of her two dicks draws a deep cackle from Minerva'):
  t=t.replace('against her crotch.</i>“Yesss', 'against her crotch.“<i>Yesss')
 if t.startswith('Isabella complains, "<i>Vere you just checking me out?') and t.endswith('nein?'):
  t+='</i>'
 # In both Izma scenes the next line already supplies the conclusion and
 # closing tag for the chosen branch (voluntary or after combat).
 if t=='"<i>Ahhhh... now that\'s a nice little hole! Did you lose on purpose?</i>" she asks, and you can hear the grin in her voice.':
  t=t.split(' Did you lose')[0]
 if t.startswith('at the cum on her faces and gives you a friendly smile. "<i<There,'):
  t=t.replace('<i<There,','<i>There,')
 if t=='I should make you do this every day!</i>"' or t.lstrip('\x9c').startswith("I didn't know I could be so aggressive while using my female parts."):
  t='<i>'+t
 if t.startswith('winks at you as you get ready to leave. I hope I\'ll get to play with you again soon.'):
  t=t.replace('I hope','<i>I hope',1)
 if t.startswith('look mighty tasty. You don’t mind if I sample') and t.endswith('“I don’t hear a no,'):
  t+='<i>'  # The quote in the next goblin fragment already has a closing tag.
 if t.startswith(('After you collapse on the ground, the goblins hold a short huddle',
                  "You collapse, utterly beaten. To make sure you'll be easier to handle, the victorious assassin")):
  t=t.replace('[player.legs]','[legs]')
 if t.startswith('You can feel that scaled cock twitch, the knot at its base enlarging.'):
  t=t.replace('[head]', 'head')  # Not a parser tag in v3.
 if t.startswith('"<i>No offence alpha, but you ain\'t exactly the leanest piece of meat'):
  t=t.replace('just remember."', 'just remember.</i>"')
 if t.startswith('"Hey, [name].</i>" Lianna greets you as she exits the kitchen,'):
  t='<i>'+t
 if t=='and take the tainted artifact, now ready to be used.</i>':
  t=t[:-4]  # Jojo’s fantasy already ends before the previous line.
 if t.startswith('Maybe.</i>" Joy says slyly.'):
  t='<i>'+t
 if t.startswith(('traces a finger along your shaft, down your balls,',
                  '"<i>I can think of better ways to have a bath,', 'get?<i>" You chuckle.')):
  t=t.replace('<i>"', '</i>"', 1)
 if t.startswith('You know that Joy’s just asking for it at her point,'):
  t=t.replace('(if clothes)', '[if (clothedlower = true) ').replace('(If naked)', '|')+']'
 if t.startswith('You grab hold of Ceraph, bending the surprised demoness over a rock') and t.endswith('over and over again.</i>"'):
  t=t[:-5]
 if t.startswith('"Oh, pet is dripping?</i>" Ceraph wonders aloud'):
  t='<i>'+t
 if t.startswith("<b>DISCLAIMER</b>: Yara's Piercing Studio") and t.endswith('removal.</b>'):
  t=t[:-4]
 if t.startswith('"We need someplace quiet and private.') and "doctor's...</i>" in t:
  t='<i>'+t
 # Isabella and Sheila pass x + 1, an ordinal, not a capacity.
 if t=='pulls your small [cockFit' or t.endswith('around your prick, obviously enjoying the [cockFit'):
  t=t.replace('[cockFit','[cock')
 if t.endswith('oozing back against your [cockheadFit'):
  t=t.removesuffix('Fit')
 if t=='"<i>Bad <SMACK>' or t.startswith('! <CRACK> Learn <SLAP> your <SWAT> lesson!'):
  t=re.sub(r'<(?:SMACK|SLAP|CRACK|SWAT)>','',t)
 if t.startswith('<i>"EXACTLY!"</i> she screams. Behind you, the bill-hook'):
  t=t.replace('snaps her fingers. I don', 'snaps her fingers. <i>I don')
 if t.startswith('<i>"My mother taught me,"</i>she says, nodding slightly.'):
  t=t.replace('slightly. "She was', 'slightly. <i>"She was')
 if t.startswith('<i>"No way am I teaching you anything now, maybe you should try being nicer.') and t.endswith('</i>]'):
  t=t[:-1]
 if t.startswith('<i>"I... well, yes... [if (flags[kFLAGS.AIKO_BOSS_INTRO]>0)'):
  t=t.replace('said. "No, I just', 'said. <i>"No, I just')
 if t.startswith('<i>"Pulling you out of your [armor] and setting it aside, Aiko'):
  t=t[4:]
 if t.startswith('<i>"Heheh… you’re such a pathetic loser, getting off on something'):
  t=t.replace('?",/i>', '?"</i>')
 if t.startswith('You <i>slam</i> back into her cumhole') and t.endswith('honeypot.</i>'):
  t=t[:-4]
 if t.startswith("You don't take too long to adjust to the tight seal,"):
  t=t.replace('[creature]', '[themonster]')
 # Raiju: these pronouns describe the opponent, not the player.
 if t.startswith(('Finally, you slowly unplug yourself from them, cum slowly seeping',
                  'Electricity courses around their form as [he] clenches',
                  'Before [he] can make any further protest, you force your overloaded outlet',
                  'Immediately you shoot your first bolt causing [his] mouth',
                  'You let loose a loud grunt as you finally achieve release, shooting all the remaining voltage into your victim\'s body')):
  t=re.sub(r'\[(he|him|his)\]',r'[monster \1]',t)
 if t.startswith('"<i>A blob of slime from a green gel? Hmm...') and t.endswith('seductively.</i>"'):
  t=t[:-5]
 if t=='You grab her by the shoulders and say, "':
  t+='<i>'
 if t.startswith("Oh, that's quite the well-formed bone you've got there,") and t.endswith('measure your cock.'):
  t='<i>'+t
 if t.startswith('You open your mouth, about to answer, when you remember') and t.endswith('"</i>...arf?"</i>'):
  t=t.replace('</i>','<i>',1)
 if t.startswith('Glancing back, you can see a puddle of white forming beneath') and '"Fffffuuuck yooooouuuu,</i>' in t:
  t=t.replace('"Fffffuuuck','"<i>Fffffuuuck')
 if t.startswith('At last, your moist, feminine prison is removed.') and t.endswith('she asks, "Are you'):
  t=t.replace('"Are you','"<i>Are you')
 # Troll village: wrong or missing opening italics in quoted speech.
 if t.startswith(('You pass your fork to Zenji as he takes a forkful of salad, "</i>Fatha',
                  'Halkano bites his lip softly, "</i>Hmm,',
                  'Jabala looks off into the distance again. "</i>I really should get going,',
                  'Jabala sighs, "</i>Puta de chongo.',
                  '"</i>Don’t mind the tool slouching at the door,',
                  'She snickers, pointing at Zenji, </i>Look at the stupid look')):
  t=t.replace('</i>','<i>',1)
 if t.startswith('"<i>You could say dat…</i>" Zenji responds. "I’m just glad ta be here'):
  t=t.replace('responds. "', 'responds. "<i>',1)
 if t.startswith('"<i>No, no! We’re fine, we’re fine!" Zenji states, </i>') and t.endswith('</i>"<i>'):
  t=t[:-3].replace('fine!" Zenji states, </i>"','fine!</i>" Zenji states, "<i>')
 if t=='"<i>Such a good girl, you’re doing well.</i>"]':
  t=t[:-1]
 if t.startswith('"<i>Let’s get out of these clothes…') and '[(pc not nudist) She approaches you' in t:
  t=t.replace('[(pc not nudist) ', '[if (hasarmor = true) ')+']'
 # Kal'ji: raw writer's notes refer to the character's anatomy. Match
 # the real parser branches and tag names rather than printing the notes.
 if t.startswith('He drives his length into you, pushing himself deeper into your cavity') and t.endswith('a taunting grin.)'):
  t=t[:-1].replace('[(pc has penis) ','[if (hasCock = true) ').replace('] [(pc lacks penis) ','|')+']'
 if t.startswith('You sink into his presence as he keeps you in place,'):
  t=t.replace('[(pc has penis) ','[if (hasCock = true) ')
 if t.startswith('You moan in pleasure through the rope as your orgasm hits. [(pc has penis)'):
  t=t.replace('[(pc has penis) ','[if (hasCock = true) ')+']'
 if t.startswith("Kal'ji brings his dagger closer to your face.") or t.startswith('Once you’re placed on the rack, he refastens your bindings'):
  t=t.replace('[handdescription]','[hands]').replace('[armdescription]','[arms]').replace('[legdescription]','[legs]')
 if t.startswith(('"Hope you\'ve had your fun, you two.</i>" Jabala teases.',
                  '"I guess you could say I’ve been a little underhanded with how I get things',
                  'She drags a finger to her cum coated breasts, licking up the residue. "I’ve had better')):
  t=t.replace('"','"<i>',1)
 if t.startswith('You tell him that a handsome lad such as himself deserves some appreciation'):
  # This stage direction is part of the preceding !player.isNaked() line in Chinese.
  t=t.replace('[(pc has clothes) Your clothes fall to the floor with a soft thud.]','')
 if t.startswith('Skymetal, uh? That’s next to impossible to find on the market.') and t.endswith('only for <b>'):
  t='<i>'+t  # The shared ore price suffix closes this quotation.
 if t.startswith('"The second time was five centuries after. A rival group of gods,') and t.endswith('and I agreed.</i>"'):
  t='<i>'+t
 # Anzu's quoted dialogue: the author used a closing italic tag in
 # place of an opening one, or omitted the start of a quotation.
 if t.startswith(('</i>"Since it’ll be hard to get in anyway,',
                  '</i>"Are…are you okay, [name]?</i>" says a preoccupied avian.',
                  '</i>"Maybe we could try another position?...If you are okay',
                  '</i>"Hey, [name]. You know, we need something to lube up',
                  '</i>"Well, how could say I no to such an offer?')):
  t=t.replace('</i>','<i>',1)
 if t.startswith('"<i>Are you sure?</i>" Well, has been a long time since I did that with someone,'):
  t=t.replace('" Well,','" <i>Well,',1)
 if t=='[name], friend…I won’t be able…to hold…much longer…</i>"':
  t='<i>'+t
 t=t.replace('a flustered Anzu answers</i>" We should', 'a flustered Anzu answers<i>" We should')
 t=t.replace('avian almost as red and flushed as you. </i>" [name],', 'avian almost as red and flushed as you. <i>" [name],')
 # The Black Cock: close the two broken conditional paragraphs and balance
 # the original dialogue markup without weakening checks on other passages.
 if t=='] from her your cum comes flooding out like a waterfall and soon she\'s back to normal.' or (
    t.startswith('] pouring seed into her squirting vulva') and t.endswith("worry: she can't get pregnant unless she takes some pill.")):
  t+=']'
 if t.startswith(('Fuck me hard, stud,</i>" she says in that country drawl.',
                  "He used to say that it was a shame that other satyrs don't care about this stuff.",
                  'Time to cum, [name]</i>" he breathes into your ear.')):
  t='<i>'+t
 if t.startswith('After a few seconds of blissful rest you begin the process of disengaging your coils'):
  t=t.replace('most of it yours.</i>]', 'most of it yours.]')
 if t.startswith(('"<i>Darlin\', you are a gem,</i>" Anita says', '"<i>Let me… just…</i>" Andy Mathis says')) and t.endswith('</i>"'):
  t=t[:-5]
 if t.startswith('He even drops your other dicks as he grabs your [legs]'):
  t=t.replace('throat.</i>" You feel', 'throat. You feel')
 if t.startswith('"<i>You hear a disheartening tsk and look up to find Harry Roswell'):
  t=t[4:]
 if t=='"</i>You come here for another piece of cake?</i>"':
  t=t.replace('</i>', '<i>', 1)
 if t.startswith('"<i>\'Allo again, [name]</i>"!</i>" [benoit ey]'):
  t=t.replace('[name]</i>"!', '[name]!',1)
 if t.startswith('She sounds slightly choked, and stops for a moment.'):
  t=t.replace('</i >','</i>')
 if t.startswith('As you lay atop the turkey,') and t.endswith('She... still wants more?</i>"'):
  t=t.removesuffix('</i>"')
 if t.startswith('...</i>" She suddenly goes silent,') and t.endswith('daddy-mommy!" She cheers'):
  t=t.replace('daddy-mommy!"', 'daddy-mommy!</i>"')
 # Belisa's two replies share an italic span across a narrator's question.
 if t.startswith('“<i>I didn’t refuse to make anything for her…') and t.endswith('of our manaweavers.'):
  t+='</i>'
 if t.startswith('You ask her why dragons would want the manaweavers to make line or rope,'):
  t=t.replace('“Because dragons', '“<i>Because dragons')
 if t.startswith('Her warm fingers travel over your body,') and 'I like dogs but not ZAT much' in t:
  t=t.replace('ZAT much, "<i>[name]', 'ZAT much, [name]')
 return checks(t), t.startswith('++'), t.count('[')-t.count(']'), re.findall(r'\[[A-Za-z/][\w.:-]*\s*$',t.rstrip())
def merge(folder, *, reserved=None):
 d={};clashes=[];bad=[];scopes={}
 for p in sorted(folder.glob('*.json'),key=lambda p:(p.name.startswith('zz'),p.name.startswith('p0'),p.name.startswith('root'),p.name)):
  for t,v in read_table(p,reserved=reserved).items():
   if not t or not isinstance(v,str) or not v.strip():raise ValueError(f'{p.name} 空词条或译文 {t[:40]}')
   if t==v:continue
   if checks(t)!=checks(v) or (p.stem.startswith('item') and sorted(re.findall(r'\{[^{}]+\}',t)) != sorted(re.findall(r'\{[^{}]+\}',v))):
    bad.append([p.name,t,v]);continue
   if p.name=="achievement.json":
    d["@achievement:"+t]=v
    continue
   if p.stem=='debugui' or p.stem.startswith('debugui-'):
    key='@debugui:'+t
    if key in d:raise ValueError(f'{p.name} 场景目录键重复：{t}')
    d[key]=v
    continue
   if p.stem in ('alerts','study','status','body','bodyedit','settings','playerui','battleui','buttons','map','raceui','keyhint','keyname','saveupdate','usehint','mutation'):
    d['@'+p.stem+':'+t]=v
    continue
   if t in d and d[t]!=v:clashes.append([p.name,t,d[t],v])
   d[t]=v
   for pre in ('p0','item','combat','perk'):
    if p.name.startswith(pre):scopes[pre,t]=v
 for (g,k),v in scopes.items():
  if d[k]!=v and '@'+g+':'+k not in d:d['@'+g+':'+k]=v
 for scope,table in scene_tables(folder.parent,reserved=reserved):
  for t,v in table.items():
   if not t or ' '.join(t.split())!=t or not isinstance(v,str) or not v.strip():
    raise ValueError(f'{scope} 原文未规范化或译文为空：{t[:70]}')
   if scene_checks(t)!=scene_checks(v):bad.append([scope,t,v]);continue
   d['@s/'+scope+':'+t]=v
 localize_places(d, read_table(folder/'geography.json'))
 print('词条（含分组变体）',len(d),'同文异译',len(clashes),'标记不符',len(bad))
 return d,clashes,bad
def inject(s,d):
 data=zlib.decompress(s[8:]);marker=b'COCXZH01:[]'
 if data.count(marker)!=1:raise ValueError('请用当前汉化工程生成的未注入模板')
 i=data.index(marker);a=i-8
 if int.from_bytes(data[a:a+2],'little')!=(87<<6)+len(marker)+6:raise ValueError('模板结构不符')
 part=b'COCXZH01:'+json.dumps(list(display_rows(d)),ensure_ascii=False,separators=(',',':')).encode()
 buf=data[:a]+struct.pack("<H",(87<<6)+63)+struct.pack('<I',len(part)+6)+data[a+2:i]+part+data[i+len(marker):]
 return s[:4]+struct.pack('<I',len(buf)+8)+zlib.compress(buf,2)
def bundle(dest,items):
 o={k:[mime,base64.b64encode(b).decode()] for k,(mime,b) in items.items()}
 dest.write_text('Object.assign(window.bundles,'+json.dumps(o)+');',encoding='utf8')
def media(src,target,font):
 assets={'CoCXHan.ttf':('font/ttf',font)}
 for root in (src/'res',src/'content'):
  for f in sorted(root.rglob('*')):
   name=f.relative_to(src).as_posix()
   if f.is_file() and (f.suffix=='.xml' or (f.suffix=='.png' and name.startswith(('res/charview/','res/icons/')))):
    assets[name]=(mimetypes.guess_type(f.name)[0] or 'application/octet-stream',f.read_bytes())
 bundle(target/'media.js',assets)
def system_coverage(folder, rows):
 """Keep the P0/P1 report separate from file-scoped story translations."""
 labels = {
  'p0': 'P0 建角、菜单、设置、存档、营地和成就',
  'item': 'P1 物品及装备',
  'perk': 'P1 特质与状态',
  'combat': 'P1 通用战斗、技能与法术',
  'core': 'P1 角色、属性、背包及系统',
  'trans': 'P1 变异、种族与外观',
 }
 groups = {name: {} for name in labels}
 for stage, path, _, _, source, translated, _ in rows:
  if stage in ('01', '02'):
   entries = groups[group(path, stage)]
   entries[source] = bool(translated) or entries.get(source, False)
 seen = set()
 totals = [0, 0, 0, 0]
 with (folder/'coverage.csv').open('w', encoding='utf-8-sig', newline='') as fp:
  report = csv.writer(fp, lineterminator='\n')
  report.writerow(['v3 源码候选分组（跨组去重）','原文条数','词典命中条数','英文词数','命中英文词数'])
  for name, entries in groups.items():
   counts = [0, 0, 0, 0]
   for source, hit in entries.items():
    if source in seen:continue
    seen.add(source)
    words = len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*", source))
    counts[0] += 1
    counts[2] += words
    if hit:
     counts[1] += 1
     counts[3] += words
   report.writerow([labels[name], *counts])
   totals = [a + b for a, b in zip(totals, counts)]
  report.writerow(['合计', *totals])

def write(folder,old,src,d,*,reserved=0):
 folder.mkdir(parents=True,exist_ok=True)
 new=snapshot(src)
 count=collections.Counter()
 def dump(f,data):
  with (folder/f).open('w',encoding='utf-8-sig',newline='') as fp:
   w=csv.writer(fp);w.writerow(['阶段','文件','行号','状态','原文','译文','内容指纹'])
   for row in data:w.writerow(["'"+s if isinstance(s,str) and s.startswith(('=','+','-','@','\t','\r')) else s for s in row])
 allrows=[];slots={};coverage=[]
 for p,v in src.items():
  stage=phase(p)
  scope=scope_of(p) if stage in ('03','04','05') else None
  hits=[];words=0
  for (t,line),h in zip(v.items(),new[p]):
   if scope:
    local=d.get('@s/'+scope+':'+t)
    if local:
     hits.append(h)
     words+=len(re.findall(r"[A-Za-z]+(?:['’-][A-Za-z]+)*",t))
   else:
    prefix={'StatusEffects.as':'status','Achievements.as':'achievement','BreastStore.as':'body','SaveUpdater.as':'saveupdate'}.get(p.rsplit('/',1)[-1],group(p,stage))
    local=d.get('@'+prefix+':'+t,d.get(t))
   status=('原文未变' if h in old.get(p,{}) else '新增或改写')+('·词典命中' if local else '·待审')
   count[status]+=1
   allrows.append([stage,p,line,status,t,local or '',h])
  if scope:
   coverage.append([stage,p,len(v),len(hits),words])
   if hits:slots[scope]=hits
 removed=[[phase(p),p,line,'已移除或改写','','',h]for p,hh in old.items() for h,line in hh.items() if h not in new.get(p,{})]
 dump('new.csv',(r for r in allrows if r[3].startswith('新增')))
 dump('removed.csv',removed)
 dump('review.csv',(r for r in allrows if r[3].endswith('待审')))
 system_coverage(folder, allrows)
 (folder/'current.json').write_text(json.dumps(new),encoding='utf8')
 with (folder/'scene-coverage.csv').open('w',encoding='utf-8-sig',newline='') as fp:
  w=csv.writer(fp)
  w.writerow(['阶段','源码文件','文件内去重候选','场景专译命中','命中英文词数'])
  w.writerows(coverage)
 (folder/'scene-slots.json').write_text(json.dumps(slots,separators=(',',':')),encoding='utf8')
 # Preserve old translations in place, but distinguish them from new, unbound
 # source strings when repacking a release built against a later upstream.
 active={name:set(ids) for name,ids in slots.items()}
 retired=collections.defaultdict(list)
 for key in d:
  if not key.startswith('@s/'):continue
  name,t=key[3:].split(':',1)
  token=fingerprint(t)
  if token not in active.get(name,()):retired[name].append(token)
 (folder/'scene-retired.json').write_text(json.dumps(retired,separators=(',',':')),encoding='utf8')
 report=dict(count);report['已移除或改写']=len(removed)
 report['预留空位']=reserved
 report['场景专译']={'文件数':len(slots),'条数':sum(r[3] for r in coverage),'英文词数':sum(r[4] for r in coverage)}
 (folder/'summary.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
 print(report)
def minimum(folder):
 counts={f.name:len(read_table(f)) for f in sorted(folder.glob('*.json'))}
 counts.update({'scenes/'+scope+'.json':len(table) for scope,table in scene_tables(folder.parent)})
 return counts

def require_template(d):
 # Repacking can change translations but cannot add new display sites to compiled AS3.
 slots=collections.defaultdict(set)
 for f in ('scene-slots.json','scene-retired.json'):
  path=here/f
  if path.exists():
   for name,ids in json.loads(path.read_text('utf8')).items():slots[name].update(ids)
 for key in d:
  if not key.startswith('@s/'):continue
  name,t=key[3:].split(':',1)
  if fingerprint(t) not in slots.get(name,()):
   raise ValueError(f'{name} 有模板未绑定的原文，请先用 build 从源码重编译：{t[:70]}')
def guard(folder):
 expected=folder.parent/'minimum.json'
 if not expected.is_file():return
 limits=json.loads(expected.read_text('utf-8'))
 now=minimum(folder)
 for k,n in limits.items():
  if now.get(k,0)<n:raise ValueError(f"{k} 现有 {now.get(k,0)} 条，低于上次发行的 {n} 条。请排查误删或覆盖。主动删减后请同步修改 minimum.json。")
def main():
 ap=argparse.ArgumentParser(description='CoCX Streamline 简中维护工具')
 ap.add_argument('action',choices=['scan','check','build','repack'])
 ap.add_argument('src',type=P,nargs='?')
 ap.add_argument('--flex',type=P,default=P(os.environ.get('FLEX_HOME','.')))
 ap.add_argument('--out',type=P,default=here.parents[1]/'.local/workstats/CoCX-review')
 ap.add_argument('--base',type=P,default=here/'baseline.json')
 ap.add_argument('--variant',choices=EDITIONS,help='仅 build：pure 纯汉化，extras 汉化＋附加修改；省略时沿用当前版本')
 ap.add_argument('--runtime',type=P,help='仅 build：Ruffle 自托管包或已有简中离线版的 CoCX/engine 目录')
 args=ap.parse_args()
 if args.action!='build' and (args.variant or args.runtime):
  ap.error('只有 build 能指定版本和外部运行资源；repack 只能沿用本版模板。')
 installed=(here/'edition.txt').read_text(encoding='utf8').strip()
 if installed not in EDITIONS:ap.error('无法识别 zh/edition.txt 中的版本。')
 variant=args.variant or installed
 runtime=args.runtime.resolve() if args.runtime else browser
 if args.action in ('build','repack'):
  if not (runtime/'ruffle.js').is_file() or not ((runtime/'engine.js').is_file() or any(runtime.glob('*.wasm'))):
   ap.error('请用 --runtime 提供含 ruffle.js 和配套 WASM 的 Ruffle 目录。')
  if args.action=='repack' and not (browser/'media.js').is_file():
   ap.error('repack 只能在完整构建生成的候选目录中执行。')
  print('简中版本：',EDITIONS[variant])
 dest=args.out.resolve()
 if dest.is_relative_to(here) or dest.is_relative_to(browser):ap.error('输出目录不能放在 zh 或 engine 下。')
 guard(here/'lang')
 reserved=collections.Counter()
 d,cl,bad=merge(here/'lang',reserved=reserved)
 if bad:raise ValueError('标记不符 '+repr(bad[:3]))
 if args.action=='check':return
 if dest.exists():raise SystemExit('输出目录已存在。请指定新目录。')
 if args.action!='repack':
  if not args.src:ap.error('scan/build 需要指定解压后的源码目录')
  src=args.src.resolve()
  if dest==src or dest.is_relative_to(src):ap.error('输出目录不能位于上游源码目录内。')
  current=scan(src)
  write(dest,json.loads(args.base.read_text(encoding='utf8')),current,d,reserved=reserved.total())
  if args.action=='scan':return
 else:
  require_template(d)
  dest.mkdir(parents=True)
 with tempfile.TemporaryDirectory() as t:
  tmp=P(t);work=tmp/'work'
  if args.action=='build':
   subprocess.run([sys.executable,'-X','utf8',str(here/'source.py'),str(src),str(work),'--variant',variant],check=True)
   compile_as3(work,args.flex.resolve(),tmp/'template.swf')
   b=(tmp/'template.swf').read_bytes()
  else:b=(here/'template.swf').read_bytes()
  swf=inject(b,d)
  assert len(zlib.decompress(swf[8:]))+8==int.from_bytes(swf[4:8],'little')
  game=dest/'CoCX';target=game/'engine'
  copy_shell(game,runtime,installed,variant)
  bundle(target/'stream.js',{'play.swf':('application/x-shockwave-flash',swf)})
  if args.action=='build':
   media(src,target,(browser/'CoCXHan.ttf').read_bytes())
  else:
   shutil.copy2(browser/'media.js',target/'media.js')
  shutil.copytree(here,game/'zh',ignore=shutil.ignore_patterns('template.swf','__pycache__','baseline.json','*.tmp'))
  (game/'zh/edition.txt').write_text(variant+'\n',encoding='utf8')
  if args.action=='build':
   for f in ('coverage.csv','scene-coverage.csv','scene-slots.json','scene-retired.json'):shutil.copy2(dest/f,game/'zh'/f)
  (game/'zh/template.swf').write_bytes(b)
  shutil.copy2(dest/'current.json' if args.action=='build' else args.base,game/'zh/baseline.json')
  (game/'zh/minimum.json').write_text(json.dumps(minimum(here/'lang'),indent=1),encoding='utf8')
  print('Created',game/'Start.html')
if __name__=='__main__':main()
