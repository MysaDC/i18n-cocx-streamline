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


def _page_titles(block):
    # A page can contain several complete updates or the end of one and
    # the beginning of another. The two manders editions share a version.
    for key, _, _ in read(block):
        match = re.match(r'(?:\(Part \d+/\d+\) )?<b>(?:\(Part \d+/\d+\) )?Version (0\.[^ :<(]+)', key)
        if not match:
            continue
        version = match[1]
        title = version
        part = re.search(r'Part (\d+)/', key[:25])
        if part and version == '0.9a':
            title += f' 第 {part[1]} 部分　' + _TOPICS[int(part[1])]
        elif part:
            title += f'（第 {part[1]} 部分）'
        elif '(Re)Edition' in key:
            title += ' 再版'
        yield title


def notes_navigation(s, *, extras=True):
    s = re.sub(r'(?m)^[ \t]*outputText\("-\\n"\);.*\n', '', s)
    # Next goes to the lower-numbered function. Use reading order for page
    # numbers, not the internal ID or the inconsistent part totals in 0.9a.
    latest = int(re.search(r'accessChangelogMenu\(\):void\s*\{\s*Changelog(\d+)\(', s)[1])
    pages = re.split(r'private function Changelog(\d+)\(\):void\s*\{', s)
    titles = {int(i): '、'.join(_page_titles(body)) for i, body in zip(pages[1::2], pages[2::2])
              if int(i) <= latest}

    def page_number(page):
        return f'第 {latest - page + 1} / {latest} 页'

    def heading(m):
        page = int(m[2])
        if page not in titles:
            return m[0]
        return m[0] + f'\n\t\t\toutputText("<b>更新日志</b>　{page_number(page)}\\n");'

    def turn(m):
        page = int(m[4])
        if page not in titles:
            return m[0]
        label = '下一页' if m[3] == 'Next' else '上一页'
        hint = json.dumps(page_number(page) + '\n' + titles[page], ensure_ascii=False)
        return f'{m[1]}addButton({m[2]}, "{label}", Changelog{page}).hint({hint});'

    s = re.sub(r'(private function Changelog(\d+)\(\):void\s*\{\s*clearOutput\(\);)', heading, s)
    s = re.sub(r'(?m)^([ \t]*)addButton\(([01]), "(Next|Previous)", Changelog(\d+)\);', turn, s)
    back = 'addButton(2, "主菜单", CoC.instance.mainMenu.mainMenu);'
    s = s.replace('addButton(2, "Back", CoC.instance.mainMenu.mainMenu);', back)
    if not extras:
        return s
    links = ['<b>更新日志目录</b>\n点击版本跳转。以下数值和条件记录的是各版发布时的情况。']
    targets = []
    previous = None
    for page in range(latest, 0, -1):
        title = titles[page]
        if not title:
            continue
        section = '0.9a' if title.startswith('0.9a') else '0.8 系列' if title.startswith('0.8') else '早期版本'
        if section != previous:
            links.append('\n<b>' + section + '</b>')
            previous = section
        targets.append(f'p{page}: Changelog{page}')
        links.append(f'第 {latest - page + 1} 页　<u><a href="event:p{page}">{title.removeprefix("0.9a ")}</a></u>')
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
