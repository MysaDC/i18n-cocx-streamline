"""Extras only. Build an index of labels, never annotate scene text or infer a speaker."""
import json
from pathlib import Path
import re
import shutil

from geography import PLACE_BUTTONS
from scenes import read_table


# Principally names without their own NPC class, including short forms.
# '=' joins spellings that share a colour. Spaces in a label use '_'.
NAMES = """
Abby Abraxas Akaassa Akbal Alyssa Andy Anita Anzu Asa Aster Atlach_Nacha
Baro_Kiteer=Baro Ben Benoit=Benoite Bernice Bigby Boon Brag Brigid Brooke
Cai'Lin=CaiLin Callu Carol Chon_Lao=Chon Chylla Chi_Chi=ChiChi=Chichi Cimer Cinnabar
Cotton Cremera Dane Dara Demetrial Derial Dominika Edryn Elenwen Elle Emerald
Enki Erlking Erma Essrayle Essy Fera Fido Flitzy Frida Frosty Furxia Gabriel
Giacomo Gobbles Godiva Greta Gul Gwynn Hakon Halkano Harriet Harry Hati Heckel
Hel=Helia Helena Hemos Hen Hyou Ifris Ignis Isabeau Isabella=Izzy Jabala Jabba Jasun
Jean-Claude Jean Joey Joyjoy Kami Kaiba Kaerb-Dnim Kal'ji Kath=Katherine Kelly
Kelt Kinarial Kiri Krystal=Onyx Kuru Laika Lailah Lianna Lildea=Lidea Loppe Lottie Lucia
Lumi Lutien Lynnette Maddie Magnar Mai Mali Marcus Meila Melania Mephi Merisiel Miko
Minerva Minx Moga Nadia Nancy Nemus Niamh Nieve Ninurta Nolan Olivia
Ophelia Oswald Pablo Pastie Pete Phylla Pierre Pinchou Priscilla Puff Rubi
Quinn Rafflesia Rebecc Rocksteady Roswell Roxanne=Roxy Ro'gar Rum-Runner
RyuBi Sam Sanura Sapphire Scylla Sean Shaytan Shigure Sidonie Sirius Skoll
Syrena Tamani Taoth Thflthkh'ngha Tripxi Uma Uriel Usagi Usa-chan Vala
Venus Victoria=Vicky Waiz'abi William Whitney Xenora Yang Yara Yenza Yu Yubi
Yvonne Zetaz Zetsuko Zinny Zug Lethice Marae Forgefather Faravinn Mori=莫里 Merlin=梅林 Titania=蒂塔妮娅
Abylon Annuna Charybdis=Chary Chelsea Fenrir=芬里尔 Holli=Hollicynthea=Hollicynthia=Hollicyntia
Izumi Laybans Lilium Mathis Poisontail Puffy Raphael=Raph Rathazul=Rath Valeria=Val Xuviel
"""

# A title or species is not a proper name. Avoid short everyday words (你、他、
# 人、男、女…) and common verbs even if some menus use them as labels.
ROLES = """
卫兵 守卫 守卫兵 守门人 侍卫 哨兵 狱卒 侍女 女仆 店主 店员 店长 掌柜
酒保 酒馆老板 旅店老板 老板娘 店老板 商人 商贩 摊主 小贩 铁匠 药剂师 炼金术士
侍者 服务生 服务员 女招待 旅人 陌生人 村民 村长 农夫 农妇 渔夫 水手 船长 船夫
僧侣 修女 神父 牧师 祭司 女祭司 信徒 教徒 骑士 守卫队长 士兵 士兵们 冒险者
强盗 盗贼 山贼 刺客 猎手 猎人 女猎手 女巫 巫师 马车夫 矿工 女王 女伯爵
哥布林 哥布林战士 哥布林萨满 鲨鱼娘 鲨鱼女 鲨鱼女孩 虎鲨娘 史莱姆女孩 史莱姆娘
史莱姆 软泥怪 蛛人 蜘蛛化人 蛇发女妖 蛇怪 蜥蜴人 鼠人 马化人 绵羊人 牛头人 牛娘
小恶魔 恶魔 恶魔女王 恶魔士兵 恶魔守卫 梦魔 魅魔 双性魔 地狱犬 牛头人领主
豺狼人 羊人 石像鬼 魔像 训练假人 野性小恶魔 哥布林刺客 狐人 妖狐 狼人
精灵 木精灵 光明精灵 黑暗精灵 巨魔 鹰身女妖 鸡身女妖 火蜥蜴 触手兽 蛇女 吸血鬼 僵尸
拜物教徒 拜物教众 拜物狂信徒 拜物传教士 拜物祭司 拜物审判官 蜂后 蜂娘 蜜蜂娘
蜂族卫兵 黄蜂娘 胡蜂娘 人造天使 石像鬼守卫 龙女 兔女郎 蜥蜴娘 母牛娘 蝎尾狮
shark-girl Shark-girl Shark-Girl goblin Goblin goblins Goblins guard Guard shopkeeper Shopkeeper
"""

# Local sites and narrative aliases outside the travel menus and geography.json.
PLACES = """
营地 营地外围 营地边缘 玛蕾湖 森林 沙漠 战场腹地 深海 冰川裂隙 冰川裂隙腹地 火山峭壁
魔王要塞 恶魔要塞 蛛人镇 奥卡 奥卡村酒馆 东游客栈 冒险者公会 灵魂竞技场
黑公鸡酒馆 滑溜溜按摩馆 自慰擂台 奇珍旧货铺 药园 法师塔 试炼场 魔法塔 竞技场 腐化之泉 献祭坑
腐化林地 渔场 潘神迷宫 魔像师商店 护甲店 武器店 神殿 宝石金库 巴罗城 梅卡尼亚
Camp Forest Desert Mountain Lake Plains Swamp Battlefield Tundra Beach Caves Glacial_Rift
High_Mountains Blight_Ridge Defiled_Ravine Ashlands Volcanic_Crag Lightless_Reach Eldritch_Caves
Deep_Sea Deep_Cave Sand_Cave River_Dungeon Troll_Village Mouse_Town Soul_Arena Adventurer_Guild
"""

# No ItemType for some quest objects or resources.
GOODS = """
哥布林轰炸机 哥布林机甲 木匠工具箱 恶魔骨骼 恶魔头骨 野性小恶魔头骨 灵魂宝石 黑色灵魂宝石
魂晶 灵石 天毒珠 疗伤草 月光草 驱蛇花 花妖蜜 止痛药 兴奋剂 药膏 解药 能量饮料
虚面碎片（可吞食） 虚面碎片（材料） 冥主面具碎片（可吞食） 冥主面具碎片（材料）
"""


def _words(labels):
    return {label.replace('_', ' ') for label in labels.split()}


def _travel_titles(scenes):
    # Use the post-translation source. Collect both layouts and both branches
    # of rebuilt villages / converted dungeons without evaluating save flags.
    camp = (scenes / 'Camp.as').read_text('utf-8-sig')
    first = camp.index('public function places():void')
    menu = camp[first:camp.index('private function maraeIsland():void', first)]
    buttons = re.findall(r'\b(?:bd\.add\(|addButton\(\d+,\s*)"([^"]+)",\s*([\w.]+)\)', menu)
    destinations = set()
    for title, callback in buttons:
        if callback == 'SceneLib.mountain.chickenHarpy':
            continue  # A visit labelled with the NPC's title.
        if callback == 'maraeIsland' or callback.startswith(('SceneLib.', 'camp.cabinProgress.')):
            destinations.add(title)
    if not set(PLACE_BUTTONS.values()) <= destinations:
        raise ValueError('地点菜单未收录全部专译目的地，请核对 Camp.places 和分页菜单。')

    # Both layouts call the same area builders. The river dungeon has its
    # own entrance in He'Xin'Dao; its local "Dungeon" is not the menu heading.
    explore = (scenes / 'Exploration.as').read_text('utf-8-sig')
    first = explore.index('private function btnExploreForestOutskirts')
    builders = explore[first:explore.index('private function canMeetXuviel', first)]
    titles = re.findall(r'new ButtonData\(Han\.scene\("([^"]+)","(Exploration)"\),\s*SceneLib\.', builders)
    if not titles or len(titles) != builders.count('private function btnExplore'):
        raise ValueError('探索区域按钮定义已变化，请核对 Exploration.btnExplore 系列。')
    island = (scenes / 'Places/HeXinDao.as').read_text('utf-8-sig')
    river = re.findall(r'Han\.scene\("([^"]+)","(Places/HeXinDao)"\),\s*entranceToRiverDungeon\)', island)
    if not river:
        raise ValueError('无法读取河心岛的河流地下城入口名称。')
    return sorted(destinations), sorted(set(titles + river))


def _index(c):
    lang = Path(__file__).with_name('lang')
    geography = read_table(lang / 'geography.json')
    places = _words(PLACES) | set(geography) | set(geography.values())
    destinations, regions = _travel_titles(c / 'classes/Scenes')
    # Keep the narrative forms of renamed sites (e.g. Lumi 实验室) too.
    p0 = read_table(lang / 'p0.json')
    places.update(p0[key] for key in PLACE_BUTTONS if key in p0 and key != 'Marae')
    goods = _words(GOODS) | set(read_table(lang / 'keyhint.json')) | set(read_table(lang / 'keyname.json'))
    names = {}
    for p in (c / 'classes/Scenes/NPCs').glob('*.as'):
        name = re.sub(r'(?:FollowerScene|Follower|Scenes?|Retainer|\d+)$', '', p.stem)
        if re.fullmatch(r'[A-Z][a-z]{2,}', name) and name not in {'Tarnish', 'Tequila', 'Preggocolypse'}:
            names[name] = name
    for group in _words(NAMES):
        variants = group.split('=')
        names.update(dict.fromkeys(variants, variants[0]))

    # Use the spawnable display-name column; the monster translation table also
    # contains weapon verbs, armour and diagnostic messages, which aren't names.
    source = (c / 'classes/Mods/EnemyList.as').read_text('utf-8-sig')
    enemies = re.findall(r'^\s*\["([^"]+)",\s*classes\.Scenes\.', source, re.MULTILINE)
    if not enemies:
        raise ValueError("无法读取 v3 的敌人显示名。")
    monsters = read_table(lang / 'monsters.json')
    roles = _words(ROLES)
    for key in enemies:
        if re.search(r'Tribulation|^300 |^Cat$|^Goo Armor$', key):
            continue
        if any(word in names for word in re.findall(r"[A-Z][A-Za-z'-]*", key)):
            continue
        # Strip the debug class qualifier from names like Shark-girl (SharkGirl).
        label = key.partition(' (')[0]
        roles.update((label, label.lower()))
        if key in monsters:
            roles.update(monsters[key].partition('（')[0].split('／'))
    return dict(names=dict(sorted(names.items())), roles=sorted(roles),
                places=sorted(places), goods=sorted(goods),
                destinations=destinations, regions=regions)


def apply(c, patch):
    for file in ('Reading.as', 'ItemInk.as'):
        shutil.copyfile(Path(__file__).with_name(file), c / 'coc' / file)
    (c / 'coc/reading.dat').write_text(json.dumps(_index(c), ensure_ascii=False), encoding='utf8')

    # No edits to Parser, currentText, the history or translated string values.
    view = ('import coc.Han;', 'import coc.Han;\nimport coc.Reading;')
    patch('coc/view/MainView.as', view,
          ('Han.layout(text);', 'Reading.render(Han.layout(text), fmt.color == 0xffffff);'))
    patch('coc/view/ToolTipView.as', view,
          ('Han.block(newText) ||', 'Reading.render(Han.block(newText), false) ||'))
    # Preserve the actual ItemType icon binding across both button builders.
    # Several crafting actions and the combat bag also use literal I_ icons.
    patch('coc/view/ButtonData.as',
          ('public var iconId:String = null;', 'public var iconId:String = null;\n    private var boundItemIcon:String;'),
          ('iconId = item.iconId;', 'iconId = boundItemIcon = item.iconId;'),
          ('iconId = "";', 'iconId = "";\n        boundItemIcon = null;'),
          ('this.iconId = iconId;', 'this.iconId = iconId;\n        boundItemIcon = null;'),
          ('.icon(iconId, iconQty)', '.icon(iconId, iconQty, boundItemIcon)'),
          ('bd.iconId = iconId;', 'bd.iconId = iconId;\n        bd.boundItemIcon = boundItemIcon;'),
          ('this.iconId = btn.iconId;', 'this.iconId = btn.iconId;\n        boundItemIcon = btn.boundItemIcon;'))
    # Apply type before fitting to width. Preserve the builder's original colour.
    patch('coc/view/CoCButton.as', view,
          ('public function icon(iconId:String, iconQty:String=""):CoCButton {',
           '''internal var boundItemIcon:String;
    public function icon(iconId:String, iconQty:String="", itemIconId:String=null):CoCButton {
        boundItemIcon = itemIconId == iconId ? itemIconId : null;'''),
          ('iconId = item.iconId;', 'boundItemIcon = item.iconId;\n        iconId = boundItemIcon;'),
          ('public function reset():CoCButton {', 'public function reset():CoCButton {\n        boundItemIcon = null;'),
          ('rawButtonLabel=value||""; value=Han.button(rawButtonLabel);',
           '''rawButtonLabel = value || "";
        drawLabel(Han.button(rawButtonLabel));
    }

    private var requestedColor:uint = 0;
    private function drawLabel(value:String):void {'''),
          ('var tf:TextFormat                  = this._labelField.defaultTextFormat;',
           '''var tf:TextFormat = this._labelField.defaultTextFormat;
        Reading.styleButton(tf, value, boundItemIcon, requestedColor, _enabled && !_flashTween);'''),
          ('_enabled                      = value;',
           '''_enabled = value;
        if (rawButtonLabel) drawLabel(_labelField.text);'''),
          ('return Color.toHex(this._labelField.textColor);', 'return Color.toHex(requestedColor);'),
          ('this._labelField.textColor = Color.convertColor(value);',
           '''requestedColor = Color.convertColor(value);
        if (_flashTween || !rawButtonLabel) _labelField.textColor = requestedColor;
        else drawLabel(_labelField.text);'''))
    # Obsidian has a light text panel but dark sidebars; use the actual sidebar
    # text colour, not the main panel theme, for both stat layouts.
    patch('coc/view/StatsView.as', view,
          ('dtf = tf.defaultTextFormat;\n\t\t\tdtf.color = style.statTextColor;',
           '''dtf = tf.defaultTextFormat;
            dtf.color = tf == nameText ? Reading.portrait(tf.text,style.statTextColor == 0xffffff,true) : style.statTextColor;'''))
    patch('coc/view/NewStatsView.as', view,
          ('UIUtils.setTextColor(tf, _textColor);',
           'UIUtils.setTextColor(tf, tf == titleLabel ? Reading.portrait(tf.text,_textColor == 0xffffff,true) : _textColor);'))
    patch('coc/view/MonsterStatsView.as', view,
          ('dtf = tf.defaultTextFormat;\n\t\t\tdtf.color = style.statTextColor;',
           '''dtf = tf.defaultTextFormat;
            dtf.bold = true;
            dtf.color = Reading.portrait(tf.text,style.statTextColor == 0xffffff,false);'''),
          ('nameText.height       = nameText.textHeight+5;',
           '''nameText.textColor = Reading.portrait(nameText.text,
            MainView.Themes[game.settings.backgroundStyle].statTextColor == 0xffffff,false);
        nameText.height = nameText.textHeight+5;'''))
    # Queue references only. Subclasses finish naming themselves after super().
    patch('classes/ItemType.as', view,
          ('ITEM_SHORT_LIBRARY[this._shortName] = this;',
           'ITEM_SHORT_LIBRARY[this._shortName] = this;\n\t\t\tReading.queue(this);'))
