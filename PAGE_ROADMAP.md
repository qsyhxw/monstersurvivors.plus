# PAGE_ROADMAP

## 2026-12-28 /buquan Kaiju Alpha 专区深度补全（同行参考拆解 + 12-27 闭服同步 + 扩增至 13 页）

| 日期 | 独立 URL | 做了什么 | 格式/增量 | 核对结果（03 §5） | 交付状态 | 下次触发 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-28 | `/kaiju-alpha/kaiju-list/` | CREATE：新建 F4 全量怪兽图鉴数据库（31 条建模条目：30 只跨时代怪兽 + 旧版 Tank 100% 游戏内真实模型图标 + 搜索/Era/Cost/Fly/Sort/深链/Reset + 官方 Universe `10732236937` API 全部 11 枚徽章快照 + 16 行补充 Wiki 参考表） | F4 database / C+E | 内容自查 PASS｜F4｜首屏 2 句总览 + 6 项筛选排序栏 + 31/31 行真实图标表｜C+E｜KA-24, KA-25｜31 模型图标全入清单 0 BLOCK/0 WARN｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 1440/390 0 findings + Playwright 排序/深链/锚点解锁回归 PASS | LOCAL_OK | 官方回归或新怪兽实装 |
| 2026-12-28 | `/kaiju-alpha/gamepasses/` | CREATE：新建官方 Gamepasses 对比与 EMJEZ 仿冒商店避坑页（Burning/Thermonuclear/Frostbite/Volcanic Biollante/Tank 历史对比、Thermonuclear 历史 Wiki 技能表、2 张实机对战帧 + 揭露非官方独立体验 EMJEZ Place `77861634807774` / Universe `8644017830` 19 个无关礼包） | other / C+B+E | 内容自查 PASS｜other｜首屏 Robux 安全提示 + 官方通行证对比表｜C+B+E｜KA-22, KA-25｜2 实机对战帧 + 3 模型图标｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | 官方回归或新通行证上线 |
| 2026-12-28 | `/kaiju-alpha/` | UPDATE：结构复审升级 8 张独立任务卡（桌面 4×2 / 手机 2×4）与 8 项单行导航；首屏与时间线同步 12-27 官方 Discord 更名 `Kaiju Alpha Memorial (closed)` 与 EXDREAM 分家公告（配实拍裁剪帧 `discord-memorial-closed.webp`）及官方 vs `EMJEZ`/`MSEGI`/`SEJME` 对比表 | F9 hub / C+B+E | 内容自查 PASS｜F9｜8 独立页卡 + 闭服警示 + 8 条 FAQ｜C+B+E｜KA-21..25｜47 现役素材清单 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | 2027-01-15 月度复盘 |
| 2026-12-28 | `/kaiju-alpha/updates-and-schedule/` | UPDATE：更新为 12-27 官方 Memorial 闭服公告、EXDREAM 独立声明、Founder 停服宣言与 12-28 `EMJEZ` 克隆现状及 Update 59 暂停边界 | other / B+C+E | 内容自查 PASS｜other｜配 `discord-memorial-closed.webp` 等 3 帧｜KA-21..23｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | 官方群组恢复公开 |
| 2026-12-28 | `/kaiju-alpha/codes/` | UPDATE：区分 `redemption_live: false` 闭服归档态，明确 4 枚 Update 58 码已归档且原服受限期间无法核验实兑，加入 `EMJEZ` Place `77861634807774` 警示（`review_by: 2027-01-04`） | F1 codes / C+E | 内容自查 PASS｜F1｜闭服归档自测 + 剪贴板降级回归 PASS｜KA-21..23｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | `review_by: 2027-01-04` |
| 2026-12-28 | `/kaiju-alpha/es/codigos/` | UPDATE：纯西语原子同步 `redemption_live: false` 闭服归档态、12-27 Memorial 公告与 `EMJEZ` 克隆警示（保持三向 `hreflang`） | F1 codes (es) / F+C+E | 内容自查 PASS｜F1｜闭服归档自测 + 剪贴板降级回归 PASS｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | `review_by: 2027-01-04` |
| 2026-12-28 | `/kaiju-alpha/pt/codigos/` | UPDATE：纯巴葡原子同步 `redemption_live: false` 闭服归档态、12-27 Memorial 公告与 `EMJEZ` 克隆警示（保持三向 `hreflang`） | F1 codes (pt-BR) / F+C+E | 内容自查 PASS｜F1｜闭服归档自测 + 剪贴板降级回归 PASS｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | `review_by: 2027-01-04` |
| 2026-12-28 | `/kaiju-alpha/tier-list/` | UPDATE：保持 19 只核心实战排行定位，补齐指向 `/kaiju-alpha/kaiju-list/`（31 建模条目全量库）与 `/kaiju-alpha/gamepasses/` 的清晰分流入口 | F3 tier / C+E | 内容自查 PASS｜F3｜19 只筛选与锚点解锁回归 PASS｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | 平衡大改 |
| 2026-12-28 | `/kaiju-alpha/cells-and-leveling/` | UPDATE：在 5 维 40 点加点下新增 6 只双引擎热搜怪兽专属 40 点 Build 预设表（Godzilla 2019/Minus One/Heisei/Shin/Burning/Shimo）与手机端触控/Fast Mode 提示 | F8 beginner / C+E | 内容自查 PASS｜F8｜6 组 20/40 点数核验 PASS｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | 机制改版 |
| 2026-12-28 | `/kaiju-alpha/boss-guide/` | UPDATE：同步 8 项新导航、相关任务互链与表格可聚焦滚动区域 | F5 location / B+C+E | 内容自查 PASS｜F5｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | 新 Boss 上线 |
| 2026-12-28 | `/kaiju-alpha/unlocks-and-locations/` | UPDATE：同步 8 项新导航、互链全量图鉴与通行证页及表格可聚焦滚动区域 | F5 location / B+C+E | 内容自查 PASS｜F5｜v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings | LOCAL_OK | 新地图坐标核实 |
| 2026-12-28 | `/kaiju-alpha/about/` | UPDATE：同步 12-27 闭服核验口径、`EMJEZ` 辨认、11 枚官方徽章与 31 条建模图鉴覆盖说明（0 AdSense） | trust | 无广告 + `check_integrations` 127 HTML `STATIC_PASS` + `image_audit` 0 findings | LOCAL_OK | 架构变更 |
| 2026-12-28 | `/kaiju-alpha/contact/` | UPDATE：同步 12-28 纠错范围（含 `EMJEZ` 等仿冒服反馈，保持 0 AdSense） | trust | 无广告 + `check_integrations` `STATIC_PASS` + `image_audit` 0 findings | LOCAL_OK | 联系邮箱变更 |

## 2026-12-27 /weihu 哨兵事件同步（Issue #27 / #28）

| 日期 | URL | 做了什么 | 格式/增量类型 | 核对结果 | 状态 | 下次触发 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-27 | `/kaiju-omega/`、`/kaiju-omega/codes/`、`/kaiju-omega/controls-and-beginner-guide/`、`/kaiju-omega/about/`、`/kaiju-omega/contact/`（含其余 2 页页脚联动、`privacy-policy/index.html` #3.6 与 `sitemap.xml`/`sitemap-recent.xml`/`feed.xml`） | 同步官方更名 `Kaiju Infinity Revamped!`（原 `Kaiju Alfa Revamped!`，canonical `/games/121212383083318/Kaiju-Infinity-Revamped`，简介仍为 `KAIJU INFINITY!`）、开发者群组 ID `879593332` 同步更名 `-Infinity_ _Studios-`（原 `KAIJU OMEGA`，URL `/communities/879593332/Infinity-Studios`）、`updated=2026-12-27T07:28:26.197Z`、快照（visits `1,282,868`、favorites `4,861`、approval `64.9%`、群成员 `9,042`）及 0 活跃兑换码复核（`review_by` 滚动至 `2027-01-03`）；`build_kaiju_omega_hub.py` 新增动态 `roblox_group_name` 渲染与变异自测，并将 `Kaiju Alfa Revamped!` 加入旧标题防回流断言；未实质改写的 `/kaiju-omega/kaiju-list/`、`/kaiju-omega/boss-raid-and-g-coins/` 保留 `2026-12-22` | 事件同步 | 三轮幂等 PASS（`IDEMPOTENCY_DRIFT=0`）+ 双版本 `content_gate` 0 BLOCK + 主题/媒体清单 0 BLOCK + `ADS_PASS`/`GA4_PASS`/`STATIC_PASS`（22 项单测 OK）+ `CI_DEPS_PASS` + 3 项 GitHub Actions 全绿 + 线上 `live_verify`（7/9 原始 64 位一致、2/9 含邮箱页 CF 解码还原一致、9/9 资源一致、`/ads.txt` PASS、2/2 404、5/5 隔离，内容提交 `1e1787d`，自动关闭 `#27`/`#28`） | PUBLISHED | `2027-01-03` (`review_by`) 或哨兵触发 |

## 2026-12-26 /weihu 哨兵事件同步（Issue #23 / #24 / #25 / #26）

| 日期 | URL | 做了什么 | 格式/增量类型 | 核对结果 | 状态 | 下次触发 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-26 | `/kaiju-omega/`、`/kaiju-omega/codes/`、`/kaiju-omega/controls-and-beginner-guide/`、`/kaiju-omega/about/`（含其余 3 页页脚联动与 `sitemap.xml`/`sitemap-recent.xml`/`feed.xml`） | 同步官方更名 `Kaiju Alfa Revamped!`（原 `Kaiju Infinity G24 UPDATE 3 hours`，canonical `/games/121212383083318/Kaiju-Alfa-Revamped`，简介仍为 `KAIJU INFINITY!`）、`updated=2026-12-26T06:34:11.05Z`、快照（visits `1,252,732`、favorites `4,792`、approval `65.2%`、群成员 `8,898`）及 0 活跃兑换码复核（`review_by` 滚动至 `2027-01-02`）；`build_kaiju_omega_hub.py` 新增旧标题防回流断言与动态 `review_by + 1d` 逾期自测；未实质改写的 `/kaiju-omega/kaiju-list/`、`/kaiju-omega/boss-raid-and-g-coins/`、`/kaiju-omega/contact/` 保留 `2026-12-22` | 事件同步 | 三轮幂等 PASS（`IDEMPOTENCY_DRIFT=0`）+ v3 `content_gate` 0 BLOCK + 主题/媒体清单 0 BLOCK + `ADS_PASS`/`GA4_PASS`/`STATIC_PASS`（22 项单测 OK）+ `CI_DEPS_PASS` + 3 项 GitHub Actions 全绿 + 线上 `live_verify`（7/9 原始 64 位一致、2/9 含邮箱页 CF 解码还原一致、9/9 资源一致、`/ads.txt` PASS、2/2 404、5/5 隔离，内容提交 `bf7f305`，自动关闭 `#23`/`#24`） | PUBLISHED | `2027-01-02` (`review_by`) 或哨兵触发 |
| 2026-12-26 | `/kaiju-impact-godzilla-x-kong-titan-brawler/`、`/kaiju-impact-godzilla-x-kong-titan-brawler/codes/`、`/kaiju-impact-godzilla-x-kong-titan-brawler/release-date-and-data-transfer/`、`/kaiju-impact-godzilla-x-kong-titan-brawler/controls-and-beginner-guide/`（含其余 4 页页脚联动与 `sitemap.xml`/`sitemap-recent.xml`/`feed.xml`） | 核实官方 API（Universe `10792666023` / Group `755497094`）：确认仍为 `500` Robux 付费抢先体验、预计 1 月中旬免费上线、截至 `2026-12-26` 无公开兑换码（`review_by` 滚动至 `2027-01-02`）；同步新版官方版权声明（`©2026 Legendary. All Rights Reserved. TM & ©TOHO CO., LTD. MONSTERVERSE TM & ©Legendary`）与 `2026-12-26` 快照（visits `405,892`、favorites `31,353`、approval `98.8%`、群成员 `21,792`）；`build_kaiju_impact_hub.py` 改为分页独立 byline 日期并解耦自测基准日期；未实质改写的 `titans-roster`/`tier-list`/`about`/`contact` 保留 `2026-12-25` | 事件同步 | 三轮幂等 PASS（`IDEMPOTENCY_DRIFT=0`）+ v3 `content_gate` 0 BLOCK + 主题/媒体清单 0 BLOCK + `ADS_PASS`/`GA4_PASS`/`STATIC_PASS` + `CI_DEPS_PASS` + 3 项 GitHub Actions 全绿 + 线上 `live_verify`（8/10 原始 64 位一致、2/10 含邮箱页 CF 解码还原一致、9/9 资源一致、`/ads.txt` PASS、2/2 404、5/5 隔离，内容提交 `bf7f305`，自动关闭 `#25`/`#26`） | PUBLISHED | `2027-01-02` (`review_by`)、价格转 `0` 或哨兵触发 |

## 2026-12-25 /weihu 哨兵核查闭环与降噪（Issue #21 / KO-SENTINEL-META-DENOISE）
- 2026-12-25 | `monstersurvivors.plus` (`config/sentinel.json`) | ① 核查版本哨兵 **Issue `#21`**（`kaiju-omega-universe-meta`，仅 `data.0.updated`: `03:00:44.296Z` → `06:17:13.677Z`）：实测 Roblox Games/Votes/Groups/Group Games/Badges API 与公开体验页 `HTTP 301` 重定向，确认标题（`Kaiju Infinity G24 UPDATE 3 hours`）、描述（`KAIJU INFINITY!`）、入口（Place `121212383083318`）、零活跃码及 `2026-12-25` 日期均无实质变化，线上页面已由 `916b896` 覆盖，按 SOP 不刷新 `lastmod`、留评关闭 Issue `#21`；② 获站主确认落地 `KO-SENTINEL-META-DENOISE`：剔除毫秒级 `data.0.updated` 字段防止同日保存重复告警（提交 `748ccf0`），写入并关闭平滑基线 Issue `#22`，云端 `version-sentinel.yml` 实测 `runs/51762218425` 9/9 来源全部 `unchanged` PASS | **PUBLISHED（`748ccf0`，Issue `#21` / `#22` 已闭环）** | 仅在改名、切换入口或简介/群公告更新时通知

## 2026-12-25 Kaiju Impact: Godzilla x Kong Titan Brawler GAME_HUB 首发记录（8 页）

| 日期 | URL | 做了什么 | 格式/增量类型 | 核对结果 | 状态 | 下次触发 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/` | 新建 Monarch 浅底战术专区首页（6 泰坦直选条、不对称任务矩阵、vs Kaiju Alpha 速览、6 条 FAQ） | F9 / C+E | 本地 0 findings + Codex R3 PASS_WITH_ADVISORIES + 线上 64 位原始字节一致 (`bf2f7bf`) | PUBLISHED | 2027-01-15（免费公测/第21天止损复盘） |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/codes/` | 新建兑换码与 U.S.S. Argo 特殊码追踪页（双时钟 3 态、防 Kaiju Alpha 假码表、连击刷 G-Cells 替代） | F1 / C+B+E | 本地 0 findings + Codex R3 PASS + 线上 64 位原始字节一致 (`bf2f7bf`) | PUBLISHED | 2027-01-01 (`review_by`) 或哨兵触发 |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/titans-roster/` | 新建可筛选可排序 10 实体 Monsterverse 技能库（含实机 HUD 图与待核实热搜形态表） | F4 / C+B | 本地 0 findings + 交互回归 PASS + Codex R3 PASS + 线上 64 位一致 (`bf2f7bf`) | PUBLISHED | 哨兵触发或新泰坦上线 |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/tier-list/` | 新建 Early Access 社区强度梯度网格（S–B 交互切换、分场景推荐、Level 100+ 加点建议） | F3 / C+E | 本地 0 findings + 交互回归 PASS + Codex R3 PASS + 线上 64 位一致 (`bf2f7bf`) | PUBLISHED | 平衡补丁或免费公测后 |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/release-date-and-data-transfer/` | 新建 500 Robux Beta、1 月中旬免费日期、老 KU 数据继承与设备性能指南 | F7 / E+B | 本地 0 findings + Codex R3 PASS + 线上 64 位一致 (`bf2f7bf`) | PUBLISHED | 官方公布确切免费日期或 price 变 0 |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/controls-and-beginner-guide/` | 新建 PC HUD 键位、4 状态条、6 大实机地图与新手生存技巧页 | F8 / B+E | 本地 0 findings + Codex R3 PASS + 线上 64 位一致 (`bf2f7bf`) | PUBLISHED | 键位/地图更新 |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/about/` | 新建无广告专区 About 信任页 | trust | 无广告 + 本地 0 findings + 线上 64 位一致 (`bf2f7bf`) | PUBLISHED | 专区范围变更 |
| 2026-12-25 | `/kaiju-impact-godzilla-x-kong-titan-brawler/contact/` | 新建无广告专区 Contact 信任页（`contact@monstersurvivors.plus`） | trust | 无广告 + 本地 0 findings + CF 邮箱解码还原 64 位一致 (`bf2f7bf`) | PUBLISHED | 联系邮箱变更 |
| 2026-12-25 | 共享集成 + 版本哨兵 | 更新 `index.html` (#more-games)、`privacy-policy/index.html` (#3.9)、`sitemap.xml`、`config/integrations.json`、`config/sentinel.json` (+2 哨兵，云端基线 `runs/51727601021` success) | 集成 / 自动化 | `ADS_PASS` / `GA4_PASS` / `STATIC_PASS` / `CI_DEPS_PASS` / `/ads.txt` PUBLISHED / `2/2` 404 / `5/5` 隔离 | PUBLISHED | 每日 `17 2 * * *` UTC 自动巡检 |

---

## 2026-12-25 Kaiju Omega 哨兵事件同步（Issue #17 / #18）

| 日期 | URL | 做了什么 | 格式/增量类型 | 核对结果 | 状态 | 下次触发 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-25 | `/kaiju-omega/`、`/kaiju-omega/codes/`、`/kaiju-omega/controls-and-beginner-guide/`、`/kaiju-omega/about/`（含其余 3 页页脚联动与 `sitemap.xml`/`sitemap-recent.xml`/`feed.xml`） | 同步官方更名 `Kaiju Infinity G24 UPDATE 3 hours`（canonical `/games/121212383083318/Kaiju-Infinity-G24-UPDATE-3-hours`）、`updated=2026-12-25T03:00:44.296Z`、快照（visits `1,213,870`、favorites `4,685`、approval `65.8%`、群成员 `8,705`）及 0 活跃兑换码复核（`review_by` 滚动至 `2027-01-01`）；`/kaiju-omega/kaiju-list/` 保留 `2026-12-22`（官方未发数值日志） | 事件同步 | 三轮幂等 PASS + 全套本地门禁 PASS + 3 项 GitHub Actions CI 全绿 + 线上 `live_verify`（7/9 原始 64 位一致、2/9 含邮箱页 CF 解码还原一致、9/9 资源一致、`/ads.txt` PASS、2/2 404、5/5 隔离，提交 `916b896`，自动关闭 `#17`/`#18`） | PUBLISHED | `2027-01-01` (`review_by`) 或哨兵触发 |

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

## 2026-12-24 /weihu 事件更新（哨兵 Issue #14 / #15 闭环）
- 2026-12-24 | `monstersurvivors.plus/kaiju-omega/` | 响应版本哨兵 `runs/51549872693` 2 条更新（**Issue `#14`** `kaiju-omega-group-games` + **Issue `#15`** `kaiju-omega-universe-meta`）：实时核对 Roblox Games / Group Games / Groups / Votes / Badges API（`2026-12-24 09:07 UTC`），确认 Place `121212383083318`（Universe `10612180512`）官方体验已更名为 **`Kaiju Infinity G24 UPDATE REVAMP!`**（`canonicalUrlPath: /games/121212383083318/Kaiju-Infinity-G24-UPDATE-REVAMP`，`updated: 2026-12-24T08:20:33.945Z`，`visits: 1,182,780`，`favorites: 4,580`，好评率 `66.4%` [1,836/929]，KAIJU OMEGA 群组成员 `8,527`），简介仍为 `KAIJU INFINITY!` 且群组简介/shout 均无公开兑换码；同步更新 `data/kaiju-omega-{pages,codes}.json`（`review_by` 顺延至 `2026-12-31`），升级 `scripts/build_kaiju_omega_hub.py` 的 `sync_shared_files()` 为原地保序回写（兼容全站 GA4 通配符 `**/*.html` 与 `sitemap.xml` 多专区原位顺序）并扩展防旧标题回流自测，原子重建 7 页并精确刷新 4 个实质更新页（`/kaiju-omega/`、`/kaiju-omega/codes/`、`/kaiju-omega/controls-and-beginner-guide/`、`/kaiju-omega/about/`）的页面日期与 `sitemap.xml` `lastmod`，同步刷新 `sitemap-recent.xml` 与 `feed.xml`（`/kaiju-omega/kaiju-list/` 因官方未公开 G24 数值日志不编造未核实改动，仅联动页脚/版本栏，保持 `2026-12-22`）| 本地门禁全绿（二次重建幂等零漂移、`SELF_TEST` PASS、`content_gate` 7 页 0 BLOCK、`check_integrations` 109 HTML STATIC_PASS、`test_guard` 22/22 OK、`check_ads` 91 内容页+13 信任页 PASS、`check_ga4` 109 HTML PASS、`check_ci_deps` PASS、XML 3/3 + JSON-LD 7/7 合法、`git diff --check` 0）；GitHub Actions GA4/Ads/Indexing 三条 CI 均 `success`；线上 64 位原始字节全量验收（`模板/live_verify.py`，提交 `5f520fc`，落盘 `_private/kaiju-omega/live-verify-final.json`）：`7/9` 可索引页与 `9/9` 关键静态资源/`sitemap.xml` 原始响应 64 位 SHA-256 逐字节一致，`2/9` 含邮箱页（`/kaiju-omega/contact/`、`/privacy-policy/`）经 CF 邮箱混淆可逆解码还原后 64 位一致，最终内容验收 `9/9` PASS；`edge_404` 2/2、`edge_isolated` 5/5、`/ads.txt` PASS；广告真实填充 `NOT_CHECKED`；隔离 worktree 与互斥锁已清理 | **PUBLISHED（`5f520fc`，`fixes #14` / `fixes #15` 自动关单并已留评）** | `review_by: 2026-12-31` 复查 Kaiju Omega 兑换码与 G24 后续实机资料

## 2026-12-23 /weihu 事件更新（哨兵 Issue #11 / #12 / #13 闭环）
- 2026-12-23 | `monstersurvivors.plus/kaiju-omega/` & `/kaiju-alpha/` | 响应版本哨兵 `runs/51290692550` 3 条更新：① **Issue `#11`**（`kaiju-alpha-fandom-status`，Fandom `Kaiju_Alpha` `revid` 831→835）：核对差异为 Update 58 降级补偿码（`x4 +50 levels`）与 12-22/23 公开下架/不可访问，两项均已由同日 `/buquan` 提交 `1b27f5d` 完整覆盖（`HEREYOURLEVEL` + 官方 Roblox API `Title-Unavailable` / `isContentRestricted: true` 披露），Wiki 单源第三方纠纷归因按事实边界不写入页面，已留评并手动关闭 Issue `#11`（0 改动）；② **Issue `#12` & `#13`**（`kaiju-omega-group-games` + `kaiju-omega-universe-meta`）：实时核对 Roblox Games / Group Games / Groups / Votes API，确认 Place `121212383083318`（Universe `10612180512`）官方体验已改名为 **`Kaiju Infinity ADMIN ABUSE!!!`**（`canonicalUrlPath: /games/121212383083318/Kaiju-Infinity-ADMIN-ABUSE`，`updated: 2026-12-23T09:16:28.808Z`，`visits: 1,131,913`，`favorites: 4,420`，好评率 `69.9%`，群成员 `8,158`），简介仍为 `KAIJU INFINITY!` 且无公开兑换码；同步更新 `data/kaiju-omega-{pages,codes}.json`（`review_by` 顺延至 `2026-12-30`），消除 `scripts/build_kaiju_omega_hub.py` 10 处旧标题硬编码并补动态标题变异自测，原子重建 7 页并精确刷新 4 个实质更新页（`/kaiju-omega/`、`/kaiju-omega/codes/`、`/kaiju-omega/controls-and-beginner-guide/`、`/kaiju-omega/about/`）的页面日期与 `sitemap.xml` `lastmod`（94 locs，`index.html`/`privacy-policy/index.html`/`config/integrations.json` 零漂移）| 本地门禁全绿（二次重建哈希一致 `h1 == h2`、提交后 `git diff --ignore-cr-at-eol --exit-code` 零漂移、动态标题变异 `SELF_TEST` PASS、仓库版与 v3 版 `content_gate` 7 页 0 BLOCK/0 WARN、`--theme` 0 BLOCK、`--manifest` 24/24 0 BLOCK/0 WARN、`verify-release.ps1` 100 HTML STATIC_PASS + `test_guard` 22/22 OK、`check_ci_deps` PASS、`sitemap.xml` 94/94 唯一有效 XML）；线上 64 位原始字节全量验收（`模板/live_verify.py`，提交 `0153588`，落盘 `_private/kaiju-omega/live-verify-final.json`）：`7/9` 可索引页（6 个非邮箱专区页 + 根首页 `/`）与 `9/9` 关键静态资源/`sitemap.xml` 原始响应 64 位 SHA-256 逐字节一致，`2/9` 含邮箱页（`/kaiju-omega/contact/`、`/privacy-policy/`）经 CF 邮箱混淆可逆解码还原后 64 位一致，最终内容验收 `9/9` PASS；`edge_404` 2/2、`edge_isolated` 5/5、`/ads.txt` PASS；广告真实填充 `NOT_CHECKED`；隔离 worktree 与互斥锁已清理，`worktree_audit.py` 0 遗留 | **PUBLISHED（`0153588`，`fixes #12` / `fixes #13` 自动关单，Issue `#11` 留评关闭）** | `review_by: 2026-12-30` 复查 Kaiju Omega 兑换码与官方标题变动

## 2026-12-23 /buquan Kaiju Alpha 增量词包复核（`extra-monstersurvivors-plus-kaiju-alpha.csv`：1 词 `SKIP` 闭环）
- 2026-12-23 | `monstersurvivors.plus/kaiju-alpha/` | 复核增量词包 `D:/ZCode/game-word-miner-migrate/trends_data/query_packs/extra-monstersurvivors-plus-kaiju-alpha.csv`（1 行：`kaiju alpha script`，Google 下拉词；主实体基准 `trends_data/benchmarks/kaiju-alpha.json` 0.47x `built`），并复用同日主补全 `1b27f5d` 线上 11 页覆盖现状 | 实查 SERP（ScriptBlox / Cheater.fun / Rscripts.net / Robscript / YouTube）确认 100% 指向 Roblox 第三方 Lua 执行器外挂脚本（Auto Farm / Kill Aura / No Cooldown / Infinite Energy / ESP），游戏本身无合法官方脚本机制；违反 Roblox ToS、Google AdSense 政策与站点 `AGENTS.md` 内容边界，与主补全 `KA-BQ-10` 一致判 `SKIP`（永久排除）；三表与映射表落盘 `_private/kaiju-alpha-buquan-20261223-extra/{candidates,coverage,decisions,query_mapping}.csv`，已通过找词员 `--sync-pack` 自动回写 `kaiju alpha script` 为 `no_go` | 0 CREATE / 0 UPDATE / 0 MERGE / 1 SKIP；网站文件与 Git 提交零改动（主补全 11 页维持 `1b27f5d` PUBLISHED） | **NO_PAGE_CHANGE（SKIP 1 已闭环）** | 无需复查（外挂噪音永久排除）

## 2026-12-23 /buquan Kaiju Alpha 专区深度补全（站主词包 6 词 + 1,047 全量候选闭环）
- 2026-12-23 | `monstersurvivors.plus/kaiju-alpha/` | CREATE 2（`/kaiju-alpha/updates-and-schedule/`、`/kaiju-alpha/boss-guide/`）+ UPDATE 9（全专区既有 9 页原子同步：`/kaiju-alpha/` 6 卡 6 导航结构复审、EN/ES/PT 兑换码页补齐 Nov–Dec 仍可用核查与 Update 58 新 SETTINGS 界面及实证 10m/30m/60m 时长门槛、Tier List 扩至 19 只正式纳入 Godzilla 2024、Cells & Builds 修正为 Update 58 5 维 40 点加点与热门怪兽 Build、Unlocks 补齐 Godzilla 2024 解锁链与工业区 Thermo Tower V 激活图文、About/Contact 同步）+ 共享清单原地保序同步（`sitemap.xml` 94 locs 保留全部 7 条 `kaiju-omega`、`config/integrations.json`、根 `index.html` `#more-games`、`data/kaiju-alpha-media-manifest.json` 32 active / 2 retired）| 输入：`D:/ZCode/game-word-miner-migrate/trends_data/query_packs/monstersurvivors-plus-kaiju-alpha.csv`（6 行，找词员 `--sync-pack` 6/6 回写 `covered`）+ 12-18/12-23 双端扩词共 1,047 去重词 → 12 任务组（三表落盘 `_private/kaiju-alpha-buquan-20261223/{candidates,coverage,decisions,query_mapping}.csv`；GSC 因本会话无 MCP 且本地导出止于 11-12 记 `NOT_VERIFIED`）；实机证据 `KA-16..KA-20` 已入 `_private/kaiju-alpha/FACT_CHECK.md`（特别实测并如实披露 12-23 官方 Place `127403135954624` 公开未登录检查返回 `Title-Unavailable` / `isContentRestricted: true`）| 本地门禁全绿（三轮哈希幂等 11/11 PASS、`--self-test` 全档 PASS、仓库版与 v3 版 `content_gate` 9 内容页 0 BLOCK/0 WARN、`--theme` 0 BLOCK、`--manifest` 32/32 0 BLOCK/0 WARN、`check_integrations` 100 HTML STATIC_PASS、`test_guard` 22/22 OK、`check_ci_deps` PASS、`git diff --check` 0、`image_audit` 11 页 1440/390 `0 findings`、Playwright 4 项交互回归 PASS）；本机异构 Codex 只读交叉复审三轮收口签核 **`PASS`**（Blocker + 2 High + Medium 100% `CLOSED`，归档 `_private/kaiju-alpha-buquan-20261223/codex-signoff-r3.md`）；线上 64 位字节验收（`模板/live_verify.py`，提交 `1b27f5d`，报告 `_private/kaiju-alpha-buquan-20261223/live-verify-final.json`）：`11/13` 可索引页（9 个非邮箱专区页 + `/kaiju-alpha/about/` + 根首页 `/`）与 `12/12` 关键静态资源/`sitemap.xml`（94 locs 有效 XML）原始响应 64 位 SHA-256 逐字节一致，`2/13` 含邮箱页（`/kaiju-alpha/contact/`、`/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `13/13` PASS；根/深层随机 404 返回 HTTP 404 且与 `1b27f5d:404.html` 64 位一致（历史 `404.html` 未含 `noindex` 标记），`5/5` 内部隔离路径 404，`/ads.txt` 裸路径与带参均 HTTP 200 含 `pub-8830315294299920`；广告真实填充 `NOT_CHECKED`；独立 worktree 已清理 | **PUBLISHED（`f1a0643`..`1b27f5d`）** | `review_by: 2026-12-30` 复查官方 Place `127403135954624` 公开访问状态与 4 码实兑；Update 59 / Evolved Godzilla 发布时复核；DEFER 项 `KA-BQ-11`（Admin/Dev 角色名录）2027-01-15 复查
  - `/kaiju-alpha/updates-and-schedule/` | CREATE｜内容自查 PASS｜other（Update Schedule & Log）｜首屏直答无固定周更日程 + Update 58 观察表（含 12-23 `Title-Unavailable` 披露）+ Patch 58 全改动 + 历史日志 + Update 59/Evolved 前瞻边界 + 4 FAQ｜C+B+E｜KA-16, KA-17, KA-18, KA-19, KA-20｜2 实机帧（`update58-settings-ui.webp`、`godzilla-2024-stats-ui.webp`）｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + Codex R3 `PASS` + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/boss-guide/` | CREATE｜内容自查 PASS｜F5 location（Boss Fight）｜首屏 Quick Loop + 84,000 HP Tiamat 实机战图 + 大厅 `BOSS` 按钮入口 + G24 5 技能体力表 + 70+ STA（3+5）/ 40–65 STA（走位+5）打断 `ABSORBING` 6 步打法 + 3 FAQ｜B+C+E｜KA-18｜4 实机帧（`tiamat-boss-fight.webp`、`godzilla-2024-stats-ui.webp`、`tiamat-red-circle.webp`、`tiamat-absorbing-interrupt.webp`）｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + Codex R3 `PASS` + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/` | UPDATE｜内容自查 PASS｜F9 hub｜6 张真实独立页任务卡（桌面 3×2 / 手机 2×3）+ 6 项导航 + Dec 23 访问检查状态与社区归属时间线 + 4 码预览 + 7 FAQ｜C+E｜KA-16..KA-20｜32 资产复用｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + Codex R3 `PASS` + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/codes/` | UPDATE｜内容自查 PASS｜F1 codes｜4 码实证时长门槛（10m/30m/60m/30m）+ Nov–Dec 仍可用核查 + Update 58 `OPTION`→`SETTINGS`→`REDEEM` 新界面实机图与 Classic GUI 切换 + 4 FAQ｜C+B+E｜KA-16, KA-17｜1 实机帧（`update58-settings-ui.webp`）｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + 模拟剪贴板拒绝降级 PASS（未测 OS 剪贴板写入）+ 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/es/codigos/` | UPDATE｜内容自查 PASS｜F1 codes（`lang="es"`）｜纯西语同步 4 码实证门槛、Dec 23 公开限制提醒、Update 58 SETTINGS 实机图与 11 月码 FAQ + 三向 `hreflang`｜F+C+B+E｜KA-16, KA-17｜1 实机帧｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + 模拟剪贴板拒绝降级 PASS + 线上 64 位原始字节一致｜1440/390 审计 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/pt/codigos/` | UPDATE｜内容自查 PASS｜F1 codes（`lang="pt-BR"`）｜纯巴葡同步 4 码实证门槛、Dec 23 公开限制提醒、Update 58 SETTINGS 实机图与 11 月码 FAQ + 三向 `hreflang`｜F+C+B+E｜KA-16, KA-17｜1 实机帧｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + 模拟剪贴板拒绝降级 PASS + 线上 64 位原始字节一致｜1440/390 审计 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/tier-list/` | UPDATE｜内容自查 PASS｜F3 tier｜19 只怪兽 S+~C 视觉矩阵（正式纳入 Godzilla 2024：5,250–7,150 HP、14–17 Speed、750k Limit Break、Supercharged V）｜C+E｜KA-08, KA-19｜19 模型图标 + 1 战斗帧｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + 19 只筛选/锚点解锁回归 PASS + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/cells-and-leveling/` | UPDATE｜内容自查 PASS｜F8 beginner｜前 30 分钟 6 步清单 + Update 58 5 维 40 点 Skill Points 改版纠错与热门怪兽 Build 表 + `V`/`Shift` 操控表｜B+C+E｜KA-06, KA-10, KA-19, KA-20｜3 实机帧 + 4 图标｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/unlocks-and-locations/` | UPDATE｜内容自查 PASS｜F5 location｜11 只终局怪兽解锁表（含 Godzilla 2024）+ 工业区 Thermo Tower 摧毁激活 V 键 Supercharged 步骤与实机图 + 链入 Boss Guide｜B+C+E｜KA-08, KA-09, KA-11, KA-19｜4 实机帧 + 11 图标｜仓库 & v3 `content_gate` 0 BLOCK/0 WARN + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/about/` | UPDATE｜内容自查 PASS｜other 专区信任页（无广告）｜同步 19 只图鉴与新增 2 页覆盖口径｜KA-16..KA-20｜品牌图标｜`check_integrations` 排除 AdSense PASS + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440 截图实看 PASS｜PUBLISHED（`1b27f5d`）
  - `/kaiju-alpha/contact/` | UPDATE｜内容自查 PASS｜other 专区信任页（无广告）｜同步 Update 58/59 与 Tiamat Boss 纠错条目｜KA-16..KA-20｜品牌图标｜`check_integrations` 排除 AdSense PASS + `image_audit` 0 findings + 线上 CF 邮箱混淆解码还原 64 位一致｜1440/390 审计 PASS｜PUBLISHED（`1b27f5d`）

## 2026-12-22 /weihu 哨兵核查闭环（Issue #10：Kaiju Omega / Kaiju Infinity 官方体验 `updated` 时间戳变动）
- 2026-12-22 | `monstersurvivors.plus/kaiju-omega/` | 核查版本哨兵 `runs/51016160805` 新开 **Issue `#10`**（`kaiju-omega-universe-meta`，仅 `data.0.updated`: `2026-12-21T05:42:55.918Z` → `2026-12-22T06:28:04.329Z`）：① 实时复查 Roblox Games / Group Games / Groups / Votes / Badges API 与商店页 HTML，`name`（`Kaiju Infinity UPDATE!!!`）、`description`（`KAIJU INFINITY!`）、`rootPlaceId`（`121212383083318`）、群简介（`Light Studio Games Group`）、`shout: null` 与空 Badges（`[]`）均零变动（Group Games v2 接口 `updated` 仍为 `2026-12-20T00:34:45.73Z`）；② 逐字节比对 1 张官方图标与 5 张官方媒体缩略图（6/6 SHA-256 与 01:18 UTC 建站存档 100% 一致）；③ 交叉检索全网、同行 Wiki 与 YouTube 最新上传，未发现 12-22 新增官方兑换码、公开补丁说明或新怪兽实录。因 `/kaiju-omega/` 专区今日刚上线（`84fe96a`，页面已标 `Updated 2026-12-22`），按 00 §1.6 与 05 §2.9 不为无实质内容的后台时间戳保存改动线上页面或刷新 `lastmod`；证据归档至 `_private/kaiju-omega/sentinel-check-20261222.json` | Issue `#10` 已留评详述多源证据并手动关闭（open `auto-sentinel` = 0）；线上 3 个关联页面抽查 HTTP 200 正常，git 提交零改动 | **NO_PAGE_CHANGE（Issue `#10` 已闭环）** | 维持 `review_by: 2026-12-29` 定期复核窗；记录 `kaiju-omega-universe-meta` 本周第 1 次仅时间戳触发，若连续 7 天触发 ≥3 次且均无实质玩法变动，按 05 §2.9.1 移除 `data.0.updated` 字段降噪

## 2026-12-22 /weihu 哨兵核查闭环（Issue #6 & #7：Kaiju Alpha 降噪切指纹与 Fandom Wiki `revid=831`）
- 2026-12-22 | `monstersurvivors.plus/kaiju-alpha/` | 核查版本哨兵 `runs/50955365948` 新开 2 条待核查 Issue：① **Issue `#6`**（`kaiju-alpha-sulu-games`，指纹 `a507f26a5297d70a` → `19c16a7493191da1`）：确认为 12-21 提交 `3fc8132` 降噪正则生效后的预期首次切指纹；实时核对 Roblox 官方接口（`SULU OPPA` 群组 `706620526` 成员 `1,134,380`、`shout: null`，Place `127403135954624` 仍为 `Update 58`，无 Update 59 或新增描述码）及外部攻略源，确认无新活跃码；② **Issue `#7`**（`kaiju-alpha-fandom-status`，`revid` `827` → `831`，`2026-12-21T12:59:39Z`）：Fandom 主条目仅由 `Yazov1964` 补写 12-20 重新开放段落（提及新 UI、Godzilla 2024、Tiamat Boss 战与初期掉级 bug），并关联发现同日新建 `Godzilla 2024` 初版词条（`revid=830`，单源记 `400,000 Cells`/基础 HP `5,250`/4 前置条件，缺满级 HP 与速度，`Tiamat` 词条尚空）。因本站已于 12-21 覆盖 Update 58 回归与 4 码（含 `HEREYOURLEVEL`），按 00 §1.6 规则不无故改页或刷 `lastmod`，证据归档至 `_private/kaiju-alpha/sentinel-check-20261222.json` | 2 条 Issue 均已留评详述证据并手动关闭（`#6`/`#7` CLOSED，open `auto-sentinel` = 0）；线上文件与 git 提交零改动 | **NO_PAGE_CHANGE（Issue `#6` & `#7` 已闭环）** | 新线索（Godzilla 2024 解锁链与完整数值、Tiamat Boss 机制、初期掉级 bug 说明）并入原定 `review_by: 2026-12-25` 统一多源复核窗处理

## 2026-12-22 /zidong 启用 Kaiju Omega 每日版本哨兵
- 2026-12-22 | `monstersurvivors.plus` (`config/sentinel.json`) | 新增 `kaiju-omega-group-games`（群组 `879593332` 公开体验列表，正则剥离 `placeVisits`/`previousPageCursor` 噪声）与 `kaiju-omega-universe-meta`（`universeIds=10612180512` 稳定字段 `name/description/updated/rootPlaceId`），复用 `.github/workflows/version-sentinel.yml` 每日 UTC 02:17 `DETECT_ONLY` 巡检（只开 Issue + Gmail 通知，不改页面）| 本地双次 `--dry-run` 指纹稳定一致（`0744324af17aad5e`）+ 噪声/空列表/改名变异单测 PASS + `check_ci_deps` PASS + `git diff --check` PASS；云端手动触发 `runs/50955365948` 返回 `success`，自动建立并关闭基线 Issue `#8`、`#9`；独立 worktree 已清理 | **PUBLISHED（`eaa3f91`）** | 每日 UTC 02:17 自动巡检；受影响页 `/kaiju-omega/`、`/kaiju-omega/codes/`、`/kaiju-omega/kaiju-list/`

## 2026-12-22 /yanjiu 新增游戏专区：Kaiju Omega（GAME_HUB，现名 Kaiju Infinity UPDATE!!!）
- 2026-12-22 | `monstersurvivors.plus/kaiju-omega/` | CREATE 7 页 + 站级集成（`index.html` `#more-games`、`privacy-policy/index.html` `#kaiju-omega`、`sitemap.xml` [92 locs]、`config/integrations.json` 注册 GA/AdSense/信任页排除及 `ko-hub-js`）| 数据源：`data/kaiju-omega-{pages,codes,roster,media-manifest}.json`；生成器：`scripts/build_kaiju_omega_hub.py --as-of-updated --self-test --sync-shared`（纯 Python 标准库零第三方依赖）；素材：24 张实机与官方 WebP（2 宣传图 + 15 实机裁切怪兽图 + 7 实机 HUD/Boss Raid 帧，溯源见 `_private/kaiju-omega/media-provenance.json`，API 存档见 `_private/kaiju-omega/api-archive-20261222.json`）| 本地门禁全绿（三轮哈希幂等 11/11 PASS、内置双时钟/过期边界/历史归档回放/日期解耦/0 码零泄漏 `SELF_TEST` PASS、仓库版与 v3 版 `content_gate` 7 页 0 BLOCK/0 WARN、`--theme` 0 BLOCK、`--manifest` 24/24 0 BLOCK/0 WARN、`check_integrations` 98 HTML STATIC_PASS、`test_guard` 22/22 OK、`check_ci_deps` PASS、`_worker.js` 内部隔离 PASS、`image_audit` 7 页 1440/390 `0 findings`、Playwright 4 项交互回归 PASS）；本机 Codex 跨模型独立只读交叉复审三轮收口签核 `PASS_WITH_ADVISORIES`（B01–B04 及 Controls 日期回归 100% CLOSED，0 Blocker，报告见 `_private/kaiju-omega/codex-signoff-r3.md`）；线上 64 位原始字节全量验收（`_private/kaiju-omega/live-verify-final.json`，提交 `84fe96a`）：`7/9` 受检页面（6 个专区页 + 根首页 `/`）与 `9/9` 关键静态资源/`sitemap.xml` 原始响应 64 位 SHA-256 一致，`2/9` 含邮箱页（`/kaiju-omega/contact/` 与 `/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `9/9` PASS；根/深层随机 404 均返回 HTTP 404 且与 `84fe96a:404.html` 64 位一致（历史 `404.html` 本身无 `noindex`），5 项内部隔离路径全部 404，`/ads.txt` 裸路径与带参均 HTTP 200 且含 `pub-8830315294299920`；广告真实填充 `NOT_CHECKED` | **PUBLISHED（`b1aca68`..`84fe96a`）** | 止损检查日：2027-01-12～01-19（上线第 21–28 天）；`review_by: 2026-12-29` 复查官方兑换码；FAST 版本哨兵建议待站主回复“建”后再启用
  - `/kaiju-omega/` | 内容自查 PASS｜F9 Hub｜破盒通栏双轴 Hero + 6 怪兽实机直选条 + 6 任务卡 + 动态 Codes/阵容预览 + 改名辨认表 + 6 条 FAQ｜C+E｜KO-01..KO-12｜24 资产复用｜仓库 & v3 `content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`84fe96a`）
  - `/kaiju-omega/codes/` | 内容自查 PASS｜F1 Codes｜首屏 0 活跃码真相表 + Kaiju Alpha 误归属码对照表 + 官方查码步骤 + Boss Raid G-Coins 替代 + 西/葡/印尼速答｜C+E｜KO-05, KO-06, KO-11｜2 实机帧｜仓库 & v3 `content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`84fe96a`）
  - `/kaiju-omega/kaiju-list/` | 内容自查 PASS｜F4 Database｜首屏搜索 + 排序 + 6 分类按钮（390px 2×3 对称网格）+ 15 只实机怪兽全表（15/15 实机缩略图）+ 15 张 `#profile-*` 资料卡｜B+C+E｜KO-09｜15 实机裁切图标｜仓库 & v3 `content_gate` 0 BLOCK + `image_audit` 0 findings + Flyers 预选/排序/空搜/锚点解锁回归 PASS + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`84fe96a`）
  - `/kaiju-omega/controls-and-beginner-guide/` | 内容自查 PASS｜F8 Beginner｜首屏前 30 分钟 6 步编号清单 + PC/PlayStation/Mobile 三端实机键位表 + 4 HUD 资源槽｜B+E｜KO-07, KO-08, KO-10｜4 实机 HUD 帧｜仓库 & v3 `content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440 截图实看 PASS｜PUBLISHED（`84fe96a`）
  - `/kaiju-omega/boss-raid-and-g-coins/` | 内容自查 PASS｜F5 Location/Boss｜首屏高收益 Boss Raid 路线 + 单场 Supernova 掉落实机帧 + 5 步打法 + 3 世界事件轮换表 + F2P 肝终局路线｜B+C+E｜KO-10, KO-11, KO-12｜3 实机帧｜仓库 & v3 `content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440 截图实看 PASS｜PUBLISHED（`84fe96a`）
  - `/kaiju-omega/about/` | 内容自查 PASS｜other 专区信任页（无广告）｜Roblox API 与实机核验口径 + 非官方声明｜KO-01..KO-06｜专区图标｜仓库 & v3 `content_gate` 0 BLOCK + `check_integrations` 排除 AdSense PASS + 线上 64 位原始字节一致｜1440 截图实看 PASS｜PUBLISHED（`84fe96a`）
  - `/kaiju-omega/contact/` | 内容自查 PASS｜other 专区信任页（无广告）｜`contact@monstersurvivors.plus` 纠错与投稿入口｜KO-01｜专区图标｜仓库 & v3 `content_gate` 0 BLOCK + `check_integrations` 排除 AdSense PASS + 线上 CF 邮箱混淆解码还原 64 位一致｜1440/390 审计 PASS｜PUBLISHED（`84fe96a`）

## 2026-12-21 /weihu 事件更新（哨兵 Issue #5：Kaiju Alpha Update 58 新码同步与哨兵降噪）
- 2026-12-21 | `monstersurvivors.plus/kaiju-alpha/` | 响应版本哨兵 Issue `#5`（`kaiju-alpha-sulu-games`，检测 Update 58 公开上架指纹变化）：① 核对 Roblox 官方接口（Place `127403135954624` 持续在线，SULU OPPA 群组成员更新为 `1,119,153`）与独立攻略源（ProGameGuides + Destructoid），在 `data/kaiju-alpha-codes.json` 增补 2 个 Update 58 回归期新码 `RETURN`（25x Levels x2）与 `HEREYOURLEVEL`（50x Levels x4），同步三语状态说明；② 优化 `scripts/build_kaiju_alpha_hub.py` 动态 FAQ 与中段历史回放自测（零硬编码泄漏），原子重建 9 个专区页（核心受影响：`/kaiju-alpha/`、`/kaiju-alpha/codes/`、`/kaiju-alpha/es/codigos/`、`/kaiju-alpha/pt/codigos/`，其余 5 页页脚 Recent Updates 动态计数由 2 同步为 4）；③ 修复 `config/sentinel.json` 中 `kaiju-alpha-sulu-games` 未过滤 `placeVisits`/`previousPageCursor` 导致的每日误报隐患（新增 `extract` 正则剥离动态字段，实测 2 次线上稳定一致且空列表/Update 59 立即变指纹）| 本地门禁全绿（三轮哈希幂等 PASS、EN/ES/PT 自测 PASS、`content_gate` 7 内容页 0 BLOCK、`--theme` 0 BLOCK、`--manifest` 27/27 0 BLOCK、`check_ci_deps` PASS、`verify-release.ps1` 91 HTML STATIC_PASS + `test_guard` 22/22 OK、`image_audit` 4 核心页 1440/390 `0 findings` 且双端截图人工实看 PASS）；线上 64 位原始字节全量验收 `ALL_PASSED=True`（`9/11` 受检页与 `9/9` 关键静态资源/`sitemap.xml` 原始 64 位一致，`2/11` 含邮箱页经 CF 解码还原 64 位一致，最终 `11/11` PASS；2 项 404、5 项内部隔离 404、`/ads.txt` 裸/带参 200 均 PASS）| **PUBLISHED（`3fc8132`，`fixes #5` 自动关单）** | 复查触发：`review_by: 2026-12-25` 核实 4 码实兑及时长门槛；哨兵下次运行将自动切入降噪后新指纹 `19c16a7493191da1`

## 2026-12-21 /yanjiu Kaiju Alpha 增补与 Update 58 同步（GAME_HUB 迭代 + ES/PT 本地化）
- 2026-12-21 | `monstersurvivors.plus/kaiju-alpha/` | UPDATE 7（全专区同步 2026-12-20 官方回归 Update 58 [Godzilla 2024 & Revamp map，Place `127403135954624`]，首页强化 `#what-happened` 时间线/正版 vs MSEGI 假服对照表/FAQ）+ CREATE 2（纯西班牙语 `/kaiju-alpha/es/codigos/` + 纯巴葡 `/kaiju-alpha/pt/codigos/`，配三向对等 `hreflang`）+ 共享同步（`index.html` `#more-games`、`sitemap.xml`、`config/integrations.json`、`config/sentinel.json`、`assets/kaiju-alpha/hub.js` 多语言复制标签、`scripts/build_kaiju_alpha_hub.py` 改为纯 Python 标准库零第三方依赖）| 数据源：`data/kaiju-alpha-{pages,codes,roster}.json`；API 证据归档：`_private/kaiju-alpha/api-archive-20261221.json`；长尾闭环见 `_private/kaiju-alpha/RESEARCH.md`（4 行 CSV → 2 任务全闭环：UPDATE 1 组 + CREATE 2 页，不另建 `/kaiju/` 防实体蚕食）| 本地门禁全绿（三轮哈希幂等 PASS、EN/ES/PT 0/1/2/3 码及 `hreflang` 内存回归 `SELF_TEST` PASS、`content_gate` 7 内容页 0 BLOCK/0 WARN、`--theme` 0 BLOCK、`--manifest` 27/27 0 BLOCK、`check_integrations` 91 页 STATIC_PASS、`test_guard` 22/22 OK、`check_ci_deps` PASS、`git diff --check` 0、`image_audit` 9 页 1440/390 `0 findings`、Playwright 三语剪贴板降级/语言切换/品牌回跳/Tier 筛选/手机菜单全 PASS）；线上 64 位原始字节全量验收 `ALL_PASSED=True`（`9/11` 受检页面与 `9/9` 关键静态资源/`sitemap.xml` 原始响应 64 位 SHA-256 一致，`2/11` 含邮箱页 `/kaiju-alpha/contact/` 与 `/privacy-policy/` 经 CF 邮箱混淆可逆解码还原后 64 位一致，最终内容验收 `11/11` PASS；根/深层随机 404 返回 404 且与 `065bdbb:404.html` 64 位一致，5 个内部路径返回 404，`/ads.txt` 裸/带参 200 `text/plain`，`sitemap.xml` 85 locs 有效 XML；广告真实填充 `NOT_CHECKED`）| **PUBLISHED（`49fe8a7`..`065bdbb`）** | 复查触发：`review_by: 2026-12-25` 核实 Update 58 实兑与 Godzilla 2024 排位数据；止损检查日沿用 2027-01-08～01-15
  - `/kaiju-alpha/` | UPDATE｜内容自查 PASS｜F9 Hub｜首屏绿色 Update 58 Live 状态栏 + `#what-happened` 时间线与正版 Place `127403135954624` vs MSEGI/SEJME 假服对照表 + FAQ｜C+E｜KA-12, KA-13, KA-14｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`065bdbb`）
  - `/kaiju-alpha/codes/` | UPDATE｜内容自查 PASS｜F1 Codes｜三语切换条 + Update 58 回归状态 + 官方直链 + 2 码一键复制 + `hreflang` 三向对等｜C+E｜KA-04, KA-05, KA-12, KA-14｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`065bdbb`）
  - `/kaiju-alpha/es/codigos/` | CREATE｜内容自查 PASS｜F1 Codes（`lang="es"`）｜纯西语首屏 Update 58 状态 + 2 码一键复制（`Copiar`/`Copiado`/`Copiar manual`）+ 5 步 Options 兑换图文 + 假服警告 + 西语 FAQ + `hreflang`｜F+C+E｜KA-04, KA-05, KA-12, KA-14｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 剪贴板降级 PASS + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`065bdbb`）
  - `/kaiju-alpha/pt/codigos/` | CREATE｜内容自查 PASS｜F1 Codes（`lang="pt-BR"`）｜纯巴葡首屏 Update 58 状态 + 2 码一键复制（`Copiar`/`Copiado`/`Copiar manualmente`）+ 5 步 Options 兑换图文 + 假服警告 + 巴葡 FAQ + `hreflang`｜F+C+E｜KA-04, KA-05, KA-12, KA-14｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 剪贴板降级 PASS + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`065bdbb`）
  - `/kaiju-alpha/tier-list/`、`/kaiju-alpha/cells-and-leveling/`、`/kaiju-alpha/unlocks-and-locations/`、`/kaiju-alpha/about/`、`/kaiju-alpha/contact/` | UPDATE｜内容自查 PASS｜同步 Update 58 回归日期、Godzilla 2024 待排位提示与地图重制提醒；`content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位验收 PASS（`/contact/` CF 邮箱解码一致）｜PUBLISHED（`065bdbb`）

## 2026-12-18 /yanjiu 新增游戏专区：Kaiju Alpha（GAME_HUB）
- 2026-12-18 | `monstersurvivors.plus/kaiju-alpha/` | CREATE 7 页 + 站级集成（`index.html` `#more-games`、`privacy-policy/index.html` `#kaiju-alpha`、`sitemap.xml`、`config/integrations.json`、`config/sentinel.json` 新增 `kaiju-alpha-sulu-games` 与 `kaiju-alpha-fandom-status`）| 数据源：`data/kaiju-alpha-{pages,codes,roster,media-manifest}.json`；生成器：`scripts/build_kaiju_alpha_hub.py --as-of-updated --self-test`；素材：27 张真实游戏内模型/UI/实录 WebP（溯源见 `_private/kaiju-alpha/media-provenance.json`，原始 API 归档见 `_private/kaiju-alpha/api-archive-20261218.json`）| 本地门禁全通过（三轮哈希幂等 PASS、0/1/2/3 码及单过期/复核/live=False 全内存回归 PASS、`content_gate` 7 页 0 BLOCK、`--theme` 0 BLOCK、`--manifest` 27/27 零差集、`check_integrations` 89 页 STATIC_PASS、`test_guard` 22/22 OK、`_worker.js` 隔离路由 PASS、`image_audit` 1440/390 7 页 `0 findings`、Playwright 4 项交互 PASS）；本机 Codex 独立只读交叉复审三轮收口签核 `PASS_WITH_ADVISORIES`（11/11 CLOSED，0 Blocker，报告见 `_private/kaiju-alpha/codex-signoff-final.md`）；线上 64 位原始字节全量验收 `ALL_PASSED=True`（`7/9` 受检页面与 `9/9` 关键静态资源/sitemap 原始响应 64 位 SHA-256 一致，`2/9` 含邮箱页 `/kaiju-alpha/contact/` 与 `/privacy-policy/` 经 CF 邮箱混淆可逆解码还原后 64 位一致，最终内容验收 `9/9` PASS；根/深层随机 404 返回 404 且与 `589ba3e:404.html` 64 位一致，5 个内部路径返回 404，`/ads.txt` 裸/带参 200 `text/plain`，`sitemap.xml` 83 locs 有效 XML；广告真实填充 `NOT_CHECKED`）；版本哨兵手动触发运行 `success`（`runs/50242520342`，已自动建立并关闭基线 Issue `#3`/`#4`）| **PUBLISHED（`6183f38`..`589ba3e`）** | 止损检查日：2027-01-08～01-15（上线第 21–28 天）；`review_by: 2026-12-25` 复核正版回归；FAST 版本哨兵已上线生效（每日 UTC 02:17）
  - `/kaiju-alpha/` | 内容自查 PASS｜F9 Hub｜首屏状态栏+6 任务卡+Codes/S+ 预览｜C+E｜KA-01..KA-08｜27 资产复用｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`589ba3e`）
  - `/kaiju-alpha/codes/` | 内容自查 PASS｜F1 Codes｜首屏 Dec 3 社区报告私有化警示+2 码复制表｜C+E｜KA-01..KA-05｜1 实拍 Options UI 图｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 模拟剪贴板拒绝降级 PASS（未测 OS 剪贴板写入）+ 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`589ba3e`）
  - `/kaiju-alpha/tier-list/` | 内容自查 PASS｜F3 Tier List｜首屏 S+~C 18 怪兽真图网格｜C+E｜KA-08｜18 怪兽图标+1 实机战图｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 筛选/搜索/预选/锚点解锁真值表 PASS + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`589ba3e`）
  - `/kaiju-alpha/cells-and-leveling/` | 内容自查 PASS｜F8 Beginner｜首屏前 30 分钟 6 步清单｜B+E｜KA-06, KA-07, KA-10｜3 实机/UI 截图+4 图标｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`589ba3e`）
  - `/kaiju-alpha/unlocks-and-locations/` | 内容自查 PASS｜F5 Location｜首屏快速路线+沙漠拱门实录图｜B+C+E｜KA-08, KA-09, KA-11｜3 实录/场景图+10 图标｜`content_gate` 0 BLOCK + `image_audit` 0 findings + 线上 64 位原始字节一致｜1440/390 截图实看 PASS｜PUBLISHED（`589ba3e`）
  - `/kaiju-alpha/about/` | 内容自查 PASS｜other 专区信任页（无广告）｜独立编辑口径与数据源说明｜KA-01..KA-08｜品牌图标｜`content_gate` 0 BLOCK + `check_integrations` 排除 AdSense PASS + 线上 64 位原始字节一致｜1440 截图实看 PASS｜PUBLISHED（`589ba3e`）
  - `/kaiju-alpha/contact/` | 内容自查 PASS｜other 专区信任页（无广告）｜`contact@monstersurvivors.plus` 纠错入口｜KA-01｜品牌图标｜`content_gate` 0 BLOCK + `check_integrations` 排除 AdSense PASS + 线上 CF 邮箱混淆解码还原 64 位一致｜1440 截图实看 PASS｜PUBLISHED（`589ba3e`）

## 2026-12-17 /yanjiu 新增游戏专区：Mechs vs Kaiju's Ragdoll（GAME_HUB）
- 2026-12-17 | `monstersurvivors.plus/mechs-vs-kaiju-s-ragdoll/` | CREATE 7 页 + 站级集成（`index.html` `#more-games`、`privacy-policy/index.html` `#mechs-vs-kaiju-s-ragdoll`、`_worker.js` 屏蔽 `/data/*` 与 `/_private/*`、`.gitignore` 排除 `/_private/`、`sitemap.xml`、`config/integrations.json`）| 数据源：`data/mechs-vs-kaiju-s-ragdoll-{pages,codes,mechs,media-manifest}.json`；生成器：`scripts/build_mvkr_hub.py --as-of-updated`；素材：22 张干净实机/官方 WebP（溯源见 `_private/mechs-vs-kaiju-s-ragdoll/media-provenance.json`）| 本地门禁全绿（三轮哈希幂等 PASS、`content_gate` 5 内容页 0 BLOCK、`content_gate --theme` 0 BLOCK、`check_integrations` 82 页 STATIC_PASS、`test_guard` 22/22 OK、`image_audit` 1440/390 `0 findings`、交互筛选/锚点解锁/手机菜单 PASS、两轮本机 Codex 独立只读交叉复审检出 B01–B05 与 A01–A05 全部收口清零）；线上 64 位原始字节验收 `ALL_PASSED=True`（7/7 页面 + 静态资源 + sitemap 200 哈希一致，`/contact/` CF 邮箱混淆解码一致，`/ads.txt` 裸/带参 200，`/data/`/`/_private/`/`/scripts/`/`/PAGE_ROADMAP.md` 全返回 404；广告真实填充 `NOT_CHECKED`）| **PUBLISHED（`c65e442`..`89637b0`）** | 止损检查日：2027-01-07～01-14；FAST 版本哨兵建议：监测 Roblox Games API (`universeIds=10775016983`)，待站主回复“建”后再配置
  - `/mechs-vs-kaiju-s-ragdoll/`（F9 Hub，C+E）：PASS
  - `/mechs-vs-kaiju-s-ragdoll/codes/`（F1 Codes，C+E）：PASS
  - `/mechs-vs-kaiju-s-ragdoll/tier-list/`（F3 Tier List，B+C+E）：PASS
  - `/mechs-vs-kaiju-s-ragdoll/beginner-guide/`（F8 Beginner，B+E）：PASS
  - `/mechs-vs-kaiju-s-ragdoll/updates-and-bosses/`（F5 Boss/Updates，B+E）：PASS
  - `/mechs-vs-kaiju-s-ragdoll/about/`（专区信任页，无广告）：PASS
  - `/mechs-vs-kaiju-s-ragdoll/contact/`（专区信任页，无广告）：PASS

## 2026-12-06 /weihu 事件更新（iOS v2.7.5 & Google Play 2026-11-16）
- 2026-12-06 | monstersurvivors.plus 事件更新 | UPDATE 10（`/versions/`、`/ios/`、`/best-builds/`、`/guides/beginner-guide`、`/guides/upgrades`、`/guides/weapon-combos`、`/guides/best-starting-weapons/`、`/guides/gilded-cores/`、`/tier-list/heroes`、`/jp/guides/saikyou/`）+ `sitemap.xml` | 同步官方 iOS App Store `v2.7.5`（2026-12-02）与 Google Play（2026-11-16）更新记录，更正 `/ios/` 原生 App 上架事实；全部保留 TDK/H1/canonical/广告/GA | 10 页 `content_gate` 0 BLOCK、`check_integrations` 75 页 STATIC_PASS、`test_guard` 22/22 通过、42 块 JSON-LD 通过、11/11 线上核对 200 命中新内容 | PUBLISHED（`44af933`） |

## 2026-12-06 /zidong 版本哨兵配置
- 2026-12-06 | monstersurvivors.plus 内容自动化 | 启用版本哨兵 `DETECT_ONLY`（`MS-SENTINEL-IOS` + `MS-SENTINEL-GP`，每日 UTC 02:17，GitHub Issue + Gmail 汇总），加固 `_worker.js` 屏蔽 `.github/`；`MS-COMP-WATCH` 暂不建 | `RUN_PASS`（提交 `304337c`，手动运行 `runs/47630689281` 21s 通过，已生成关闭基线 Issue #1/#2；3 项 Gmail Secrets 已核对齐全，首次定时触发待次日验证） |

## 2026-12-06 /buquan 补全
- 2026-12-06 | monstersurvivors.plus 全站补全 | CREATE 2（`/guides/pets/`、`/guides/crashing-fix/`）+ UPDATE 5（`/heroes/echo/`、`/guides/bosses/`、`/guides/levels/`、`/guides/stats/`、`/guides/best-gear-set`）+ DEFER 3（blessed weapons/s currency、status effects、日文引き継ぎ）+ SKIP 16 | 格式 other/fix，增量 A/C/E | 内容自查 PASS（7页 content_gate 0 BLOCK、check_integrations 75页通过、test_guard 22/22通过、image_audit 0 findings、1440/390 截图实看通过，9/9 线上核对 200 命中新内容） | PUBLISHED（`0663f16`） | 下次月度复盘复查新页收录与 3 项 DEFER 证据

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
