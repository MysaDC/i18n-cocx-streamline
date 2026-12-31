package coc {
import classes.CoC;
import classes.GlobalFlags.kFLAGS;
import classes.ItemType;
import classes.Scenes.NPCs.CelessScene;
import classes.Scenes.NPCs.XXCNPC;
import classes.Scenes.NPCs.EtnaDaughterScene;
import classes.Scenes.NPCs.ZenjiScenes;
import classes.Scenes.SceneLib;
import coc.view.Color;
import flash.text.TextFormat;
import flash.utils.ByteArray;

// Only the display layer calls this class. No markup in parser results, button
// keys, save fields or the game's history, even when the same page is redrawn.
public final class Reading {
    [Embed(source="reading.dat",mimeType="application/octet-stream")]
    private static var Content:Class;
    private static const PLAYER:int = 0, ROLE:int = 1, PLACE:int = 2,
                         SPEECH:int = 3, ITEM:int = 4, PERSON:int = 5;
    private static const LIGHT:Array = [
        0x003f94,0x803418,0x005233,0x004d61,0x6b3900,
        0x732063,0x512982,0x8a1641,0x353789,0x871936,0x64238a,0x135278,0x742b40
    ];
    private static const DARK:Array = [
        0x83c8ff,0xffaf88,0x85e2ac,0x91e1e6,0xffd388,
        0xf3a9e1,0xc6afff,0xff8fba,0xa6adff,0xff969e,0xe1a9ff,0xa2daff,0xffc0c8
    ];
    private static const words:Object = {};
    private static const itemLinks:Object = {};
    private static var active:Object = {};
    private static var ready:Boolean;
    private static const waiting:Array = [];

    public static function queue(item:ItemType):void {
        waiting.push(item);
    }

    private static function person(name:String):int {
        var n:uint = 0;
        for (var i:int = 0; i < name.length; ++i) n = n*31 + name.charCodeAt(i);
        return PERSON + n % (LIGHT.length-PERSON);
    }

    // Both indices are prefix trees. The small overlay is replaced when reading
    // a new page so old slot names never become permanent dictionary entries.
    private static function add(tree:Object, s:String, kind:int, item:ItemType=null):void {
        if (!s || /[<>\r\n\t]|^\s*$/.test(s)) return;
        var node:Object = tree;
        for (var i:int = 0; i < s.length; ++i) {
            var ch:String = s.charAt(i);
            if (!node[ch]) node[ch] = {};
            node = node[ch];
        }
        if (node.label && node.label.kind == kind && node.label.item == item) return;
        if (kind == ITEM && node.label && node.label.kind != ITEM) return;
        node.label = {word:s,kind:kind,item:item};
    }

    private static function exact(tree:Object, s:String):Object {
        for (var i:int = 0; tree && i < s.length; ++i) tree = tree[s.charAt(i)];
        return tree ? tree.label : null;
    }

    // ItemType has descriptive names and short button names. Ignore bare
    // equipment slots, article fragments and ambiguous body/attack terms.
    private static function addItemLabel(s:String, item:ItemType=null):void {
        if (!s) return;
        s = s.replace(/^\s+|\s+$/g, "");
        if (s.length < 2 || s.length > 56 || /[。！，；：？\[\]{}]/.test(s)) return;
        if (/^(?:无|无名|空手|拳头|双拳|利爪|爪子|牙齿|裸身|裸体|衣物|装备|物品|武器|护甲|饰品|头饰|首饰|戒指|项链|盾牌|飞剑|法术|魔法|身体|内衣|双手|精液|种子|皮肤|手臂|头发|攻击|治疗|经验|普通|Nothing|nothing|gear|fists|claws|none|None|Hands|hands)$/.test(s)) return;
        add(words,s,ITEM,item);
    }

    private static function prepare():void {
        if (!ready) {
            var bytes:ByteArray = new Content() as ByteArray;
            bytes.position = 0;
            var data:Object = JSON.parse(bytes.readUTFBytes(bytes.length));
            var s:String;
            for each (s in data.roles) {
                add(words,s,ROLE);
                var local:String = Han.tr(s,"combat");
                if (local.length > 1 && local != s && !/^(?:虚空|空虚|噩梦|火焰|守护|警戒|防御|防守|格挡|偷窃|训练|虫子)$/.test(local))
                    add(words,local,ROLE);
            }
            for each (s in data.places) {
                add(words,s,PLACE);
                add(words,Han.tr(s),PLACE);
            }
            // Resolve titles exactly as the button does, including scene-specific
            // names and translations supplied later by a dictionary repack.
            for each (s in data.destinations) add(words,Han.button(s),PLACE);
            for each (var region:Array in data.regions) {
                var title:String = Han.scene(region[0],region[1]);
                add(words,title,PLACE);
                add(words,Han.button(title),PLACE);
            }
            for (s in data.names) add(words,s,person(data.names[s]));
            for each (s in data.goods) {
                addItemLabel(s);
                var label:String = Han.tr(s,"keyname");
                addItemLabel(label);
                if (label.indexOf("图纸·") == 0) addItemLabel(label.substr(3));
            }
            ready = true;
        }
        for each (var item:ItemType in waiting) {
            if (item.isNothing) continue;
            itemLinks["~"+encodeURI(item.id)] = item;
            addItemLabel(Han.tr(item.shortName,"item"),item);
            addItemLabel(Han.button(Han.itemLabel(item,true)),item);
            addItemLabel(Han.tr(item.name,"item"),item);
            addItemLabel(Han.itemLabel(item),item);
            addItemLabel(item.longNameBase,item);
            addItemLabel(Han.tr(item.longNameBase,"item"),item);
        }
        waiting.length = 0;
    }

    private static function custom(name:*, player:Boolean=false):void {
        if (!(name is String) || !name || /^(?:0|You|you|你|我|他|她|它|[?？]+)$/.test(name)) return;
        var known:Object = exact(words,name);
        var kind:int = known && known.kind >= PERSON ? known.kind : person(name);
        add(active,name,player ? PLAYER : kind);
    }

    private static function names(game:CoC):void {
        active = {};
        if (!game || !game.player || !game.flags) return;
        custom(game.flags[kFLAGS.GOO_NAME]);
        custom(game.flags[kFLAGS.GAR_NAME]);
        custom(game.flags[kFLAGS.MILK_NAME]);
        custom(game.flags[kFLAGS.HELSPAWN_NAME]);
        custom(game.flags[kFLAGS.ELDEST_GOBLIN_DAUGHTER]);
        custom(game.flags[kFLAGS.LETHICE_NAME]);
        custom(game.flags[kFLAGS.GHOULISH_VAMPIRE_SERVANT_NAME]);
        custom(EtnaDaughterScene.EtnaDaughterName);
        custom(ZenjiScenes.Z1stKid);
        custom(ZenjiScenes.Z2ndKid);
        // Don't call CelessScene.instance: its getter can spawn a character.
        for each (var npc:XXCNPC in XXCNPC.SavedNPCs)
            if (npc is CelessScene) custom(npc.Name);
        if (SceneLib.midokaScene) custom(SceneLib.midokaScene.MidokaName);
        if (game.monster && game.monster.short && game.monster.short != "You") {
            var enemy:String = Han.enemy(game.monster,game.monster.short);
            if (enemy && enemy.length > 1 && !exact(active,enemy) && !exact(words,enemy))
                add(active,enemy,enemyKind(enemy));
        }
        custom(game.player.short,true);
    }

    private static function enemyKind(s:String):int {
        var label:Object = exact(active,s) || exact(words,s);
        if (label && label.kind >= PERSON) return label.kind;
        // A title can surround a proper name in the monster panel.
        for each (var part:String in s.match(/[A-Z][A-Za-z'-]+/g)) {
            label = exact(words,part);
            if (label && label.kind >= PERSON) return label.kind;
        }
        return ROLE;
    }

    public static function portrait(s:String, dark:Boolean, player:Boolean):uint {
        if (!player && s) prepare();
        return (dark ? DARK : LIGHT)[player ? PLAYER : (s ? enemyKind(s) : ROLE)];
    }

    private static function ink(label:Object, dark:Boolean):uint {
        if (label.item) return ItemInk.color(label.item.iconId,dark);
        return (dark ? DARK : LIGHT)[label.kind];
    }

    public static function styleButton(tf:TextFormat, s:String, itemIconId:String, requested:uint, enabled:Boolean):void {
        tf.color = requested;
        tf.bold = tf.italic = tf.underline = false;
        if (!enabled || requested || !s || !CoC.instance || !CoC.instance.flags) return;
        // Actual item labels can be decorated with a price, enchantments or
        // quantity. Their binding is stronger evidence than a text match.
        if (itemIconId && itemIconId.indexOf("I_") == 0) {
            tf.color = ItemInk.color(itemIconId,false);
            tf.bold = tf.italic = true;
            return;
        }
        prepare();
        s = s.replace(/\s*[×x]\s*\d+$/, "");
        var label:Object = exact(active,s) || exact(words,s);
        if (!label) return;
        // Wood is darker than the main text panel, particularly on hover.
        tf.color = label.kind == PLACE ? 0x00371f : ink(label,false);
        tf.bold = true;
        tf.italic = label.kind == ITEM;
        tf.underline = label.kind == PLACE;
    }

    private static function latin(code:int):Boolean {
        return (code >= 65 && code <= 90) || (code >= 97 && code <= 122) ||
               (code >= 48 && code <= 57) || code == 95;
    }

    private static function match(tree:Object, s:String, start:int):Object {
        var node:Object = tree[s.charAt(start)];
        if (!node || (start > 0 && latin(s.charCodeAt(start)) && latin(s.charCodeAt(start-1)))) return null;
        var best:Object;
        for (var i:int = start+1; node; ++i) {
            if (node.label && !(latin(s.charCodeAt(i-1)) && latin(s.charCodeAt(i)))) {
                // A single-character custom name can also be an ordinary word.
                if (i > start+1 || !/[\u3400-\u9fff]/.test(s.charAt(start-1)+s.charAt(i))) best = node.label;
            }
            if (i == s.length) break;
            node = node[s.charAt(i)];
        }
        return best;
    }

    private static function wrap(text:String, kind:int, color:uint, style:int):String {
        if (!text) return text;
        if (kind != PLACE && kind != SPEECH && !(style & 1)) text = "<b>"+text+"</b>";
        if ((kind == SPEECH || kind == ITEM) && !(style & 2)) text = "<i>"+text+"</i>";
        if (kind == PLACE && !(style & 4)) text = "<u>"+text+"</u>";
        return '<font color="'+Color.toHex(color)+'">'+text+'</font>';
    }

    private static function renderRun(s:String, dark:Boolean, style:int, quote:Boolean):String {
        var out:Array = [];
        var pos:int = 0;
        for (var i:int = 0; i < s.length; ) {
            var ch:String = s.charAt(i);
            if (!words[ch] && !active[ch]) { ++i; continue; }
            var label:Object = match(words,s,i);
            var live:Object = match(active,s,i);
            if (live && (!label || live.word.length >= label.word.length)) label = live;
            if (!label) { ++i; continue; }
            var prefix:String = s.substring(pos,i);
            out.push(quote ? wrap(prefix,SPEECH,(dark ? DARK : LIGHT)[SPEECH],style) : prefix);
            out.push(wrap(label.word,label.kind,ink(label,dark),style));
            i += label.word.length;
            pos = i;
        }
        var tail:String = s.substr(pos);
        out.push(quote ? wrap(tail,SPEECH,(dark ? DARK : LIGHT)[SPEECH],style) : tail);
        return out.join("");
    }

    // Store unstyled runs until a matching quote arrives. The same pair can
    // span several outputText calls and inline tags; an orphan stays ordinary.
    public static function render(s:String, dark:Boolean):String {
        if (!s || /^\s*\{\s*"/.test(s)) return s;
        prepare();
        names(CoC.instance);
        var tokens:RegExp = /<\/?[a-zA-Z][^<>]*>|https?:\/\/[^\s<>]+|&(?:#\d+|#x[\da-f]+|\w+);|[“”"「」]/gi;
        var spans:Array = [], fonts:Array = [];
        var depths:Object = {a:0,b:0,i:0,u:0,pre:0,table:0,code:0,textformat:0};
        var linked:ItemType;
        var keyItem:Boolean;
        var color:int = 0;
        var pos:int = 0;
        var quote:Object;
        var m:Object;
        while (true) {
            m = tokens.exec(s);
            var end:int = m ? m.index : s.length;
            var part:String = s.substring(pos,end);
            var style:int = (depths.b ? 1 : 0) | (depths.i ? 2 : 0) | (depths.u ? 4 : 0);
            var skip:Boolean = color || depths.a || depths.pre || depths.table || depths.code || depths.textformat;
            if (part && !color && (linked || keyItem)) {
                // The inventory's underlined link is still one clickable name.
                var linkInk:uint = linked ? ItemInk.color(linked.iconId,dark) : (dark ? DARK : LIGHT)[ITEM];
                spans.push(wrap(part,ITEM,linkInk,style));
            } else if (part) {
                spans.push(skip || part.indexOf("\t") >= 0 ? part : {text:part,style:style,pair:quote});
            }
            if (!m) break;
            var token:String = m[0];
            pos = tokens.lastIndex;
            if (token.charAt(0) == "<") {
                var tag:Array = /^<(\/?)([a-zA-Z]+)/.exec(token);
                var key:String = tag[2].toLowerCase();
                if (token.substr(-2) != "/>") {
                    if (key == "font") {
                        if (tag[1]) {
                            if (fonts.pop()) --color;
                        } else {
                            var painted:Boolean = /\bcolor\s*=/i.test(token);
                            fonts.push(painted);
                            if (painted) ++color;
                        }
                    } else if (/^(?:a|b|i|u|pre|table|code|textformat)$/.test(key)) {
                        depths[key] = Math.max(0, depths[key] + (tag[1] ? -1 : 1));
                        if (key == "a") {
                            var href:Array = /^<a href="event:([^"]+)">$/i.exec(token);
                            linked = href ? itemLinks["~"+href[1]] as ItemType : null;
                            keyItem = href && /^zhkey\d+$/.test(href[1]);
                        }
                    }
                }
                spans.push(token);
            } else if (quote && token == quote.close) {
                // Corner brackets usually quote a menu label, not dialogue.
                quote.closed = token != "」" || /[！？。…]|<i>/i.test(s.substring(quote.start,end));
                spans.push(skip ? token : {text:token,style:style,pair:quote});
                quote = null;
            } else if (token == "“" || (!quote && (token == "「" || token == "&quot;" ||
                       (token == '"' && !/\d/.test(s.charAt(end-1)))))) {
                quote = {close:token == "“" ? "”" : token == "「" ? "」" : token, start:pos, closed:false};
                spans.push(skip ? token : {text:token,style:style,pair:quote});
            } else spans.push(token);
        }
        for (var j:int = 0; j < spans.length; ++j) {
            var span:* = spans[j];
            if (!(span is String))
                spans[j] = renderRun(span.text,dark,span.style,span.pair && span.pair.closed);
        }
        return spans.join("");
    }
}
}
