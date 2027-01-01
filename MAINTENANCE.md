# 词典与接入位置

所有相对路径均从 [CoCX/zh](CoCX/zh) 开始。改译一处文本时，先判断它来自场景、通用系统短语，还是由界面代码按运行状态拼接。位置键和构建方式见 [README](README.md)。

- 系统词典、成就和术语：`CoCX/zh/lang/`、`CoCX/zh/terms.txt`。地点、地图和按钮的显示词表分别是 `geography.json`、`map.json` 和 `buttons.json`。人名通常保留原文。
- `geography.py` 按原版房间标题、通行条件和领奖条件生成地图图例与任务提示。地点菜单和探索地图的提示区分直达、继续探索和返营。主线、支线和公会日志分别在 `MainQuestJournal.asinc`、`SideQuestJournal.asinc` 和 `GuildJournal.asinc`。蜂巢、凤凰塔和河流地下城的下一步提示按当前楼层、同伴进度及关键物品生成。
- `discovery_text.common` 在两版中按实际颁发的 ID 显示「探窟学徒」和 xXx 11～15 的解锁记录，`checkAll(true)` 仍按原版 ID 统计。附加版另用 `discovery_text.apply` 对照 `SaveUpdater` 和 `Combat` 的判定条件，列出当前存档的成就缺项与图鉴进度。
- `geography.py` 从上游「寻敌Ⅰ」读取解锁等级，将 `CaveHunt.asinc` 接入诡秘洞窟。只有普通战后菜单能进入摧心招揽的敌人才参与抽取。拜物教众先设置原有子类型再创建敌人，招揽与进化仍由战后回调结算。
- `settings_ui.py` 处理设置选项及其保存，`ControlText.asinc` 让按键设置和游戏指南按玩家的实际绑定显示键名。`navigation.py` 的存档帮助区分播放器单档、游戏内栏位备份和网页启动器 JSON；旧档升级、覆盖警告和补选外观的文本在 `lang/saveupdate.json`。`player_ui.py` 和 `battle_ui.py` 处理玩家及战斗面板的动态文本。
- `lang/alerts.json` 收录游戏内错误说明。`Han.alertText` 按完整消息或最长的完整词前缀匹配，`alertKey` 处理紧接参数、对象名在前的异常。直接写入装备属性的报错按字段拆出装备栏、序号和属性。存读档报错用 `ss.` 加 `stateObjectName()` 的原值标出受影响的模块。原始信息和可用的调用栈仍保留，播放器自身的报错由播放器处理。
- `Han.requirement` 按原版条件对象显示特质、突变和种族阶位要求。可替代体质判定的属性按当前角色取值。特质效果和习得说明在 `lang/perk.json`，原版 `withBuffs` 自动列出的数值不必在正文中重复。
- `player_ui.py` 的 `_super_perks` 处理超级特质的分页、兑换和职业要求。生存、玄秘、魔法训练的阶位显示取自各自的 `PerkClass.value1`，预览和已学特质共用 `Han.trainingBonus`；英文特质名仍供游戏识别。
- `player_ui.py` 的 `_body_panel` 对照 `PlayerEvents` 和 `EventParser` 显示黏液渴求、哺乳和滞育状态。`_recovery_panel` 区分回合、短时和整小时三种自然恢复计算。`_jojo_descriptions` 区分调息、净化掌和悟道的腐化条件。
- `_ranked_descriptions` 按实际阶位和增益显示特质效果。属性、种族、装备和特质共用 `StatUtils.percentText`，避免把不足 1% 的加成截为 0。`lang/status.json` 按保存的状态 ID 查词；v3 的 `Dovakhiin` 和 `Distracted` 常量使用了彼此的 ID。
- 突变图鉴和注射菜单共用 `mutation_ui.py`、`MutationText.asinc`。`lang/mutation.json` 用 `MNAME:阶位` 收录 107 种可选突变的 408 条阶位说明。正文列出这一阶的总效果，属性加成按 `buffsForTier` 逐项显示。地狱犬火睾的原版函数只读当前阶位，预览按目标阶位换算。
- `release_notes.py` 按阅读顺序计算更新日志页码和翻页目的地，附加版另有可跳转的版本目录。正文由 `scenes/Changelog.json` 提供，单列为 05 组。
- `race_ui.py` 与 `RacePhrases.asinc` 负责种族评分、身体条件和阶位加成。两种列表布局使用同一套判定。仅附加版调整肤色、角、翼、皮肤纹样及摧心魔之脑的评分，具体条件见[附加修改清单](CoCX/EXTRAS.txt)。普通恶魔角的 `hornCount` 记录支数，高阶小恶魔角记录英寸数。字段用语在 `lang/raceui.json`。附加版的 `RacePreviewControls.asinc` 负责立绘切换，`RacePortrait.as` 只向模型渲染器提供部件和配色，不调用实际变身逻辑。
- `portrait_runtime.py` 按需加载内置图集，身体编辑器和种族预览复用同一套图层。新模型缺少高阶小恶魔整身图，显示 `fullbodyBg/imp` 时临时使用旧模型图组；深色主题只在该图层调整过暗的四肢阴影。
- `body_editor.py` 和 `BodyEditor.asinc` 负责身体编辑器右栏。`lang/bodyedit.json` 用部位类型和枚举 ID 区分同名选项，供身体编辑器、种族评分、化形和敌情详查共用。`appearance_text.py` 处理立绘旁的身体描述和剧情标签中的配色、外形与数量。
- `debug_ui.py` 与 `DebugDirectory.asinc` 负责测试场景、敌人战后事件和变异目录。`lang/debugui.json` 用 `title.对象名` 修正目录标题、`对象名.函数名` 区分 `SceneLib` 各入口、`tf.` 加内部标识区分同名变异。
- 两种场景目录共用 `debugui` 词表。找不到对象名时，按声明类查 `类名.成员名`。`lang/debugui-*.json` 分区维护子场景、字段和继承方法；同名键只能定义一次。链接和参数检查仍用原代码。补丁新增的公共显示函数须列入 `DISPLAY_HELPERS`，避免出现在可执行场景中。
- `navigation.py` 的 `_body_steps` 按单位设置显示尺寸改变量，`_trial_labels` 按原版回调区分人物名、招式名和实际对手。旧菜单的 `FightTheDummy` 生成牛头人，石像鬼手臂页的 `Human` 实际调用 `BatsWings`。
- `metamorph_ui.py` 处理变身叙述、化形预览、消耗和飞升时永久保留化形的条件。变异描述中的部位、主副配色和穿着分支在拼句时翻译。皮肤、翅膀和基因记忆沿用英文键，旧版写入的「皮肤」「大型蚁状」「小型蚁状」也能识别。
- `buildings.py` 与 `BuildingText.asinc` 按施工回调生成建筑和家具的材料、工时及疲劳提示，输出营地防御叙述。药园按地块的实际剩余时间列出成熟进度；渔场显示实际入库量。训练假人和寻人模式的说明也在这里。
- `services_ak.py`、`services_lz.py`、`services_s.py`、`farm_services.py` 处理同伴与农场服务的动态用语。
- `companion_events.py` 处理同伴日常和成长提示。`_curse_relief` 按虚弱、耗竭、受损三阶分别计算可解除的惩罚，固定值用点数，倍率用百分点。Urta 的腾跃攻击按实装的基础伤害倍率 ×2 显示。
- `calendar_ui.py` 处理节日文本中的人数和语法，`selfcare_ui.py` 处理特殊行动及其关键道具提示。
- 建角改动由 `CoCX/zh/creation.py` 接入，`OpeningChoices.asinc`、`OpeningSize.asinc`、`OpeningRules.asinc` 分管多选、尺寸与规则。天赋和出身描述沿用上游原文及 `p0.json` 译文。
- `HeritageText.asinc` 显示飞升与转生的选项说明。可转换的 15 项出身、53 项后裔及 8 项前世职业对应关系由 `creation.py` 直接从原版结算分支提取。
- 飞升稀有特质的说明在 `metamorph_ui.py`。预览传入目标阶位，购买结果读取已习得的 `PerkClass`。永久化形上限按重回飞升菜单时的 `genMemPatch` 计算，v3 在这里未计入扩展倍率。
- `measures.py` 为译文中的长度、重量和美制液量生成公制版本，`Han.as` 按当前设置选用。把数字和单位放在同一个译文片段里，避免同一句中英尺已经换算、英寸却仍照原样输出。动态长度在输出时换算；内部计算、条件和存档仍按原单位处理。纯版建角仍用英寸输入，附加版允许按公制输入，设置页文案由 `settings_ui.py` 区分。
- `item_display.py` 处理背包、提示框、附魔及调试页的道具生成器，`item_use.py`、`item_gear.py`、`item_shop.py` 分别处理消耗品与材料、装备和商店。物品词条在 `CoCX/zh/lang/item*.json`，物品 ID、存档字段不翻译。
- 旧版生成器的按钮名未必对应实际物品。`item_display.py` 的 `_spawn_pages` 沿 `inventory.takeItem` 的连续回调列出物品及顺序，直接入库的营地材料用库存增量。`item_shop.py` 处理整批卖出、Lumi 的金属片入库与退款，以及河心岛修炼秘籍共用的支脉名额。
- 五种典籍共用 `StudyText.asinc`。`lang/study.json` 以原版学习提示中的招式名为键，收录 77 条效果说明。属性门槛、习得标记、注魂前置和研读减轻诅咒的数值直接取自原版选项和结算代码。法师塔与 Dominika 的授课结果按习得标记查同一份招式名，避免把「武器充能」误写成「冲锋」。
- `item_use.py` 从每本魂技、飞剑秘籍的使用逻辑提取前置条件、习得标记和重读回复量。`item_gear.py` 用原版御剑与飞剑攻击的计算式显示待购飞剑的费用。
- `alchemy_ui.py` 显示试剂库存、提取损耗和配方不合的后果。`item_use.py` 从 `StatPillCrafting.PillRecipes` 读取六种属性丹的材料，有配方书时才显示对应配方。
- `RecoveryText.asinc` 显示食物、疗伤丹、回魂丹和奥术恢复剂的预计回复量。进食提示按饱腹度、过量进食阈值和战伤治疗上限计算。使用回魂丹与奥术恢复剂后的实际回复量取自原版结算。
- `HerbalText.asinc` 供药剂袋、战报和角色状态共用。用药前按不掷骰的属性均值估算，使用后读取实际回复量和状态计时。香水按小时结算，止痛药、兴奋剂和人参按战斗回合结算。
- `WeaponFitText.asinc` 显示持握条件和武器攻击系数，档位由 `item_gear.py` 从 `Weapon.attack` 读取。`GearRaceText.asinc` 按角色面板的种族阶位说明装备加成，区分护甲物防、盾牌格挡和攻击数值或百分比。
- `GearSetText.asinc` 从装备栏读取套装件数，从实际状态和特质读取生效信息。装备通用说明与固定项链说明共用这套文本。
- `AetherText.asinc` 显示以太双子的喂食、进化与变形说明。`item_gear.py` 从原版的进化条件、喂食对象和变形回调生成所需清单及形态数值。
- `item_gear.py` 从进战时的装填逻辑提取固定弹量，`AmmoText.asinc` 用它生成装备说明和战斗按钮提示。容量随库存或角色状态变化的武器单独标注。
- `melee_ui.py` 和 `ranged_ui.py` 分别从 `Combat.basemeleeattacks`、`Combat.fireBow` 提取攻击次数的计算式。`MeleeText.asinc` 和 `RangeText.asinc` 只在局部变量中预估次数，不执行攻击或消耗资源。
- 玩家近战战报按 `lang/combat.json` 的整句翻译，`enemy_text.py` 单独处理敌方出招和防御结果。`lang/status.json` 中驯兽、公会委托和资源点的括注与原版状态值的顺序对应。
- `KitsuneText.asinc` 共用于幽林与营地神社、狐珠、秘宝珠、红宝石晶体和沙漠莓的增尾说明。烬狐的种族名用 Kitsumori，旧的部位和存档标识仍用 Kitshoo。
- `cultivation_ui.py` 从原版提取悟道和练武的层级门槛与进度公式。`CultivationText.asinc` 共用于本体修炼和分身任务，分别列出 8 小时的进度范围和每小时的进度。`navigation.py` 的 `_soul_training` 负责炼魂件数、上限和灵魂修复。悬停提示不进行随机抽取，也不结算修炼。
- `navigation.py` 的 `_pocket_watch` 从各项合并回调提取要替换的特质和返还点数，只列出角色已拥有的特质。`source.py` 处理元素契约的升阶上限：普通元素阶位表的索引 1 对应 0 阶，升阶判定通过后索引加 1。
- `navigation.py` 的 `_fusion_menu` 从融合特技的元素表读取招式名，用史诗元素的阶位预览形态与解锁条件。黄道灌注的两种伤害加成按当前腐化值显示。
- `lang/usehint.json` 按物品 ID 收录 397 条用途说明：315 种消耗品、81 种材料与杂物、调试魔杖。仅查说明时去掉旧 ID 末尾的空格。3 种元素宝珠、4 种魂晶和 2 种身高点心由 `item_use.py` 按特质、回复量和单位设置生成说明。
- `KeyItemHelp.asinc` 负责关键物品链接和当前数量、进度、改装级别。`lang/keyhint.json` 按原始物品名收录 353 条中文说明，依据 v3 获取、制作、使用和交付逻辑整理；`lang/keyname.json` 单独处理与装备同名的零件等显示名。两份词表都可用 `repack` 更新。
- 战斗「查看」和调试模式的敌情详查共用 `CoCX/zh/MonsterReport.asinc`。身体部位、底层和外层、主色和副色与编辑器用词一致，也会列出敌人的远程武器。图像键和类名保留原文。
- `battle_ui.py` 在原版处理完目标抗性后翻译伤害预览，区分每段和合计伤害。消耗说明在 `costDescription` 筛选完资源后生成，按血法师、最后手段、血修、灵质精华等条件区分扣除的资源。四项可升阶魂技的说明列出已用次数和升阶境界。
- 战后提示先于奖励发放。`battle_ui.py` 的 `_awards` 从 `Combat.awardPlayer` 读取宝石与经验上限，按本次可入账的数值显示。`enemy_text.py` 处理免疫提示和部分首领战报，用受击前后的生命值之差区分实际损失与招式面板伤害。
- 汲血疗伤和汲血回魔的按钮在 `lang/combat.json` 中按层数命名。`battle_ui.py` 用各按钮传给技能的层数显示基础回复量。强力攻击和强力射击的怒气消耗上限都取决于「强力攻击（Su）」和「风暴冥想」；「强力射击（Su）」影响伤害倍率。
- `battle_ui.py` 的 `_focus_hints` 和 `_physical_cost_hints` 区分按钮门槛与实际消耗；`companion_combat.py` 在战斗译文接入后补上队友行动、助战伤害和驯兽名册。v3 可手动指挥 1～18 号驯兽。自动先攻读取 1～20 号中最靠前的主力；后备不出击。
- 战斗中 `Han.enemy` 优先使用敌人所属场景的译名。写入驯兽名册后只剩英文短名，需在 `lang/monsters.json` 提供通用译名。若不同敌人共用短名，保留场景里的细分称呼，给名册用不含形态推断的通称。
- `battle_ui.py` 按回调区分同名擒抱和纠缠招式，敌情面板按状态来源显示各类束缚、流血和中毒。常用栏保留原技能 ID。
- `TacticText.asinc` 处理防御、盾击、狂暴、钻魂锥和飞行提示。`battle_ui.py` 只为回合开始时先检查归零、否则减 1 的冷却计时器显示预计剩余回合。`ImpactText.asinc` 按突变和对手状态显示物理特技的眩晕条件。
- `CombatFormText.asinc` 供战斗菜单和开战选项共用。战士之怒、战狼形态、阿修罗形态与鬼族暴走的数值预览取自原版发动函数中的计算段，自动施放另按 `applyAutocast2` 的门槛与扣费逻辑说明。技能的收藏键和回调参数仍用英文。
- `GadgetText.asinc` 处理投掷物、机甲武器与战士怒吼提示，按已有升级、敌方特质和本回合的装置使用记录选择文本。`battle_ui.py` 中的灵能治疗与心灵技能分开显示剩余耐力门槛及实际消耗的资源。
- `CoCX/zh/SceneConditions.asinc` 处理原版解析器无法识别的特定文案条件，`CoCX/zh/winions.py` 负责仆从名称、分组、资源消耗与升阶提示。
- 剧情按源码文件隔离：例如 `classes/classes/Scenes/Areas/Lake.as` 对应 `CoCX/zh/scenes/Areas/Lake.json`。Tel'Adre 四家商铺的 XML 叙事在 `CoCX/zh/scenes/XML/teladreshops.json`。
- 原文区分大小写，去掉首尾空白并把连续空白归为一个空格。中文保留变量、条件、标签、段落和实际数值。显示时按文件查词，程序标识、物品键与分支判断仍用原文。
- `Han.usesChineseTags` 让正文和悬停说明中的独立标签（如 `[weapon]`）也使用中文。`scenes.py` 在文本拼接前处理带下标、取模或条件表达式的身体描述。`metamorph_ui.py` 在更换皮毛或鳞片之前取旧色，在输出时读新色。

## 附加版的阅读配色

- `reading.py` 从 NPC 类名、`EnemyList.ENEMIES` 的显示名、目的地按钮及 `monsters`、`geography`、`keyhint`、`keyname` 词表生成 `reading.dat`。增补别称、无名角色、菜单外的地点或无实物的任务道具分别改 `NAMES`、`ROLES`、`PLACES`、`GOODS`；空格写成 `_`，同色的名字用 `=` 连接。改动索引或渲染代码需重新 `build` 附加版。
- `geography.PLACE_BUTTONS` 只收录旅行时要改名的按钮，例如 Marae 在地点菜单显示为「湖心岛」。`reading._travel_titles` 从处理后的 `Camp.places` 和分页菜单读取各分支的目的地，另取 `Exploration.btnExplore*` 和河心岛地下城入口的场景键。`Reading.as` 用按钮实际显示的译名匹配正文与提示框，不需要在 `PLACES` 重抄。翻页、返回、切换布局和拜访「鸡身女妖」不作为地名。
- `Reading.as` 在主文本和提示框显示前匹配最长名称，另读当前玩家、可命名角色和敌人的名字。成对引号可跨行内标签和多次拼接的剧情片段，不追踪说话人。两种状态栏按侧栏自己的底色选色。原有颜色标签和一般链接不重排，背包装备链接只修饰可见名称。
- `CoCButton.itemIcon` 和 `ButtonData.forItem` 保留物品绑定的图标 ID，按钮附带价格、附魔或数量也能取色。战斗背包和制作菜单也借用 `I_` 图标，不能仅凭前缀把操作当成道具。无物品绑定的按钮只匹配整名（可带数量）。字形在原来的字号适配前应用。
- `ItemType` 登记物品时先排队，等子类构造和动态命名完成后再收录显示名。背包链接按原事件参数关联物品，正文按名称匹配。`ItemInk.as` 从 `item.iconId` 和 `IconLib.getBitmap` 取得实际图标，按色相聚合主体像素，降低轮廓、阴影和高光权重。深浅两色按位图缓存，不改图集。v3 的 `res/icons.xml` 中部分装备没有独立图标，会沿用类别图标或灰色问号箱。

## 更新 README 中的进度

`scan` 和 `build` 都在输出目录生成统计。系统词典条目数取 `lang/*.json` 各表非空译文数之和；场景按 `scene-coverage.csv` 的阶段分组，汇总「场景专译命中」和「命中英文词数」，只统计有命中的文件。03 是探索与任务，04 是角色与日常，05 是更新日志。

词典中以 `@v3:` 开头、值为 JSON `null` 的位置表示保留原文。`scenes.read_table` 仍解析坐标并检查重复，再过滤空位。这样不会产生空白正文、空按钮或无效提示，也不会增加 `minimum.json` 的保底数量。`summary.json` 的「预留空位」按位置键统计，不另加到候选总数里。空字符串不是空位。

未启用的 JojoyScene、Preggocolypse 和 MonsterSummons 译稿单独放在 [workstats/drafts](workstats/drafts)，以含路径的 v3 位置键定位。它们不随游戏加载，也不计入进度。若上游启用这些脚本，先比对新的原文和调用点，再把仍适用的条目移入对应场景或系统词典。

全项目词典命中率按 `summary.json` 中当前原文的命中数除以命中与待审之和，分子、分母分别扣除 05 组的命中数和候选数。

拆分 `review.csv` 时，先排除 05 组和预留位置，再单列 `JojoyScene.as`、`Preggocolypse.as`、`AbstractSummonMonster.as` 及 `MonsterSummons/` 下的条目。其余候选用规范化原文精确匹配 `lang/*.json` 所有不同于原文的非空译项，每个候选只计一次。对照实际输出时还要看 `Han.scene`、`Han.tr` 的调用范围和组句顺序，尤其是变量两侧的空格、条件分隔符以及数字标签的编号。

[系统文本分组统计](CoCX/zh/coverage.csv)只汇总 01、02 组，重复原文归入表中最靠前的分组，在该组任一出处查到译文即计为命中。此表跨文件去重，不能与场景报告相加。发布时将新生成的 `coverage.csv` 和构建目录内的 `CoCX/zh/minimum.json` 更新回仓库。
