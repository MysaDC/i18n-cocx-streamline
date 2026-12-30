"""Package a private build or install only its playable files outside Git."""
from pathlib import Path
import argparse
import json
import shutil
import zipfile

root = Path(__file__).resolve().parents[1]
here = root / '.local' / 'workstats'
ap = argparse.ArgumentParser()
ap.add_argument('name')
ap.add_argument('--adopt', type=Path, metavar='GAME_ROOT', help='已安装 CoCX 和 CoCX-Pure 的父目录')
args = ap.parse_args()
release = (here / args.name).resolve()
if release.parent != here:
    ap.error('请指定 .local/workstats 下的单个构建目录名。')
game = release / 'CoCX'
marker = game / 'zh/edition.txt'
# Builds up to fan-73 were all combined and had no edition marker.
edition = marker.read_text('utf8').strip() if marker.exists() else 'extras'
if edition not in ('pure', 'extras'):
    raise SystemExit('无法识别构建版本。')
pure = edition == 'pure'
zipname = 'CoCX-Streamline-v3-zhCN' + ('-pure' if pure else '') + '.zip'
archive = release / zipname
required = ('Start.html', 'README.txt', 'engine/engine.js', 'engine/ruffle.js',
            'engine/stream.html', 'engine/run.js', 'engine/stream.js', 'engine/media.js',
            'engine/LICENSE_APACHE', 'engine/LICENSE_MIT', 'engine/OFL.txt')
if marker.is_file():
    required += ('EXTRAS.txt', 'README-extras.txt' if pure else 'README-pure.txt')
if not all((game / name).is_file() for name in required):
    raise SystemExit('Incomplete build')
summary = json.loads((release / 'summary.json').read_text('utf8'))

def install(source, dest):
    tmp = dest.with_suffix(dest.suffix + '.incoming')
    if tmp.exists():
        raise FileExistsError(tmp)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, tmp)
    tmp.replace(dest)

if args.adopt:
    if not archive.is_file():
        raise SystemExit('Package the snapshot before adopting it')
    destination = (args.adopt / ('CoCX-Pure' if pure else 'CoCX')).resolve()
    label = '纯汉化' if pure else '汉化＋附加修改'
    if destination.is_relative_to(root) or not (destination / 'engine/stream.js').is_file():
        ap.error('只能更新仓库外已安装的离线游戏。')
    if label not in (destination / 'Start.html').read_text(encoding='utf8'):
        ap.error(f'目标不是对应版本：{destination}')
    for name in required:
        install(game / name, destination / name)
    print('Active:', destination / 'Start.html')
else:
    with zipfile.ZipFile(archive, 'x', zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        for name in required:
            z.write(game / name, 'CoCX/' + name)
        z.write(root / 'LICENSE', 'CoCX/LICENSE-zh.txt')
print(archive, archive.stat().st_size)
print(edition, summary['场景专译'])
