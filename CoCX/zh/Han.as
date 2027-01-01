package coc {
import classes.CoC;
import classes.GlobalFlags.kFLAGS;
import classes.ItemType;
import classes.Measurements;
import classes.PerkLib;
import classes.Player;
import flash.utils.ByteArray;
import flash.utils.getQualifiedClassName;
public final class Han {
 [Embed(source="han.dat",mimeType="application/octet-stream")]
 private static var Content:Class;
 private static var dict:Object;
 private static const crafted:Object = {};
 private static function init():void {
   dict={};
   try {
     var data:ByteArray=new Content() as ByteArray;
     data.position=0;
     var rows:Array=JSON.parse(data.readUTFBytes(data.length).substring(9)) as Array;
     for each(var row:Array in rows) dict['~'+row[0]]=row[1];
   } catch(e:Error) {trace(e);}
 }
 // Resolve the unit when the text is requested, not when the dictionary loads.
 private static function lookup(key:String):* {
   var v:* = dict[key];
   if (!(v is Array)) return v;
   var game:CoC = CoC.instance;
   return v[game && game.settings && game.settings.useMetrics == 1 ? 1 : 0];
 }
 public static function tr(s:String,scope:String=""):String {
   if(!s || !(/[a-zA-Z]/.test(s))) return s;
   if(!dict) init();
   var v:*;
   if(scope){v=lookup('~@'+scope+':'+s); if(v is String)return String(v);}
   if(!scope || scope=="item" || scope=="buttons" || scope=="status"){
     v=crafted["~"+s];
     if(v is String)return String(v);
   }
   v=lookup('~'+s);
   if(v is String) return String(v);
   if(/^Elemental Contract Rank \d+$/.test(s))return "元素契约 " + s.substr(s.lastIndexOf(" ")+1) + " 阶";
   var clean:String=s.replace(/^\s+|\s+$/g,'');
   var key:String=clean.replace(/\s+/g,' ');
   v=scope?lookup('~@'+scope+':'+key):null; if(!(v is String))v=lookup('~'+key);
   // IMutationPerkType appends the form after the name, including in
   // temporary stat labels. Keep the complete English name for game logic.
   if (!(v is String) && key.charAt(key.length-1)==")") {
     var form:Array=/^(.+?)(\((?:Primitive|Evolved|Final Form)\))$/.exec(key);
     if (form) v=tr(form[1],"perk")+tr(form[2],"perk");
   }
   if(v is String) {
    var n:int=s.indexOf(clean);
    return s.substring(0,n)+String(v)+s.substring(n+clean.length);
   }
   return s;
 }
 // A missing note should leave the name as plain text, not turn the
 // ordinary item-name translation into its own tooltip.
 public static function keyHint(key:String):String {
   if(!dict) init();
   var value:* = lookup("~@keyhint:"+key);
   return value is String ? String(value) : "";
 }
 public static function literal(text:String):String {
   return (text || "").replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;");
 }
 // Monster.checkError is also used to decide if setup succeeded. Leave
 // the original findings in place, and translate the two display sites.
 public static function monsterIssues(raw:String):String {
   var text:String = literal(raw);
   return text.replace(/Missing phases: /g, "未初始化的项目：")
      .replace(/Ability condition is not a Function/g, "技能条件不是可调用的函数")
      .replace(/Misspelling in ([\w.]+): '([^']+)'/g, "字段「$2」不存在或类型错误（$1）")
      .replace(/Null '([^']+)'/g, "字段「$1」尚未赋值")
      .replace(/Empty '([^']+)'/g, "字段「$1」不能为空")
      .replace(/Negative '([^']+)'/g, "字段「$1」不能为负数")
      .replace(/Balls are present but ballSize = /g, "有睾丸，但尺寸为 ")
      .replace(/No balls but ballSize = /g, "没有睾丸，但尺寸为 ")
      .replace(/No hair but hairType = /g, "没有头发，但发质编号为 ")
      .replace(/No tail but tailCount = /g, "没有尾巴，但尾数为 ")
      .replace(/horns &gt; 0 but horns.type = NONE/g, "角的数量大于零，但没有指定角的类型")
      .replace(/Has horns but their number 'horns' = 0/g, "指定了角的类型，但角的数量为零")
      .replace(/Not pierced but (?:_pShortDesc|pLong) = /g, "没有阴茎穿孔，但保留了饰品描述：")
      .replace(/Pierced but no _pShortDesc/g, "阴茎穿孔缺少饰品简称")
      .replace(/Pierced but no pLong/g, "阴茎穿孔缺少饰品描述")
      .replace(/Labia (not )?pierced but labiaP(Short|Long) = '[^']*'/g, "阴唇穿孔状态与饰品信息不一致")
      .replace(/Clit (not )?pierced but labiaP(Short|Long) = '[^']*'/g, "阴蒂穿孔状态与饰品信息不一致")
      .replace(/\.\s+/g, "。");
 }
 // A few error sites concatenate arguments directly onto the opening
 // token, or put a variable object name before the diagnostic.
 private static function alertKey(line:String):String {
   var call:Array = /^(.+?(?:\(null,|\(name=|\(type='))/.exec(line);
   if (call) return call[1];
   var suffix:Array = /(is not a dynamic item!|, not GooGirl!|Invalid operator|Unknown operator)$/.exec(line);
   if (suffix) return suffix[1];
   if (/^In .+: Cannot dereference /.test(line)) return "Cannot dereference";
   if (line.indexOf("Not a <zone> ") == 0) return "Not a zone";
   return line;
 }
 // Keep the original diagnostic for reports. Dynamic messages use the
 // longest whole-word prefix so IDs, arguments and paths are never translated.
 public static function alertText(message:String, details:Boolean=false):String {
   if (!message) return "游戏没有提供具体原因。";
   if (!dict) init();
   var raw:String = message.replace(/<\/?b>/gi, "").replace(/^\s*error:\s*/i, "");
   const monsterPrefix:String = "Monster not initialized:";
   if (!details && raw.indexOf(monsterPrefix)==0)
       return "敌人数据不完整：" + monsterIssues(raw.substr(monsterPrefix.length));
   var first:String = raw.split("\n")[0].replace(/^\s+|\s+$/g, "");
   // EvalCompiler puts the expression on line one and its diagnosis
   // on line two. The part after ": " is the unparsed input, not a key.
   if (first.indexOf("In expr:") == 0) {
     var cause:String = raw.substring(raw.indexOf("\n") + 1).split(": ")[0];
     var expected:Array = /^Operator or (.+?)\s*expected$/.exec(cause);
     var issue:* = lookup("~@alerts:" + (expected ? "Operator or" : cause));
     if (issue is String) {
       var explanation:String = expected ? String(issue) + "「" + literal(expected[1]) + "」。" : String(issue);
       return explanation + "\n原文：" + literal(raw);
     }
   }
   var state:Array = /^Error (saving|loading) (ss\.[^:\s]+):/.exec(first);
   if (state) {
     var title:* = lookup("~@alerts:" + state[2]);
     var section:String = title is String ? title : literal(state[2]);
     return (state[1] == "saving" ? "未能保存「" + section + "」，请保留之前的存档。"
                                 : "未能读取「" + section + "」，这部分进度可能不完整。")
         + "\n原文：" + literal(raw);
   }
   // Player's equipment setters identify the slot and property in one
   // field name. Keep the exact diagnostic below the localized message.
   var gear:Array = /^attempt to directly set player\.(armor|weapon|weaponOffhand|weaponRange|shield|necklace|headjewelry|jewelry|miscjewelry|upperGarment|lowerGarment|vehicles)(Name|Verb|Attack|Value|Def|MDef|Perk|Block|EffectId|EffectMagnitude)(2?)\.$/.exec(first);
   if (gear) {
     var slots:Object = {armor:"护甲", weapon:"主手武器", weaponOffhand:"副手武器", weaponRange:"远程武器",
         shield:"盾牌", necklace:"项链", headjewelry:"头饰", jewelry:"戒指", miscjewelry:"配饰",
         upperGarment:"上身内衣", lowerGarment:"下身内衣", vehicles:"载具"};
     var fields:Object = {Name:"名称", Verb:"攻击动作", Attack:"攻击力", Value:"价值",
         Def:"物防", MDef:"魔防", Perk:"特质", Block:"格挡值", EffectId:"效果编号", EffectMagnitude:"效果强度"};
     var slot:String = slots[gear[1]];
     if (gear[1] == "jewelry" || gear[1] == "miscjewelry") slot += gear[3] ? "②" : "①";
     return slot + " · " + fields[gear[2]] + "：" + lookup("~@alerts:attempt to directly set") +
         "\n原文：" + literal(raw);
   }
   var key:String = alertKey(first);
   while (key) {
     var hint:* = lookup("~@alerts:" + key);
     if (hint is String) return hint + (details || key != raw ? "\n原文：" + literal(raw) : "");
     var end:int = key.lastIndexOf(" ");
     if (end < 0) break;
     key = key.substr(0,end);
   }
   return literal(raw);
 }
 // Legacy IDs can have trailing spaces. Normalize only the display lookup.
 public static function useHint(id:String):String {
   if(!dict) init();
   var note:* = lookup("~@usehint:"+id.replace(/ +$/,""));
   return note is String ? "\n<b>用途：</b>"+note : "";
 }
 // The fixed and generated spears share "Spear" as their button key.
 // Their actual names remain distinct even after loading a crafted spear.
 public static function itemLabel(item:ItemType,button:Boolean=false):String {
   if (button && item.shortName == "Spear") return tr(item.name,"item");
   switch(item.id) {
     case "HollowMaskFrag": return button ? "虚面·吞食" : "虚面碎片（可吞食）";
     case "HollowMaskFragment": return button ? "虚面·材料" : "虚面碎片（材料）";
     case "MortarchMaskFrag": return button ? "冥主·吞食" : "冥主面具碎片（可吞食）";
     case "MortarchMaskFragment": return button ? "冥主·材料" : "冥主面具碎片（材料）";
   }
   return button ? item.shortName : tr(item.longName,"item");
 }
 // Character and the combat recovery routines apply the same level cap.
 // Share it between a training preview and the acquired perk description.
 public static function trainingBonus(level:Number, rank:Number, pool:String):String {
   var steps:int = Math.min(Math.round((level - 1) / 3), rank * 10);
   var text:String = "按当前等级，超限加成 +" + steps + "%";
   return text + (pool ? "，基础回复额外增加" + pool + "上限的 " + (steps / 10) + "%" :
        "，生命下限降低生命上限的 " + steps + "%") + "。";
 }
 public static function knowledgeHint(p:Player, stat:String):String {
   var value:Number = p.statStore.findBuffableStat(stat+".mult").valueOfBuff("Knowledge");
   var cap:Number = p.hasPerk(PerkLib.MunchkinAtGym) ? 0.25 : 0.2;
   return "知识倍率加成：+" + Math.round(value*100) + "%" +
       (value < cap ? " → +" + Math.round((value+0.01)*100) + "%" : "（已达上限）");
 }
 public static function hbAttackHint():String {
   var game:CoC = CoC.instance;
   var p:Player = game.player;
   var factor:Number = 1;
   if (p.armor == game.armors.HBARMOR) factor *= 1.5;
   if (p.headJewelry == game.headjewelries.HBHELM) factor *= 1.2;
   if (p.upperGarment == game.undergarments.HBSHIRT) factor *= 1.1;
   if (p.lowerGarment == game.undergarments.HBSHORT) factor *= 1.1;
   if (game.flags[kFLAGS.SOULFORCE_STORED_IN_AYO_ARMOR] > 0) factor *= 1.25;
   return "\n按现有装备和储量，哀嚎女妖机甲近战与弓弩普攻伤害 ×" + Math.round(factor*10000)/10000 + "。";
 }
 // ItemType uses the original short name as a lookup key. Register display
 // forms as generated items are constructed, including during save loading.
 public static function craftedItem(shortName:String,longName:String,brief:String,full:String):void {
   crafted["~"+shortName]=brief;
   crafted["~"+longName]=full;
 }
 public static function count(n:int,one:String,many:String):String {
   return String(n)+(n==1 ? one : many);
 }
 public static function pearlLabel():String {
   return CoC.instance.player.hasKeyItem("Dimensional Pocket") >= 0 ? "次元口袋" : "天毒珠";
 }
 // The cap bonus is added to maxVenom's multiplier, not to the final
 // value. Spirit stone inheritance is capped even without the pearl.
 public static function pearlMastery(rank:int):String {
   return "天毒珠精通 " + rank + " 阶：转生时可携带的灵石上限为原来的 " + (rank+1) + " 倍。" +
       "\n持有天毒珠时：从 " + ((rank+1)*14) + " 格起步，储物格提前 " + (rank*6) + " 级解锁，上限 98 格。" +
       "\n毒液恢复基数 +" + (rank*3) + "，毒液上限倍率 +" + rank + "，毒素抗性 +" + (rank*10) + "%。";
 }
 public static function venomUsage(p:Player):String {
   var unit:Number=p.VenomWebCost();
   return "毒液和蛛丝共用同一份储量。\n毒咬、蜇刺、普通蛛网每次消耗 "+(5*unit)+
     " 点，秘法蛛网固定消耗 25 点。涂毒攻击每次用毒消耗 "+unit+" 点。";
 }
 public static function venomCost(p:Player,need:Number,volley:Boolean=false):String {
   var line:String="\n毒液／蛛丝："+Math.floor(p.tailVenom)+" / "+p.maxVenom();
   if (volley) line+="\n至少发射 2 枚，共需 "+need+" 点。每多发射 1 枚再消耗 "+(need/2)+" 点。";
   else line+="　消耗："+need+" 点";
   if (p.tailVenom<need) line+="\n<b>储量不足，还差 "+Math.ceil(need-p.tailVenom)+" 点。</b>";
   return line;
 }
 private static function pigment(s:String):String {
   if (!s) return "";
   if (!dict) init();
   var name:* = lookup("~@bodyedit:" + s);
   if (name is String) return String(name).replace(/（(?:别名|英式|旧名)）$/, "");
   return tr(s,"item");
 }
 public static function color(s:String,adjective:Boolean=true):String {
   // Black eggs prepend the new hair texture to the saved color, which
   // can itself be a two-tone value. Split only for display.
   if (s && s.indexOf("rubbery ") == 0)
     return "橡胶质感的" + color(s.substr("rubbery ".length), adjective);
   if (s && s.indexOf("latex-textured ") == 0)
     return "乳胶质感的" + color(s.substr("latex-textured ".length), adjective);
   var z:String=pigment(s);
   if(z!=s || !s || s.indexOf(" and ")<0)return z;
   var colors:Array=s.split(" and ");
   return pigment(colors[0])+"与"+pigment(colors[1])+(adjective ? "相间的" : "相间");
 }
 public static function partColor(s:String):String {
   return (chineseText || onSheet) ? color(s,false) : s;
 }
 // The score sheet and the editor must name the same selectable color
 // alike. Descriptive prose may still use its own contextual wording.
 public static function swatch(name:String):String {
    if (!name) return "未指定";
    var label:String = tr(name,"bodyedit");
    return label != name ? label : color(name,false);
 }
 public static function skinTexture(value:String):String {
    if (!value) return "无修饰";
    var key:String = "texture." + value;
    var label:String = tr(key,"bodyedit");
    return label != key ? label : tr(value,"bodyedit").replace(/的$/, "");
 }
 // Keep the English descriptions on the player. Yara assembles these from
 // a material, a location and a type; older characters use the same words.
 private static const piercingMaterials:Array = ["","Amethyst","Diamond","Gold","Emerald","Jade","Onyx",
   "Ruby","Steel","Lethite","Fertite","Furrite","Crimstone","Icestone"];
 private static const piercingLocations:Array = ["clit","cock","ear","eyebrow","lip","nipple","nose","tongue","labia"];
 private static const piercingParts:Object = {clit:"阴蒂",cock:"阴茎",ear:"耳",eyebrow:"眉",lip:"唇",
   nipple:"乳",nose:"鼻",tongue:"舌",labia:"阴唇"};
 private static const piercingTypes:Array = ["","stud","ring","jacob's ladder","hoop","chain"];
 private static const piercingForms:Object = {stud:"钉",ring:"环",hoop:"圈",chain:"链"};
 public static function piercing(s:String):String {
   if (!s) return s;
   var value:String=s.toLowerCase();
   var match:Array=/^(\w+) (clit|cock|ear|eyebrow|lip|nipple|nose|tongue|labia)?-?(stud|ring|hoop|chain|jacob's ladder)s?$/.exec(value);
   if (!match) return tr(value,"item");
   var material:String=String(match[1]).charAt(0).toUpperCase()+String(match[1]).substr(1);
   if (piercingMaterials.indexOf(material)<1) return tr(value,"item");
   var prefix:String=scene(material,"Places/TelAdre/YaraPiercingStudio");
   if (match[3]=="jacob's ladder") return prefix+"阴茎排钉";
   if (!match[2]) return tr(value,"item");
   return prefix+piercingParts[match[2]]+piercingForms[match[3]];
 }
 public static function piercingQuote(loc:int, type:int, mat:int, gems:Number):String {
   var name:String=piercing(piercingMaterials[mat]+" "+piercingLocations[loc]+"-"+piercingTypes[type]);
   var cost:int=mat==13 ? 2000 : mat>8 ? 1000 : 100;
   return "\n\n<b>"+name+"</b>　"+cost+" 颗宝石\n现有 "+gems+" 颗，打孔后剩 "+(gems-cost)+" 颗。";
 }
 // Names can contain "and", commas or a trailing rank. The original
 // requirement object keeps the individual names and logical operator.
 public static function requirement(cond:Object,player:Player):String {
   var s:String=cond.text is Function ? cond.text(player) : cond.text;
   var names:Array=[];
   var kind:String=cond.type;
   if (kind=="anyperk" || kind=="allperks" || kind=="noperks") {
     var perks:Array=kind=="allperks" ? cond.allperks : cond.perks;
     for each (var perk:Object in perks) names.push(tr(perk.name(),"perk"));
     if (kind=="noperks") return "与以下特质冲突："+names.join("、");
     return names.join(kind=="anyperk" ? "或" : "且");
   }
   if (cond.alternative) {
     return tr(s,"perk")+"或「"+tr(cond.alternative.name(),"perk")+"」恰为第 "+cond.layer+" 层";
   }
   if (kind=="race") {
     if (cond.tier==1) return "种族："+tr(cond.race.name,"raceui");
     return "种族："+tr(cond.race.name,"raceui")+"达到第 "+cond.tier+" 阶（"+tr(cond.race.tiers[cond.tier-1].name,"raceui")+"）";
   }
   var value:String=tr(s,"perk");
   if (!s || value!=s) return value;
   if (kind=="anyrace") {
     for each (var race:Object in cond.races) names.push(tr(race.name,"raceui"));
     return "种族："+names.join("或");
   }
   var m:Array=/^Free (.+) Mutation Slot$/.exec(s);
   if (m) {
     var free:String=kind=="mutationslot" ? "（空闲 "+Math.max(0,player.maxCurrentMutationsInSlot(cond.slot))+
        " / "+player.maxTotalMutationsInSlot(cond.slot)+"）" : "";
     return "需要 1 个"+tr(m[1],"perk")+"突变槽"+free;
   }
   m=/^(.+?) (?:(&lt;) )?(-?\d+(?:\.\d+)?%?)$/.exec(s);
   if (!m) return s;
   var label:String=tr(m[1],"perk");
   if (kind=="attr" || kind=="attr-lt") {
     // Icy Flesh and Halted Vitals replace Toughness in both the label
     // and the check. Use the actual attribute when showing a shortfall.
     var attr:String=m[1]=="Intelligence" ? "inte" : m[1]=="Libido" ? "lib" : cond.attr;
     var current:Number=player[attr];
     var missing:Boolean=kind=="attr-lt" ? current>=cond.value : current<cond.value;
     return label+(kind=="attr-lt" ? "低于 " : "至少 ")+m[3]+
         (missing ? "（当前 "+Math.floor(current*100)/100+"）" : "");
   }
   if (kind=="level" && player.level<cond.value && cond.fn(player)) return "硬核 II 免除等级要求";
   if (kind=="level" || kind=="ng+" || kind=="minlust" || kind=="minsensitivity" ||
       kind=="soulforce" || kind=="mana" || kind=="venom_web") return label+"至少 "+m[3];
   return label+(m[2] ? "低于 " : " ")+m[3];
 }
 // The same words can be a button, a sentence fragment or a key in a save.
 // The scene compiler calls this only for text that is about to be displayed.
 public static function scene(s:String,scope:String,keepBreaks:Boolean=true):String {
   if (!s) return s;
   if (!dict) init();
   var prefix:String = "~@s/" + scope + ":";
   var v:* = lookup(prefix+s);
   if (v is String) return String(v);
   var clean:String = s.replace(/^\s+|\s+$/g,"");
   if (!clean) return s;
   v = lookup(prefix+clean.replace(/\s+/g," "));
   if (!(v is String)) return s;
   if (!keepBreaks) return String(v);
   var n:int = s.indexOf(clean);
   // A tag split around a numeric argument must keep its separator: "[cock "+id+"]".
   var tagSpace:String = /\[[^\[\]]+$/.test(clean) && /[ \t]$/.test(s) && !/\s$/.test(v) ? " " : "";
   return s.substring(0,n).replace(/[ \t]/g,"") + String(v)
       + tagSpace + s.substring(n+clean.length).replace(/[ \t]/g,"");
 }
 // Descriptions interpolated with + are evaluated before outputText enters the parser.
 public static function phrase(descriptor:Function,...args):String {
   var previous:Boolean=chineseText;
   var value:String;
   chineseText = true;
   try { value = tr(descriptor.apply(null,args)); }
   finally { chineseText=previous; }
   return value;
 }
 public static var chineseText:Boolean=false;
 public static var onSheet:Boolean=false;
 // A sentence may be split across calls, leaving only a tag such as
 // [weapon] or "<b>[Themonster]" in this piece. Resolve those in Chinese
 // without switching the nouns in an untranslated English paragraph.
 public static function usesChineseTags(text:String):Boolean {
   if (!text) return false;
   if (/[\u3400-\u9fff]/.test(text)) return true;
   if (text.indexOf("[") < 0) return false;
   var words:String = text.replace(/<\/?[biu]>|\[\/?[a-z][\w.:-]*(?:\s+[\w.-]+)?\]/gi, "");
   return !/[A-Za-z]/.test(words);
 }
 public static function describe(s:String):String {
   return (chineseText||onSheet)?tr(s):s;
 }
 // A noun and its optional adjective are chosen separately. Resolve them
 // before they become a combination that is not itself a dictionary key.
 public static function detail(s:String):String {
   if (!s || !(chineseText || onSheet)) return s;
   if (/^(?:s|es|,?\s+|,)$/.test(s)) return "";
   var key:String=s.replace(/^\s+|\s+$/g,"");
   return tr(key,"body");
 }
 public static function armor(s:String):String {
   // Exgartuan stores this modifier as part of the original equipment name.
   const fit:String = "crotch-hugging ";
   if(s && s.indexOf(fit)==0) return "紧裹胯部的"+armor(s.substr(fit.length));
   var v:String=scene(s,"Areas/Lake/FetishCultistScene");
   if(v==s)v=scene(s,"Areas/Lake/FetishZealotScene");
   return v==s ? tr(s,"item") : v;
 }
 public static function worn(items:Array):String {
   var names:Array=[];
   for each (var piece:String in items) names.push(armor(piece));
   return names.join("、");
 }
 // These phrases are made by joining several independently chosen modifiers.
 // Keep the choices, but join their Chinese stems before the noun.
 public static function anatomy(text:String,kind:String):String {
   if (!text || !(chineseText || onSheet)) return text;
   if (kind=="hipDescription") {
     if (onSheet) text=text.replace(/^(?:蜂腰般的|细腰衬得格外宽的)/,"");
     return text.replace(/^外张的/,"向外舒展、").replace(/^向外展开的/,"向外舒展、")
                .replace(/^蜂腰般的/,"细腰衬托下").replace(/^细腰衬得格外宽的/,"细腰衬托下");
   }
   var anal:Boolean=kind=="assholeDescript";
   if (onSheet) {
     text=anal ? text.replace(/(?:屁股|菊穴|后门|后穴|屁眼)$/,"肛门")
               : text.replace(/(?:小穴|蜜穴|阴穴|骚穴|嫩穴|肉穴|阴户)$/,"阴道");
   }
   text=text.replace("处女的",anal ? "未经开发的" : onSheet ? "紧致的" : "未经人事的");
   text=text.replace("湿漉漉的","湿润的").replace("很松的","十分松弛的");
   return text.replace(/(湿润|滑腻|干涩|紧致|松弛|宽松)的(?=(湿润|滑腻|干涩|紧致|松弛|宽松)的)/g,"$1")
              .replace(/的(?=(?:湿润|滑腻|干涩|紧致|松弛|十分松弛|敞开|大张|宽松|被撑开|流着黏液|淌着黏液|穿了孔)的)/g,"、");
 }
 // faceDesc supplies a sentence on the appearance sheet, but a modifier
 // inside a story. Its first two variants assemble beard clauses at runtime.
 public static function storyFace(p:Player,withNoun:Boolean=true):String {
   var adj:String;
   if (p.femininity < 20) {
     adj = p.femininity < 10 ? "下巴方正、棱角分明" : "粗犷英俊";
     if (p.facePart.hasBeard()) adj += "、蓄着胡须";
   } else adj = tr(p.faceDesc(),"body");
   return adj + (withNoun ? "的脸庞" : "");
 }
 // On the sheet the description precedes a predicate, rather than a noun.
 public static function profilePart(text:String,part:String):String {
   if (text.substr(-part.length)!=part) return text;
   var adj:String=text.substr(0,text.length-part.length).replace(/的$/,"");
   return part+(adj ? adj+"，" : "");
 }
 public static function profileText(s:String):String {
   return s.replace(/([\u3400-\u9fff，。！？：；、])[ \t]+(?=[\u3400-\u9fff，。！？：；、])/g,"$1")
           .replace(/([\u3400-\u9fff])\. *(?=<|$|[\u3400-\u9fff])/g,"$1。")
           .replace(/(英寸|厘米) (阴蒂|乳头|乳孔|乳穴)/g,"$1的$2");
 }
 // Wings.desc is also a save field. Most descriptions already translate
 // as complete nouns; a few are just colors, sizes or species in English.
 public static function wings(s:String):String {
   switch(s) {
     case "non-existent": return "翅膀";
     case "small": return "小巧的翅膀";
     case "butterfly": return "蝶翼";
     case "大型蚁状":
     case "large ant-like": return "大型蚁翼";
     case "小型蚁状":
     case "small ant-like": return "小型蚁翼";
     case "leathery": return "皮翼";
     case "levitation": return "悬浮之力";
     case "cockvine": return "阳具藤翼";
   }
   return tr(s);
 }
 // The English descriptions double as save values and are searched by numTats().
 public static function tattoo(s:String):String {
   const scope:String = "Places/Farm/FarmCorruption";
   var full:String = scene(s,scope);
   if (full != s) return full;
   var parts:Array = /^(.+) (collarbone|shoulders|lower back|butt)\.$/.exec(s);
   if (!parts) return s;
   var art:String = scene(parts[1],scope);
   var part:String = scene(parts[2],scope);
   return art == parts[1] || part == parts[2] ? s : art + part + "。";
 }
 // Some scenes append a plural ending or final punctuation in a separate call.
 public static function ending(s:String,previous:String):String {
   if(!s || s.length>10 || !/^(?:s|es|ren|\.{3,}|[.!?,;])\s*$/.test(s))return s;
   if(!previous || !/[\u3400-\u9fff]/.test(previous.substr(-56)))return s;
   return s.replace(/^(?:ren|es|s)/,"").replace(/\.{3,}/,"……")
           .replace(".","。").replace("!","！").replace("?","？")
           .replace(",","，").replace(";","；").replace(/[ \t]+$/,"");
 }
 public static function enemy(who:Object,s:String):String {
    if(!s)return s;
    var scope:String=getQualifiedClassName(who).replace(/^classes\.Scenes\./,"").replace("::","/").replace(/\./g,"/");
    // The four upper-tier constructs inherit their short field. In v3
    // the two Superior classes even inherit the opposite group's base.
    if (s=="corrupted basic flesh golem" || s=="corrupted basic flesh golems") {
      switch(scope) {
        case "Monsters/CorruptedFleshGolemAdvanced": return tr("Corrupted Flesh Golem Advanced");
        case "Monsters/CorruptedFleshGolemsAdvanced": return tr("Corrupted Flesh Golems Advanced");
        case "Monsters/CorruptedFleshGolemSuperior": return tr("Corrupted Flesh Golem Superior");
        case "Monsters/CorruptedFleshGolemsSuperior": return tr("Corrupted Flesh Golems Superior");
      }
    }
    // These two copy the player's original item names, including custom
    // crafted gear and the modifier applied by Exgartuan.
    if (scope=="Dungeons/D3/Doppleganger" || scope=="Explore/RNGod") {
      if (s==who.armorName) return s=="gear" ? "无" : armor(s);
      if (s==who.weaponName) return tr(s,"item");
    }
    var z:String=scene(s,scope);
    if (z==s && scope=="Areas/Bog/Phouka") z=scene(s,"Areas/Bog/PhoukaScene");
    if (z==s && scope.indexOf("classHeavenTribulation")>=0) z=scene(s,"Camp/HclassHeavenTribulation");
    if(z==s)z=tr(s,"combat");
    if(z==s){
      var title:String=s.charAt(0).toUpperCase()+s.substr(1);
      var alternative:String=tr(title,"combat");
      if(alternative!=title)z=alternative;
    }
    return z;
 }
 public static function mob(who:Object,s:String,article:String=""):String {
    if (!chineseText) return article+s;
    var prefix:String = article ? enemy(who,article) : "";
    return (prefix == article ? "" : prefix) + enemy(who,s);
 }
 // CoCXHan uses proportional Latin glyphs, including spaces. These map
 // symbols each occupy one em. Convert only after resolving room keys.
 public static function mapGrid(text:String):String {
    const cells:Object = {" ":"　","[":"［","]":"］","-":"─","—":"─","|":"│",
        "P":'<font color="#006355">Ｐ</font>',"L":'<font color="#943622">Ｌ</font>',
        "S":"Ｓ","s":"ｓ","W":"Ｗ","?":"？"};
    var lines:Array=text.split("\n");
    for (var i:int=0; i<lines.length; ++i) {
        var line:String=lines[i];
        if (line.indexOf("<")>=0) continue;
        var result:String="";
        for (var j:int=0; j<line.length; ++j) {
            var c:String=line.charAt(j);
            result+=cells[c] || c;
        }
        lines[i]=result;
    }
    return lines.join("\n");
 }
 public static function person(s:String,poss:Boolean=false):String {
    if(!s)return s;
    // The mirror and RNGod copy the player's pronouns as tags. The
    // parser does not expand tags returned by a second tag lookup.
    if (s=="[he]" || s=="[him]" || s=="[his]")
        return CoC.instance.player.mf("他","她") + (poss ? "的" : "");
    var a:Object={he:"他",him:"他",his:"他",she:"她",her:"她",hers:"她",they:"他们",them:"他们",their:"他们",it:"它",its:"它",you:"你",your:"你"};
    var v:*=a[s.toLowerCase()];
    return (v is String)?v+(poss?"的":""):s;
 }
 public static function button(b:String):String {
   var z:String=tr(b,"buttons");
   if(z!=b || !b) return z;
   b=layout(b);
   z=tr(b,"buttons");
   if(z!=b) return z;
   var stack:Array=/^(.+) x(\d+)$/.exec(b);
   if(stack)return tr(stack[1],"item")+" ×"+stack[2];
   var m:Array=/^(.+?)(\s*(?:\(\d+\)|\d+\/\d+|x\d+|\d+%|\([Oo][NnFf][Ff]?\)))$/.exec(b);
   if(m!=null) return tr(m[1],"buttons")+m[2].replace("(ON)","（开）").replace("(OFF)","（关）");
   return b;
 }
 public static function dimension(n:Number,tail:String="英寸"):String {
    var feet:Boolean = tail.substr(0,2) == "英尺";
    if (!feet && tail.substr(0,2) != "英寸") return n + tail;
    var system:int = CoC.instance.settings.useMetrics;
    if (system == 1) {
       var size:String = feet ? Measurements.footInchOrMetres(n * 12) : units(Measurements.inchesOrCentimetres(n,2));
       return size + tail.substr(2);
    }
    var value:String = String(Math.round(n * 100) / 100);
    return system == 2 ? value + (feet ? "'" : "\"") + tail.substr(2) : value + " " + tail;
 }
 public static function units(s:String):String {
    return s.replace(/ metres?/g," 米").replace(/ foot/g," 英尺").replace(/[- ]inch(es)?/g," 英寸").replace(/ centimetres?|-cm/g," 厘米");
 }
 public static function sentences(parts:Array,last:String="，",sep:String="，",lc:Boolean=true):String {
   var clean:Array=[];
   for each(var p:String in parts) if(p) clean.push(tr(p));
   var out:String="";
   for(var i:int=0;i<clean.length;i++) {
     var piece:String=clean[i];
     if(i>0){
       var cn:Boolean=/[\u3400-\u9fff]/.test(piece);
       if (cn && /[。.!?]$/.test(out)) out=out.substr(0,out.length-1);
       else if(!cn && /\.$/.test(out)) out=out.substr(0,out.length-1);
       out+=cn?(i+1==clean.length ? last:sep):", and ";
     }
     out+=piece;
   }
   return out;
 }
 public static function layout(s:String):String {
   if (!s) return s;
   return s.replace(/face=["'](?:Georgia|Arial|Times New Roman|Lucida Sans Typewriter)["']/gi, 'face="CoCXHan"')
           .replace(/([A-Za-z])\u2019(?=[A-Za-z])/g,"$1'");
 }
 public static function block(s:String):String {
   if(!s) return s;
   var tx:String=tr(s,"buttons");
   if(tx!=s) return layout(tx);
   var lines:Array=s.split('\n');
   for(var i:int=0;i<lines.length;i++){
     var z:String=tr(lines[i],"buttons");
     if(z==lines[i]) z=z.replace(/(^|>)([^<>]+)(?=<|$)/g,part);
     lines[i]=z;
   }
   return layout(lines.join('\n'));
 }
 private static function part(...a):String {return a[1]+tr(a[2],"buttons");}
}
}
