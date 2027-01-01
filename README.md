# Corruption of Champions · Xianxia Streamline v3 简中汉化

面向 [JesseppiM 的 Streamline v3](https://github.com/JesseppiM/CoC-Xianxia-Streamline/tree/5740010896c83dd5cf49f280d516d290e3edcdc5)。本仓库只提供汉化译稿、接入代码和构建工具。**不含可直接运行的游戏、上游源码、模拟器或图包。** 仅供成年人查阅，译稿含剧情剧透。

| 版本 | 构建参数 | 适合的玩法 |
| --- | --- | --- |
| 纯汉化 | `pure` | 保留 v3 原有的建角、规则、存档行为和种族评分。 |
| 汉化＋附加修改 | `extras` | 增加阅读配色、多选建角、种族预览、招揽寻敌、评分调整和菜单修复。[改动清单](CoCX/EXTRAS.txt) |

## [下载简中补丁](https://github.com/MysaDC/i18n-cocx-streamline/releases/latest)

1. 下载 `CoCX-v3-zhCN-pure.zip`（纯汉化）或 `CoCX-v3-zhCN-extras.zip`（汉化＋附加修改），二选一。请勿下载 Source code。
2. 备份游戏和存档。解压补丁，用新版桌面 Chrome 或 Edge 打开 `Start.html`，选择[未修改的 v3 原版 SWF](https://github.com/JesseppiM/CoC-Xianxia-Streamline/releases/download/v3/CoC_all_changes_v3.swf)。
3. 点「保存汉化 SWF」，用下载的文件替换原来的 `CoC_all_changes_v3.swf`。若文件名多了 `(1)`，请改回原名。用原来的 SWF 播放器打开。

补丁在本机离线合并，不含游戏本体或播放器。中文缺字时请安装包内的 `CoCXHan.ttf` 并重启播放器。换版请从原版重新生成。旧网页启动器导出的 JSON 不能直接作为 SWF 存档，请保留旧目录和备份。

## 汉化进度

两版共用译稿。**建角、设置、存读档、背包、商店、战斗、种族评分、探索地图和任务日志等常用界面已有中文。** 人名通常保留原文。以下统计对应 `main` 分支，下载包以各次 Release 为准。

- **探索与营地**：主线、公会和地下城日志按进度提示下一步。营地描述会反映围墙、大门和防御设施的变化。家具菜单列出材料与工时，药园显示成熟地块和下一批收获时间。
- **同伴与商店**：覆盖招募、切磋、家庭、节庆与梦境等分支。以太双子的喂食和进化清单会区分同名装备，商店提示区分本次报价与物品基础价值。
- **角色与战斗**：种族评分列出前置阶位、双色顺序和血脉门槛。部分招式分别提示使用条件与实际消耗。驯兽名册区分主力、后备及编组，战报按当前队伍和装备生成。
- **附加版**：用绿色下划线标出地名。未解锁的「???」保留原有灰色。人名和对白各有配色，道具与装备名取对应图标的主色。成就页会列出部分目标缺少的装备、家具或属性。

| 内容 | 收录范围 | 译文条目 |
| --- | --- | ---: |
| [系统词典](CoCX/zh/lang) | 界面、战斗、装备、技能、特质等 38 份词典 | 50,968 |
| [探索与任务](CoCX/zh/scenes) | 地区、城镇、地下城、野外事件、任务和图鉴等 547 份场景词典 | 75,771 |
| [角色与日常](CoCX/zh/scenes/NPCs) | 同伴、节日、梦境等 170 份场景词典 | 53,584 |
| [原版更新日志](CoCX/zh/scenes/Changelog.json) | 单独统计，不计入游玩场景 | 6,271 |

游玩场景合计 **129,355 条**，对应约 419 万个英文词。统计在各词典内按原文去重，一条可以是按钮、对白或拼句片段。测试场景和变异目录的 7,885 条标签计入系统词典。

**保留原文**：部分露骨内容涉及未成年、幼态或年龄不明确的角色。29 份词典中有 **2,750 个位置**用 `null` 预留，其中角色与日常 2,649 个、探索与任务 100 个、系统提示 1 个。同一支线内可独立翻译的日常和对白仍有中文。空位不计入上表，游戏在这些位置保留英文，不会显示 `null`。

**源码扫描**：排除更新日志后，194,129 条候选中有 174,397 条直接命中对应词典（**89.84%**）。这个比例不代表实际游玩时的汉化率。例如，驯兽的英文短名和角色的能力编号仍用于读写存档，显示时才换成中文。

其余 19,732 条中，除去上面的 2,750 个空位，还剩 16,982 条扫描候选：

- **521 条**来自未启用的脚本。其中 [509 条备用译稿](workstats/drafts)单独保存，不计入游戏内进度。另有 10 条程序字段、调试记录或专名，以及 2 条因角色年龄存疑未译的文案。
- **5,273 条**在其他系统词表中有同文译项，包括通用按钮和按场景选用的术语。能匹配同文不等于每个分支都会调用这条译文。
- **11,188 条**包括属性键、资源名、格式标签、人名、拼句片段和直接在显示代码中处理的文本。例如 `spe.mult` 在 211 个文件中出现，属性面板把它显示为「速度倍率」。

若游玩时见到英文残句，请在 [Issues](https://github.com/MysaDC/i18n-cocx-streamline/issues) 附上所在菜单、上一项操作和包含前后文的截图。动态句可能由几处译文共同生成。[系统文本分组统计](CoCX/zh/coverage.csv)另按跨文件去重计算。

## 从 v3 构建本地离线版（开发者用）

需要 Python 3.10 或更高版本、Java、Flex SDK 4.6.0 和 [Ruffle 自托管版](https://ruffle.rs/downloads)（测试使用 0.8.0）。请自备对应版本的上游源码，保持目录结构。以下在仓库根目录用 PowerShell 执行：

```powershell
$src = 'D:\Sources\CoC-Xianxia-Streamline-v3'  # 含 classes、content、img、lib、res
$flex = 'D:\Tools\flex_sdk'                   # 含 lib/mxmlc.jar
$runtime = 'D:\Tools\ruffle'                  # 含 ruffle.js 和配套 .wasm

python -X utf8 CoCX/zh/bind.py $src
python -X utf8 CoCX/zh/update.py check
python -X utf8 CoCX/zh/update.py build $src --flex $flex --runtime $runtime --variant pure --out .local/workstats/v3-pure
```

第一次绑定会核对 v3 基线，把位置键对应的原文保存在本地的 `.local/v3-keys.json`。已有简中离线版也可以用它的 `CoCX/engine` 作为 `$runtime`。构建附加版时使用 `--variant extras`，并改用新的输出目录。

打开 `.local/workstats/v3-pure/CoCX/Start.html` 游玩。请使用桌面版 Edge 或 Chrome。浏览器存档可能随路径和浏览器变化；换版本前先在游戏里存档，再从顶栏导出备份。详见[纯汉化说明](CoCX/README-pure.txt)与[附加版说明](CoCX/README.txt)。

若需在本机另存离线包，运行 `python workstats/stage.py v3-pure`。包会留在该次构建目录。要更新已安装的版本，退出游戏后使用 `python workstats/stage.py v3-pure --adopt 'D:\Games\coc'`，最后一项是放置 `CoCX-Pure` 和 `CoCX` 的父目录。只更新对应版本的运行文件。**构建结果含上游游戏数据，请勿提交。**

## 修改译文

- [系统词典](CoCX/zh/lang) 按模块分组。[场景词典](CoCX/zh/scenes) 与上游文件一一对应，例如 `Areas/Lake.json` 对应 `classes/classes/Scenes/Areas/Lake.as`。
- `@v3:44.1` 表示该文件第 44 行第一个首次出现的可翻译字符串。系统词典的同类键还包含文件路径；`J` 开头的序号表示由相邻字面量拼接的文本。程序标识、短词和动态界面匹配项可直接作键。
- 改右侧中文，保留格式标签、变量和条件分隔符。运行 `check` 后重新构建。用 `scan` 比较新版原文时仍用原来的 v3 索引，避免按移动后的行号错配。

[术语表](CoCX/zh/terms.txt) · [模块与接入位置](MAINTENANCE.md)

## 署名与许可

汉化新增内容采用 [MITNC-1.0](LICENSE)。原作归 Fenoxo 及贡献者，Xianxia 模组由 Ormael 及贡献者制作，Streamline 由 JesseppiM 维护。触手植物、蠕虫寄生、Giacomo 及相关物品事件由 Dxasmodeus 创作，原有授权见上游 [WormsScene.as](https://github.com/JesseppiM/CoC-Xianxia-Streamline/blob/5740010896c83dd5cf49f280d516d290e3edcdc5/classes/classes/Scenes/Areas/Mountain/WormsScene.as) 和 [TentacleBeastScene.as](https://github.com/JesseppiM/CoC-Xianxia-Streamline/blob/5740010896c83dd5cf49f280d516d290e3edcdc5/classes/classes/Scenes/Areas/Forest/TentacleBeastScene.as)。

CoCXHan 由 Noto Sans SC 调整度量并更名，采用 [SIL OFL 1.1](CoCX/engine/OFL.txt)。Ruffle 适用其 [Apache](CoCX/engine/LICENSE_APACHE) 和 [MIT](CoCX/engine/LICENSE_MIT) 许可。上述原作及第三方内容不适用本仓库的汉化许可。
