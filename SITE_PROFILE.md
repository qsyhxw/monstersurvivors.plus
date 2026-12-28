# SITE_PROFILE.md

2026-10-29集成登记：config/integrations.json为唯一机器期望；config/integrations.baseline-2026-10-29.json保留施工前首次盘点。scripts/check_integrations.py扫描根发布目录全部HTML，按PAGE_ROADMAP授权说明比较基线；scripts/test_guard.py为22项反例测试。根目录手写HTML为Git可恢复生成源，无构建器。_worker.js禁止内部MD/config/scripts公开访问。信任页/404不加载广告，保留原有GA统计；日文两页统一现有AdSense加载器及client。无远端强制门禁，不宣称后台采集或真实填充已核实。

> 用途：为后续页面创建、SEO 优化、内部链接和 GSC 分析提供稳定的站点事实、意图分工和编辑边界。最后核对：2026-08-24。

## 1. 站点定位

| 项目 | 当前结论 |
| --- | --- |
| 站点 | `monstersurvivors.plus` |
| 类型 | Monster Survivors App 的静态多语言攻略、Wiki、Tier List、Build 和 FAQ 站 |
| 默认语言 | 英文 |
| 核心目标 | 帮助玩家理解 App 版本内容，选择英雄、武器、装备和升级路线，并快速进入游戏或找到版本信息 |
| 主要受众 | 新玩家、想比较武器/英雄/Build 的玩家、遇到升级或 Boss 问题的玩家、通过本地语言搜索的玩家 |
| 站点阶段 | 增长阶段：曝光扩张明显，但近期 CTR 和平均排名承压，需要优先做意图分工和摘要匹配 |
| 内容策略 | 以可验证的实用攻略为主，不做未经证实的代码、Mod、掉率、伤害或官方身份声明 |

官方事实边界：目前可确认的基础信息来自 [Google Play 上的 Monster Survivors 官方页面](https://play.google.com/store/apps/details?hl=en_GB&id=games.rivvy.monstersurvivors)：名称为 Monster Survivors，开发者为 VOODOO，页面描述为 RPG/roguelike、单人体验，存在角色成长和 Boss 战，并面向 Android/Windows。版本、平台、功能和商店描述会变化，写入页面前应重新核对官方来源。

## 2. 语言与站点架构

| 语言/市场 | 当前入口或页面 | 备注 |
| --- | --- | --- |
| 英文 | `/`、`/guides/`、`/tier-list/`、`/best-builds/`、`/heroes/`、`/weapons-database/`、`/wiki/` | 主站和主要搜索入口 |
| 日文 | `/jp/guides/kouryaku`、`/jp/guides/saikyou/`、`/jp/codes/` | 已覆盖攻略、最强、代码三类核心意图 |
| 中文 | `/zh/guides/gonglue` | 当前有攻略入口，与英文、日文攻略入口构成已确认对应组 |
| 韩文 | `/guides/gongnyak` | 现有本地化页面；未自动与所有语言页添加 hreflang |
| 俄文 | `/guides/gaid` | 现有本地化页面；未自动与所有语言页添加 hreflang |

### hreflang 现行规则

目前真正对应的攻略入口组为：

| hreflang | URL |
| --- | --- |
| `en` | `https://monstersurvivors.plus/guides/` |
| `ja` | `https://monstersurvivors.plus/jp/guides/kouryaku` |
| `zh` | `https://monstersurvivors.plus/zh/guides/gonglue` |
| `x-default` | `https://monstersurvivors.plus/guides/` |

只在页面主题、功能和正文覆盖真正对应时扩展该组。`/jp/guides/saikyou/`、`/jp/codes/` 等日文专属页面没有自动对应的英文/中文/韩文/俄文版本，不应为了语言数量强行添加 hreflang。

## 3. 页面地图与内容资产

### 核心 Hub

- `/guides/`：英文攻略总入口。
- `/resources/`：资源决策 Hub，统一连接 Gilded Cores、Pandora's Box、Gear、Upgrade Materials 和 Resource Farming。
- `/tier-list/`：Tier List 总入口。
- `/best-builds/`：Build 总入口。
- `/heroes/`：英雄目录及英雄详情。
- `/weapons-database/`：武器数据库及武器详情。
- `/wiki/`：Wiki/百科入口。
- `/codes/`：英文代码入口；`/jp/codes/` 是日文代码入口。
- `/versions/`：版本、更新或版本边界信息入口。
- `/play/`、`/download/`、`/ios/`：进入游戏、下载和平台相关入口。
- `/faq/` 下是 FAQ；`/contact/`、`/privacy-policy/`、`/terms/` 是信任与合规页面。

### 攻略和专题

现有英文攻略覆盖 beginner、best weapons、best starting weapons、best hero、best gear set、upgrades、gilded cores、Pandora’s Box、weapon combos、weapon evolution、secret weapons、tips and tricks、achievements、bosses、levels、stats、trophy、PS5 和相关专题。页面创建前必须先检查这些现有页面，避免同主题新建重复 URL。

现有 Tier List 包括：

- `/tier-list/heroes`：英雄排名。
- `/tier-list/weapons`：武器排名，承接 `weapon tier list`。

现有英雄详情包括 `arcanix`、`balencio`、`echo`、`knight`、`mage`、`miyu`；现有武器详情包括 axe、chain lightning ring、crossbow and throwing knife、fist、frostbite、holy book and fire wand、holy cross、magic staff、plasma gun、rocket launcher、shotgun、steel sword、wooden wand 和 Voodoo weapons guide。

## 4. 搜索意图分工

这是当前最重要的页面归属表。优化页面时先保持归属，再决定是否需要新页。

| 主意图 | 首选页面 | 页面必须回答什么 | 不应承担什么 |
| --- | --- | --- | --- |
| 综合攻略、`monster survivors guide` | `/guides/` | 从入门到专题的导航和下一步选择 | 不复制每篇专题全文 |
| 资源导航、`monster survivors resources` | `/resources/` | 根据当前资源问题选择 Gilded Cores、Pandora's Box、Gear、Upgrades 或安全 farming 页面 | 不提供未经验证的固定价格、掉落量或通用 farming 数字 |
| 最佳武器、按场景选武器 | `/guides/best-weapons` | crowd clear、boss damage、first weapon、按角色/场景的推荐 | 不做完整武器排名榜主页面 |
| 武器 Tier List | `/tier-list/weapons` | 明确排序标准、梯度、版本判断和武器定位 | 不复制 best weapons 推荐长文 |
| 武器组合和协同 | `/guides/weapon-combos` | 组合、协同、进化路线、替换规则 | 不使用泛化的 best weapons 标题 |
| 新账号第一把武器 | `/guides/best-starting-weapons/` | first weapon、new account、what to pick first | 不承接泛化 `best weapons tier list` |
| 完整构筑 | `/best-builds/` | 可执行的武器/英雄/装备组合 | 不取代单一武器或升级专题 |
| 最佳英雄选择 | `/guides/best-hero` | 按玩法、阶段和目标选择英雄 | 不取代英雄 Tier List |
| 英雄排名 | `/tier-list/heroes` | 英雄梯度和排序依据 | 不复制 best hero 选择指南 |
| 装备组合 | `/guides/best-gear-set` | 装备搭配和适用 Build | 不泛化为所有升级问题 |
| 升级优先级 | `/guides/upgrades` | 资源分配、升级顺序、长期收益 | 不做泛泛的 best build 汇总 |
| Gilded Cores | `/guides/gilded-cores/` | 核心机制、获取/使用边界和升级建议 | 不把所有资源问题混在一起 |
| 日文综合攻略 | `/jp/guides/kouryaku` | `モンスターサバイバーズ攻略`、`モンスターサバイバル攻略`、武器、英雄、Build、初心者向け | 不取代日文最强或代码专页 |
| 日文最强 | `/jp/guides/saikyou/` | `モンスター サバイバー 最強`、`モンスター サバイバル 最強`、`モンバサ 最強`、最强武器/英雄/装备/Build | 不复制综合攻略首段和代码信息 |
| 日文代码 | `/jp/codes/` | `モンスター サバイバル コード`、`モンスター サバイバル ギフト コード` | 不发布未确认代码 |

### 当前蚕食重点

- `best weapons` 同时触发 `/guides/best-weapons`、`/tier-list/weapons`、`/guides/best-starting-weapons/` 和 `/guides/weapon-combos`。通过标题、H1、首段、链接文本和独有表格明确四者边界。
- `best weapons tier list` 的主入口应逐步让 `/tier-list/weapons` 承担；`/guides/best-weapons` 链接过去时要明确“查看完整排名”。
- `best hero` 在 `/tier-list/heroes`、`/tier-list/`、`/best-builds/`、`/guides/best-hero` 之间分散。`/guides/best-hero` 应强化选择方法和内部链接，不新建第二个英文英雄页。
- `best build`、`best gear`、`gilded cores` 会触发 `/guides/upgrades`。升级页应突出升级顺序和资源分配，减少泛化的最佳构筑表述。
- 日文攻略变体集中触发 `/jp/guides/kouryaku`，但此前 CTR 明显偏低，标题、H1、首段和 description 必须直接显示日文搜索变体及攻略范围。

## 5. GSC 基线与分析方法

### 项目 GSC 配置

- GSC Property：`sc-domain:monstersurvivors.plus`
- GSC 数据目录：`D:\Codex\GSC数据\monstersurvivors.plus`
- 分析时显式把上述 property 作为 `siteUrl` 传给 GSC 工具；不要只依赖全局默认站点。

数据文件位于 `D:\Codex\GSC数据\monstersurvivors.plus`。分析时分清两套数据：

- 日汇总/按月数据用于站点总曝光、点击、CTR、平均排名和生命周期趋势。
- Query + Page 联合数据用于查询词到 Landing Page 映射、页面蚕食、页面机会和 CTR 问题。
- 联合数据是筛选子集，不能与日汇总相加。

### 建站以来基线（截至 2026-08-19）

| 指标 | 结果 |
| --- | --- |
| 日汇总范围 | 2025-09-08 至 2026-08-19，共 346 个日行 |
| 首次曝光 | 2025-09-09 |
| 首次点击 | 2026-01-13 |
| 累计点击 | 2,746 |
| 累计展示 | 28,033 |
| 加权 CTR | 9.80% |
| 加权平均位置 | 6.25 |
| Query + Page 行数 | 3,212 |
| 联合数据查询数/页面数 | 146 个查询、45 个页面 |
| 联合数据点击/展示 | 916 / 6,866 |

### 月度趋势

完整月份中，2026-07 是当前峰值月：748 clicks、6,411 impressions。2026-08 数据截至 8 月 19 日为 477 clicks、5,662 impressions，不能直接和完整月比较。

最近 30 天相对前 30 天：点击约 `+13.6%`、展示约 `+66.6%`，但 CTR 从约 `13.10%` 降至 `8.93%`，平均位置从约 `5.78` 变为 `7.03`。这表示站点正在获得更多非核心/较低排名曝光，下一步优先优化摘要匹配、页面归属和排名 4–15 的页面，不要只追求新增 URL 数量。

### 重点页面基线

以下是此前 Query + Page 数据中最值得持续观察的页面：

| 页面 | 展示 | 点击 | CTR | 平均位置 | 判断 |
| --- | ---: | ---: | ---: | ---: | --- |
| `/guides/best-weapons` | 1,184 | 205 | 17.31% | 4.82 | 核心流量页；保留推荐意图并让 tier list 分流 |
| `/tier-list/` | 731 | 173 | 23.67% | 5.25 | 强入口；继续向武器/英雄子页分流 |
| `/zh/guides/gonglue` | 335 | 130 | 38.81% | 3.76 | 高 CTR 本地化入口 |
| `/guides/` | 783 | 92 | 11.75% | 6.55 | 综合导航页 |
| `/tier-list/heroes` | 381 | 90 | 23.62% | 4.46 | 英雄排名主页面 |
| `/best-builds/` | 363 | 30 | 8.26% | 7.47 | Build 主入口，需要保持与升级/装备页分工 |
| `/jp/guides/kouryaku` | 1,166 | 14 | 1.20% | 7.96 | 最大 CTR 机会，已优化标题、H1、首段和 description |
| `/tier-list/weapons` | 105 | 10 | 9.52% | 6.78 | 有排名机会，应强化 Weapon Tier List 主旨 |
| `/guides/weapon-combos` | 278 | 3 | 1.08% | 10.03 | 组合意图排名不远但摘要点击弱 |
| `/guides/best-starting-weapons/` | 237 | 6 | 2.53% | 10.41 | 应专注新账号和 first weapon |
| `/guides/upgrades` | 158 | 6 | 3.80% | 14.94 | 资源分配与升级优先级机会 |

这些数字是历史快照，不代表实时 GSC。新一轮月度分析应以最新导出或已授权的 GSC 分析工具为准。

## 6. 内部链接拓扑

推荐的导航关系：

```text
/guides/
├── /guides/best-weapons
│   ├── /tier-list/weapons
│   ├── /guides/weapon-combos
│   └── /guides/best-starting-weapons/
├── /guides/best-hero
│   └── /tier-list/heroes
├── /best-builds/
├── /guides/best-gear-set
└── /guides/upgrades

/resources/
├── /guides/gilded-cores/
├── /guides/pandoras-box/
├── /guides/best-gear-set
├── /guides/upgrades
├── /guides/levels/
└── /best-builds/

/jp/guides/kouryaku
├── /jp/guides/saikyou/
├── /jp/codes/
├── /guides/best-weapons
├── /tier-list/heroes
└── /guides/best-gear-set

/jp/guides/saikyou/
├── /tier-list/weapons
├── /tier-list/heroes
├── /weapons-database/
├── /heroes/
└── /guides/best-gear-set
```

链接目标必须是可索引的相关页面。不要把 `strategies/`、`faq/monster-survivors-mod-apk.html`、`guides/boss-battles.html`、`guides/maps.html`、`guides/weapon-choice.html` 作为主导航目标，因为这些页面当前 noindex 或 canonical 指向其他页面。

## 7. SEO 与技术约定

### Metadata

- Title 以真实搜索意图和玩家收益为核心，避免所有页面都使用相同的 `Monster Survivors App攻略` 或 `Best Guide` 模板。
- H1 必须与页面主题一致；首段要让搜索者立即知道这是推荐、排名、组合、升级、日文攻略或代码页面中的哪一种。
- Description 是搜索摘要的补充，不应堆关键词；重点页面的主要日文变体、`武器`、`ヒーロー`、`ビルド`、`初心者向け攻略` 等词应在自然句中出现。
- `meta keywords` 可以保留兼容历史，但不能作为唯一的关键词覆盖位置。
- JSON-LD 只描述页面真实提供的内容，URL 使用 canonical 的公开地址。

### URL 和索引

- 目录型页面通常使用尾斜杠，如 `/jp/codes/`、`/jp/guides/saikyou/`。
- 平面 HTML 页面通常使用无尾斜杠的公开 URL，如 `/guides/best-weapons`、`/tier-list/weapons`、`/jp/guides/kouryaku`。
- `/tier-list/weapons` 当前应保持可索引；曾经的 301 已由用户移除，不要重新加回，除非用户另行要求迁移。
- sitemap 只列可索引主 URL，并保持与 canonical、内部链接的尾斜杠规则一致。
- 不对不相等的语言版本添加 hreflang；已确认的攻略入口组必须双向一致。

### 运行与商业脚本

- 当前页面使用 Google Analytics ID `G-511JG9F2HD` 和 AdSense client `ca-pub-8830315294299920`。修改页面时保留现有脚本和加载位置，确保每页各加载一次，不要复制脚本。
- 外部 CDN 目前包括 Tailwind、Google Fonts 和 Font Awesome。除非解决明确问题，不要替换为新的依赖或新增不必要的网络请求。
- 站点适合继续使用静态 HTML；局部页面优化优先于全站框架迁移。

## 8. 编辑边界和更新触发器

### 不应直接写入页面的内容

- 未经官方确认的兑换码、活动、版本号、平台支持、开发者声明。
- 没有测试或数据来源的精确伤害、掉率、胜率、排名和“最佳”绝对结论。
- 以 SEO 为目的的关键词列表、CTR、GSC 表格和内部工作备注。
- 诱导下载 Mod/APK、绕过付费或无限资源的承诺。

### 应重新检查的情况

- Google Play 或官方渠道出现新版本、平台、功能或名称变化。
- GSC 新月度数据显示某组查询的主页面改变、CTR 下降、平均位置恶化或多个页面争夺同一词。
- 新建页面前发现已有页面覆盖相同意图。
- 修改 URL、尾斜杠、canonical、301、noindex 或 hreflang。
- 发布代码、Build 数值、Tier List 结论或任何会随版本变化的具体判断。

## 9. 当前工作优先级

1. 观察已优化的 `/jp/guides/kouryaku`，确认日文攻略变体的 CTR 是否改善。
2. 继续区分 `/tier-list/weapons` 与 `/guides/best-weapons`，让 Weapon Tier List 承担排名主意图。
3. 优化 `/guides/weapon-combos` 的组合/协同摘要和独有规则。
4. 保持 `/guides/best-starting-weapons/` 聚焦 first weapon、新账号和首次选择。
5. 保持 `/guides/upgrades` 聚焦升级优先级、资源分配和 Gilded Cores 关系。
6. 在日文页之间维持“攻略 → 最强/代码”和“最强 → 武器/英雄/装备”的清晰链路。
7. 在没有新的 Query + Page 证据前，不要批量创建泛化的同义词页面。

## 10. 内容自动化（2026-12-06 启用）

- 仓库与分支：`qsyhxw/monstersurvivors.plus`（`main`），只读通知不改页面；工作流：`.github/workflows/version-sentinel.yml`；脚本：`scripts/site_watch.py`；配置：`config/sentinel.json`。
- 通知渠道：GitHub Issue（标签 `auto-sentinel`）+ Gmail 汇总（`GMAIL_USERNAME` / `GMAIL_APP_PASSWORD` / `PATCH_ALERT_EMAIL`，由站主在仓库 Secrets 配置）。
- 暂停方式：删除或注释 `.github/workflows/version-sentinel.yml` 中的 `schedule` 块，保留 `workflow_dispatch`。

| 候选ID | 来源 | 模式 | 频率（UTC） | 标签 | 状态 |
| --- | --- | --- | --- | --- | --- |
| `MS-SENTINEL-IOS` | iTunes Lookup API（`id=6463493974`，VOODOO `games.rivvy.monstersurvivors`） | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 已启用（含 Gmail 通知） |
| `MS-SENTINEL-GP` | Google Play 商店页 `Updated on`（`games.rivvy.monstersurvivors`） | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 已启用（含 Gmail 通知） |
| `KA-SENTINEL-GAMES` | Roblox 官方蓝标群组 `SULU OPPA` (`706620526`) 公开游戏列表指纹 | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 2026-12-18 启用（`runs/50242520342`，基线 Issue `#3`） |
| `KA-SENTINEL-WIKI` | Fandom `Kaiju_Alpha` 主条目修订号与时间戳 | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 2026-12-18 启用（`runs/50242520342`，基线 Issue `#4`） |
| `KO-SENTINEL-GAMES` | Roblox 群组 `KAIJU OMEGA` (`879593332`) 公开体验列表指纹（剥离动态计数/游标） | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 2026-12-22 启用（`runs/50955365948`，基线 Issue `#8`） |
| `KO-SENTINEL-META` | Roblox Games API (`universeIds=10612180512`) 稳定字段（`name/description/rootPlaceId`，2026-12-25 降噪剔除毫秒级 `updated`） | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 2026-12-22 启用，2026-12-25 降噪（`748ccf0`，基线 `#22`，云端实测 `runs/51762218425` PASS） |
| `KI-SENTINEL-META` | Roblox Games API (`universeIds=10792666023`) 稳定字段（`name/description/price/updated/rootPlaceId`） | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 2026-12-25 启用（`runs/51727601021`，监测 500 Robux 免费转正与更新） |
| `KI-SENTINEL-GAMES` | Roblox 群组 `Kaiju Impact` (`755497094`) 公开体验列表指纹（剥离动态计数/游标） | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 2026-12-25 启用（`runs/51727601021`） |
| `SEW-SENTINEL-META` | Roblox Games API (`universeIds=10779278931`) 稳定非空字段（`name/description/rootPlaceId`，剔除动态计数与毫秒级 `updated`） | `DETECT_ONLY` | 每日 1 次（`17 2 * * *`） | `auto-sentinel` | 2026-12-28 启用（首发同会话直建，含 Gmail 通知） |
| `MS-COMP-WATCH` | 同行 sitemap（实测候选体量过小或过重） | `DEFER` | — | — | 暂不建（待指定同行域名再评估） |

## 11. Kaiju Alpha 游戏专区上线与验收状态（2026-12-18 首发，2026-12-28 /buquan 扩增至 13 页）

- 首次上线日期：`2026-12-18`｜最新补全上线：`2026-12-28`｜当前内容线上提交：`4cc0bf6`（`6787142..4cc0bf6`）｜生成源：`scripts/build_kaiju_alpha_hub.py --as-of-updated --self-test`（纯 Python 标准库零第三方依赖）＋`data/kaiju-alpha-{pages,codes,roster,media-manifest}.json`（31 条建模条目、19 只核心排行、11 枚官方徽章、47 现役 WebP / 2 退役）。
- 线上 64 位字节总口径（`4cc0bf6`，`模板/live_verify.py`）：`13/15` 受检页面（12/13 专区页 + 根首页 `/`）与 `12/12` 关键静态资源及 `sitemap.xml`（121 locs，13 条专区 URL）/`sitemap-recent.xml` 原始响应 64 位 SHA-256 逐字节一致；`2/15` 含邮箱页（`/kaiju-alpha/contact/`、`/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `15/15` PASS；`/ads.txt` PASS、`5/5` 内部路径隔离 404、`2/2` 随机 404 返回 HTTP 404 且与 `4cc0bf6:404.html` 64 位一致（详见 `_private/kaiju-alpha-buquan-20261228/live-verify-final.json`）；本机 Codex 独立只读交叉复审二轮签核 `PASS`（8/8 全部 `CLOSED`，`_private/kaiju-alpha-buquan-20261228/codex-signoff-r2.md`）。
- 专区三向对等 `hreflang` 组（仅限 100% 等价的兑换码页）：`en` → `/kaiju-alpha/codes/`、`es` → `/kaiju-alpha/es/codigos/`、`pt-BR` → `/kaiju-alpha/pt/codigos/`、`x-default` → `/kaiju-alpha/codes/`。

| 独立 URL | 本地 QA | 线上 64 位验收 | 提交号 | 诚实保留项 |
| --- | --- | --- | --- | --- |
| `/kaiju-alpha/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 已同步 12-27 官方 Discord `Kaiju Alpha Memorial (closed)` 与 EXDREAM 分家公告及 EMJEZ 仿冒服对比；广告真实填充 `NOT_CHECKED` |
| `/kaiju-alpha/kaiju-list/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 31 建模条目（30 怪兽 + 旧版 Tank）+ 11 枚官方徽章（12-28 API 快照）+ 16 行 Wiki 辅表；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/gamepasses/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | Burning/Frostbite 现价明标未核实，Thermonuclear 伤害标历史 Wiki 记录，EMJEZ 19 个礼包标明属独立未验证体验；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/codes/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | `redemption_live: false` 闭服归档态（4 码归档，原服受限期间无法实兑核验，`review_by: 2027-01-04`）；未测 OS 剪贴板写入 |
| `/kaiju-alpha/es/codigos/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 西语 F1 闭服归档码页（4 码同步 + EMJEZ 警示）；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/pt/codigos/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 巴葡 F1 闭服归档码页（4 码同步 + EMJEZ 警示）；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/updates-and-schedule/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 同步 12-27 Memorial 闭服公告实拍帧、EXDREAM 分家与 Update 59 暂停边界；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/boss-guide/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 10–20 分钟与无弹窗掉落限定为 Update 58 首发实录观察；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/tier-list/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 19 只核心实战怪兽社区综合排名（互链 31 条全量图鉴与通行证页）；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/cells-and-leveling/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 新增 6 只热门怪兽 40 点 Build 预设表与手机端触控提示；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/unlocks-and-locations/` | PASS（0 BLOCK / 0 WARN / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | Godzilla 2024 前置标明社区报告；广告填充 `NOT_CHECKED` |
| `/kaiju-alpha/about/` | PASS（无广告 / 0 findings） | 原始响应 64 位一致 | `4cc0bf6` | 无广告信任页 |
| `/kaiju-alpha/contact/` | PASS（无广告 / 0 findings） | CF 邮箱混淆解码后 64 位一致 | `4cc0bf6` | 触发 CF 邮箱混淆，可逆还原一致；无广告信任页 |
| `/404.html`（根/深层随机 404） | 历史既有文件未改 | HTTP 404 且原始 64 位一致 | `4cc0bf6` | 老站原版 `404.html` 未含 `robots noindex` 标签 |

## 12. Kaiju Omega 游戏专区上线与验收状态（2026-12-22 首发，2026-12-27 事件同步，现名 Kaiju Infinity Revamped!）

- 首次上线日期：`2026-12-22`｜最新维护同步：`2026-12-27`（哨兵 Issue `#27`/`#28`，同步更名 `Kaiju Infinity Revamped!` 与群组更名 `-Infinity_ _Studios-`）｜当前内容线上提交：`1e1787d`｜生成源：`scripts/build_kaiju_omega_hub.py --as-of-updated --self-test --sync-shared`（纯 Python 标准库零第三方依赖）＋`data/kaiju-omega-{pages,codes,roster,media-manifest}.json`。
- 视觉方向（设计参考卡）：Obsidian Plasma & Molten Gold（黑曜石曜紫暗底 `#0b0912` + 熔岩金 `#f5b82e` + 进化品红 `#e855c5` + 极光冰青 `#5eead4`），全宽通栏双轴 Hero + 6 怪兽实机直选条 + 2 宽幅头条 & 4 紧凑任务卡非均等拼版，彻底区隔于同站 `/kaiju-alpha/` 与 `/mechs-vs-kaiju-s-ragdoll/`。
- 线上 64 位字节总口径（`1e1787d`）：`7/9` 受检页面（6 个专区页 + 根首页 `/`）与 `9/9` 关键静态资源及 `sitemap.xml` 原始响应 64 位 SHA-256 逐字节一致；`2/9` 含邮箱页（`/kaiju-omega/contact/`、`/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `9/9` PASS（详见 `_private/kaiju-omega/live-verify-final.json`）；首发本机 Codex 独立只读交叉复审终局签核 `PASS_WITH_ADVISORIES`（`_private/kaiju-omega/codex-signoff-r3.md`）。

| 独立 URL | 本地 QA | 线上 64 位验收 | 提交号 | 诚实保留项 |
| --- | --- | --- | --- | --- |
| `/kaiju-omega/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `1e1787d` | 广告真实填充 `NOT_CHECKED`；`review_by: 2027-01-03` |
| `/kaiju-omega/codes/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `1e1787d` | 截至 2026-12-27 公开 Roblox 描述与群组无活跃码；广告填充 `NOT_CHECKED` |
| `/kaiju-omega/kaiju-list/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `1e1787d` | 15 只实机核实怪兽，3 条单场 Level 200 HP 示例其余以 `—` 标示；广告填充 `NOT_CHECKED` |
| `/kaiju-omega/controls-and-beginner-guide/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `1e1787d` | 三端键位来自实机 HUD 截帧；广告填充 `NOT_CHECKED` |
| `/kaiju-omega/boss-raid-and-g-coins/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `1e1787d` | Boss Raid 掉落数字标明为单场实机示例；广告填充 `NOT_CHECKED` |
| `/kaiju-omega/about/` | PASS（无广告） | 原始响应 64 位一致 | `1e1787d` | 无广告信任页 |
| `/kaiju-omega/contact/` | PASS（无广告） | CF 邮箱混淆解码后 64 位一致 | `1e1787d` | 触发 CF 邮箱混淆，可逆还原一致；无广告信任页 |
| `/404.html`（根/深层随机 404） | 历史既有文件未改 | HTTP 404 且原始 64 位一致 | `1e1787d` | 老站原版 `404.html` 未含 `robots noindex` 标签 |

## 13. Kaiju Impact: Godzilla x Kong Titan Brawler 游戏专区上线与验收状态（2026-12-25 首发，2026-12-28 /buquan 扩增至 9 页 GAME_HUB）

- 首次上线日期：`2026-12-25`｜最新深度补全：`2026-12-28`（`/buquan` 同行拆解 + 25 核实实体/8 实证地图 + 新建 `/military-invasion-and-npcs/`）｜当前内容线上提交：`4a434e2`（首发 `4a3e22a` + 哨兵追加 `bf2f7bf` + 12-26 同步 `bf7f305` + 12-28 补全 `130f662..4a434e2`）｜生成源：`scripts/build_kaiju_impact_hub.py --as-of-updated --self-test --sync-shared --sync-manifest`（纯 Python 标准库零第三方依赖）＋`data/kaiju-impact-godzilla-x-kong-titan-brawler-{pages,codes,roster,media-manifest}.json`（25 核实实体：24 可见菜单位 + 独立战斗 HUD 证实的 Monster Zero，含 7 个编辑归类为 Original 的非 Monsterverse 设计；8 张原生 UI/官方加载提示实证地图；45 现役 WebP / 0 冗余）。
- 视觉方向（四维视觉基准）：Monarch Tactical Dossier（浅冷石板白底 `#f1f5f9` / `#ffffff` + 深炭战术顶栏 `#0d1520` + 哥斯拉核能深青 `#0369a1` × 金刚熔核赤橙 `#c2410c`），Edge-to-Edge 双轴通栏指挥 Hero + 横贯 6 泰坦实机直选条 + 2 宽幅头条 & 2×2 次级战术卡（共 6 核心入口），彻底区隔于同站暗色与蓝图专区。
- 线上 64 位字节总口径（`4a434e2`，`模板/live_verify.py`）：`9/11` 受检页面（8/9 专区页 + 根首页 `/`）与 `12/12` 关键静态资源及 `sitemap.xml`（9 条专区 URL）/`sitemap-recent.xml`/`feed.xml` 原始响应 64 位 SHA-256 逐字节一致；`2/11` 含邮箱页（`/kaiju-impact-godzilla-x-kong-titan-brawler/contact/`、`/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `11/11` PASS；`/ads.txt` PASS、`2/2` 随机 404 PASS、`6/6` 内部路径隔离 PASS（详见 `_private/kaiju-impact-buquan-20261228/live-verify-final.json`）；本机异构 Codex（`gpt-6.2-sol`）四轮独立只读交叉复审 R4 终局签核 `PASS_WITH_ADVISORIES`（`_private/kaiju-impact-buquan-20261228/codex-signoff-r4.md`）。

| 独立 URL | 本地 QA | 线上 64 位验收 | 提交号 | 诚实保留项 |
| --- | --- | --- | --- | --- |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 广告真实填充 `NOT_CHECKED`；2027 年份系由 2026-12 官方描述推断；API `isOfficiallyLicensed: false` 已精确分述版权声明 |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/codes/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 截至 2026-12-28 无可验证公开码（`shout: null`）；`review_by: 2027-01-04`；剪贴板降级已脚本回归，OS 剪贴板写入 `NOT_CHECKED` |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/titans-roster/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 25 核实实体（24 菜单位 + 独立 HUD 证实 Monster Zero，含 7 编辑归类 Original）筛选/排序/深链/异常输入已回归；部分未公开冷却与 G-Cells 标价以实证边界明示；广告填充 `NOT_CHECKED` |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/tier-list/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 明确标为 Community-Reported Early Access；`UPGRADE 20` 严格限定为 Lv 100 Male MUTO 单账号示例角标；广告填充 `NOT_CHECKED` |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/military-invasion-and-npcs/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 2026-12-28 新建；Military Invasion 限定为 New York `WAVE 1/5` HUD 观察；野生 `Skull Crawler LV 8 (3,250 HP)` 限定为 Birth Island 单场观察样本；广告填充 `NOT_CHECKED` |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/release-date-and-data-transfer/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 已同步 2026-12-28 API 快照与非官方授权精确版权口径；老 KU ~1M G-Cells 上限标为创作者估计；广告填充 `NOT_CHECKED` |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/controls-and-beginner-guide/` | PASS（0 BLOCK / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 8 张原生 UI/官方加载提示实证地图（新增 Isla de Mara、Antarctica）；核电厂辐射回血与 Disable Impact Frames 标为玩家报告；广告填充 `NOT_CHECKED` |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/about/` | PASS（无广告 / 0 findings） | 原始响应 64 位一致 | `4a434e2` | 无广告信任页 |
| `/kaiju-impact-godzilla-x-kong-titan-brawler/contact/` | PASS（无广告 / 0 findings） | CF 邮箱混淆解码后 64 位一致 | `4a434e2` | 触发 CF 邮箱混淆，可逆还原一致；无广告信任页 |
| `/404.html`（根/深层随机 404） | 历史既有文件未改 | HTTP 404 且原始 64 位一致 | `4a434e2` | 老站原版 `404.html` 未含 `robots noindex` 标签 |

## 14. Full Metal Kaiju Hunters 2 游戏专区上线、验收状态与版本哨兵（2026-12-24 首发）

- 首次上线日期：`2026-12-24`｜首发页面提交：`3b505c0`（`d202b94..3b505c0`）｜生成源：`scripts/build_fmkh2_hub.py --as-of-updated --self-test --sync-shared`（纯 Python 标准库零第三方依赖）＋`data/full-metal-kaiju-hunters-2-{pages,codes,jaegers,media-manifest}.json`（12 台实机核实 Jaeger、27 项现役 WebP）。
- 视觉方向（设计参考卡）：Shatterdome Tactical Steel & Caution Yellow（深海军钢蓝 `#070f18` + 警戒黄 `#facc15` + 雷达冰青 `#38bdf8` + 夜视绿 Striker Eureka 主视觉），破盒全宽通栏 Hero + 6 台人气 Jaeger 实体直选条 + 非均等指挥台拼版，彻底区隔于同站 `/kaiju-omega/`、`/kaiju-alpha/` 与竞品浅米白模板壳。
- 版本哨兵（`config/sentinel.json`）：已直建 `fmkh2-universe-meta`（`DETECT_ONLY`，每日 UTC `17 2 * * *` 监测 Roblox Games API `universeIds=342897443` 稳定字段 `name/description/updated/rootPlaceId`，不自动改页）。
- 线上 64 位字节总口径（`模板/live_verify.py`）：`8/10` 可索引页（7 个专区页 + 根首页 `/`）与 `9/9` 关键静态资源原始响应 64 位 SHA-256 逐字节一致；`2/10` 含邮箱页（`/full-metal-kaiju-hunters-2/contact/`、`/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `10/10` PASS；`2/2` 真实 404、`5/5` 内部隔离路径、`sitemap.xml`（含 8 条专区 URL）与 `/ads.txt` 均通过（详见 `_private/full-metal-kaiju-hunters-2/live-verify-final.json`）；本机 Codex 独立只读交叉复审 R3 终局签核 `PASS_WITH_ADVISORIES`（`_private/full-metal-kaiju-hunters-2/codex-signoff-r3.md`）。

| 独立 URL | 本地 QA | 线上 64 位验收 | 提交号 | 诚实保留项 |
| --- | --- | --- | --- | --- |
| `/full-metal-kaiju-hunters-2/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `3b505c0` | 广告真实填充 `NOT_CHECKED`；`review_by: 2026-12-31` |
| `/full-metal-kaiju-hunters-2/tier-list/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `3b505c0` | 12 台 Jaeger 社区综合排名口径已前置标注；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters-2/jaegers/` | PASS（0 BLOCK / T1–T4 交互 PASS） | 原始响应 64 位一致 | `3b505c0` | 3 台实测面板数值明标为升级实机样本；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters-2/codes/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `3b505c0` | 截至 2026-12-24 公开 Roblox 描述 `alpha` 无活跃码；OS 剪贴板写入 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters-2/contracts-and-mythics/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `3b505c0` | Garrison 2,500 Credits / 50 Tickets 与 8 被动来自 2026-12 实机截帧；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters-2/controls-and-beginner-guide/` | PASS（0 BLOCK / 1 非阻断 WARN / 0 image findings） | 原始响应 64 位一致 | `3b505c0` | PC/Mobile 键位与 Leatherback 4.2s EMP 来自实机 HUD 截帧；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters-2/about/` | PASS（0 AdSense / 0 findings） | 原始响应 64 位一致 | `3b505c0` | 无广告信任页 |
| `/full-metal-kaiju-hunters-2/contact/` | PASS（0 AdSense / 0 findings） | CF 邮箱混淆解码后 64 位一致 | `3b505c0` | 触发 CF 邮箱混淆，可逆还原一致；无广告信任页 |
| `/404.html`（根/深层随机 404） | 历史既有文件未改 | HTTP 404 且原始 64 位一致 | `3b505c0` | 老站原版 `404.html` 未含 `robots noindex` 标签 |

## 15. Full Metal Kaiju Hunters（初代 v1.2b）游戏专区上线与验收状态（2026-12-25 首发）

- 首次上线日期：`2026-12-25`｜首发页面提交：`36a385c`（`5f520fc..36a385c`）｜生成源：`scripts/build_fmkh1_hub.py --as-of-updated --self-test --sync-shared --sync-manifest`（纯 Python 标准库零第三方依赖）＋`data/full-metal-kaiju-hunters-{pages,codes,jaegers,media-manifest}.json`（25 台实机核实 Jaeger、13 种打造材料、8 个官方徽章含 7 个 Boss 徽章、40 项现役 WebP）。
- 视觉方向（设计参考卡）：Shatterdome Hangar Forge（暖工业钢纸亮底 `#f4f1ea` + 深锻钢通栏 Hero/顶栏/页脚 `#131820` + 电弧橙 `#c2410c`），跨骑地平线 4 阶段实机路线带 + 非均等指挥台双栏，彻底区隔于同站暗黑海军蓝 `/full-metal-kaiju-hunters-2/` 与暗黑紫金 `/kaiju-omega/`。
- 版本哨兵分流：节奏 `NORMAL`（主开发已转向续作 FMKH 2 Alpha），按 04 §5 / 05 §2.9.1 默认暂缓不建哨兵，留待上线 21–28 天跑出稳定流量后复评。
- 线上 64 位字节总口径（`模板/live_verify.py`）：`8/10` 可索引页（7 个专区页 + 根首页 `/`）与 `9/9` 关键静态资源原始响应 64 位 SHA-256 逐字节一致；`2/10` 含邮箱页（`/full-metal-kaiju-hunters/contact/`、`/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `10/10` PASS；`2/2` 真实 404、`5/5` 内部隔离路径、`sitemap.xml`（含 8 条专区 URL）与 `/ads.txt` 均通过（详见 `_private/full-metal-kaiju-hunters/live-verify-final.json`）；本机 Codex 独立只读交叉复审 R6 终局签核 `PASS`（`_private/full-metal-kaiju-hunters/codex-signoff-r6.md`）。

| 独立 URL | 本地 QA | 线上 64 位验收 | 提交号 | 诚实保留项 |
| --- | --- | --- | --- | --- |
| `/full-metal-kaiju-hunters/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `36a385c` | 广告真实填充 `NOT_CHECKED`；`review_by: 2027-01-01` |
| `/full-metal-kaiju-hunters/tier-list/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `36a385c` | 25 台 Jaeger 社区综合排名口径已前置标注；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters/jaegers/` | PASS（0 BLOCK / T1–T8 交互 PASS / 0 findings） | 原始响应 64 位一致 | `36a385c` | 25 台实机核实机甲，部分数值注明为实机升级样本；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters/materials-and-research-lab/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `36a385c` | 13 种材料掉落路线与 Ragnarok 配方来自实机视频交叉核验；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters/codes/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `36a385c` | 截至 2026-12-25 公开 Roblox Place `4863916053` 无活跃码；OS 剪贴板写入 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters/controls-and-beginner-guide/` | PASS（0 BLOCK / 0 image findings） | 原始响应 64 位一致 | `36a385c` | DNA 34/100 升级与按键来自实机 UI/视频核验；广告填充 `NOT_CHECKED` |
| `/full-metal-kaiju-hunters/about/` | PASS（0 AdSense / 0 image findings） | 原始响应 64 位一致 | `36a385c` | 无广告信任页（0 AdSense） |
| `/full-metal-kaiju-hunters/contact/` | PASS（0 AdSense / 0 image findings） | CF 邮箱混淆解码后 64 位一致 | `36a385c` | 触发 CF 邮箱混淆，可逆还原一致；无广告信任页（0 AdSense） |
| `/404.html`（根/深层随机 404） | 历史既有文件未改 | HTTP 404 且原始 64 位一致 | `36a385c` | 老站原版 `404.html` 未含 `robots noindex` 标签 |

## 16. Survive Evil Worms 游戏专区上线、验收状态与版本哨兵（2026-12-28 首发）

- 首次上线日期：`2026-12-28`｜首发内容提交：`7ae7578`（`da08455..7ae7578`）｜生成源：`scripts/build_survive_evil_worms_hub.py --as-of-updated --self-test --sync-shared --sync-manifest`（纯 Python 标准库零第三方依赖）＋`data/survive-evil-worms-{pages,codes,db,media-manifest}.json`（5 槽 Weapon Locker 15 项装备与建筑、9 个官方 Game Passes、10 条敌人/Boss 威胁记录、2 枚活跃 Shop 兑换码 + 4 档 Watch Ad 阶梯 + 4 档 Robux 虫币包、50 项现役 WebP / 0 冗余）。
- 视觉方向（四维视觉基准）：Comic Ink High-Contrast（暖石灰底 `#f7f3eb` + 纯白卡片 `#ffffff` + 深紫炭反色顶栏/Hero/页脚 `#181320` + 酸柠绿焦点/强调 `#c6f135` + 深莓红 `#a31954` + 2px 粗墨线边框与 4px 硬偏移阴影 + 本站托管 `goldman-700-latin.woff2`），彻底区隔于同站暗黑海军蓝、黑曜紫金与冷灰战术专区。
- 版本哨兵（`config/sentinel.json`）：命中自动直建档（`GAME_HUB` + `FAST` 节奏 + 官方 Roblox Games API 结构化源），已于同会话直建 `sew-universe-meta`（`DETECT_ONLY`，每日 UTC `17 2 * * *` 监测 `universeIds=10779278931` 稳定字段 `name/description/rootPlaceId`，不自动改页）。
- 线上 64 位字节总口径（`模板/live_verify.py`，`_private/survive-evil-worms/live-verify-final.json`）：`7/9` 受检页面（6/7 专区页 + 根首页 `/`）与 `10/10` 关键静态资源（`theme.css?v=45608a5f`、`hub.css?v=d6d866d7`、`hub.js?v=472ec3b4`、`goldman-700-latin.woff2` 及 6 张核心实机/宣传图）与 `sitemap.xml`（含 7 条专区 URL）原始响应 64 位 SHA-256 逐字节一致；`2/9` 含邮箱页（`/survive-evil-worms/contact/`、`/privacy-policy/`）经 Cloudflare 邮箱混淆可逆解码还原后 64 位逐字节一致，最终内容验收 `9/9` PASS；`2/2` 随机 404、`6/6` 内部路径隔离 404 与 `/ads.txt` 均通过；本机异构 Codex（`gpt-6.2-sol`）四轮独立只读交叉复审 R4 终局签核 **`PASS_WITH_ADVISORIES`**（B01–B03 全部 `CLOSED`，报告见 `_private/survive-evil-worms/codex-signoff-r4.md`）。

| 独立 URL | 本地 QA | 线上 64 位验收 | 提交号 | 诚实保留项 |
| --- | --- | --- | --- | --- |
| `/survive-evil-worms/` | PASS（0 BLOCK / 0 findings / 4 处深色区 Tab 酸柠绿焦点实测 PASS） | 原始响应 64 位一致 | `7ae7578` | 广告真实填充 `NOT_CHECKED`；`review_by: 2027-01-04` |
| `/survive-evil-worms/codes/` | PASS（0 BLOCK / 0 findings / 5 态同步自测 & 剪贴板降级回归 PASS） | 原始响应 64 位一致 | `7ae7578` | `WEAPONSFORYOU` / `BOSSHUNT` 区分 2026-12-24 录屏实兑与 2026-12-28 公开清单复核（含 30 Worms 剪辑差额说明）；OS 剪贴板写入与广告填充 `NOT_CHECKED` |
| `/survive-evil-worms/weapons-and-loadouts/` | PASS（0 BLOCK / 0 findings / 筛选/排序/深链/XSS/预算器交互 PASS） | 原始响应 64 位一致 | `7ae7578` | `Heal Pistol` 2,000 Worms 明标为社区报告估价（预算器静态提示节点空由 JS 填充）；广告填充 `NOT_CHECKED` |
| `/survive-evil-worms/worms-and-boss-guide/` | PASS（0 BLOCK / 0 findings / Tier Chip `#enemy-*` 高亮 & 唯一 ID PASS） | 原始响应 64 位一致 | `7ae7578` | Broodmother 4/5 卵囊与 54,149 / 132,768 HP 均严格限定为不同场次实拍观察样本；广告填充 `NOT_CHECKED` |
| `/survive-evil-worms/beginner-farming-guide/` | PASS（0 BLOCK / 0 findings / 战斗态手机 HUD 实拍核验 PASS） | 原始响应 64 位一致 | `7ae7578` | 广告真实填充 `NOT_CHECKED` |
| `/survive-evil-worms/about/` | PASS（0 AdSense / 0 findings） | 原始响应 64 位一致 | `7ae7578` | 无广告信任页（0 AdSense） |
| `/survive-evil-worms/contact/` | PASS（0 AdSense / 0 findings） | CF 邮箱混淆解码后 64 位一致 | `7ae7578` | 触发 CF 邮箱混淆，可逆还原一致；无广告信任页（0 AdSense） |
| `/404.html`（根/深层随机 404） | 历史既有文件未改 | HTTP 404 且原始 64 位一致 | `7ae7578` | 老站原版 `404.html` 未含 `robots noindex` 标签 |
