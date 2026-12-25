# PAGE_ROADMAP

## 2026-12-25 Full Metal Kaiju Hunters GAME_HUB（`/full-metal-kaiju-hunters/`）

- 承载与决策：主力老站游戏分区优先模式，独立站 NO GO（Trends 0.027x），老站 `monstersurvivors.plus` 题材强相关（承接 Roblox Kaiju/Mechs 受众，且与兄弟专区 `/full-metal-kaiju-hunters-2/` 严格区分 Place `4863916053` v1.2b 与 Place `822864576` Alpha）且满足 5 个以上独立合格意图，建 `GAME_HUB`（6 内容页 + 2 专区信任页 = 8 页，零第三方依赖生成源 `scripts/build_fmkh1_hub.py --as-of-updated --self-test --sync-shared --sync-manifest` + `data/full-metal-kaiju-hunters-{pages,codes,jaegers,media-manifest}.json`）。
- 视觉与主题：Shatterdome Hangar Forge（暖工业钢纸亮底 `#f4f1ea` + 深锻钢通栏 Hero/顶栏/页脚 `#131820` + 电弧橙 `#c2410c`），跨骑地平线 4 阶段进阶带 + 非均等指挥台双栏，彻底区隔于同站暗黑海军蓝 `/full-metal-kaiju-hunters-2/`、暗黑紫金 `/kaiju-omega/` 与 `/kaiju-alpha/`；40 张核验素材（5 官方画廊/图标 + 25 台 Jaeger 真实游戏内图标 + 10 实机截帧）全部入库 `data/full-metal-kaiju-hunters-media-manifest.json`。
- 验收与上线：本机 Codex 独立只读交叉复审 R6 终局签核 `PASS`（`_private/full-metal-kaiju-hunters/codex-signoff-r6.md`，B01–B04 与 A01–A05 9/9 清零）；首发提交 `36a385c`（`5f520fc..36a385c`）推送 `origin/main` 后线上 64 位全量验收 `10/10` PASS（`8/10` 可索引页与 `9/9` 关键静态资源原始响应 64 位 SHA-256 逐字节一致，`2/10` 含邮箱页经 CF 邮箱混淆可逆解码还原 64 位逐字节一致；`2/2` 真实 404、`5/5` 隔离路径、`sitemap.xml` 与 `/ads.txt` 均通过，见 `_private/full-metal-kaiju-hunters/live-verify-final.json`）。
- 版本哨兵分流：FMKH 1 节奏判定为 `NORMAL`（`2026-10` Place 更新、`2026-12-14` Universe 更新，主力开发现集中于 FMKH 2 Alpha），按 04 §5 / 05 §2.9.1 默认暂缓不建哨兵；留待上线第 21–28 天 GSC 复盘或作者重启初代大更时启用（候选源：`games.roblox.com/v1/games?universeIds=1654971928`）。
- 复查触发：2027-01-01（Codes `review_by`）；上线后第 21–28 天（2027-01-15～01-22）GSC 复盘。

| 日期 | 独立 URL | 做了什么 | 格式/增量 | 核对结果（03 §5） | 交付状态 | 下次触发 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | `/full-metal-kaiju-hunters/` | 建 FMKH 1 专区首页（工业风暴通栏 Hero + 4 阶段实机路线带 + 非均等指挥台 + FMKH 1 vs 2 对照表 + 6 题 FAQ） | F9 hub / C+B+E | 内容自查 PASS｜F9｜首屏含状态/CTA/4 阶段入口/核心任务卡与实时数据预览｜C+B+E｜FMKH1-01~15｜40 现役素材清单校验 0 BLOCK / 0 WARN｜content_gate 0 BLOCK + image_audit 1440/390 0 findings｜Codex R6 签核 PASS｜线上原始 64 位逐字节一致（`36a385c`）；广告填充 NOT_CHECKED | PUBLISHED | 2027-01-01 |
| 2026-12-25 | `/full-metal-kaiju-hunters/tier-list/` | 建 25 台 Jaeger 社区综合 S+ 至 D 强度排行、首屏速查表、分阶段选机表与补丁变更 | F3 tier / C+B+E | 内容自查 PASS｜F3｜首屏速查表 + 25 机甲 S+–D 网格与社区综合口径前置｜C+B+E｜FMKH1-13,14,15｜25 机甲图标 + 2 战斗帧｜content_gate 0 BLOCK + image_audit 0 findings｜线上原始 64 位逐字节一致（`36a385c`） | PUBLISHED | 机甲平衡补丁 |
| 2026-12-25 | `/full-metal-kaiju-hunters/jaegers/` | 建全量 25 台 Jaeger 可搜索（含武器检索）/按 Source/Power/Tier 筛选与深链图鉴库 + 25 张详情卡 | F4 database / C+B | 内容自查 PASS｜F4｜首屏筛选栏/Tier 芯片/25 行带实机头像表｜C+B｜FMKH1-09,11,14,15｜25 图标 + 1 Store 帧｜Playwright T1–T8 交互回归（武器检索/深链/隐藏锚点解锁/Reset）PASS｜线上原始 64 位逐字节一致（`36a385c`） | PUBLISHED | 新机甲实装 |
| 2026-12-25 | `/full-metal-kaiju-hunters/materials-and-research-lab/` | 建 13 种打造材料最优掉落路线、Black Market Synthesis/Dig 避坑、Ragnarok 完整配方与 Fusion Payload 开关指南 | F5 location / C+B+E | 内容自查 PASS｜F5｜首屏直接路线 + Obsidian Fury 实机图 + 13 材料总表 + Ragnarok 精确配方｜C+B+E｜FMKH1-10~13｜3 实机 UI/Boss 帧｜content_gate 0 BLOCK + image_audit 0 findings｜线上原始 64 位逐字节一致（`36a385c`） | PUBLISHED | 掉落或新配方更新 |
| 2026-12-25 | `/full-metal-kaiju-hunters/codes/` | 建 FMKH 1 双时钟动态 Codes 页（截至 2026-12-25 诚实 0 活跃码 + 跨游戏假码警示 + 刷币/DNA 替代） | F1 codes / C+E | 内容自查 PASS｜F1｜首屏动态码表与诚实 0 码结论｜C+E｜FMKH1-04,08,10｜1 大厅 UI 帧｜hub.js 剪贴板失败兜底静态校验 PASS（OS 剪贴板写入 NOT_CHECKED）｜线上原始 64 位逐字节一致（`36a385c`） | PUBLISHED | 2027-01-01 (`review_by`) |
| 2026-12-25 | `/full-metal-kaiju-hunters/controls-and-beginner-guide/` | 建前 30 分钟路线（Romeo Blue→Cherno Alpha）、34/100 DNA 升级、PC/Mobile 按键格挡、Prestige 与 8 官方徽章（7 Boss + 1 Prologue） | F8 beginner / B+E | 内容自查 PASS｜F8｜首屏 6 步清单 + DNA/Prestige 实机图 + 8 官方徽章表｜B+E｜FMKH1-05,08,09｜3 实机 UI/战斗帧｜content_gate 0 BLOCK + image_audit 0 findings｜线上原始 64 位逐字节一致（`36a385c`） | PUBLISHED | 按键或新 Boss 徽章 |
| 2026-12-25 | `/full-metal-kaiju-hunters/about/` | 建专区独立 About 信任页（0 AdSense，含官方核验方法与 FMKH 1/2 实体边界） | other / 信任页 | 内容自查 PASS｜plain 信任页｜0 AdSense（check_ads 97/15 PASS & check_integrations 117 页 PASS）｜image_audit 0 findings｜线上原始 64 位逐字节一致（`36a385c`） | PUBLISHED | 架构变更 |
| 2026-12-25 | `/full-metal-kaiju-hunters/contact/` | 建专区独立 Contact 信任页（0 AdSense，统一 `contact@monstersurvivors.plus`） | other / 信任页 | 内容自查 PASS｜plain 信任页｜0 AdSense（check_ads & check_integrations PASS）｜image_audit 0 findings｜线上经 CF 邮箱混淆可逆解码还原 64 位逐字节一致（`36a385c`） | PUBLISHED | 联系方式变更 |

## 2026-12-24 Full Metal Kaiju Hunters 2 GAME_HUB（`/full-metal-kaiju-hunters-2/`）

- 承载与决策：主力老站游戏分区优先模式，独立站 NO GO（Trends 0.012），老站 `monstersurvivors.plus` 题材强相关（承接 Roblox Kaiju/Mechs 受众）且满足 6 个独立合格意图，建 `GAME_HUB`（6 内容页 + 2 专区信任页 = 8 页，零第三方依赖生成源 `scripts/build_fmkh2_hub.py --as-of-updated --self-test --sync-shared` + `data/full-metal-kaiju-hunters-2-*.json`）。
- 视觉与主题：Shatterdome Tactical Steel & Caution Yellow（深海军钢蓝 `#070f18` + 警戒黄 `#facc15` + 雷达冰青 `#38bdf8` + 夜视绿 Striker Eureka 主视觉），与同站 `/kaiju-omega/`、`/kaiju-alpha/` 视觉与版式彻底区隔；27 张核验素材（4 官方图 + 12 机甲图标 + 11 实机截帧）全部入库 `data/full-metal-kaiju-hunters-2-media-manifest.json`。
- 验收与上线：本机 Codex 独立只读交叉复审 R3 终局签核 `PASS_WITH_ADVISORIES`（`_private/full-metal-kaiju-hunters-2/codex-signoff-r3.md`，全部 Blocker 清零）；首发提交 `3b505c0` 推送 `origin/main` 后线上 64 位全量验收 `10/10` PASS（`8/10` 可索引页与 `9/9` 静态资源原始 64 位 SHA-256 逐字节一致，`2/10` 含邮箱页经 CF 邮箱混淆解码还原逐字节一致；`2/2` 真实 404、`5/5` 隔离路径与 `/ads.txt` 均通过，见 `_private/full-metal-kaiju-hunters-2/live-verify-final.json`）。
- 版本哨兵：已直建 `DETECT_ONLY` 哨兵 `fmkh2-universe-meta`（Roblox Games API `universeIds=342897443` 稳定字段 `name/description/updated/rootPlaceId`，写入 `config/sentinel.json`）。
- 复查触发：2026-12-31（Codes `review_by` 与 H 层 7 天在线复查）；上线后第 21–28 天（2027-01-14～01-21）GSC 复盘。

| 日期 | 独立 URL | 做了什么 | 格式/增量 | 核对结果（03 §5） | 交付状态 | 下次触发 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/` | 建 FMKH 2 专区首页（破盒通栏 Hero + 6 机甲直选条 + 非均等指挥台 + 6 题 FAQ） | F9 hub / C+B+E | 内容自查 PASS｜F9｜首屏含状态/指标/CTA/6 机甲直选条｜C+B+E｜FMKH-01~15｜27 现役素材清单校验 0 BLOCK｜content_gate 0 BLOCK + image_audit 1440/390 0 findings｜Codex R3 签核 PASS_WITH_ADVISORIES｜线上原始 64 位逐字节一致（`3b505c0`）；广告填充 NOT_CHECKED | PUBLISHED | 2026-12-31 / 哨兵触发 |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/tier-list/` | 建 12 台 Jaeger 社区综合 S–C 强度排行与按目标推荐表 | F3 tier / C+B+E | 内容自查 PASS｜F3｜首屏 12 机甲 S–C 网格与社区综合口径前置｜C+B+E｜FMKH-13,15｜12 机甲实机图标 + 2 战斗帧｜content_gate 0 BLOCK + image_audit 0 findings｜线上原始 64 位逐字节一致（`3b505c0`） | PUBLISHED | 机甲平衡补丁 |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/jaegers/` | 建全量 12 台 Jaeger 可筛选/搜索（含武器检索）/深链图鉴库与 12 张详情卡 | F4 database / C+B | 内容自查 PASS｜F4｜首屏筛选芯片/搜索栏/12 行带头像表｜C+B｜FMKH-09,13｜12 图标 + 1 Supply 帧｜content_gate 0 BLOCK + image_audit 0 findings + Playwright T1–T4 交互回归（含武器检索与隐藏锚点解锁）PASS｜线上原始 64 位逐字节一致（`3b505c0`） | PUBLISHED | 新机甲实装 |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/codes/` | 建 FMKH 2 双时钟动态 Codes 追踪页（截至 2026-12-24 诚实 0 活跃码 + 刷币替代） | F1 codes / C+E | 内容自查 PASS｜F1｜首屏动态码表与诚实 0 码结论｜C+E｜FMKH-05,07,10｜2 实机 UI 帧｜content_gate 0 BLOCK + image_audit 0 findings｜hub.js 剪贴板失败兜底静态/模拟 PASS（OS 剪贴板写入 NOT_CHECKED）｜线上原始 64 位逐字节一致（`3b505c0`） | PUBLISHED | 2026-12-31 (`review_by`) |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/contracts-and-mythics/` | 建 Contracts、Garrison Mythic 副驾招募（2,500 Credits / 50 Tickets）与 8 被动及 Hard Duel 刷钱指南 | F5 location / B+C+E | 内容自查 PASS｜F5｜首屏直接路线 + Garrison Mythic 实机截帧｜B+C+E｜FMKH-06~08,10｜3 实机 UI 帧｜content_gate 0 BLOCK + image_audit 0 findings｜线上原始 64 位逐字节一致（`3b505c0`） | PUBLISHED | 经济/副驾补丁 |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/controls-and-beginner-guide/` | 建 PC/Mobile 实机键位、5 部位断肢 HUD、48 点 Mastery 8 属性与 Leatherback EMP/Otachi Boss 对策 | F8 beginner / B+E | 内容自查 PASS｜F8｜首屏前 30 分钟摘要与 6 步清单｜B+E｜FMKH-11,12,14｜5 实机 HUD/Boss 帧｜content_gate 0 BLOCK（1 Advisory WARN：清单位于首个 H2 下方以保手机 844px 首屏）+ image_audit 0 findings｜线上原始 64 位逐字节一致（`3b505c0`） | PUBLISHED | 按键或新 Boss 补丁 |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/about/` | 建专区独立 About 信任页（无广告，含核验方法与跨游戏实体边界） | other / 信任页 | 内容自查 PASS｜plain 信任页｜0 AdSense（check_integrations 108 页 PASS）｜image_audit 0 findings｜线上原始 64 位逐字节一致（`3b505c0`） | PUBLISHED | 架构变更 |
| 2026-12-24 | `/full-metal-kaiju-hunters-2/contact/` | 建专区独立 Contact 信任页（无广告，统一 `contact@monstersurvivors.plus`） | other / 信任页 | 内容自查 PASS｜plain 信任页｜0 AdSense（check_integrations 108 页 PASS）｜image_audit 0 findings｜线上经 CF 邮箱混淆可逆解码还原 64 位逐字节一致（`3b505c0`） | PUBLISHED | 联系方式变更 |

## 2026-10-29 月度复盘

- 本轮5内容页：best-weapons、tier-list、best-gear-set、guides版本事实纠正；knight实体区分与无证数值撤下；推荐页首屏加强武器排序入口。详情及逐页03自查见 TRAFFIC_REVIEW_2026-10.md。标题/H1/URL保持；Knight description/Schema按00 §5A事实纠错例外处理。
- 73HTML首次盘点、站外施工前基线及Git副本；同client修正日文两页加载路径，依SOP排除信任页/404广告。唯一期望config/integrations.json及检测器入Git；22反例测试通过；全部HTML静态扫描及带授权说明的基线比较通过。手写HTML即生成源，无构建器。Privacy补Cloudflare；_worker.js隔离内部材料。
- 当前28日620点击/7921展示，对比前28日-26.8%/-27.9%；日文最强是主要跌点。2026-11-29复查日文、Knight错实体曝光和榜单主页面份额。
- 验收：73HTML静态/基线及22反例通过，Chrome 1440/390共24次渲染无JS异常/横向溢出、手机菜单通过。PUBLISHED：b6c9533批次已推送并核对五内容页新版、日文加载器、信任页无广告、Privacy、内部材料及随机404、ads.txt与sitemap（含原生XML浏览器显示）。远端CI/分支保护/部署依赖未设置，后台与真实填充NOT_CHECKED。PowerShell入口受机器执行策略限制，等效Python门禁命令已逐条执行通过；完整证据见TRAFFIC_REVIEW_2026-10.md及站外review-2026-10目录。

更新时间：2026-09-29

## 已创建页面

| 页面 | 状态 | 目标搜索意图 | 集成情况 |
| --- | --- | --- | --- |
| `/jp/guides/saikyou/` | PUBLISHED | `モンスター サバイバー 最強`、`モンスター サバイバル 最強`、`モンバサ 最強`、最强武器/英雄/装備/Build | 已加入 sitemap、canonical 列表；日文攻略页提供入口；2026-09-21 复核并保护现有 TDK/H1 |
| `/jp/codes/` | PUBLISHED | `モンスター サバイバル コード`、`モンスター サバイバル ギフト コード` | 已加入 sitemap、canonical 列表；日文攻略页提供入口；无可核实代码时继续显示透明状态 |
| `/resources/` | PUBLISHED | `monster survivors resources`；Gilded Cores、Pandora's Box、Gear、Upgrade Materials、Resource Farming | 已加入 sitemap、canonical 列表；`/guides/` 提供资源 Hub 入口；各专题页保留独立搜索意图 |

## 站内集成

- `/jp/guides/kouryaku.html` 已增加「最強ビルド」和「ギフトコード」导航及首屏入口。
- `/jp/guides/kouryaku.html` 的 title、description、JSON-LD、H1 和首段已补充「モンスターサバイバーズ攻略」「モンスターサバイバル攻略」及「初心者向け」搜索意图，不再只依赖 meta keywords。
- 新增 `/resources/` 资源 Hub，统一连接 Gilded Cores、Pandora's Box、Gear、Upgrade Materials、Resource Farming 和完整 Build；页面不发布未经当前 App 屏幕确认的固定价格、掉落量或活动规则。
- `/guides/index.html` 已增加资源 Hub 的上下文入口，避免把资源决策重复塞入某一个专题页。
- 日文新页面使用日文正文；新增页面均使用相对站内链接、独立 canonical，并保留站点 GA 与广告脚本。
- 代码页不发布未经官方出典确认的代码；页面当前显示无可验证的有效代码。

## 已优化页面

| 页面 | 状态 | 本次优化 | 验证范围 |
| --- | --- | --- | --- |
| `/jp/guides/kouryaku` | PUBLISHED | 重写日文搜索变体对应的 Title、Description、JSON-LD、H1 和首段，强化武器、ヒーロー、ビルド、初心者向け意图 | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和平台边界 |
| `/guides/weapon-combos` | PUBLISHED | 将页面主旨收敛为 weapon combinations、synergy、upgrade path 和 replacement rules；降低与 best weapons、tier list 的标题和首屏重叠，并补充 Weapons Tier List、First Weapon 分流入口 | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；组合内容作为站内策略建议表达 |
| `/guides/best-starting-weapons/` | PUBLISHED | 将页面 Title、Description、JSON-LD、FAQ 和首屏主旨收敛为 first weapon、new account、what to pick first 和 beginner weapon choice；FAQ 增加到 Best Weapons by Role 与 Weapon Tier List 的明确分流 | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；具体首选属于站内策略建议 |
| `/guides/best-weapons` | PUBLISHED | 作为 `monster survivors best weapons` 主页面，承接 by role、crowd clear、boss damage；将 S–C 排名意图分流到 Weapon Tier List，并保留 first weapon 与 combos 入口 | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；推荐结论属于站内策略建议 |
| `/tier-list/` | PUBLISHED | 作为 Tier List Hub 承接通用 tier list、build、hero 和 stat 入口；将英雄排名与 `best hero` 导向 `/tier-list/heroes`，并将武器 S–C 与 `best weapons tier list` 导向 `/tier-list/weapons` | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；各榜单属于站内编辑框架 |
| `/tier-list/heroes` | PUBLISHED | 作为 `monster survivors best hero` 主页面，承接英雄排名、强度、Tier 和 App hero-card 比较；将新账号首次解锁问题分流到 `/guides/best-hero`，完整构筑分流到 `/best-builds/` | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；具体排名属于站内编辑框架 |
| `/guides/best-hero` | PUBLISHED | 保持为首次解锁和新账号选择页，并明确其 Browser Game 版本边界；App 英雄排名导向 `/tier-list/heroes`，完整英雄构筑导向 `/best-builds/` | 2026-08-24，页面事实和版本边界以现有正文为准；首次解锁建议属于站内策略建议 |
| `/guides/` | PUBLISHED | 作为 `monster survivors guide` 的英文总入口；导航到 Beginner、Build、Weapon、Hero、Gear、Upgrade 和版本专题，不复制子页面全文 | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；页面为站内导航和策略入口 |
| `/guides/beginner-guide` | PUBLISHED | 收窄到 first run、new account、starter loadout 和 early resource decisions；明确分流到总攻略入口与 Upgrade Priority | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；具体路线属于站内策略建议 |
| `/best-builds/` | PUBLISHED | 作为完整 Build 主页面，承接英雄、武器、装备、技能和地图目标的组合；将具体装备组合分流到 `/guides/best-gear-set`，升级顺序分流到 `/guides/upgrades`，Core 奖励与花费分流到 `/guides/gilded-cores/` | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；具体构筑属于站内策略建议 |
| `/guides/best-gear-set` | PUBLISHED | 专注 `monster survivors best gear set`、装备组合、Build Goal、keeper 判断和强化替换；不承担完整英雄/武器/技能 Build | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；具体装备建议属于站内策略建议 |
| `/guides/gilded-cores/` | PUBLISHED | 作为 `gilded cores monster survivors` 专属目标页；2026-09-21 增加“无已验证固定免费周期”的直接答案、Death Trials 线索边界、三步游戏内核验、冲突社区证据及去重来源区 | 官方 Google Play 2026-09-08 更新说明未公开掉落表；2026-05/07 社区报告对 10/20/50 关间隔相互冲突，不能写成固定事实 |
| `/tier-list/weapons` | PUBLISHED | 独立承接 `best weapons tier list`、weapon tier list、S–C ranking 和排序标准；使用 wave control、boss pressure、scaling、safety、investment value 框架，避免复制 Best Weapons by Role 正文 | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；S–C 排名是编辑框架，不是官方 VOODOO 排名 |
| `/guides/upgrades` | PUBLISHED | 将页面 Title、H1、Description、JSON-LD 和首屏主旨收敛为 upgrade priority、resource allocation、Gilded Cores 和 what to upgrade first；通过 Beginner Guide 入口承接新账号，再将 Build/Gear 入口作为次级资源决策 | 2026-08-24，官方 Google Play 页面确认 App 名称、开发者和 Android/Windows 平台边界；具体升级顺序属于站内策略建议 |
| `/versions/` | PUBLISHED | 扩展为 Updates & Versions 页面；2026-09-21 增加 2026-09-08 官方更新记录，并同步核心指南中的版本说明，继续承担 App vs Browser 分流 | 官方 Google Play 列表显示 2026-09-08 更新，What&rsquo;s new 仍仅写 Improvements and bug fixes；未公开逐条武器、英雄、装备、关卡或奖励变更 |
| `/faq/why-monster-survivors-keeps-changing/` | PUBLISHED | 将“Versions”入口明确改为 “Versions & Updates”，直达更新记录，帮助玩家在 App 变化后先核对来源和版本 | 2026-08-25，内部链接与页面 JSON-LD 日期同步 |
| `/play/` | PUBLISHED | 承接 `monster survivors freezenova`，将 Title、H1、Description、OG/Twitter 和首屏文案统一为 FreezeNova 浏览器游戏入口，并保持与 VOODOO App 指南的版本边界 | 2026-08-24，官方 Google Play 页面确认 VOODOO App 的名称、开发者和 Android/Windows 平台边界；浏览器版内容以站内实际嵌入页面为准 |
| `/faq/how-to-play-unblocked` | PUBLISHED | 承接 unblocked 相关问题，补充 FreezeNova 与 no-download、允许访问、fullscreen、local saves、loading 的摘要和首屏表达；保留不提供绕过网络规则的安全边界 | 2026-08-24，FAQ 与内部链接静态检查；访问限制说明属于站点安全与合规文案 |
| `/weapons-database/holy-cross/` | PUBLISHED | 承接 `holy cross sword`，强化 Holy Cross → Holy Sword 的实体词、evolution、build priorities、crowd clear、boss damage，并增加 Best Weapons、Weapon Tier List、Combos 和 Builds 分流 | 2026-08-25，官方 Google Play 确认 App/VOODOO/平台边界；独立攻略页交叉支持旋转覆盖与 Short Sword + Holy Cross 路线；配方和伤害需游戏内复核 |
| `/weapons-database/monster-survivors-voodoo-weapons-guide.html` | PUBLISHED | 承接 `monster survivors voodoo`，扩展为 VOODOO-listed App 的 weapon overview、实体武器目录、evolution routes、build 和 damage roles；不新建批量武器页 | 2026-08-25，官方 Google Play 确认开发者/平台和 App 的角色成长、Boss 战；官方未提供完整武器配方或伤害表，页面已披露限制 |

## 下一步

`NONE - MONITOR MS-2026-09-29-01 AFTER A COMPLETE 28-DAY WINDOW`

## 2026-09-29 成熟站月度 SEO Audit 范围与唯一队列

### 数据范围

- 模式：`ANALYZE_AND_IMPLEMENT`；`WINDOW_MODE=ROLLING_28D`；`REVIEW_DEPTH=OPERATING_REVIEW`。
- GSC Property：`sc-domain:monstersurvivors.plus`，权限 `siteFullUser`；请求 `dataState=final`，本轮已确认的最新完整日为 2026-09-26（PT 日口径）。
- 当前窗口：2026-08-30—2026-09-26；对比窗口：2026-08-02—2026-08-29；长期背景：2026-04-01—2026-09-26 日汇总。
- 日汇总为站点总趋势口径；Page 对比返回 63 个当前/历史 URL 联合行；Query + Page 完整导出当前 322 行、对比 403 行，均未截断。
- Query + Page 当前窗口含 189 个可见查询/33 个原始页面 URL，对比窗口含 215 个可见查询/38 个原始页面 URL；未发现需要合并的 URL 变体，规范化前后计数不变。
- 原始导出：`D:\Codex\GSC数据\monstersurvivors.plus\2026-09-29-query-page-current28-final.csv` 与 `2026-09-29-query-page-previous28-final.csv`。Query 视图受匿名/低量过滤影响，不与日汇总相加；无 24 小时数据。

### 月度判断

- 健康状态：`Watch`。日汇总从 2,151 点击/21,523 展示变为 973/12,424（点击 -54.8%，展示 -42.3%，CTR 9.99% → 7.83%，-2.16 个百分点）；加权平均排名 7.52 → 6.47，数值改善 1.05。
- 下降主要是 2026-08-22—08-29 日文需求峰值消退：`/jp/guides/saikyou/` 为 1,390/12,285 → 349/4,500，但页面平均排名略有改善。该页在 Page 可见子集的点击集中度从约 62.4% 回落到 34.0%，集中风险降低，不属于技术性全站崩落。
- 2026-04—07 的月点击为 398/437/468/748；2026-09 截至 26 日为 851。长期基线仍高于年中水平，不把事件峰值回落定性为站点长期衰退。
- 上轮生产部署已重新核对：`/versions/`、`/guides/gilded-cores/`、`/jp/guides/saikyou/` 与 sitemap 均在正式域名返回 200，线上 HTML 包含 2026-09-08 版本边界与 Death Trials 正文；搜索抓取缓存仍可见旧文本，不用它否定源站部署。

### PROTECT / RECOVER / GROW

| Task ID | 分类 | URL / 意图 | 证据与决策 | 本轮实施范围 / 触发 |
| --- | --- | --- | --- | --- |
| `MS-2026-09-29-P1` | PROTECT | `/jp/guides/saikyou/` 日文最强 | 28 日需求回落但排名未同比崩落；09-22—09-26 对 09-17—09-21 为 1/52 对 3/55，平均排名 14.78 → 10.25。 | 保留 Title/Description/H1/canonical 和正文结构；不再改 TDK。日文同名游戏事件/实体碰撞只记风险，缺准确市场分解时不改定位。 |
| `MS-2026-09-29-P2` | PROTECT | `/guides/`、`/guides/best-weapons`、`/guides/best-gear-set`、`/tier-list/weapons` | Guide 点击 +17 且排名改善；Best Weapons 主查询排名保持约 2.2；Best Gear 点击 +6；Weapons Tier List 从 0/68 增至 8/206。 | 保留 TDK 与现有意图分工；本轮不改。 |
| `MS-2026-09-29-01` | RECOVER | `/guides/gilded-cores/` — `how to consistently get gilded` | 28 日页面展示 199 → 844，目标查询 31 → 672 展示但仍 0 点击；上线后 5 日该查询 135 → 450 展示，平均排名 7.85 → 6.48。新增原始玩家证据指向 Death Trials 第 10/30 级奖励，可与“约每 20 级”线索互证，但仍不足以证明固定永久周期。 | `UPDATE`：仅补 Quick Answer、“Consistently”正文、FAQ/JSON-LD 与去重来源；保留 Title/Description/H1/canonical、布局、图片与广告。 |
| `MS-2026-09-29-D1` | RECOVER / DEFER | `/jp/guides/kouryaku` 日文综合攻略 | 30/2,015 → 17/613，且平均排名变差；当前 SERP 存在另一个日文同名游戏的持续事件需求，与本站 VOODOO App 实体边界不同。 | 缺少按国家/设备/实体分解后的归属证据；本轮不改 TDK，不启动合并或迁移。 |
| `MS-2026-09-29-G1` | GROW / MONITOR | `/tier-list/weapons` 与现有英文集群 | 独立 Weapon Tier List 页已获得更多展示、点击和更好排名；新需求仍可由现有页面承接。 | `NONE`：无通过独立成页门槛的新页。`Knight Survivor` 查询属另一游戏，`OUT_OF_SCOPE`。 |

本轮不删除/合并 URL，不做 301、批量 noindex/canonical 迁移，不改首页或广告账户。

### 实施与上线验收

- `MS-2026-09-29-01`：`PUBLISHED`。正文、可见 FAQ、FAQPage JSON-LD 与验证来源已更新；Title、Description、H1、canonical、robots、现有图片、页面结构和广告加载器保持不变。未创建新页。
- Content QA：`PASS`。答案先给 Death Trials，再说明玩家报告中的第 10/30 级与约 20 级间隔只是当前线索；同时保留版本变化和游戏内预览优先的事实边界。
- Technical QA：`PASS`。5 个 JSON-LD 块均可解析；页面仅 1 个 title、H1、canonical、robots 和 AdSense loader；12 个内部链接目标均存在；`git diff --check` 通过（仅 Git 的 LF/CRLF 工作区提示）。
- Visual QA：`PASS`。在真实浏览器检查默认桌面视口与 390×844 移动视口；首屏、长表格、移动导航和新增 FAQ 展开均正常。控制台仅有仓库既有的 Tailwind CDN 提示，无本次新增错误。Page Image：`ALREADY_PRESENT`，继续使用 `/images/guides/monster-survivors-app-heroes-builds.jpg`，未重复生成图片。
- Git：范围记录提交 `864ef12`；正文与 sitemap 独立提交 `151a95e`，均已推送 `origin/main`。
- Production：2026-09-29 源站 `/guides/gilded-cores/` 返回 200，已命中新答案、更新日期和自指 canonical；生产 sitemap 返回 200，目标 URL 的 `lastmod` 为 `2026-09-29`。部署状态 `PUBLISHED`；GSC 重抓取与 28 日效果仍为 `UNKNOWN / MONITOR`。
- 唯一后续队列：等待一个完整 28 日窗口后复查目标 query→page 的点击、展示、CTR 与排名；期间不再次改 TDK。`MS-2026-09-29-D1` 继续 `DEFER`，具体缺项为日文查询的国家、设备与实体归属证据。

## 2026-09-21 上线后复查与迭代

### 数据口径

- GSC 最终数据请求范围：2026-08-24 至 2026-09-21；接口最后返回日为 2026-09-18。
- 完整 7 日对比：2026-09-12 至 2026-09-18 对比 2026-09-05 至 2026-09-11；全站日汇总分别为 189/2,106 与 294/3,600（点击/展示），CTR 8.97% 对 8.17%，加权平均排名约 6.37 对 6.07。
- Query + Page 低量长尾参考：2026-08-22 至 2026-09-18，共 403 行，未截断；该视图受隐私/低量过滤影响，不与全站日汇总相加。
- 最近 24 小时：本轮可用 GSC 接口不提供小时级 recent 数据，记为 NOT_CHECKED，不用于决策。
- Google Trends：使用用户提供的 `monster survivors.csv` 作为最近 7 日相对兴趣线索；文件无地区、时区和导出日期字段，不能当作搜索量。未独立取得 30/90 日背景。

### 本轮任务与决策

| 意图组 | 决策 | 目标 URL | 理由与实际贡献 | Content Review |
| --- | --- | --- | --- | --- |
| 官方更新日期、App 版本边界 | UPDATE | `/versions/` 及 10 个核心英文指南 | 官方页面已更新至 2026-09-08；版本页增加实际更新行，指南将旧日期替换为新日期并明确公开说明未列具体平衡变更 | PASS：标题未承诺细项补丁；正文版本说明已生效；TDK/H1/canonical 保持 |
| Gilded Cores 如何稳定获得 | UPDATE | `/guides/gilded-cores/` | 28 日及近 7 日已有相关曝光；旧页未直接回答固定周期是否可靠。新增冲突证据边界、Death Trials 线索、三步核验和来源区，不创建重复 URL | PASS：Quick Answer、获取表、核验流程、FAQ、JSON-LD 与来源区一致；正文图片沿用已验证资产 |
| 日文最强/攻略/アップデート | UPDATE + COVERED | `/jp/guides/saikyou/` | 7 日下滑集中于既有赢家页，但 Trends 仍有相关兴趣；不改排名结构和元数据，仅补充 2026-09-08 更新日期、公开说明边界及版本页入口 | PASS：正文版本说明实际可见；未把通用修复说明扩写成虚构武器/英雄变化 |
| 英文 guide、tier list、best weapons/build/hero | COVERED | 现有各 Hub/专题页 | 查询任务已有清晰分工，未发现需独立 URL 的新任务 | PASS：不重复建页 |
| 日文 Boss/关卡具体攻略 | DEFER | 待定 | 目前缺少版本匹配的机制、Boss 名称和可复现步骤，讨论热度不能代替完整答案 | 触发：官方逐项说明、当前游戏内证据，或两份相互吻合的近期完整流程 |
| Knight Survivor / mythic weapon 等 | OUT_OF_SCOPE | 无 | 属于另一游戏实体，虽误落到 `/heroes/knight/`，不扩写本站页面追逐该流量 | 不实施 |

### 保护与复查触发

- `/jp/guides/saikyou/` 的 2026-09-05 至 09-11 为 145 点击/1,757 展示，2026-09-12 至 09-18 为 5/160；先按事件/排名波动保护 TDK/H1，不据一周数据重写页面。
- 下次在获得至少 7 个新的完整日后复查；若日文页展示仍低于前一基线 50% 且主要查询排名继续下降，再检查 SERP/索引/模板问题。
- `/guides/gilded-cores/` 在获得 28 日新窗口后复查 `how to consistently get gilded` 的展示、点击和目标页；只有获得可复现游戏内证据时才把具体间隔写成事实。
- 本轮 CREATE：0。零新增符合独立页面价值门槛；不以薄内容试流量。
