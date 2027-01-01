"""Supply unit variants for translated text, not for runtime player data."""
import re
from pathlib import Path

from index import read
from scenes import scene_tables


# Keep deliberately vague distances vague. Repeated inches are often idioms,
# not a series of measurements to be printed to two decimal places.
_PROSE = {
    '一英寸一英寸': '一点一点', '一英寸接一英寸': '一点一点',
    '一英寸又一英寸': '一点一点', '一英寸是一英寸': '一点是一点',
    '每一英寸都比前一英寸': '每往里一点都比之前', '每一英寸': '每一寸',
    '第一英寸': '最初的两三厘米', '到第十五英寸时': '到 38 厘米时',
    '一平方英寸': '一小块', '好几英寸': '好几厘米', '几英寸': '几厘米',
    '数英寸': '数厘米', '几十英寸': '一米左右', '十来英寸': '二三十厘米',
    '一两英寸': '三五厘米', '两三英寸': '五到八厘米', '三四英寸': '八到十厘米',
    '四五英寸': '十来厘米', '五六英寸': '十三四厘米',
    '好几英尺': '一两米', '几英尺': '一两米', '一两英尺': '三十到六十厘米',
    '三四英尺': '一米左右', '四五英尺': '一米多', '八九英尺': '两米半左右',
    '十几英尺': '三五米', '十多英尺': '三米多', '二三十英尺': '六到九米',
    '几十英尺': '十来米', '数十英尺': '十来米', '百来英尺': '三十来米',
    '几百英尺': '上百米', '数百英尺': '上百米', '几千英尺': '上千米',
    '几英里': '几公里', '数英里': '数公里', '一两英里': '两三公里',
    '几百英里': '数百公里',
    '几码': '几米', '几十码': '几十米', '五十多码': '五十米左右',
    '几百码': '几百米', '数百码': '数百米', '百码外': '近百米外',
    '好几磅': '几公斤', '几磅': '一两公斤', '一磅又一磅': '半公斤又半公斤',
    '几百磅': '上百公斤', '好几百磅': '一两百公斤', '数百磅': '上百公斤',
    '一加仑又一加仑': '一升又一升', '几加仑': '十来升', '好几加仑': '十几升',
    '不知多少加仑': '不知多少升', '成千上万加仑': '成千上万升',
    '以加仑计': '以升计', '按加仑': '一升一升地',
    '好几品脱': '一两升', '一品脱又一品脱': '半升又半升', '好几盎司': '一百来毫升',
    # The forging recipe consumes one inventory entry, not 473 items.
    '神赐蜜酒 1 品脱': '神赐蜜酒 1 份（约 473 毫升）',
}
_DIGITS = {ch: n for n, ch in enumerate('零一二三四五六七八九')}
_DIGITS.update({'两': 2, '半': 0.5, '四分之一': 0.25, '四点八': 4.8, '一百': 100, '两百': 200, '一千': 1000})
_NUM = r'(?:[0-9]+(?:\.[0-9]+|½)?|四分之一|四点八|一千|[一两]百|[二三四五]?十[一二三四五六七八九]?|[一二两三四五六七八九半])'
_EXTRA = {'码': (0.9144, '米'), '磅': (0.45359237, '千克'),
          '加仑': (3.785411784, '升'), '品脱': (473.176473, '毫升')}
_TOKEN = re.compile(
    # Only the comparison is code. The two branches can contain measurements.
    r'https?://[^\s<]+|<[^>]*>|\[if\s*\((?:[^()]|\([^()]*\))*\)|\[(?!if\s*\()[^\[\]]*\]|\{[^{}]*\}|'
    r'(?P<phrase>' + '|'.join(sorted(_PROSE, key=len, reverse=True)) + r')|'
    rf'(?P<amount>{_NUM})\s*(?P<measure>码(?!事)|磅(?!蛋糕|礴)|加仑|品脱)|'
    rf'(?:(?P<low>{_NUM})\s*[至到～]\s*)?(?P<num>{_NUM})(?P<close></i>)?\s*英'
    rf'(?:(?P<ft>尺)(?:\s*零?(?P<inches>{_NUM})(?P<end></i>)?\s*英寸)?|(?P<unit>寸|里))'
    r'(?P<half>半)?(?:（约 [\d.]+ 厘米）)?')
_LIMIT = re.compile('身高(?:达到|至少|不足|低于|不超过)|需要|(?:长度|发长|最长一根|睾丸大小)(?:超过|至少|不足)|至少为|还不到|身高要求|建议身高|罩杯，或|长度调整为')


def _number(word):
    if word in _DIGITS:
        return _DIGITS[word]
    if word.endswith('½'):
        return float(word[:-1]) + 0.5
    if '十' in word:
        ten, one = word.split('十')
        return _DIGITS.get(ten, 1) * 10 + _DIGITS.get(one, 0)
    return float(word)


def _convert(m):
    if m['phrase']:
        return _PROSE[m['phrase']]
    if m['measure']:
        scale, unit = _EXTRA[m['measure']]
        value = _number(m['amount']) * scale
        precision = 0 if unit == '毫升' or value >= 100 else 2 if value < 1 else 1
        text = f'{value:.{precision}f}'
        if precision:
            text = text.rstrip('0').rstrip('.')
        if m.start() and re.match(r'[\u3400-\u9fff]', m.string[m.start()-1]):
            text = ' ' + text
        return text + ' ' + unit
    if not m['num']:
        return m[0]
    scale = 30.48 if m['ft'] else 1.609344 if m['unit'] == '里' else 2.54
    value = _number(m['num']) * scale
    if m['inches']:
        value += _number(m['inches']) * 2.54
    if m['half']:
        value += (2.54 if m['inches'] else scale) / 2
    before = m.string[max(0, m.start() - 21):m.start()]
    # A rounded metre figure can put the player on the wrong side of a gate.
    exact = _LIMIT.search(before) or before.endswith(('（长', '（阴茎长度 +', '（身高'))
    unit = '公里' if m['unit'] == '里' else '米' if m['ft'] and value >= 100 and not exact else '厘米'

    def display(n):
        if unit == '米':
            n /= 100
        digits = 2 if exact or unit == '米' or n < 10 else 1
        return f'{n:.{digits}f}'.rstrip('0').rstrip('.')

    text = display(value)
    if m['low']:
        text = display(_number(m['low']) * scale) + ' 至 ' + text
    if before and re.search(r'[\u3400-\u9fff]$', before):
        text = ' ' + text
    return text + (m['close'] or m['end'] or '') + ' ' + unit


def display_rows(entries):
    """Only changed values need two forms. Do not count variants as new translations."""
    for key, zh in entries.items():
        if (any(u in zh for u in ('英', '码', '磅', '加仑', '品脱', '盎司'))
                and not key.startswith(('@s/Changelog:', '@settings:'))
                and '（48英寸）' not in zh):
            metric = _TOKEN.sub(_convert, zh)
            if metric != zh:
                yield key, [zh, metric]
                continue
        yield key, zh


# These are numeric expressions immediately followed by a separate, translated
# unit in outputText. Never replace a property read in a condition or assignment.
_RANDOM_FEET = 'String(int(((Math.random() * player.str / 12) + player.str / 6) * 10) / 10)'
_VALUE = re.compile(
    r'(?:\+\s*|outputText\(\s*)(?P<expr>'
    + re.escape(_RANDOM_FEET) + '|'
    r'(?:String|int|Math\.round)\((?:[^()"\n]|\((?:[^()"\n]|\([^()"\n]*\))*\))*\)(?:\s*/\s*10)?|'
    r'flags\[kFLAGS\.[A-Z_]+\]|\(Math\.round\(dinahNippleSize\(\)\*10\)/10\)|'
    r'(?:joyScene\.)?joyCock(?:Length|Girth)\(\)|cockWidth\(\)|(?:katherine\.)?cockLength|'
    r'ballSize|knotSize|\((?:cockLength|pcLen) - 1[45]\)'
    r')\s*\+\s*$')


def _scene_sizes(source, scope, units):
    if scope == 'Masturbation':
        # One random distance is split across two output calls. Evaluate it once.
        source = re.sub(re.escape('outputText(' + _RANDOM_FEET + ');') + r'\s*outputText\((?=Han\.scene\(" feet away)',
                        'outputText(' + _RANDOM_FEET + ' + ', source)
    out = []
    pos = 0
    for key, i, end in read(source):
        if key not in units or source[i-10:i] != 'Han.scene(':
            continue
        tail = ',"' + scope + '")'
        if not source.startswith(tail, end):
            continue
        value = _VALUE.search(source, max(pos, i - 190), i - 10)
        if value:
            out.append(source[pos:value.start('expr')])
            pos = end + len(tail)
            out.append('Han.dimension(Number(' + value['expr'] + '),' + source[i-10:pos] + ')')
    return ''.join(out) + source[pos:]


def apply(c, patch, addhan):
    for scope, table in scene_tables(Path(__file__).parent):
        units = {k for k, v in table.items() if v.startswith(('英寸', '英尺'))}
        if not units or scope.startswith('XML/'):
            continue
        p = c / ('classes/Scenes/' + scope + '.as')
        text = p.read_text('utf-8-sig')
        projected = _scene_sizes(text, scope, units)
        if projected != text:
            addhan(p, projected)

    # The alternative branch spells out "six" and shares the next sentence.
    # Its translation includes the unit, so supply one on the numeric branch too.
    patch('classes/Scenes/NPCs/CeraphScene.as',
          ('outputText(String(int(player.cocks[x].cockLength / 12)));',
           'outputText(Han.dimension(int(player.cocks[x].cockLength / 12), "英尺"));'))
    patch('classes/PlayerInfo.as', *[
        (r'Math.round(' + var + r') + Han.tr(" inches\n")', 'Han.dimension(' + var + r') + "\n"')
        for var in ('totalCockLength', 'totalCockGirth')])
    patch('classes/BodyParts/Horns.as',
          ('(player.horns.count >= 3 ? Han.describe("nine"):Han.describe("seven")) + Han.describe(" inches long.")',
           '(Han.chineseText || Han.onSheet ? Han.dimension(player.horns.count >= 3 ? 9 : 7) + "。" : (player.horns.count >= 3 ? "nine" : "seven") + " inches long.")'))
    patch('classes/BodyParts/Tail.as',
          ('(player.tallness > 72 ? "五" : "四") + Han.describe(" feet long and prehensile.',
           'Han.dimension(player.tallness > 72 ? 5 : 4, Han.describe(" feet long and prehensile.'),
          ('when in contact with the victim.");', 'when in contact with the victim."));'))
    patch('classes/Appearance.as',
          ('description += Han.detail(" ") + i_creature.clitLength < 1.5 + Han.describe(" inches");',
           'description += " " + Han.dimension(i_creature.clitLength);'))
    patch('classes/Items/Mutations.as',
          ('Measurements.inchesOrCentimetres(11*12 - player.tallness, 0)', 'Han.dimension(11*12 - player.tallness)'),
          ('String(Math.round(player.hairLength)) + Han.tr(" inches long.","item")', 'Han.dimension(player.hairLength) + "。"'),
          ('String(gain) + Han.tr(" inches longer!</b>","item")', 'Han.dimension(gain) + "！</b>"'),
          ('increment + Han.tr(" inches.","item")', 'Han.dimension(increment) + "。"'))
    for item in ('Mutations', 'Consumables/AsumaKirin'):
        patch('classes/Items/' + item + '.as',
              ('temp2 + Han.tr(" inches of length to your scalp.","item")', 'Han.dimension(temp2) + "。"'))
