from pathlib import Path as P
import argparse,re,shutil,collections
from index import lexer
from scenes import apply_scenes, interpolate, joined_output, description_parts, DESCRIPTION_FUNCTIONS
from winions import tamed_names
from creation import apply_creation
import geography, discovery_text, settings_ui, player_ui, navigation, mutation_ui, buildings
import battle_ui, companion_combat, enemy_text, ranged_ui, melee_ui
import item_display, item_gear, item_shop, item_use, alchemy_ui
import race_ui, portrait_runtime, body_editor, appearance_text, metamorph_ui, measures, debug_ui
import services_ak, services_lz, services_s, farm_services, companion_events, calendar_ui, selfcare_ui
root=P(__file__).resolve().parent
ap = argparse.ArgumentParser(description="生成指定简中版本的 AS3 源码")
ap.add_argument("src", type=P)
ap.add_argument("out", type=P)
ap.add_argument("--variant", choices=("pure", "extras"), default=(root/"edition.txt").read_text("utf8").strip())
args = ap.parse_args()
src=args.src.resolve();out=args.out.resolve()
extras = args.variant == "extras"
assert out!=src and not out.is_relative_to(src)
for n in ['res','classes','content','lib','img']:
 shutil.copytree(src/n,out/n,dirs_exist_ok=True)
c=out/'classes'
def addhan(p,s):
 if 'import coc.Han;' not in s:s=re.sub(r'(\bpackage\s*[.\w]*\s*\{)',r'\1\nimport coc.Han;',s,count=1)
 p.write_text(s)
def patch(f,*pairs):
 p=c/f
 s=p.read_text(encoding='utf-8-sig')
 for a,b in pairs:
  if a not in s:raise ValueError((p,a))
  s=s.replace(a,b)
 addhan(p,s)
shutil.copyfile(root/'Han.as',c/'coc/Han.as')
(c/'coc/han.dat').write_bytes(b'COCXZH01:[]')
apply_creation(c, patch, extras=extras)
patch('coc/view/CoCButton.as',('embedFonts       : true','embedFonts       : false'),('(new ButtonLabelFont() as Font).fontName','"CoCXHan"'),('function set labelText(value:String):void {','function set labelText(value:String):void {\n rawButtonLabel=value||""; value=Han.button(rawButtonLabel);'),('public function get labelText():String {\n\t\treturn this._labelField.text;', 'private var rawButtonLabel:String = "";\n public function get labelText():String {\n        return rawButtonLabel;'))
patch('coc/view/ToolTipView.as',('embedFonts:true','embedFonts:false'),('htmlText = newText ||','htmlText = Han.block(newText) ||'))
patch('classes/EngineCore.as',
      ('temp = Utils.capitalizeFirstLetter(temp);', 'temp = Utils.capitalizeFirstLetter(Han.tr(temp,"item"));'))
for f in ['CoCButton','ButtonData']:
 patch('coc/view/'+f+'.as',
       ('Utils.capitalizeFirstLetter(item.longName)', 'Utils.capitalizeFirstLetter(Han.itemLabel(item))'),
       ('item.shortName', 'Han.itemLabel(item,true)'),
       ('+slot.quantity+" x "+toolTipHeader', '+slot.quantity+" × "+toolTipHeader'))
patch('coc/view/StatBar.as',('_nameLabel.text = value;', '_nameLabel.text = Han.tr(value);'))
patch('classes/ItemType.as',('return _description;', 'return Han.tr(_description,"item");'))
# Equipment reports are sorted pairs (priority, text). Translate their display
# values before numbers and modifiers get appended. Never translate item IDs,
# tag comparisons, stat codes, enchantment names or the serialized parameters.
for name in ('Equipable','Weapon','WeaponRange','Armor','FlyingSwords','HeadJewelry','Shield','Jewelry'):
 p=c/'classes/Items'/(name+'.as')
 s=p.read_text(encoding='utf-8-sig')
 start=s.index('function effectDescriptionParts():Array')
 end=s.index('return list;',start)
 report=s[start:end]
 def item_label(m):
  v=m[0]
  if v[0]!='"' or not re.search('[a-zA-Z]',v):return v
  before=report[report.rfind('\n',0,m.start())+1:m.start()]
  if not re.search(r'(?:list\.push\(\[\d+,|\b(?:desc2?|type)(?::String)?\s*\+?=\s*(?!=))',before):
   return v
  return 'Han.tr("'+v[1:-1].strip()+'","item")'
 # v3 groups "Medium" with "Light" even though the next branch handles Medium.
 report=report.replace('if (perk == "Light" || perk == "Medium")','if (perk == "Light")')
 if name=='Armor':
  # Studded Leather and Heavy Leather only say "armor" in the long name.
  report=report.replace('this.name.toLowerCase()', '(this.name + " " + this.longName).toLowerCase()')
 report=lexer.sub(item_label, report)
 if name=='Equipable':
  report=report.replace('desc2 += tag;', 'desc2 += Han.tr(tag,"item");')
  report=report.replace('desc += ", ";', 'desc += "、";').replace('desc2 += ", ";', 'desc2 += "、";')
 if name=='Weapon':
  report=report.replace('WeaponSizeNames[size] + " " + type',
                        'Han.tr(WeaponSizeNames[size],"item") + Han.tr(type == WT_SPEAR ? "spear" : type,"item")')
  report=report.replace(' + baseAttack + ")"', ' + baseAttack + "）"')
 if name=='WeaponRange':
  report=report.replace(' + perk]', ' + Han.tr(perk,"item")]')
 if name=='FlyingSwords':
  report=report.replace(' + perk;', ' + Han.tr(perk,"item");').replace('")"','"）"')
  report=report.replace('CombatAbility.AllTags[element].name','Han.tr(CombatAbility.AllTags[element].name,"combat")')
 report=report.replace('+ "."', '+ "。"').replace('+ "%."', '+ "%。"')
 addhan(p,s[:start]+report+s[end:])
patch('classes/Items/Equipable.as',
      ('var s:String = _description;', 'var s:String = Han.tr(_description,"item");'),
      ('return Utils.mapOneProp(list, \'1\').join("\\n");',
       '''var rows:Array = Utils.mapOneProp(list, '1');
        for (var i:int = 0; i < rows.length; i++) rows[i] = Han.tr(rows[i],"item");
        return rows.join("\\n");'''))
patch('classes/Items/DynamicItems.as',
      ('"Rarity: " + capitalizeFirstLetter(rname)', 'Han.tr("Rarity:","item") + Han.tr(rname,"item")'),
      ('"Quality: " + qname', 'Han.tr("Quality:","item") + qname'),
      ('"Effect: " + description','Han.tr("Effect:","item") + Han.tr(description,"item")'))
patch('classes/Items/Effects/SimpleItemEffect.as',
      ('Utils.substitute(descPattern, prop,', 'Utils.substitute(Han.tr(descPattern,"item"), prop,'))
patch('classes/Items/Effects/RaceTfItemEffect.as',
      ('"Every "+Utils.numberOfThings(effect.power,"hour")+" hours transforms you into "+(effect.value1 as Race).name',
       '"每隔 " + effect.power + " 小时向" + Han.tr((effect.value1 as Race).name) + "变异。"'))
p=c/'classes/Items/IELib.as'
s=re.sub(r'Utils\.substitute\(("[^"\n]+"), ie,',r'Utils.substitute(Han.tr(\1,"item"), ie,',p.read_text())
addhan(p,s.replace('race: (ie.value1 as Race).name','race: Han.tr((ie.value1 as Race).name,"raceui")'))
patch('classes/Items/Enchantment.as',
      ('EnchantmentType.parseEnchantmentText(type.descPattern, this);',
       '''EnchantmentType.parseEnchantmentText(Han.tr(type.descPattern,"item"), this);
            if (type.descPattern && type.descPattern.indexOf("{race.name}") >= 0) {
                var raceName:String = EnchantmentType.parseEnchantmentText("{race.name}", this);
                description = description.split(raceName).join(Han.tr(raceName,"raceui"));
            }'''))
patch('classes/MainViewManager.as',('fmt.font = "Times New Roman";','fmt.font = "CoCXHan";'))
patch('classes/BaseContent.as',('+linkText+','+Han.tr(linkText,"item")+'))
patch('coc/view/MainView.as',('aCb.defaultLabel = propmt;', 'aCb.defaultLabel = Han.tr(propmt);'),('this.mainText.htmlText = text;', 'this.mainText.htmlText = Han.layout(text);'),('this.mainText.htmlText += text;', 'this.mainText.htmlText += Han.layout(text);'))
patch('coc/view/MainView.as',('= this.mainText.defaultTextFormat;\n\t\tfmt.bold = false;', '= this.mainText.defaultTextFormat;\n\t\tfmt.leading = 3;\n\t\tfmt.bold = false;'))
patch('coc/view/UIUtils.as',('= options[key];','= options[key];\n                if (e is TextField && (key=="text" || key=="htmlText") && value is String) value=Han.tr(value);'),('e.htmlText = options.htmlText;','e.htmlText = Han.tr(options.htmlText);'),('e.text = options.text;', 'e.text = Han.tr(options.text);'))
patch('coc/view/StatsView.as',('+ "Time: " + hrs','+ Han.tr("Time: ") + hrs'),(" : '<u>Date: ' +"," : Han.tr('<u>Date: ') +"))
patch('coc/model/TimeModel.as',('''var monthDayYear:Array = d.toDateString().split(" ").slice(1);
			if (settings.useMetrics) return monthDayYear[1] + " " + monthDayYear[0] + " " + monthDayYear[2];
			else return monthDayYear[1] + " " + monthDayYear[0] + " " + monthDayYear[2];''',
      'return d.fullYear + "年" + (d.month+1) + "月" + d.date + "日";'))
for f in ['NewStatsView','StatBar','StatsView','ToolTipView','MainView','MonsterStatsView']:
 p=c/f'coc/view/{f}.as'
 s=re.sub(r"""['"](?:Georgia|Lucida Sans Typewriter|Times New Roman|Arial)['"]""","'CoCXHan'",p.read_text())
 if f=='NewStatsView':s=s.replace('size:16,','size:14,')
 if f=='MonsterStatsView':s=s.replace('Utils.capitalizeFirstLetter(monster.short);','Utils.capitalizeFirstLetter(Han.enemy(monster,monster.short));')
 addhan(p,s)
patch('classes/EngineCore.as',('output = Parser.recursiveParser(output);',r'''output = Han.tr(Han.ending(output,CoC.instance.currentText));
        output = Parser.recursiveParser(output);
        if (Han.onSheet) output=Han.profileText(output);'''))
# Keep all additional comparisons in the text parser. The original spellings
# stay in the scene tables, so incremental checks can still validate each tag.
conditions=(root/'SceneConditions.asinc').read_text(encoding='utf8').rstrip()
patch('classes/Parser/Parser.as',
      ('import classes.CoC_Settings;', """import classes.CoC_Settings;
import classes.GlobalFlags.kFLAGS;
import classes.Items.ArmorLib;
import classes.Items.WeaponLib;
import classes.PerkLib;
import classes.Player;
import classes.Races;"""),
      # Buttons, perk sheets and stat tooltips also call the parser directly.
      # Resolve the language at the shared entry point, before tags expand.
      ('var ret:String = recParser(contents, 0);', '''var previous:Boolean = Han.chineseText;
        var ret:String;
        Han.chineseText = previous || Han.usesChineseTags(contents);
        try { ret = recParser(contents, 0); }
        finally { Han.chineseText = previous; }'''),
      ('var isExp:RegExp =', conditions+'\n            var isExp:RegExp ='))
show=re.compile(r'(?:\b(?:rawOutputText|outputText|outputTextNoParser|displayHeader|outputTextOnly|clearOutput)\s*\(|(?:\b\w*(?:[Ss]tats|[Tt]ext|[Dd]esc|[Dd]escription|[Tt]ip|[Ee]ffects|[Ss]tring|[Ii]nfo)|\b(?:str|msg|output))\s*\+?=\s*(?!=))')
guard=re.compile(r'(?:\w|\])\s*\(\s*$|(?:\[|[=!<>]=?|\bcase|\bis|\bas)\s*$')
ok=re.compile(r'\b(?:outputText|rawOutputText|displayHeader|outputTextOnly)\s*\(\s*$|\+=\s*$')
cn=collections.Counter()
for p in c.rglob('*.as'):
 rel=p.relative_to(c).as_posix()
 # Camp sub-scenes were previously covered only by the generic UI pass.
 # Once a scoped file exists, leave its literals intact for apply_scenes().
 if '/Scenes/Camp/' in rel and (root/'scenes/Camp'/(p.stem+'.json')).is_file():continue
 if '/Scenes/' in rel and not ('/Combat/' in rel or p.stem in ['Camp','Inventory','Metamorph','ItemBag','DebugMenu','TestMenu'] or '/Camp/' in rel):continue
 if p.stem in ['Han','Parser','ParserTags','StatusEffects','SaveUpdater','CoC','GameSettingsDummy'] or rel.startswith('com/'): continue
 s=p.read_text('utf-8-sig')
 if rel=='classes/PlayerAppearance.as':
  # Format the selected body parts as a Chinese predicate on the sheet.
  # Keep the original decisions about anatomy, arousal and wetness.
  s=s.replace('pussyDesc += "Your " + vaginaDescript(i);',
              'pussyDesc += "你的" + Han.profilePart(vaginaDescript(i),"阴道");')
  s=s.replace('pussyDesc += "Your  " + num2Text2(i+1) +" "+ vaginaDescript(i);',
              'pussyDesc += "第 " + (i+1) + " 处" + Han.profilePart(vaginaDescript(i),"阴道");')
  s=s.replace('pussyDesc += " hides a ";','pussyDesc += "内藏一枚长约 ";')
  s=s.replace(' + " clit";',' + "的阴蒂";')
  s=s.replace('pussyDesc += ". ";','pussyDesc += "。";')
  start=s.index('//Wetness check.',s.index('function describePussy('))
  end=s.index('return pussyDesc;', start)
  wet=s[start:end]
  for english,chinese in [('Moisture gleams in ','泛着水光'),('Occasional beads of ','偶尔渗出几滴'),
                          ('Thin streams of ','偶尔淌出几缕'),('Thick streams of ','不断涌出一股股浓稠的')]:
   wet=wet.replace('pussyDesc += "'+english+'";', 'moisture = "'+chinese+'";')
  wet=re.sub(r'pussyDesc \+= "lubricant [^"]+";', 'moisture += "润滑液";',wet)
  wet=wet.replace('"your " + vaginaDescript(i) + "."', '"阴道口" + moisture + "。"')
  wet=wet.replace('"your " + vaginaDescript(i) + ", its lips slightly parted."',
                  '"两片阴唇微微分开，阴道口" + moisture + "。"')
  wet=re.sub(r'"the massive hole that is your (?:cunt\."|" \+ vaginaDescript\(0\) \+ "\.")',
             '"大张的阴道口" + moisture + "。"',wet)
  s=s[:start]+'var moisture:String = "";\n\t\t'+wet+s[end:]
  s=s.replace('"<b>You are currently " + (player.armorDescript() != "gear" ? "wearing your " + player.armorDescript() : "naked")',
              '"<b>" + (player.armorDescript() != "gear" ? "你身穿" + player.armorDescript() : "你一丝不挂")')
  s=s.replace('lowerBodyDesc += " You have " + hipDescript();','lowerBodyDesc += "你有" + hipDescript();')
  s=s.replace('piercingsDesc += "Your ears are pierced with " + player.earsPShort + ". ";',
              'piercingsDesc += "你的耳朵上戴着" + player.earsPShort + "。";')
 if rel=='classes/Scenes/Inventory.as':
  s=s.replace('"You place " + itype.longName + " in your " + inventorySlotName[temp] + " pouch, giving you " + player.itemSlots[temp].quantity + " of them."',
              '"你把"+itype.longName+"放进背包第 "+(temp+1)+" 格，共 "+player.itemSlots[temp].quantity+" 件。"')
  s=s.replace('"You place " + itype.longName + " in your " + inventorySlotName[temp] + " pouch."',
              '"你把"+itype.longName+"放进背包第 "+(temp+1)+" 格。"')
  s=s.replace('bd.add("Next", function', 'bd.add("下一页", function').replace('addButton(13, "Next",', 'addButton(13, "下一页",')
 if rel=='classes/Scenes/TestMenu.as':
  s=s.replace(r'+ q + "\"" + (total > 300', '+ q + "」" + (total > 300')
 if rel=='classes/PlayerInfo.as':
  s=s.replace('(player.perkPoints > 1 ? "s":"")','""').replace('(player.negativeLevel > 1 ? "s" : "")','""')
  s=s.replace('if (player.perkPoints > 1) outputText("s");','')
  s=s.replace('numberOfThings(player.perkPoints,"perk point","perk points")+".', 'player.perkPoints+" 点特质点。')
  s=s.replace(' + "!</b>"', ' + "！</b>"').replace(' + "" + "!");', ' + "！");')
  s=s.replace('Num2Text(player.negativeLevel,100)','String(player.negativeLevel)')
 if rel=='classes/display/PerkMenu.as':
  s=s.replace('numberOfThings(player.perkPoints, "perk point")+"</b>.', 'player.perkPoints+" 点特质点</b>。')
  s=s.replace('if(player.perkPoints > 1) outputText("s");','').replace('if(player.superPerkPoints > 1) outputText("s");','')
 scope='p0' if p.stem in ['CharCreation','GameSettings','Camp','MainMenu','Saves'] else 'combat' if '/Combat/' in rel else 'item' if '/Items/' in rel or p.stem=='Inventory' else 'perk' if p.stem.startswith('Perk') else ''
 def wrap(m):
  t=m[0]
  if t[0]=='/' or not re.search('[a-zA-Z]',t):return t
  pre=s[s.rfind('\n',0,m.start())+1:m.start()]
  if t=='" x"' and p.stem in ('CoCButton','ButtonData'):return t  # raw stack key for EngineCore
  # These are stored material names, not the local *Desc display buffers.
  # Mutations compares skinDesc with "skin"; the editor selects the raw wing key.
  if re.search(r'\bplayer\.(?:skinDesc|wings\.desc)\s*=\s*$',pre):return t
  if len(pre)>2400 or re.search(r"\b(?:addButton\w*|setMenuButton|\.show|\.call)\s*\(",pre):return t
  ma=show.search(pre)
  if not ma or re.search(r':\s*String\s*=|\bconst\b',pre) or 'function ' in pre or '// ' in pre:return t
  if guard.search(pre) and not (ok.search(pre) or ma.end()==len(pre)):return t
  if re.match(r'\s*(?:[=!]=|\]|:\s*function)',s[m.end():m.end()+30]):return t
  tail=pre[ma.end():]
  if re.search(r'\b\w+\s*\([^()]*$',tail) or tail.count('[')>tail.count(']'):return t
  if re.search(r'\b(?:hasKeyItem|hasStatusEffect|createStatusEffect|createKeyItem|hasPerk|setFlag|removeKeyItem|removeStatusEffect|indexOf|curry|bind|lookupItem)\s*\([^)]*$',pre):return t
  if t[1:-1].startswith(('http','event:','img/')):return t
  cn[p.name]+=1
  return 'Han.tr('+t+(',"'+scope+'"' if scope else '')+')'
 ns=joined_output(lexer.sub(wrap,s),scope)
 if s!=ns:addhan(p,ns)
print(len(cn),sum(cn.values()),cn.most_common(10))
patch('coc/view/NewStatsView.as',('+player.race();','+Han.tr(player.race(),"raceui");'))
patch('classes/GameSettings.as',
      ('"EXP Banking (" + (flags[kFLAGS.EXP_BANKING] > 0 ? "On" : "Off") + ")"',
       'flags[kFLAGS.EXP_BANKING] > 0 ? "Exp Banking (On)" : "Exp Banking (Off)"'),
      *((text,'Han.tr('+text+',"p0")') for text in [
       r'" in-game days per year)</b>[/font]\n In-game date is calculated from the days spent in Mareth."',
       '"<b>[font-olive]Enabled[/font]</b> (PC can stack experience indefinitely from defeated opponents)"',
       '"<b>[font-red]Disabled[/font]</b>"']))
p=c/'classes/Parser/ParserTags.as'
s=p.read_text().replace('return CoC.instance.monster.a + CoC.instance.monster.short;', 'return Han.mob(CoC.instance.monster,CoC.instance.monster.short,CoC.instance.monster.a);')
for field in ['short','armorName','weaponName','weaponVerb']:
 value='CoC.instance.monster.'+field
 s=s.replace('return '+value+';', 'return Han.mob(CoC.instance.monster,'+value+');')
for j in range(1,4):
 value='CoC.instance.monster.pronoun'+str(j)
 s=s.replace('return '+value+';','return Han.chineseText ? Han.person('+value+(',true' if j==3 else '')+') : '+value+';')
for v in ['campDevelopmentStage()','race()','maleFemaleHerm()','eyes.colour','hairColor','hipDescript()','weaponName','shieldName','weaponRangeName','skin.describe(layer, noAdj, noTone)','buttDescript()','cockDescript(0)']:
 s=s.replace('return CoC.instance.player.'+v+';', 'return Han.tr(CoC.instance.player.'+v+');')
# Translate gendered tag values, not the tag, its conditions or the player's name.
for male,female,masc,fem in [
 ('man','woman','男士','女士'),('men','women','男人','女人'),('boy','girl','小伙子','姑娘'),
 ('guy','girl','男生','女生'),('boyfriend','girlfriend','男友','女友'),('master','mistress','主人','女主人'),
 ('he','she','他','她'),('him','her','他','她'),('his','her','他的','她的'),
 ('his','hers','他的','她的'),('himself','herself','他自己','她自己')]:
 expr=r'(return [\w.]*[mM][fF]\()"'+male+r'",\s*"'+female+r'"\);'
 s=re.sub(expr,rf'\1Han.chineseText?"{masc}":"{male}",Han.chineseText?"{fem}":"{female}");',s)
s=s.replace('CoC.instance.player.mf(Han.chineseText?"他自己":"himself",Han.chineseText?"她自己":"herself")',
            'CoC.instance.player.mf(Han.chineseText?"本人":"himself",Han.chineseText?"本人":"herself")')
s=s.replace('return CoC.instance.player.armorName;', 'return (Han.chineseText || Han.onSheet) ? Han.armor(CoC.instance.player.armorName) : CoC.instance.player.armorName;')
s=s.replace('return SceneLib.excelliaFollower.humanCow("moan", "moo");',
            'return Han.chineseText ? SceneLib.excelliaFollower.humanCow("低吟", "哞叫") : SceneLib.excelliaFollower.humanCow("moan", "moo");')
s=s.replace('return SceneLib.excelliaFollower.humanCow("slut", "cow");',
            'return Han.chineseText ? SceneLib.excelliaFollower.humanCow("荡妇", "奶牛") : SceneLib.excelliaFollower.humanCow("slut", "cow");')
s=s.replace('return SceneLib.excelliaFollower.girlRacial();',
            'return Han.chineseText ? Han.scene(SceneLib.excelliaFollower.girlRacial(),"NPCs/ExcelliaFollower") : SceneLib.excelliaFollower.girlRacial();')
for garment in ('lowerGarmentName', 'upperGarmentName'):
 value='CoC.instance.player.'+garment
 s=s.replace('return '+value+';', 'return (Han.chineseText || Han.onSheet) ? Han.tr('+value+',"item") : '+value+';')
# The Domain script prints editorial directions about the current ruler,
# equipment and prior quest outcomes. Read the existing flags at display time.
s=s.replace('import classes.Scenes.SceneLib;', 'import classes.Scenes.SceneLib;\nimport classes.Races;\nimport classes.Scenes.Places.DomsDomain;')
s=s.replace('"hasarmor"      : function', '''"haslowergarment": function ():* { return !CoC.instance.player.lowerGarment.isNothing; },
        "hastailornaga" : function ():* { return CoC.instance.player.hasTail() || CoC.instance.player.isNaga(); },
        "clothedlower"  : function ():* { return CoC.instance.player.clothedOrNakedLower("yes") == "yes"; },
        "catlike"       : function ():* { return CoC.instance.player.isAnyRaceCached(Races.CatlikeRaces); },
        "meilaincharge" : function ():* { return DomsDomain.whosincharge == 1; },
        "ceraphpierced" : function ():* { return CoC.instance.flags[kFLAGS.CERAPH_FOLLOWER_PIERCING] == 1; },
        "lethicedefeated":function ():* { return CoC.instance.flags[kFLAGS.LETHICE_DEFEATED] > 0; },
        "lethicekilled" : function ():* { return CoC.instance.flags[kFLAGS.LETHICE_KILLED] > 0; },
        "hasarmor"      : function''')
for who in ('CoC.instance.player.', 'CoC.instance.monster.'):
 for v in ['armorName','shieldName','weaponRangeName','clitDescript()','chestDesc()','allChestDesc()','face()',
           'hairDescript()','hairOrFur()','bodyType()','nippleDescript(0)',"skin.describe('skin', false, false)","skin.describe('coat')"]:
  s=s.replace('return '+who+v+';', 'return Han.describe('+who+v+');')
 s=s.replace('return '+who+'nippleDescript(0) + "s";','return Han.describe('+who+'nippleDescript(0)) + (Han.chineseText ? "" : "s");')
 branch='('+who+'hasVagina() ? '+who+'vaginaDescript() : '+who+'assholeDescript())'
 s=s.replace('return '+branch+';', 'return Han.describe('+branch+');')
addhan(p,s)
p=c/'classes/display/PerkMenu.as'
s=p.read_text().replace(' + PERK_GROUP_NAMES[g] +',' + Han.tr(PERK_GROUP_NAMES[g]) +').replace(' + temp.perkName + ', ' + Han.tr(temp.perkName,"perk") + ').replace(' + temp.perkDesc + ', ' + Han.tr(temp.perkDesc,"perk") + ')
for v in ['pPerk','pPerks1','ptype']:
 s=re.sub(r'(?<![a-zA-Z0-9_"])'+v+r'\.name\(\)(?=\s*\+)', 'Han.tr('+v+'.name(),"perk")',s)
s=s.replace('+pc.perkName+', '+Han.tr(pc.perkName,"perk")+').replace('Parser.recursiveParser(pc.perkDesc)','Parser.recursiveParser(Han.tr(pc.perkDesc,"perk"))')
# The square job selectors have room for a single ideograph plus a counter.
# Keep the full occupation in the title and hover text. Both original "Stl"
# labels are distinct occupations; the PerkType argument still selects each.
job_icons='全兽异守领侠游诱术魂驯械战 工斗交防舞召附欲野像枪卜医猎骑僧灵剑督 弓祭吟狂缚德畏死哨道魔潜风邪'.replace(' ','')
start=s.index('var basicJobs:Array')
end=s.index('var allJobs:Array',start)
entries=re.findall(r'\["\w+", PerkLib\.\w+\]',s[start:end])
icons=dict(zip(entries,job_icons,strict=True))
s=s[:start]+re.sub(r'\["\w+", PerkLib\.\w+\]',lambda m:'["'+icons[m[0]]+'",'+m[0].split(',',1)[1],s[start:end])+s[end:]
s=s.replace(r'return job.name(null).replace(/^Job \( \w+ \):\s*/, "")',r'return Han.tr(job.name(null),"perk").replace(/^.*?职业·|^Job \( \w+ \):\s*/, "")')
s=s.replace('"Perks in the " + name + " group.", name','"查看"+name+"的专属特质。", Han.tr(perk.name(null),"perk")')
s=s.replace('catName + " perks: (" + navail + "/" + nperks + ")"','Han.tr(catName)+"特质（可学 "+navail+" / "+nperks+"）"')
if extras:
 # The upstream list already excludes acquired perks. Correct its count
 # only in the enhanced UI, without changing which perks can be learned.
 s=s.replace('if (player.hasPerk(perk) && perk.available(player)) {\n\t\t\t\tnavail++;', 'if (perk.available(player)) {\n\t\t\t\tnavail++;')
s=s.replace('"<b>(+"+n+" follow-up "+(n>1?"perks":"perk")+")</b>"','"<b>（后续 "+n+" 项）</b>"')
s=s.replace('"<b>" + pc.perkName + "</b> gained!"','"已习得<b>" + Han.tr(pc.perkName,"perk") + "</b>！"')
i=s.index('if (cond.text is String)',s.index('function formatPerkRequirements'))
j=s.index('}',s.index('+cond.text(player)+',i))+1
s=s[:i]+'reqs.push("[font-"+color+"]"+Han.requirement(cond,player)+"[/font]");'+s[j:]
s=s.replace('"<b>Requires:</b> " + reqs.join(", ")+". "', '"<b>条件：</b>" + reqs.join("；")+"。"')
addhan(p,s)
p=c/'classes/PlayerInfo.as'
s=p.read_text().replace('+ability.name+', '+Han.tr(ability.name,"combat")+').replace('+ability.catObject.name+', '+Han.tr(ability.catObject.name)+').replace(' + pt.name() + ', ' + Han.tr(pt.name(),"perk") + ').replace('(player.statPoints == 1 ? "" : "s")','""')
s=re.sub(r'(\+\s*)((?:p(?:\.perk)?|selected|perk)\.perkName)(?=\s*\+)',r'\1Han.tr(\2,"perk")',s)
s=s.replace('+ selected.perkLongDesc', '+ Han.tr(selected.perkLongDesc,"perk")').replace('+ pt.longDesc +', '+ Han.tr(pt.longDesc,"perk") +')
s=s.replace(' + "</b> gained!"', ' + "</b>已获得！"')
addhan(p,s)
for f in ['display/PerkMenu','PlayerInfo']:
 p=c/('classes/'+f+'.as')
 s=re.sub(r'num2Text\((player\.(?:superPerkPoints|perkPoints|statPoints|level|negativeLevel))\)', r'String(\1)',p.read_text())
 p.write_text(s)
p=c/'classes/Stats/StatUtils.as'
addhan(p,re.sub(r'return ((?:PlainNumberStats|PercentageStats)\[stat\])',r'return Han.tr(\1)',p.read_text()))
p=c/'classes/Stats/SkillXpStat.as'
s=p.read_text().replace('return skillName+" Skill";','return Han.tr(skillName)+"技能";')
s=s.replace('skillFullName + ":"','skillFullName + "："').replace('" (Exp: "',' "（经验："').replace('s += "MAX";','s += "已满";').replace('s += ")";','s += "）";')
s=s.replace('skillName + " XP +" + amount','Han.tr(skillName)+"经验 +"+amount')
s=s.replace('skillName + " leveled up to " + level + "!"','Han.tr(skillName)+"升至 "+level+" 级！"')
addhan(p,s)
for p in (c/'classes/BodyParts').glob('*.as'):
 s=p.read_text()
 if 'function formatDescription(desc:' in s:
  s=re.sub(r'(function formatDescription\(desc:\s*String,.*?\{)',r'\1\n        desc=Han.tr(desc);',s)
  addhan(p,s)
p=c/'classes/BodyParts/Hair.as'
addhan(p,p.read_text().replace('getHairLength(creature) + " " +  creature.hairColor + " " +  hair','Han.tr(getHairLength(creature)) + Han.tr(creature.hairColor) + Han.tr(hair)'))
p=c/'classes/PlayerAppearance.as'
s=p.read_text()
for nm in ['basetallness','tallness','effectiveTallness']:
 a=f'Measurements.footInchOrMetres(player.{nm})'
 s=s.replace(a,'Han.units('+a+')')
s=s.replace('return Measurements.shortSuffix.apply(null, args);','return Han.units(Measurements.shortSuffix.apply(null, args));')
s=s.replace(' + player.faceDescArticle() +',' + Han.tr(player.faceDescArticle()) +').replace(' + player.startingRace +',' + Han.tr(player.startingRace) +').replace(' + hipDescript()', ' + Han.tr(hipDescript())').replace('label: x.name,','label: Han.tr(x.name),').replace('outputText(Han.tr("You are a "));','outputText("你的身高是");').replace('Utils.mergeSentences(', 'Han.sentences(')
s=s.replace('num2Text(player.breastRows','String(player.breastRows').replace('num2Text2(cock_index+1)','String(cock_index+1)').replace('num2Text2(i+1)','String(i+1)').replace('return Measurements.inchesOrCentimetres.apply(null, args);','return Han.units(Measurements.inchesOrCentimetres.apply(null, args));').replace('Han.tr(" is ") + inchesOrCentimetres','"长约 " + inchesOrCentimetres')
s=s.replace(' + player.armorDescript() :',' + Han.tr(player.armorDescript(),"item") :').replace(' + buttDescript();',' + Han.tr(buttDescript());').replace('nippleDescript(temp)', 'Han.tr(nippleDescript(temp))').replace('cockDesc += player.cockDescript(cock_index) +','cockDesc += Han.tr(player.cockDescript(cock_index)) +')
s=s.replace('Utils.capitalizeFirstLetter(rtier?rtier.nameFor(body):race.name)','Han.tr(Utils.capitalizeFirstLetter(rtier?rtier.nameFor(body):race.name))')
addhan(p,s)
p=c/'classes/CharCreation.as'
s=p.read_text().replace('+ choice + Han.tr(', '+ Han.tr(choice,"p0") + Han.tr(').replace('+ player.skinColor + Han.tr(', '+ Han.color(player.skinColor,false) + Han.tr(').replace('+ player.breastCup(0) + Han.tr(', '+ Han.tr(player.breastCup(0)) + Han.tr(').replace('"Light", confirmComplexion','"浅色", confirmComplexion').replace('"Dark", confirmComplexion','"深色", confirmComplexion')
addhan(p,s)
p=c/'classes/Scenes/Inventory.as'
s=re.sub(r'(outputText\([^;\n]*?)(?<![\w.])((?:item|itype|iType)\.(?:longName|shortName))(?=[ +)])',r'\1Han.tr(\2,"item")',p.read_text())
addhan(p,s)
patch('classes/Scenes/Metamorph.as',('(genMem.name || genMem.id)','Han.tr(genMem.name || genMem.id)'))
p=c/'classes/Scenes/Combat/Combat.as'
s=p.read_text()
for tag in ['player.weaponVerb','player.weaponOff.verb','monster.weaponVerb']:
 s=re.sub(r'(outputText\([^;\n]*?\+\s*)'+re.escape(tag)+r'(?=\s*\+)',r'\1Han.tr('+tag+',"combat")',s)
s=s.replace('Han.tr(monster.weaponVerb,"combat")', 'Han.enemy(monster,monster.weaponVerb)')
s=s.replace('outputText(monster.capitalA + monster.short +', 'outputText(Han.enemy(monster,monster.short) +')
addhan(p,s)
p=c/'classes/Saves.as'
s=p.read_text();i=s.index('public function loadSaveDisplay');j=s.index('private function loadSaveFromSlotNumber',i)
block=s[i:j]
for a,b in [('U','无性'),('M','男'),('F','女'),('H','双性')]:
 block=block.replace('holding += "'+a+'";','holding += "'+b+'";')
block=lexer.sub(lambda m:'Han.tr('+m[0]+',"p0")' if m[0].startswith('"') and re.search(r'[a-zA-Z]{2,}',m[0]) and not m[0].startswith('"No notes') else m[0],block)
block=block.replace('+ saveFile.data.notes +','+ (saveFile.data.notes=="No notes available."?"暂无备注":saveFile.data.notes) +')
addhan(p,s[:i]+block+s[j:])
patch('classes/ImageManager.as',('if (Security.sandboxType != Security.REMOTE)','if (Security.sandboxType != Security.REMOTE && stage.loaderInfo != null && stage.loaderInfo.parameters.zhImages == "yes")'))
p=c/'classes/ImageManager.as'
p.write_text(p.read_text().replace('stage.loaderInfo != null && stage.loaderInfo.parameters.zhImages', 'stage.getChildAt(0).loaderInfo != null && stage.getChildAt(0).loaderInfo.parameters.zhImages'))
for part in ('LowerBody', 'Tail'):
 p=c/f'classes/BodyParts/{part}.as'
 p.write_text(p.read_text().replace('num2Text(creature.legCount)', 'String(creature.legCount)').replace('num2Text(creature.legCount - 2)', 'String(creature.legCount - 2)'))
p=c/'classes/PlayerInfo.as'
s=p.read_text().replace('= player.combatMastery[index].desc;', '= Han.tr(player.combatMastery[index].desc);')
s=re.sub(r'(\b(?:statEffects|[a-zA-Z]+Stats)\s*\+=\s*[^\n;]*?\+\s*)("[a-zA-Z ,()\+%./\-!0-9]+(?:\\n)?")(?=;)',r'\1Han.tr(\2)',s)
p.write_text(s)
p=c/'classes/Player.as'
s=p.read_text().replace('= masteryObj.desc;', '= Han.tr(masteryObj.desc);').replace('desc+" leveled up to "+level', 'Han.tr(desc)+" 升至 "+level')
s=s.replace('num2Text(ncocks)', 'String(ncocks)').replace('num2Text(removed)', 'String(removed)')
s=s.replace('if (textArray.length > 0) text = formatStringArray(textArray);',
            'if (textArray.length > 0) text = (Han.onSheet || Han.chineseText) ? Han.worn(textArray) : formatStringArray(textArray);')
for en,zh in [('Mining','采矿'),('Farming','农耕'),('Herbalism','草药学')]:
 s=s.replace('"'+en+' XP +"+XP','"'+zh+'经验 +"+XP')
 s=s.replace('"'+en+' skill leveled up to " + '+en.lower()+'Level + "!"','"'+zh+'升至 " + '+en.lower()+'Level + " 级！"')
 s=s.replace(en.lower()+'Level + Han.tr("!</b>")',en.lower()+'Level + " 级！</b>"')
addhan(p,s.replace('"Tease skill level up!"','"挑逗技能升级！"'))
p=c/'classes/Appearance.as'
s=p.read_text().replace('randomChoice(options)','Han.tr(randomChoice(options))')
s=s.replace('return tongueTypes[type];','return Han.tr(tongueTypes[type]);').replace('return "tongue";','return Han.tr("tongue");')
s=s.replace(' + " " + cockNoun(cockType);',' + Han.tr(cockNoun(cockType));')
s=s.replace('Han.tr("s")','""').replace('Han.tr("a ")','""')
addhan(p,s)
p=c/'classes/BodyParts/Face.as'
s=p.read_text().replace('Utils.mergeSentences([desc,','Han.sentences([desc,').replace('], "; however, ")','], "，不过")')
i=s.index('public function describeMF(');j=s.index('override protected function loadFromOldSave',i)
s=s[:i]+s[i:j].replace('if (article) {','if (false) {').replace('a + "square chin"','a + Han.tr("square chin")').replace('+= " and chiseled jawline"', '+= Han.tr(" and chiseled jawline")').replace('+= ", chiseled jawline, and "', '+= Han.tr(", chiseled jawline, and ")').replace('a + "rugged look "', 'a + Han.tr("rugged look ")').replace('+= "and " + beard()', '+= "，还留着" + beard()').replace('faceo + "that\'s surely handsome"', 'faceo + "，相当英俊"')+s[j:]
addhan(p,s)
p=c/'classes/BodyParts/SkinLayer.as'
s=p.read_text().replace('return c_adj + (c_adj && c_color ? ", " : "") + c_color + (c_color || c_adj ? " " : "") + desc;', 'return Han.tr(c_adj)+Han.tr(c_color)+Han.tr(desc);')
addhan(p,s)
p=c/'classes/BodyParts/Skin.as'
s=p.read_text().replace('? "completely" : "partially"', '? "完全" : "部分"')
addhan(p,s)
p=c/'classes/BodyParts/Hair.as'
s=p.read_text().replace('Styles[idStyle].adjective + " "', 'Han.tr(Styles[idStyle].adjective)').replace('.replace(hairPattern, hair)', '.replace(hairPattern, Han.tr(hair))')
s=s.replace('getHairLength(creature) + " " +  creature.hairColor','Han.tr(getHairLength(creature)) + Han.tr(creature.hairColor)')
addhan(p,s)
p=c/'classes/PlayerAppearance.as'
s=p.read_text().replace('return player.ass ? "You have one " + assholeDescript() + ", placed between your butt-cheeks where it belongs."','return player.ass ? "两瓣臀肉之间是" + Han.tr(assholeDescript()) + "。"')
s=re.sub(r'\+ (player\.(?:headjewelryName|necklaceName|jewelryName[234]?)) \+',r'+ Han.tr(\1,"item") +',s)
s=re.sub(r'\+ (player\.(?:\w+PShort|cocks\[0\]\.pShortDesc|vaginas\[0\]\.\w+PShort)) \+', r'+ Han.piercing(\1) +', s)
s=s.replace('piercingsDesc += Han.tr("A ") + Han.piercing', 'piercingsDesc += "一枚" + Han.piercing')
s=s.replace('PShort) + ". ";','PShort) + "。";')
s=re.sub(r'(?<!Han.tr\()\b(player.breastCup\(\w+\)|Hair.getHairLength\(player\)|vaginaDescript\(\w+\)|breastDescript\(temp\))',r'Han.tr(\1)',s)
s=re.sub(r'Measurements.shortSuffix\(int\(player\.(?:nipple|clit)Length[^\n]*?\)/?\s*/?\s*10\)',lambda m:'Han.units('+m[0]+')',s)
s=s.replace('Han.tr("s")','""').replace('Han.tr(" You have ") + Han.tr(hipDescript())', '"你的" + Han.tr(hipDescript())').replace('Han.tr(" You have ") + Han.tr(hipDescript())','"你的" + Han.tr(hipDescript())')
s=s.replace('Han.tr(" You have ")','"你有"').replace('Han.tr("Your ") + Han.tr(vaginaDescript(i))','"你的" + Han.tr(vaginaDescript(i))')
s=s.replace('Han.tr(" Your features are adorned by ")', '"你的面部特征是"').replace(' + "."); //M/F',' + "。"); //M/F')
s=s.replace(' + ".";', ' + "。";').replace(' += ".";', ' += "。";')
addhan(p,s)
p=c/'classes/Monster.as'
s=p.read_text().replace('Han.tr("s")','""').replace('Han.tr("ed")','""')
s=s.replace('import classes.BodyParts.Beard;', 'import classes.BodyParts.Beard;\nimport classes.BodyParts.Claws;')
# Debug inspection is a report, not a sequence of independent narrative
# fragments. Keep the same raw values, including the image key and class.
start=s.index('\t\tpublic function generateDebugDescription():String {')
end=s.index('\n\t\t}',start)+4
s=s[:start]+(root/'MonsterReport.asinc').read_text(encoding='utf8').rstrip()+s[end:]
s=re.sub(r'(outputText\([^;\n]*?\+\s*)weaponVerb(?=\s*\+)',r'\1Han.tr(weaponVerb,"combat")',s)
# Pronouns in these sentences are evaluated before EngineCore enters the
# parser. The subject and reflexive clauses are already complete in Chinese.
def monster_line(line):
 if 'outputText(' not in line or 'pronoun' not in line:return line
 line=re.sub(r'\+\s*pronoun[123]\s*(?=\+\s*Han\.tr\("(?:sel(?:f|ves)| (?:eyes|see|watch|own bod|hands|lips|wounds)))','',line)
 return re.sub(r'(\+\s*)pronoun([123])(?=\s*\+)',lambda m:m[1]+'Han.person(pronoun'+m[2]+(',true' if m[2]=='3' else '')+')',line)
s=''.join(monster_line(line) for line in s.splitlines(keepends=True))
s=s.replace(' + pronoun3 + " " + Han.tr(weaponVerb,"combat")',' + Han.tr(weaponVerb,"combat")')
addhan(p,s)
p=c/'classes/EngineCore.as'
addhan(p,p.read_text().replace(' + title + Han.tr("[/font]</b>")',' + Han.tr(title) + Han.tr("[/font]</b>")'))
p=c/'classes/PlayerAppearance.as'
s=p.read_text().replace('String(player.breastRows[temp].nipplesPerBreast) + " "', 'String(player.breastRows[temp].nipplesPerBreast) + "个长约"').replace('String(player.breastRows[temp].breasts) + (', 'String(player.breastRows[temp].breasts) + "只" + (').replace('String(player.breastRows[temp].breasts) + " "', 'String(player.breastRows[temp].breasts) + "只"').replace('Han.tr(" with ")','"，每只长有"').replace('Han.tr(" Your features are adorned by ")','"你"').replace('"你的面部特征是"', '"你"').replace('Han.tr("You have ") + String(player.breastRows[temp].breasts)', '"你有" + String(player.breastRows[temp].breasts)')
s=s.replace('Han.tr(" breasts, each supporting ")','"的乳房，每只上面有"')
addhan(p,s)
p=c/'classes/Monster.as'
s=p.read_text().replace(' + Han.person(pronoun3,true) + " " + Han.tr(weaponVerb,"combat")', ' + Han.tr(weaponVerb,"combat")').replace(' + Han.person(pronoun3,true) + Han.tr(" powerful ")',' + Han.tr(" powerful ")')
s=s.replace('Han.tr(weaponVerb,"combat")','Han.enemy(this,weaponVerb)')
s=re.sub(r'(outputText\([^;\n]*?\+\s*)(?:(?:capitalA|a)\s*\+\s*)?short(?=\s*[+)])', r'\1Han.enemy(this,short)',s)
addhan(p,s)
# Translate component fragments only when they belong to a localized sentence.
for p in [c/'classes/Appearance.as',*(c/'classes/BodyParts').glob('*.as')]:
 s=p.read_text()
 if 'Han.tr(' in s:
  s=s.replace('Han.tr(', 'Han.describe(')
  if p.stem=='Face':
   s=s.replace('if (false) {','if (article && !Han.onSheet && !Han.chineseText) {').replace('+= "，还留着" + beard()', '+= (Han.onSheet?"，还留着":"and ") + beard()').replace('faceo + "，相当英俊"', 'faceo + (Han.onSheet?"，相当英俊":"that\'s surely handsome")')
  if p.stem=='SkinLayer':
   s=s.replace('return Han.describe(c_adj)+Han.describe(c_color)+Han.describe(desc);','if(!Han.chineseText && !Han.onSheet)return c_adj + (c_adj && c_color ? ", " : "") + c_color + (c_color || c_adj ? " " : "") + desc;\n        return Han.describe(c_adj)+Han.describe(c_color)+Han.describe(desc);')
  p.write_text(s)
p=c/'classes/PlayerAppearance.as'
s=p.read_text().replace('public function appearance(debug: Boolean = false):void {','''public function appearance(debug: Boolean = false):void {
  Han.onSheet=true;
  try { localizedAppearance(debug); } finally { Han.onSheet=false; }
 }
 private function localizedAppearance(debug:Boolean):void {''')
s=s.replace('Han.tr(" You have ")','"你有"')
addhan(p,s)
p=c/'classes/Parser/ParserTags.as'
s=p.read_text().replace('return Han.tr(CoC.instance.player.', 'return Han.describe(CoC.instance.player.').replace('return CoC.instance.monster.a;', 'return Han.chineseText?"":CoC.instance.monster.a;')
addhan(p,s)
p=c/'classes/CharCreation.as'
s=p.read_text().replace('label: specialCharacters.customs[t][0],','label: specialCharacters.customs[t][1] ? specialCharacters.customs[t][0] : Han.tr(specialCharacters.customs[t][0]),').replace('+ selectedItem.data[3]);', '+ Han.tr(selectedItem.data[3]));')
addhan(p,s)
p=c/'classes/Creature.as'
s=p.read_text().replace(' + gainText + ',' + Han.tr(gainText) + ').replace(' + loseText + ',' + Han.tr(loseText) + ').replace('+ptype.name()+','+Han.tr(ptype.name(),"perk")+').replace(' + ptype.desc() + ', ' + Han.tr(ptype.desc(),"perk") + ')
s=s.replace('Han.tr(")\\n")','"）\\n"').replace('Han.tr("</b>)\\n")','"</b>）\\n"')
addhan(p,s)
p=next(c.rglob("PlayerEvents.as"))
s=p.read_text().replace('"With enhanced insectoid limbs, your superior an"+(silly()?"t":"")+"atomy allows you to dual wield weapons <i>or</i> wield large weapons."', '(silly()?"有了这身强「蚁」有力的虫肢，你可以双持武器，<i>也可以</i>使用大型武器。":"凭借强化过的虫肢，你可以双持武器，<i>也可以</i>使用大型武器。")')
addhan(p,s)
p=next(c.rglob("BindingPane.as"))
addhan(p,p.read_text().replace(' + _functions[i].Name + ', ' + Han.tr(_functions[i].Name) + ').replace('_keyDict[ -1] = "Unbound"', '_keyDict[ -1] = Han.tr("Unbound")'))
for p in [*(c/'classes/Items').rglob('*.as'), *(c/'classes/Transformations').rglob('*.as'),c/'classes/Player.as',c/'classes/PlayerEvents.as']:
 if not p.exists():continue
 s=p.read_text()
 ns=re.sub(r'Han\.tr\("s"(?:,"item")?\)','""',s)
 if s!=ns:p.write_text(ns)
p=next(c.rglob("Mutations.as"))
s=p.read_text().replace('Han.tr("ies","item"):Han.tr("y","item")','"":""')
addhan(p,s)
# Interpolate compound anatomy descriptions only on localized pages.
for p in (c/'classes/BodyParts').glob('*.as'):
 s=p.read_text()
 def piece(m):
  val=m[0]
  if val[0]=='/' or not re.search('[a-zA-Z]',val):return val
  pre=s[s.rfind('\n',0,m.start())+1:m.start()]
  if not re.match(r'^\s*var desc:\s*String\s*=\s*["\x27]',pre+val) or 'Han.describe(' in pre or 'public var' in pre: return val
  return 'Han.describe('+val+')'
 ns=lexer.sub(piece,s)
 if p.stem=='Horns':
  ns=re.sub(r'(?:(?:Utils\.)?num2Text)\(player.horns.count\)', 'String(player.horns.count)',ns)
  ns=ns.replace('Han.describe("A pair of ") + Measurements.inchesOrCentimetres(int(player.horns.count)) + Han.describe(" horns grow from the sides of your head, sweeping backwards and adding to your imposing visage.")','"头部两侧各长着一支长约" + Han.units(Measurements.inchesOrCentimetres(int(player.horns.count))) + "的角，向后舒展，衬得你威风凛凛。"')
  ns=ns.replace('+Measurements.inchesOrCentimetres(player.horns.count,0)+','+Han.units(Measurements.inchesOrCentimetres(player.horns.count,0))+')
 if p.stem=='Tail':
  ns=ns.replace('Han.describe("five") : Han.describe("four")','"五" : "四"')
 if s!=ns:addhan(p,ns)
p=c/'classes/Scenes/Camp.as'
s=p.read_text().replace('Han.tr("s","p0")','""').replace('num2Text(timeQ)','String(timeQ)').replace('Han.tr(" child","p0")','"个孩子"')
for slot,name,label in [(0,'Make','造魔像'),(1,'Summon','召唤元素'),(5,'Tame','驯兽'),(6,'Fusions','元素融合')]:
 s=re.sub(r'(addButton(?:Disabled)?\('+str(slot)+r', )"'+name+r'"(?=, (?:SceneLib\.campMakeWinions\.|druidMenu|"You (?:need|should)))',r'\1"'+label+'"',s)
s=s.replace('Num2Text(timeUsed)', 'String(timeUsed)').replace('NUMBER_WORDS_CAPITAL[timeToSleep]', 'String(timeToSleep)')
s=s.replace('NUMBER_WORDS_NORMAL[newClone+2]', 'String(newClone+2)')
# Curse-tag powers and phylactery runes share a [status, name] table.
# Resolve the name before wrapping it in bold; the buttons use the raw key.
s=s.replace(' + statusNames[i][1] + ', ' + Han.tr(statusNames[i][1],"p0") + ')
for key,label in [('Bunny','兔耳发饰'),('Cat','猫耳发饰'),('Fox','狐耳发饰'),
                  ('Long hair','加长头发'),('Short hair','剪短头发')]:
 s=s.replace('"'+key+'", CampRemodel2,', '"'+label+'", CampRemodel2,')
s=s.replace('"-2-", CampRemodel,', '"下一页", CampRemodel,')
s=s.replace('"-1-", CampRemodel,', '"上一页", CampRemodel,')
s=re.sub(r'num2Text\((flags\[kFLAGS\.[A-Z_]+\])\)',r'String(\1)',s)
addhan(p,s)
p=c/'classes/Scenes/DebugMenu.as'
s=p.read_text().replace(' + e[0] + Han.tr(', ' + Han.tr(e[0],"combat") + Han.tr(').replace(' + title + Han.tr(', ' + Han.tr(title) + Han.tr(').replace('Han.tr("s")','""')
s=s.replace('label = c[1];','label = Han.tr(c[1]);').replace('+ o.name +','+ directoryTitle(o.code) +')
s=s.replace('+ SceneCategories.friendlyName(codeName) +','+ directoryTitle(codeName) +')
s=s.replace('cats[c][2] + " (" + count + " characters/places)"','Han.tr(cats[c][2]) + "（" + count + " 个角色或地点）"')
s=s.replace('"Every enemy A-Z. Pick one to start its win or lose scenes (" + EnemyList.ENEMIES.length + " enemies)."',
            '"按英文名首字母查找敌人，直接进入战胜或战败场景。共 " + EnemyList.ENEMIES.length + " 名敌人。"')
s=s.replace('counts[L] + " enemies starting with " + L',
            '(L == "#" ? "非字母开头" : "英文名以 " + L + " 开头") + "的敌人：" + counts[L] + " 名。"')
s=s.replace('"Needs Setup (" + EnemyList.MANUAL.length + ")"', '"需设置（" + EnemyList.MANUAL.length + "）"')
s=s.replace('+ e[2] + (e[3] ?', '+ Han.tr(e[2]) + (e[3] ?')
s=s.replace('outputText("\'"+effect.stype.id+', '''var translated:String=Han.tr(effect.stype.id,"status");
                outputText((translated!=effect.stype.id ? translated+" · " : "")+"'"+effect.stype.id+''')
addhan(p,s)
for p in (c/'classes/Scenes/Combat').rglob('*.as'):
 s=p.read_text()
 ns=s.replace('Han.tr("s","combat")','""')
 if ns!=s:p.write_text(ns)
# The game computes resistance from English text. Keep previews intact until the
# numeric calculation has finished. Derive display fragments from upstream again.
import json
from index import read
fragments=set()
for p in (c/'classes/Scenes/Combat').rglob('*.as'):
 s=p.read_text()
 def undo(m):
  body=re.sub(r'Han\.tr\(("(?:[^"\\]|\\.)*"),"combat"\)',r'\1',m[0])
  for t,i,j in read(body):
   if len(t)>2 and not t.startswith(('[','<')):fragments.add(t)
  return body
 s=re.sub(r'function describeEffectVs[^{}]*\{.*?\n\s*\}',undo,s,flags=re.S)
 def tip(m):
  if m[0][0]=='/' or not re.search('[a-zA-Z]',m[0]):return m[0]
  pre=s[s.rfind('\n',0,m.start())+1:m.start()]
  start=re.search(r'\.(?:hint|disable)\(\s*$',pre)
  if start:return 'Han.tr('+m[0]+',"combat")'
  return m[0]
 ns=lexer.sub(tip,s)
 if ns!=p.read_text():addhan(p,ns)
p=c/'classes/Scenes/Combat/CombatAbility.as'
s=p.read_text().replace('fullDesc += description +','fullDesc += Han.tr(description,"combat") +').replace('+effectDesc+','+Han.preview(effectDesc)+').replace('+ucheck +','+Han.tr(ucheck,"combat") +').replace('return AllTags[tag].name;', 'return Han.tr(AllTags[tag].name,"combat");')
s=re.sub(r'costs.push\(("[^"\n]+")\s*\+',r'costs.push(Han.tr(\1,"combat") +',s)
s=s.replace('var durationText:String = "This ability ends in " + Appearance.numberOfThings(currentDuration, "round") + ".";', 'var durationText:String = "此能力将在 "+currentDuration+" 回合后结束。";')
s=s.replace('"Deactivate "+name : name;', '"停用"+Han.tr(name,"combat") : Han.tr(name,"combat");').replace('bd.hint(fullDesc,deactivating ? "Deactivate " + name : name);','bd.hint(fullDesc,deactivating ? "停用" + Han.tr(name,"combat") : Han.tr(name,"combat"));')
s=s.replace('Han.tr("<b>Deactivate ","combat")+name+', 'Han.tr("<b>Deactivate ","combat")+Han.tr(name,"combat")+')
addhan(p,s)
p=c/'coc/Han.as'
s=p.read_text().replace('public static function units',r'''private static const parts:Array=FRAGMENTS;
 public static function preview(s:String):String {
    if(!s)return s;
    var result:String=tr(s,"combat");
    if(result!=s)return result;
    for each(var partKey:String in parts){
       if(s.indexOf(partKey)<0)continue;
       // A bare "for" here separates a buff value from its duration.
       var value:String=partKey=="for" ? "，持续 " : tr(partKey,"combat");
       if(value!=partKey)s=s.split(partKey).join(value);
    }
    return s;
 }
 public static function units'''.replace('FRAGMENTS',json.dumps(sorted(fragments|{'rounds'},key=lambda x:(-len(x),x)))))
p.write_text(s)
p=c/'classes/PlayerAppearance.as'
s=re.sub(r'const ballsSizeDesc: String = .*', 'const ballsSizeDesc: String = "直径约" + inchesOrCentimetres(Math.round(player.ballSize));',p.read_text())
s=s.replace('swingsWhere = " where a penis would normally grow."','swingsWhere = "在原本长阴茎的位置。"').replace('swingsWhere = " under your [cocks]."','swingsWhere = "在[cocks]下方。"')
addhan(p,s)
p=c/'classes/BodyParts/LowerBody.as'
s=p.read_text()
for t in ['legs','leg','feet','foot']:
 orig='return prefix + " " + (Types[type].'+t+' || "'+t+'");'
 s=s.replace(orig,'if(Han.onSheet||Han.chineseText)return Han.tr(prefix)+Han.tr(Types[type].'+t+' || "'+t+'");\n        '+orig)
s=s.replace('return num2Text(legCount) + " legs";','return (Han.onSheet||Han.chineseText)?String(legCount)+"条腿":num2Text(legCount)+" legs";').replace('case PLANT_FLOWER: return num2Text(legCount) + " " + Types[type].legs;', 'case PLANT_FLOWER: return (Han.onSheet||Han.chineseText)?String(legCount)+"条"+Han.tr(Types[type].legs):num2Text(legCount) + " " + Types[type].legs;')
addhan(p,s)
p=c/'classes/Parser/ParserTags.as'
s=p.read_text()
s=s.replace('"allbreasts"            : function ():* { return CoC.instance.player.allBreastsDescript(); },',
            '"allbreast"             : function ():* { return CoC.instance.player.allBreastsDescript(); },\n'
            '        "allbreasts"            : function ():* { return CoC.instance.player.allBreastsDescript(); },')
s=s.replace('return CoC.instance.player.arm();','return Han.describe(CoC.instance.player.arm());')
s=s.replace('return CoC.instance.player.hands();','return Han.describe(CoC.instance.player.hands());')
s=re.sub(r'return (CoC\.instance\.player\.(?:allBreastsDescript|ballsDescriptLight|ballsDescriptArticle|breastDescript|cockHead|multiCockDescriptLight|sMultiCockDesc|earsDescript|feet|foot|hornDescript|leg|legs|oMultiCockDesc|tailDescript|oneTailDescript|vaginaDescript|weaponDescript|armorDescript|assholeDescript|buttDescript)\(\d*\));',r'return Han.describe(\1);',s)
addhan(p,s)
p=c/'classes/Scenes/Achievements.as'
s=p.read_text().replace(' + title + ', ' + Han.tr(title,"achievement") + ').replace(' + descUnlocked);',' + Han.tr(descUnlocked,"achievement"));').replace(' + descLocked);',' + Han.tr(descLocked,"achievement"));')
s=s.replace('[font-green]Unlocked[/font] - ', '[font-green]已解锁[/font]　').replace('[font-dred]Locked[/font] - ', '[font-dred]未解锁[/font]　').replace('[font-dark]Shadow Achievement[/font]', '[font-dark]隐藏成就[/font]').replace('Note: Some achievements are contradictory and may require multiple playthroughs to obtain every achievement.', '提示：部分成就互斥，可能需要多周目才能全部解锁。').replace(' + " shadow"', ' + " 项隐藏"').replace('"achievements", EngineCore.doNothing','"成就", EngineCore.doNothing').replace('"unlocked", EngineCore.doNothing','"已解锁", EngineCore.doNothing').replace(' + " of " + ', ' + " / " + ')
addhan(p,s)
p=c/'classes/EngineCore.as'
addhan(p,p.read_text().replace('Han.tr(title) + Han.tr("[/font]</b>")','Han.tr(title,"achievement") + Han.tr("[/font]</b>")'))

# Story strings are scoped by file. These display projections handle data that
# is also used as an identifier or is assembled from several separate calls.
services_ak.apply(c, patch, addhan, extras=extras)
services_lz.apply(c, patch, addhan, extras=extras)
companion_events.apply(c, patch, addhan, extras=extras)
selfcare_ui.prepare(patch)
apply_scenes(root, c, addhan, extras=extras)
calendar_ui.apply(c,patch,addhan)
services_s.apply(c, patch, addhan, extras=extras)
farm_services.apply(c, patch, addhan, extras=extras)
selfcare_ui.apply(c,patch,addhan)
patch('classes/Scenes/Dungeons/D3/Doppleganger.as',
      ('import classes.Appearance;', 'import classes.Appearance;\nimport classes.Measurements;'),
      ('str += String(Math.floor(player.tallness / 12) + Han.scene(" foot ","Dungeons/D3/Doppleganger") + player.tallness % 12 + Han.scene(" inch tall ","Dungeons/D3/Doppleganger"));',
       'str += Measurements.footInchOrMetres(player.tallness) + "的";'))
if (root/'scenes/Camp/CampMakeWinions.json').is_file():
 # The English perkName is parsed to find the highest contract rank.
 # Translate its display name in Han.tr, and just the two descriptions here.
 p=c/'classes/PerkLib.as'
 s=p.read_text()
 # A rank-N contract allows one more upgrade while the internal index
 # is N. The rank array starts at index 1 for the displayed rank 0.
 s=re.sub(r'("As Elemental Contract rank increase,[^"]+ to) "\+ CampMakeWinions.NORMAL_ELEMENTAL_RANKS\[rank\] \+"\."',
          r'Han.tr(\1","perk") + Han.scene(CampMakeWinions.NORMAL_ELEMENTAL_RANKS[rank + 1],"Camp/CampMakeWinions") + "。"', s)
 s=re.sub(r'("You\'ve chosen the \'Elemental Contract Rank) "\+rank\+("\' perk, raising your ability to command more and stronger elementals\.")',
          r'Han.tr(\1","perk") + rank + Han.tr(\2,"perk")', s)
 addhan(p,s)
 patch('classes/Perks/DaoOfTheElementsPerk.as', ('+ params.value1 + ")";', '+ params.value1 + "。";'))
 for f in ('Player', 'Scenes/Combat/CombatTamedMonstersActions'):
  p=c/'classes'/(f+'.as')
  addhan(p,tamed_names(p.read_text()))
patch('classes/Appearance.as',
      ('return Wings.Types[i_creature.wings.type].name + " wings";',
       'if (Han.chineseText || Han.onSheet) return Han.wings(i_creature.wings.desc);\n\t\t\treturn Wings.Types[i_creature.wings.type].name + " wings";'))
for owner in DESCRIPTION_FUNCTIONS:
 p=c/'classes'/(owner+'.as')
 addhan(p,description_parts(p.read_text(),owner))
# Inline descriptions in older combat and camp messages are evaluated before
# EngineCore switches the parser to Chinese. Enter that mode for those calls too.
for name in ('Monster', 'Player', 'PlayerEvents', 'EventParser', 'CharCreation', 'Scenes/Camp', 'Scenes/Camp/UniqueCampScenes',
             'Scenes/Combat/CombatTeases', 'Scenes/Combat/Combat', 'Scenes/Combat/CombatSoulskills'):
 p=c/'classes'/(name+'.as')
 if (root/'scenes'/(name.removeprefix('Scenes/')+'.json')).exists():continue
 s=p.read_text()
 localized=interpolate(s,None)
 if localized!=s:addhan(p,localized)
# Bad-ending captions are chosen from an array, then wrapped in bold.
# Resolve the fragments before the player's name is inserted. Keep the
# original selection (four ordinary lines, ten in silly mode) intact.
p=c/'classes/EventParser.as'
s=p.read_text(encoding='utf-8-sig')
start=s.index('var textChoices:Array = [',s.index('public static function gameOver('))
end=s.index('];',start)
choices=lexer.sub(lambda m:'Han.tr('+m[0]+')' if m[0][0]=='"' else m[0],s[start:end])
addhan(p,s[:start]+choices+s[end:])
# Materials are stored as English stats. Reuse the gemcutter's material
# names for the appearance sheet, the parser tag and the second statue.
patch('classes/Parser/ParserTags.as',
      ('return Forgefather.material;', 'return Han.chineseText || Han.onSheet ? Han.scene(Forgefather.material,"NPCs/Forgefather") : Forgefather.material;'))
p=c/'classes/BodyParts/Wings.as'
s=p.read_text()
i=s.rindex('var desc:',0,s.index('desc += Forgefather.material;'))
s=s[:i]+'''if (Han.chineseText || Han.onSheet)
                return "你肩上生着一对巨大的"+Han.scene(Forgefather.material,"NPCs/Forgefather")+
                    "翅膀，展开比臂展还宽，轻轻一振就能直上云霄。虽然是石头做的，这对形似"+
                    (Forgefather.wings == 1 ? "蝙蝠" : "鸟类")+"翅膀的双翼却能让你在空中灵活翱翔。";
            '''+s[i:]
addhan(p,s)
patch('classes/Scenes/Places/TempleOfTheDivine/PlayerGargoyleBuilder.as',
      ('else\n\t\t\t\t\toutputText(Han.scene("You need a soul gem, but have no idea',
       'else if (!player.hasItem(useables.SOULGEM, 1))\n\t\t\t\t\toutputText(Han.scene("You need a soul gem, but have no idea'))
# Only the location is conditional. The original concatenation otherwise
# selects the labyrinth even when the ceremony takes place at the oasis.
patch('classes/Scenes/NPCs/Forgefather.as',
      ('+ celessScene.isCorrupt ? Han.scene(', '+ (celessScene.isCorrupt ? Han.scene('),
      ('High Mountain</i>","NPCs/Forgefather") +', 'High Mountain</i>","NPCs/Forgefather")) +'),
      ('addButtonDisabled(1,Han.scene("Explain Mat', 'addButtonDisabled(1,"请教材质",Han.scene("Explain Mat'),
      ('addButtonDisabled(2,Han.scene("Explain Refine', 'addButtonDisabled(2,"请教精修",Han.scene("Explain Refine'))
patch('classes/Scenes/Soulforce.as',
      ('cultStanding += " Soul ";','var substage:String = cultStanding; cultStanding = "";'),
      ('[player.perkv2(PerkLib.JobSoulCultivator)];','''[player.perkv2(PerkLib.JobSoulCultivator)];
            cultStanding = player.perkv1(PerkLib.JobSoulCultivator) == 5 ? substage + cultStanding : cultStanding + substage;'''),
      ('(stages[i][2] as ItemType).shortName + "s"', 'Han.tr((stages[i][2] as ItemType).shortName,"item")'),
      ('(stages[i][2] as ItemType).longName','Han.tr((stages[i][2] as ItemType).longName,"item")'),
      ('(stages[i][3] as PerkType).name()', 'Han.tr((stages[i][3] as PerkType).name(),"perk")'),
      ('+ useables.BTSOLUTION.longName)', '+ Han.tr(useables.BTSOLUTION.longName,"item"))'),
      ('+ useables.HFSOLUTION.longName)', '+ Han.tr(useables.HFSOLUTION.longName,"item"))'),
      ('+ perk.name() +', '+ Han.tr(perk.name(),"perk") +'),
      ('addButton(btn++, dao[0], daoContemplationsEffect', 'addButton(btn++, Han.scene(dao[0],"Soulforce"), daoContemplationsEffect'),
      ('NUMBER_WORDS_POSITIONAL[curLevel+1]', 'String(curLevel+1)'),
      ('addButtonDisabled(7, "200",','addButtonDisabled(7, "2000",'),
      ('addButtonDisabled(8, "200",','addButtonDisabled(8, "10000",'),
      ('addButtonDisabled(9, "200",','addButtonDisabled(9, "20000",'))
p=c/'classes/Scenes/Soulforce.as'
s=p.read_text()
# All four manuals use the same stage layout. The callback determines
# which materials are actually consumed, even when the button is enabled.
for action, extra in [
    ('daoistSubPathChosen1', ''),
    ('daoistSubPathChosen2', ' ×10'),
    ('bodycultivationSubPathChosen', '、淬体液 1 瓶'),
    ('heartforceSubPathChosen2', '、淬心液 1 瓶'),
]:
 button=f'addButton(i, stages[i][0], {action}, stages[i][1], stages[i][2])'
 s=s.replace(button, button + r'''
                .hint("消耗：" + Han.tr((stages[i][2] as ItemType).longName, "item") + "''' + extra + r'''。耗时 4 小时。\n" +
                    (stages[i][1] as PerkType).desc().replace(/^你(?:已达到|的体修功法)[^。]*境。/, ""),
                    Han.tr((stages[i][1] as PerkType).name(), "perk"))''')
# Show which pool is spent. The numeric labels in both directions overlap.
start=s.index('public function ManaAndSoulforce()')
end=s.index('public function convertSoulforce(',start)
def conversion_label(m):
 slot=int(m[2])
 direction='魂→法 ' if slot in (10,11) or slot < 5 else '法→魂 '
 return m[1]+'"'+direction+m[3].strip('-')+('%' if slot >= 10 else '')+'"'
labels=re.sub(r'(addButton(?:Disabled)?\((\d+), )"(-?\d+-?)"',conversion_label,s[start:end])
s=s[:start]+labels+s[end:]
s=re.sub(r'(Han\.scene\("[\w.]+","Soulforce"\)), (ImprintingSF(?:Separate1|Combine)),',
         lambda m: ('"拆·" + ' if m[2].endswith('Separate1') else '"合·" + ') + m[0],s)
s=re.sub(r'(\+deCost\([^;\n]*?)\+"\)"',r'\1+"）"',s)
addhan(p,s)
patch('classes/Scenes/API/SimpleEncounter.as',
      ('Utils.capitalizeFirstLetter(encounterName())',
       'Han.tr(Han.scene(Utils.capitalizeFirstLetter(encounterName()),"Exploration"),"s/API/ExplorationEntry")'))
patch('classes/Scenes/API/AbstractQuest.as',
      ('var s:String = obj.name;', 'var s:String = Han.scene(obj.name,"API/AbstractQuest");'))
patch('classes/Scenes/Questlog.as',
      ('+quest.title+" ("', '+quest.title+"（"'),
      ('+ " / 10)"', '+ " / 10）"'),
      ('+ SceneLib.dungeons.nextAwardEL() + "."', '+ SceneLib.dungeons.nextAwardEL() + "。"'))
patch('classes/Scenes/Quests/SimpleGuildQuest.as',
      ('+ item.longName +', '+ Han.tr(item.longName,"item") +'),
      ('= item.shortName +', '= Han.tr(item.shortName,"item") +'),
      ('+ quantity+". "', '+ quantity+"。"'),
      ('+AdventurerGuild.GuildRanks[guildLevel].name+',
       '+Han.scene(AdventurerGuild.GuildRanks[guildLevel].name,"Places/HeXinDao/AdventurerGuild")+'))
patch('classes/Scenes/API/MerchantItem.as',
      (r'/Base value: \d+/', r'/(?:Base value: |基础价值：\s*)\d+/'))
patch('classes/Scenes/API/MerchantMenu.as',
      ('": " +\n\t\t\t\t\t\t(playerCanSell', '"：" +\n\t\t\t\t\t\t(playerCanSell'),
      ('.show("Next", curry(mod', '.show("下一页", curry(mod'))
patch('classes/Scenes/API/MultiBuy.as',
      ('+shopKeep+', '+Han.tr(shopKeep,"combat")+'),
      ('Han.scene(" more ","API/MultiBuy")', '(useStones ? "块" : Han.scene(" more ","API/MultiBuy"))'))
patch('classes/Scenes/Places/TelAdre/Shop.as',
      ('keyItem=keyItem.toLowerCase();','keyItem=Han.tr(Utils.capitalizeFirstLetter(keyItem.toLowerCase()),"item");'),
      ('import classes.ItemType;', 'import classes.ItemType;\nimport classes.internals.Utils;'))
patch('classes/Scenes/Areas/Lake/GooGirl.as',
      ('return bodyColor;', 'return Han.scene(bodyColor,"Areas/Lake/GooGirl");'))
patch('classes/Scenes/Places/TelAdre/BakeryScene.as',
      (' + flags[kFLAGS.TEMP_STORAGE_PASTRY_NAME] + ', ' + Han.scene(flags[kFLAGS.TEMP_STORAGE_PASTRY_NAME],"Places/TelAdre/BakeryScene") + '))
patch('classes/Scenes/Places/TelAdre/JewelryShop.as',
      *(('), '+callback+');', ')+" '+str(page)+'", '+callback+');')
        for callback,page in [('enchantedRings1',1),('enchantedRings2',2),('normalRings2',1),('normalRings3',2),('normalRings4',3)]))
patch('classes/Scenes/Explore/ExploreDebug.as',
      ('+ m.a + " " + m.short +', '+ Han.enemy(m,m.short) +'))
patch('classes/Scenes/Dungeons/DungeonMap.as',
      (r'var fullMap:String = mapName + "\n\n";', 'var fullMap:String = "";'),
      ('return fullMap;', r'return mapName + "\n\n" + Han.mapGrid(fullMap);'))
patch('classes/Scenes/Codex.as',
      ('addButton(btn++, page, openPage, page)', 'addButton(btn++, Han.scene(page,"Codex"), openPage, page)'),
      ('entry[1]', 'Han.scene(entry[1],"Codex")'),
      (r'face=\"Georgia\"',r'face=\"CoCXHan\"'))
patch('classes/Scenes/Explore/Gargoyle.as',
      ('+ flags[kFLAGS.GAR_NAME] + "；"', '+ flags[kFLAGS.GAR_NAME] + "。"'))
patch('classes/Scenes/Places/TempleOfTheDivine.as',
      ('Han.scene("Pearl","Places/TempleOfTheDivine"), takingPurePearlFromAltar',
       '"取回珍珠", takingPurePearlFromAltar'),
      ('+ 50 + ")."', '+ 50 + " 份）。"'),
      ('else addButtonDisabled(0, "Marae", Han.scene(',
       '''else addButtonDisabled(0, "Marae", flags[kFLAGS.TEMPLE_OF_THE_DIVINE_MARAE] != 1 ? "请先修复 Marae 的祭坛。" :
       flags[kFLAGS.FACTORY_SHUTDOWN] != 1 ? Han.scene("Marae can't help you anymore in her current condition...","Places/TempleOfTheDivine") :
       Han.scene('''))
companion_events.prayers(c, patch)
patch('classes/Scenes/Camp.as',
      ('"The factory is still running. Marae wants you to shut down the factory!"',
       r'"\n\nThe factory is still running. Marae wants you to shut down the factory!"'),
      *((f'"Visit the ruined cathedral{comma} where " + flags[kFLAGS.GAR_NAME] + " resides."',
         '"去大教堂废墟探望 "+flags[kFLAGS.GAR_NAME]+"。"') for comma in [',','']))
patch('classes/Scenes/NPCs/ChiChi.as',
      ('str += Han.scene(" Chi Chi appears to be in great pain',
       'str += "<b>" + Han.scene(" Chi Chi appears to be in great pain'))
# Unlike other stock, this button carries out the exchange immediately.
patch('classes/Scenes/NPCs/DinahFollower.as',
      (', getHarkonnenIIMade);',
       ''', getHarkonnenIIMade).hint("立即用 2 门 Harkonnen 炮和 4,500 颗宝石换取Ⅱ型。点击即扣款，当前有 "+player.gems+" 颗宝石。");'''),
      ('+dinahNippleSize()+', '+(Math.round(dinahNippleSize()*10)/10)+'))
# This shop charges even if the viridian enchantment conflicts with an
# existing perk. Show the consequence before the final choice.
patch('classes/Scenes/Places/Bazaar.as',
      ('addButton(0,"Yes",cockSockInstall,',
       r'''if (cockSocksVariant[cocksock_type] == "viridian" && player.hasPerk(PerkLib.LustyRegeneration))
            outputText("\n\n<b>你已拥有“欲望再生”。翠绿茎套无法生效，若仍确认，将照常扣除 "+cost+" 颗宝石。</b>");
        addButton(0,"Yes",cockSockInstall,'''))
p=c/'classes/Scenes/NPCs/ChiChiFollower.as'
s=p.read_text().replace(r'outputText("\"<i></i>\"\n\n");','')
addhan(p,s)
if extras:
 # doNext flushes the scene. Keep the recipe booklet on the same receipt as
 # the magazine rather than appending it after the menu has already rendered.
 p=c/'classes/Scenes/Explore/Rocksteady.as'
 s=p.read_text()
 start=s.index('private function buyTelAdreMagazineIssue2()')
 end=s.index('private function pitchTelAdreMagazineIssue5()',start)
 receipt=s[start:end].replace('doNext(bookMenu);\n\t\t\t\tplayer.gems -= 100;','player.gems -= 100;')
 receipt=receipt.replace('before you start.","Explore/Rocksteady"));','before you start.","Explore/Rocksteady"));\n\t\t\t\tdoNext(bookMenu);')
 if receipt.count('doNext(bookMenu);')!=2:raise ValueError('Magazine receipt changed')
 addhan(p,s[:start]+receipt+s[end:])
# Several purchases reuse the lowest-grade receipt in the original. The
# createKeyItem call is authoritative about the bag received.
p=c/'classes/Scenes/Explore/Giacomo.as'
s=p.read_text()
for callback,bag in [('buyMHerbsBag','Herbs Bag (Mid grade)'),('buyLPotionsBag','Potion Bag (Low grade)'),('buyMPotionsBag','Potion Bag (Mid grade)')]:
 start=s.index('private function '+callback+'()')
 end=s.index('player.createKeyItem("'+bag+'"',start)
 part=re.sub(r'outputText\(Han\.scene\("[^"]*You decided to buy the bag\.[^\n]*;',lambda m:
             r'outputText("\n\n你买下了袋子。<b>获得"+Han.tr("'+bag+r'","item")+"。</b>");',s[start:end])
 s=s[:start]+part+s[end:]
addhan(p,s)
p=c/'classes/Scenes/Explore/Lumi.as'
s=p.read_text()
# checkMaterials already lists the same metal inventory and its actual cap.
s=re.sub(r'(SceneLib\.camp\.campUpgrades\.checkMaterials\(\);)\s*outputText\(Han\.scene\("Metal Pieces: ","Explore/Lumi"\)[^\n]*;',r'\1',s)
s=s.replace(',"Explore/Lumi"), lumiEnhance0);',',"Explore/Lumi")+"Ⅰ", lumiEnhance0);')
s=s.replace(',"Explore/Lumi"), lumiEnhance1);',',"Explore/Lumi")+"Ⅱ", lumiEnhance1);')
s=s.replace('improvables[i][0],improvables[i][1]);', '''improvables[i][0],improvables[i][1])
                        .hint(Han.tr(improvables[i][0].longName,"item")+" → "+Han.tr(improvables[i][1].longName,"item")+"（100 颗宝石）");''')
s=s.replace('"-2-", lumi','"下一页", lumi').replace('"-1-", lumi','"上一页", lumi')
s=s.replace('+itemName+Han.scene(', '+Han.tr(itemName,"item")+Han.scene(')
s=s.replace('"" + player.vehiclesName + ""', 'Han.tr(player.vehiclesName,"item") + "上"')
s=s.replace('player.gems += gems;',r'player.gems += gems; outputText("卖出金属片×"+metal_pieces+"，获得 "+gems+" 颗宝石。\n\n");')
# Work at the daughters' workshop takes 1/4/8 hours rather than 4/8/12.
# Only adjust the recipe hint, never the callback, cost or passage of time.
s=s.replace('public function lumiWorkshop():void {','''private function craftTime(hint:String):String {
        if(!player.hasStatusEffect(StatusEffects.PCDaughtersWorkshop))return hint;
        return hint.replace("耗时 4 小时","耗时 1 小时").replace("耗时 8 小时","耗时 4 小时").replace("耗时 12 小时","耗时 8 小时");
    }
    public function lumiWorkshop():void {''')
s=re.sub(r'(\.hint\()(Han\.scene\([^\n;]*?(?:hour work|hours of work)[^;\n]*?"Explore/Lumi"\))\);',
         r'\1craftTime(\2));',s)
addhan(p,s)
p=c/'classes/Scenes/Camp/CampUpgrades.as'
s=p.read_text().replace('helpers.names = formatStringArray(helperArray);','helpers.names = helperArray.join("、");')
s=s.replace('NUMBER_WORDS_NORMAL[hrs]','String(hrs)')
s=re.sub(r'NUMBER_WORDS_(?:POSITIONAL|NORMAL)\[([^\]]+)\]',r'String(\1)',s)
# The conduit menu checks half the mana later consumed by both callbacks.
s=s.replace('+ stoneShardCost + Han.scene(" Elemental Shards and ","Camp/CampUpgrades") + manaCost +',
            '+ stoneShardCost + Han.scene(" Elemental Shards and ","Camp/CampUpgrades") + manaCost + " 点法力，施工消耗 " + (2*manaCost) +')
# The stage has been incremented twice when the first warehouse is finished.
s=s.replace('WAREHOUSE_GRANARY] == 1 ? Han.scene("first"', 'WAREHOUSE_GRANARY] == 2 ? Han.scene("first"')
s=s.replace('+"! "+CampStatsAndResources.', '+"，现有 "+CampStatsAndResources.')
# The stock is capped immediately after the notification; show the stored
# total rather than an impossible over-cap amount.
s=re.sub(r'\+CampStatsAndResources\.(NailsResc|WoodResc|StonesResc|MetalPieces)\+"/"\+(checkMaterialsCap\w+\(\))',
         r'+Math.min(CampStatsAndResources.\1,\2)+"/"+\2',s)
addhan(p,s)
patch('classes/Scenes/Exploration.as',
      (' + "+)"', ' + "+）"'), ('+"+)"', '+"+）"'),
      ('outputText(".\\n\\n");', 'outputText("。\\n\\n");'))
patch('classes/Scenes/API/ExplorationEngine.as', ('+e.label+"!"', '+e.label+"！"'))
patch('classes/Scenes/Places/Ingnam.as',
      ('capitalizeFirstLetter(item.longName)', 'Han.tr(item.longName,"item")'),
      ('"Next", sellAtTradingPost', '"下一页", sellAtTradingPost'))
patch('classes/Scenes/Places/Ingnam/ThiefScene.as', ('outputText(".");', 'outputText("。");'))
patch('classes/Scenes/NPCs/AlvinaFollower.as', (r'outputText("\"");', 'outputText("”");'))
# rand() excludes the upper bound. Include the last description in the
# selection while keeping the same one draw per phrase.
patch('classes/Scenes/Monsters/Imp.as',
      ('return (Appearance.vaginaDescript(player,rand(player.vaginas.length - 1)) + "s");',
       'return (Appearance.vaginaDescript(player,rand(player.vaginas.length - 1)) + (Han.chineseText ? "" : "s"));'),
      ('Appearance.vaginaDescript(player,rand(player.vaginas.length - 1))',
       'Appearance.vaginaDescript(player,rand(player.vaginas.length))'))
patch('classes/Scenes/NPCs/DianaFollower.as',
      ('+slot.itype.longName+" ("+cost+', '+Han.tr(slot.itype.longName,"item")+"（"+cost+'),
      ('+item.longName+" ("+cost+', '+Han.tr(item.longName,"item")+"（"+cost+'),
      ('+cost+")")', '+cost+"）")'),
      ('"Cursed Bow","NPCs/DianaFollower"), dianaAtJttECursedItemsRemovalBow);',
       '"Cursed Bow","NPCs/DianaFollower"), dianaAtJttECursedItemsRemovalBow).hint("花 500 颗宝石，封住诅咒并卸下这把弓。");'),
      ('"Cursed Necklace","NPCs/DianaFollower"), dianaAtJttECursedItemsRemovalNecklace);',
       '"Cursed Necklace","NPCs/DianaFollower"), dianaAtJttECursedItemsRemovalNecklace).hint("花 500 颗宝石，封住诅咒并摘下项链。");'))
# Use the same amount as the wage calculation above it, including the loyalty discount.
patch('classes/Scenes/NPCs/NeisaFollower.as',
      ('(8 - flags[kFLAGS.SPIRIT_STONES])', '((neisaMPA() + 1) - flags[kFLAGS.SPIRIT_STONES])'))
patch('classes/Scenes/NPCs/WaizAbiFollower.as',
      (', bimboMonkeyDrink);', ', bimboMonkeyDrink).hint("消耗 3 块灵石、1 瓶去艳剂和 1 瓶稀释灵髓。");'))
patch('classes/Scenes/NPCs/Michiko.as',
      ('+slot.itype.longName+', '+Han.tr(slot.itype.longName,"item")+'),
      ('+(items.length*100)+")"', '+(items.length*100)+"）"'),
      (r'+mkLink(item.itype.longName, item.itype.id)+"\""', '+mkLink(item.itype.longName, item.itype.id)+"。”"'))
patch('classes/Scenes/Places/Farm/FarmCorruption.as',
      (' + flags[kFLAGS.FOLLOWER_PRODUCTION_SOPHIE_COLORCHOICE] + ',
       ' + Han.tr(String(flags[kFLAGS.FOLLOWER_PRODUCTION_SOPHIE_COLORCHOICE]).split("(")[0],"item") + '),
      ('capitalizeFirstLetter(slotNames[slot])', 'Han.scene(slotNames[slot],"Places/Farm/FarmCorruption")'))
for scene in ['Places/Farm/Kelly','Places/Farm/FarmCorruption','NPCs/AmilyScene','NPCs/JojoScene',
              'NPCs/MilkWaifu','NPCs/SophieBimbo','NPCs/SophieFollowerScene','NPCs/Vapula']:
 p=c/'classes/Scenes'/(scene+'.as')
 s=re.sub(r'outputText\((flags\[kFLAGS\.\w+_TATTOO_(?:COLLARBONE|SHOULDERS|LOWERBACK|BUTT)\])',
          r'outputText(Han.tattoo(\1)',p.read_text())
 addhan(p,s)
patch('classes/Scenes/Places/Boat/MaraeScene.as', (r'outputText("\"\n\n");',r'outputText("”\n\n");'))
# Refining keeps English stock keys and item IDs. Display compound names from
# their components, so a discovered recipe and a saved pill agree.
patch('classes/Items/Alchemy/AlchemyReagent.as',
      ('public function key():* {', '''public function displayName():String {
        var n:String=name();
        var pos:int=n.lastIndexOf(" ");
        return Han.tr(n.substring(0,pos),"item")+Han.tr(n.substr(pos+1),"item");
    }
    public function key():* {'''))
patch('classes/Transformations/PossibleEffect.as',
      ('public function PossibleEffect(name:String)', '''public function get alchemyDisplayName():String {
        var z:String=Han.tr(alchemyLongName,"item");
        if(z!=alchemyLongName)return z;
        var a:String=AlchemyLib.Essences[essence].name;
        var b:String=AlchemyLib.Substances[substance].name;
        if(a=="Growth" || a=="Shrinking")return Han.tr(b,"item")+Han.tr(a,"item");
        return Han.tr(a,"item")+Han.tr(b,"item");
    }
    public function PossibleEffect(name:String)'''))
patch('classes/Items/Alchemy/MutagenPill.as',
      ('super(id, shortName, longName, Math.round(value), description);',
       '''super(id, shortName, longName, Math.round(value), description);
        if(pillEffect) {
            var effectName:String=pillEffect.alchemyDisplayName;
            Han.craftedItem(shortName,longName,Han.tr(powerMeta.short,"item")+"·"+effectName+"丹",
                Han.tr(powerMeta.name,"item")+"·"+effectName+"变异丹");
            _description="服用后有 "+powerMeta.chance+"% 的概率引发「"+effectName+"」变异。"
                +"免疫变异时无法服用。药力不足、已有该特征或身体不适合时不会生效，丹药仍会消耗。";
        }'''),
      ('+longNameBase+', '+Han.tr(longName,"item")+'))
patch('classes/Items/Alchemy/StatBonusPill.as',
      ('super(id, shortName, longName, value, description);',
       '''super(id, shortName, longName, value, description);
        var target:String=Han.tr(residueMeta.name,"item");
        Han.craftedItem(shortName,longName,Han.tr(powerMeta.short,"item")+"·"+target+"丹",
            Han.tr(powerMeta.name,"item")+"·"+target+"属性丹");
        _description = Han.tr(StatUtils.nameOfStat(stat),"item");
        if(!isMutagenBonus) _description += (residueMeta.sign>0 ? "永久提高 " : "永久降低 ") + Math.abs(bonus) + " 点。";'''),
      # Preview the cap and the curse that would take precedence. Calling
      # MutagenBonus itself here would change the player before consumption.
      (r'''var cap:Number = player.MutagenBonusCap100();
		return super.description.replace(/\{cap}/, cap)
					.replace(/\{cap\+5}/, cap + 5)
					.replace(/\{cap\+10}/, cap + 10);''',
       r'''if (!isMutagenBonus) return super.description;
        var cap:Number = player.MutagenBonusCap100();
        var current:Number = player.GetMutagenBonus(stat);
        var extra:int = power == AlchemyLib.PP_RADIANT ? 10 : power == AlchemyLib.PP_POTENT ? 5 : 0;
        var full:Boolean = current >= cap * 0.01;
        var desc:String = _description + "变异加成：" + Math.round(current * 10000) / 100 + "%　普通上限：" + cap + "%。";
        if (extra > 0) desc += "达到普通上限后，每颗再提升 1 个百分点，最高 " + (cap + extra) + "%。";
        if (bonus == 0 || current >= cap * 0.01 + extra * 0.01)
            desc += "\n<b>这颗丹药已无法提高加成，服用仍会消耗。</b>";
        else if (player.buff("Weakened").getValueOfStatBuff(stat) < 0)
            desc += "\n<b>本次只会缓解这项属性的虚弱效果，不增加变异加成。</b>";
        else {
            var nextBonus:Number = Math.min(full ? cap + extra : cap, current * 100 + (full ? 1 : bonus));
            desc += "\n服用后，" + _description + "的变异加成将提高到 " + Math.round(nextBonus * 100) / 100 + "%。";
        }
        return describeConsumable(desc);'''),
      (' + longNameBase + ', ' + Han.tr(longName,"item") + '),
      ('+AlchemyLib.Residues[residue].feedback+', '+Han.tr(AlchemyLib.Residues[residue].feedback,"item")+'))
for dye,kind in [('HairDye','染发剂'),('SkinOil','护肤油'),('EyeDye','眼药水')]:
 p=c/'classes/Items/Consumables'/(dye+'.as')
 s=p.read_text()
 caption='Han.tr(_color,"item")+"'+kind+'"'
 s=re.sub(r'\b_color = color(?:\.toLowerCase\(\))?;',r'\g<0>'+'\n\t\t\tHan.craftedItem(_shortName,_longName,'+caption+','+caption+');',s)
 if dye=='SkinOil':
  s=s.replace('_color = color.toLowerCase();','''_color = color.toLowerCase();
            _description="小玻璃瓶里盛着清澈滑润的液体，正面的标签上写着「"+Han.tr(_color,"item")+"护肤油」。"
                +"涂抹后改变肤色。肤色相同或身体免疫变异时，改为减轻 10 点疲劳。";''')
  s=re.sub(r'player\.clothedOrNaked\(("[^"]+"), ("[^"]+")\)',r'player.clothedOrNaked(Han.tr(\1,"item"), Han.tr(\2,"item"))',s)
 if dye=='HairDye':
  s=s.replace('var name:String = BodyMaterial.Types[type].name;', 'var name:String = Han.tr(BodyMaterial.Types[type].name);')
  s=s.replace(' + BodyMaterial.Types[material].name + ',' + Han.tr(BodyMaterial.Types[material].name) + ')
  s=s.replace('+bm.color+" "+bm.name+', '+Han.color(bm.color)+Han.tr(bm.name)+')
  s=s.replace(' + player.bodyMaterialColor(type) + ', ' + Han.color(player.bodyMaterialColor(type)) + ')
  s=re.sub(r'\b(itemReq\.shortName|bm\.color[12])\b',r'Han.tr(\1,"item")',s)
  s=re.sub(r'hint = "You.ll need [^;]+;', 'hint = "染"+name+"需要 "+itemCnt+" 份"+Han.tr(itemReq.shortName,"item")+"。";',s)
  s=re.sub(r'"You don.t have enough "\+Han\.tr\(itemReq\.shortName,"item"\)\+" \("\+itemCnt\+" needed\)"',
           '"需要 "+itemCnt+" 份"+Han.tr(itemReq.shortName,"item")+"，现有数量不足。"',s)
  s=s.replace('"You already have "+_color+" "+name+"!"','"你的"+name+"已经是"+Han.tr(_color,"item")+"了！"')
  s=s.replace('"You don\'t have any "+name+" on your body!"','"你没有"+name+"！"')
 if dye=='EyeDye':
  s=s.replace('+player.eyes.noun+', '+Han.tr(player.eyes.noun)+')
 s=re.sub(r'\+(\s*)_color(?=\s*\+)',r'+\1Han.tr(_color,"item")',s)
 addhan(p,s)
patch('classes/Scenes/Crafting.as',
      ('ac.name()', 'ac.displayName()'),
      ('AlchemyLib.ReagentTypes[type].name', 'Han.tr(AlchemyLib.ReagentTypes[type].name,"item")'),
      ('?selectedPigment:', '?Han.tr(selectedPigment,"item"):'),
      ('+selectedPigment+', '+Han.tr(selectedPigment,"item")+'))
p=c/'classes/Scenes/Crafting.as'
s=re.sub(r'(addButton(?:Disabled)?\((\d+), )(?=Han\.scene\("(?:CopperOre|TinOre|BronzeBar|IronOre|EbonIngot|Moonstone)","Crafting"\))',
         lambda m:m[1]+('"存"+' if int(m[2]) in (0,2,5,7,10,12) else '"取"+'),p.read_text())
addhan(p,s)
patch('classes/Scenes/Crafting/AlchemyExtraction.as',
      ('return alembicObject().name;', 'return Han.scene(alembicObject().name,"Crafting");'),
      ('"<li>" + numberOfThings(qty, ac.name())',r'"\n　• "+qty+" × "+ac.displayName()'),
      ('outputText("</li>");\n\t\t\t}', '}'),
      ('ar.name()', 'ar.displayName()'),
      ('(alembicItemCount > 1 ? "s" : "") + ', ''),
      ('alembicItem ? alembicItem.longName :', 'alembicItem ? Han.tr(alembicItem.longName,"item") :'),
      ('+ alembicName() + ")"','+ alembicName() + "）"'), ('+ mult + ")"', '+ mult + "）"'))
patch('classes/Scenes/Crafting/AbstractPillCraftingContent.as',
      ('return crafting.alchemyFurnaceObject().name;', 'return Han.scene(crafting.alchemyFurnaceObject().name,"Crafting");'),
      ('+ furnaceName() + ")"', '+ furnaceName() + "）"'))
patch('classes/Scenes/Crafting/MutagenPillCrafting.as',
      ('if (debug || crafting.hasRecipeBook() || crafting.isTfPillKnown(furnaceSubstance, furnaceEssence)) {',
       '''if (!furnaceSubstance || !furnaceEssence) outputText("待放入基质和精华");
        else if (debug || crafting.hasRecipeBook() || crafting.isTfPillKnown(furnaceSubstance, furnaceEssence)) {'''))
patch('classes/Scenes/Crafting/StatPillCrafting.as',
      ('switch (currentRecipe()) {\n\t\t\tcase "StatBonus":', '''if (!furnaceIngredient1 || !furnaceIngredient2 || !furnaceResidue)
            outputText("待放入两份原料和一种残渣");
        else switch (currentRecipe()) {
            case "StatBonus":'''))
for p in (c/'classes/Scenes/Crafting').glob('*.as'):
 s=p.read_text().replace('numberOfThings(', 'Han.count(')
 s=s.replace('button(12).show("Next", curry(', 'button(12).show("下一页", curry(')
 s=s.replace('tf.alchemyLongName','tf.alchemyDisplayName')
 s=s.replace('AlchemyLib.Substances[furnaceResidue].name','AlchemyLib.Residues[furnaceResidue].name')
 s=re.sub(r'AlchemyLib\.(?:Residues|Substances|Essences|PillPowerTiers)\[[\w\[\]]+\]\.name',r'Han.tr(\g<0>,"item")',s)
 s=s.replace('.longNameBase,"item")','.longName,"item")')
 s=re.sub(r'\b(\w+(?:\[\w+\])*)\.longNameBase',r'Han.tr(\1.longName,"item")',s)
 if p.stem=='StatPillCrafting':
  s=s.replace('"<li>" + Han.tr(PillRecipes', r'"\n　• " + Han.tr(PillRecipes')
  s=s.replace('Han.scene(" enhancer pill</li>","Crafting/StatPillCrafting")',
              'Han.scene(" enhancer pill</li>","Crafting/StatPillCrafting").replace("</li>","")')
 if p.stem=='MutagenPillCrafting':
  s=s.replace('lines.push("<li>+ "',r'lines.push("\n　+ "').replace('tf.alchemyDisplayName + "</li>");','tf.alchemyDisplayName);')
 addhan(p,s)
patch('classes/Scenes/Places/HeXinDao.as',
      ('capitalizeFirstLetter(Crafting.ALEMBIC_LEVELS[tier].name)', 'Han.scene(Crafting.ALEMBIC_LEVELS[tier].name,"Crafting")'),
      ('capitalizeFirstLetter(Crafting.FURNACE_LEVELS[tier].name)', 'Han.scene(Crafting.FURNACE_LEVELS[tier].name,"Crafting")'),
      ('+shopKeep+', '+Han.tr(shopKeep,"combat")+'),
      ('+ item.longName +', '+ Han.tr(item.longName,"item") +'))
# Fourteen identical Sell buttons are ambiguous without a hover device. Include
# the item that was already checked in the condition, not a second item list.
p=c/'classes/Scenes/Places/HeXinDao.as'
s=re.sub(r'(if \(player\.hasItem\((useables\.\w+), [15]\)\) addButton\(\d+, )(Han\.scene\("Sell [15]","Places/HeXinDao"\))',
         r'\1\3 + Han.tr(\2.shortName,"item")',p.read_text())
# The first two ordinal labels are shared by the companion and lecture menus.
pre,sep,post=s.partition('public function mrsShigureLectures()')
for tag in ['1st','2nd']:
 label='Han.scene("'+tag+'","Places/HeXinDao")'
 pre=pre.replace(label,label+'+"位"')
 post=post.replace(label,label+'+"讲"')
s=pre+sep+post
addhan(p,s)
patch('classes/Scenes/Places/HeXinDao/AdventurerGuild.as',
      ('public function BoardkeeperYangMain():void {',
       r'''private function promotionNote():String {
            var rank:int = playerGuildLevel;
            if (rank == RANK_BRONZE) return "青铜牌已是当前版本的最高阶位。";
            var plate:String = GuildRanks[rank].keyItem;
            return "晋升进度 " + Math.min(2, player.keyItemvX(plate, 1)) + "/2　持有灵石 " +
                flags[kFLAGS.SPIRIT_STONES] + " 块\n" + Han.keyHint(plate);
        }
        public function BoardkeeperYangMain():void {'''),
      ('BoardkeeperYangPromotion).hint(Han.scene("Ask Yang for a promotion once you have achieved enough jobs.","Places/HeXinDao/AdventurerGuild"))',
       'BoardkeeperYangPromotion).hint(promotionNote())'),
      ('Han.scene("Promotion","Places/HeXinDao/AdventurerGuild"), Han.scene("Not meet req.","Places/HeXinDao/AdventurerGuild")',
       'Han.scene("Promotion","Places/HeXinDao/AdventurerGuild"), promotionNote()'),
      ('+itemType.shortName, curry(', '+Han.tr(itemType.shortName,"item"), curry('))
patch('classes/Scenes/Places/HeXinDao/JourneyToTheEast.as',
      ('"4/0/0", tableNo4', '"四号桌", tableNo4'),
      ('"4/0/0", Han.scene(', '"四号桌", Han.scene('),
      ('if (model.time.hours >= 16) outputText(Han.scene("afternoon","Places/HeXinDao/JourneyToTheEast"));',
       'if (model.time.hours >= 18 || model.time.hours < 5) outputText("晚上好，"); else if (model.time.hours >= 12) outputText(Han.scene("afternoon","Places/HeXinDao/JourneyToTheEast"));'),
      (r'+ itype.longName + ".\n\n"', r'+ Han.tr(itype.longName,"item") + "。\n\n"'),
      (', visitMadamConvert);', ', visitMadamConvert).hint("10 块灵石和 5 点属性点换 1 点特质点。每转换两次，额外获得 1 点超级特质点。每次耗时 30 分钟，最多 10 次。");'),
      (', visitTemptressConvert);', ', visitTemptressConvert).hint("10 块灵石和 1 点特质点换 5 点属性点。每次耗时 30 分钟，最多 10 次。");'))

# Translate text nodes before TextStmt folds whitespace. Tests and <output>
# expressions continue to run in the unmodified upstream XML.
patch('coc/xxc/StoryCompiler.as', ('return new TextStmt(s, trimStyle);',
      r'''if (x.childIndex()==0 && s.replace(/\s/g,"")=='"') return new TextStmt("“",0);
        return new TextStmt(Han.scene(s,"XML/teladreshops",false), trimStyle);'''))
patch('coc/xxc/stmts/OutputStmt.as', ('EngineCore.outputText(""+ value);',
      # "crown" can be headgear or an anatomical description. The XML
      # expression still determines which meaning the player will see.
      '''var scope:String = content.src.indexOf("player.cockHead(") >= 0 ? "body" : "item";
        EngineCore.outputText(Han.tr(Han.scene(value,"XML/teladreshops"),scope));'''))

# Both editions use the same translation tables. Only the extras edition
# adds new choices, changes game state or replaces the portrait renderer.
geography.apply(c, patch, addhan, extras=extras)
discovery_text.common(c, patch)
if extras:
 discovery_text.apply(c, patch, addhan)
settings_ui.apply(c, patch, addhan, extras=extras)
player_ui.apply(c, patch, addhan)
mutation_ui.apply(c, patch, addhan)
battle_ui.apply(c, patch, addhan, extras=extras)
companion_combat.apply(c, patch, addhan)
enemy_text.apply(c, patch, addhan)
navigation.apply(c, patch, addhan, extras=extras)
buildings.apply(c, patch, addhan)
item_display.apply(c, patch, addhan, extras=extras)
item_gear.apply(c, patch, addhan)
ranged_ui.apply(c, addhan)
melee_ui.apply(c, addhan)
item_use.apply(c, patch, addhan)
alchemy_ui.apply(c, patch, addhan)
item_shop.apply(c, patch, addhan)
race_ui.apply(c, patch, addhan, extras=extras)
if extras:
 portrait_runtime.apply(patch)
body_editor.apply(c, patch, addhan, extras=extras)
debug_ui.apply(c, patch, addhan)
metamorph_ui.apply(c, patch, addhan)
appearance_text.apply(c, patch, addhan)
measures.apply(c, patch, addhan)
if extras:
 import reading
 reading.apply(c, patch)
