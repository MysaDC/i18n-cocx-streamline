# Corruption of Champions · Xianxia Streamline v3 简中汉化

面向 [JesseppiM 的 Streamline v3](https://github.com/JesseppiM/CoC-Xianxia-Streamline/tree/5740010896c83dd5cf49f280d516d290e3edcdc5)。本仓库只提供汉化译稿、接入代码和构建工具。**不含可直接运行的游戏、上游源码、模拟器或图包。** 仅供成年人查阅，译稿含剧情剧透。

| 版本 | 构建参数 | 适合的玩法 |
| --- | --- | --- |
| 纯汉化 | `pure` | 保留 v3 原有的建角、规则、存档行为和种族评分。 |
| 汉化＋附加修改 | `extras` | 增加多选建角、种族预览、招揽寻敌、评分调整和菜单修复。[改动清单](CoCX/EXTRAS.txt) |

两版共用词典。除界面、战斗、物品和技能外，[场景词典](CoCX/zh/scenes) 有 718 份、131,085 条，其中包含更新日志。部分 NPC、可选任务和节日事件仍会出现英文。

## 从 v3 构建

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
