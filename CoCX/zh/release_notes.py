"""Navigation for the upstream change notes. Page numbers are not versions."""
import json
import re

from index import read


_TOPICS = {
    11: "新区域与敌人、同伴招募、特质和战斗调整",
    10: "装备与技能修正、场景与界面改动",
    9: "职业条件、建角、护甲与属性调整",
    8: "战技、探索事件、合成与拆解",
    7: "武器、服装、变异道具和材料",
    6: "内在突变、机甲升级与命匣附魔",
    5: "种族与内在突变",
    4: "敌人特质与内在突变",
    3: "事件特质与修炼境界",
    2: "高阶特质、黑暗飞升与事件特质",
    1: "各类升级特质",
}


def notes_navigation(s, *, extras=True):
    s = re.sub(r'(?m)^[ \t]*outputText\("-\\n"\);.*\n', '', s)
    s = s.replace('addButton(0, "Next",', 'addButton(0, "下一页",')
    s = s.replace('addButton(1, "Previous",', 'addButton(1, "上一页",')
    back = 'addButton(2, "主菜单", CoC.instance.mainMenu.mainMenu);'
    s = s.replace('addButton(2, "Back", CoC.instance.mainMenu.mainMenu);', back)
    if not extras:
        return s
    # Some pages have several version headers. Others are empty templates
    # for future updates; only index pages reachable from the published one.
    latest = int(re.search(r'accessChangelogMenu\(\):void\s*\{\s*Changelog(\d+)\(', s)[1])
    pages = re.split(r'private function Changelog(\d+)\(\):void\s*\{', s)
    blocks = {int(i): body for i, body in zip(pages[1::2], pages[2::2])}
    links = ['<b>更新日志目录</b>\n点击条目跳转。下列记录按发布时的版本编写，后续版本可能已调整数值和条件。\n']
    targets = []
    previous = None
    for page in range(latest, 0, -1):
        versions = []
        for key, _, _ in read(blocks[page]):
            title = re.search(r'\bVersion (0\.[^ :<(]+)', key[:60])
            if not title:
                continue
            version = title[1]
            part = re.search(r'Part (\d+)/', key[:25])
            if version == '0.9a' and part:
                number = int(part[1])
                versions.append(f'{number:02}　{_TOPICS[number]}')
            else:
                versions.append(version + (' · ' + part[1] if part else ''))
        if not versions:
            continue
        section = '0.9a' if version == '0.9a' else '0.8 系列' if version.startswith('0.8') else '早期版本'
        if section != previous:
            links.append('\n<b>' + section + '</b>')
            previous = section
        targets.append(f'p{page}: Changelog{page}')
        title = '、'.join(versions)
        links.append(f'<u><a href="event:p{page}">{title}</a></u>')
    index = '''
        private function showNotesIndex():void {
            clearOutput();
            var pages:Object = {''' + ', '.join(targets) + '''};
            mainView.linkHandler = function(key:String):void {
                if (pages.hasOwnProperty(key)) pages[key]();
            };
            outputText(''' + json.dumps('\n'.join(links), ensure_ascii=False) + ''');
            menu();
            addButton(0, "最新记录", accessChangelogMenu);
            addButton(2, "主菜单", CoC.instance.mainMenu.mainMenu);
        }
'''
    s = s.replace(back, back + '\n            addButton(3, "版本目录", showNotesIndex);')
    return s.replace('public function accessChangelogMenu()', index + '        public function accessChangelogMenu()')
