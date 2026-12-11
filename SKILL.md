---
name: steamworks-game-audit
description: >-
  End-to-end Steamworks game visibility, storefront conversion, wishlist, sales, refund,
  playtime, and Demo funnel audit workflow. Activate whenever the user asks to analyze,
  audit, or review a Steam game's impressions, traffic, store page, wishlists, or sales
  by giving a game name, AppID, or Steamworks URL.
---

# Steamworks 游戏全链路曝光与商业闭环分析

本 Skill 将“只提供一个游戏名称、AppID 或 Steamworks 链接”转化为一次端到端的 Steamworks 深度审计，自动串联内置浏览器全量采集、安全登录接管、Python 量化交叉核算、胶囊图与截图像素级视觉审查，并输出 8 大模块 Markdown 终极诊断报告。

## 核心执行原则

1. **全程复用同一个 `browser` 子代理**：首次通过 `invoke_subagent(TypeName="browser", Model="flash")` 启动，后续阶段统一通过 `send_message` 继续，保持同一浏览器会话与登录态，绝不在任务中途 `kill`。
2. **严格遵守安全登录边界**：在 `partner.steamgames.com` 或 `partner.steampowered.com` 遇到任何登录页、Steam Guard 二次验证或验证码，**立即暂停并请用户在浏览器窗格手动完成登录**；严禁尝试输入凭据或绕过鉴权。用户完成后通过 `send_message` 唤醒同一子代理继续。
3. **数据零误差与事实核验**：对照主机返回的 `BROWSER_HOST_FACTS` 验证来源与截图路径；所有曝光、访问、地区、愿望单汇总必须通过本 Skill 附带的 Python 脚本精确对账。

---

## 标准 5 阶段执行流

### Phase 1：定位游戏与基础元数据

1. 若用户只给出游戏名称：让 `browser` 子代理打开 `https://partner.steamgames.com/apps/`，在应用列表中按中/英文名称搜索匹配该游戏。若用户已提供 AppID 或链接，直接打开着陆页 `https://partner.steamgames.com/apps/landing/<AppID>`。
2. 如跳转登录页 → 立即暂停提示用户手动登录。
3. 提取并记录基础元数据：
   - **主游戏 `AppID`、中英文名、所属 Partner / Publisher 名称与 ID**；
   - **发行状态、发售日期与时间、基础定价、首发/当前折扣及包 ID（PackageID）**；
   - **Store Admin 编辑链接**（`https://partner.steamgames.com/admin/game/edit/<edit_id>`）；
   - 打开 `https://partner.steamgames.com/apps/associated/<AppID>` 确认是否存在 **关联 Demo `AppID`**。

### Phase 2：曝光量与站内流量全量采集（`partner.steamgames.com`）

在同一 `browser` 子代理中采集：
1. 打开 `https://partner.steamgames.com/apps/navtrafficstats/<AppID>?attribution_filter=all&preset_date_range=lifetime`：
   - 点击导出 **总计全量 CSV**（`以 CSV 格式下载曝光量及访问量数据` / `Download Impressions and Visits Data as CSV`）并记录绝对路径；
   - 若游戏已发售且发售日为 `R`，按自定义日期范围分别导出 **发售前 CSV**（起始日 至 `R-1`）与 **发售后 CSV**（`R` 至最新可用日）；
   - 点击 `显示曝光量图表`（`Show Impressions Graph`），从页面 jqPlot 底层数据对象或 DOM 提取 **曝光量 & 访问量逐日精确序列**；
     - *防坑提示*：jqPlot `<canvas>` 悬停层 `.jqplot-highlighter-tooltip` 显示的 `<月 日> - <数值>`（如 `Nov 4 - 13`）是该日访问量 tooltip，**不是**活动或大促标记；
   - 展开页面下方全部可折叠流量分类行，核对 `曝光内容点击量`、`来自所有者的访问量` 与页面说明。
2. 依次核查同页其余 3 个标签页：
   - **曝光轮次**（`/apps/marketing/<AppID>`）：首发 30 天状态、剩余更新曝光轮次数（`X/5`）及季节性特卖禁用规则；
   - **UTM 分析**（`/apps/utmtrafficstats/<AppID>`）：切到 `总计`，剥离垃圾广告机器人投毒（如可信任访问为 `0` 的 `zap.ad` 等推广垃圾 UTM），记录真实站外 UTM 转化；
   - **小部件**（`/apps/widget/<AppID>`）：确认是否有外部网站嵌入数据。
3. 若存在 **关联 Demo**：访问 `/apps/navtrafficstats/<DemoAppID>?attribution_filter=all&preset_date_range=lifetime`，提取 Demo 总曝光/访问、前 10 曝光渠道（重点关注 `免费试用版中心`）以及通过 `试用版父应用链接` 回流本体的点击量。

### Phase 3：商店前台像素级视觉审查、评测解剖与后台配置体检

1. **公开商店页（中文 + 英文）**：访问 `https://store.steampowered.com/app/<AppID>/` 与 `?l=english`：
   - 提取中英文短简介、`关于此游戏` 图文/动图结构、宣传片数量、Demo 按钮曝光位置（右侧小钮 vs 购买框正上方大横幅）、前 7–10 个热门用户标签、支持语言数量；
   - 提取近期评测列表，**必须按 `购得方式` 严格拆分 `Steam 购买`（唯一计入官方评分与 10 篇门槛的评测）与 `Key/免费激活`**，统计后台真实付费好评率、提炼差评痛点，并检查首屏 `最后更新` 公告标题是否偏负面（如写着“坏档/崩溃”）；
   - **截取或下载主胶囊图、宣传片缩略图及前 4 张商店截图**（前 4 张是 Steam 列表悬停轮播图）到本地，由主 Agent 调用 `read_file` **亲眼进行像素级视觉诊断**（重点评估缩放到 `184×69` 后的亮度、饱和度、信息密度、核心玩法传达与席位利用）。
2. **关联 Demo 公开页**（`https://store.steampowered.com/app/<DemoAppID>/`）：检查回流本体 CTA 与右侧特性栏是否漏勾多人/在线合作等关键特性。
3. **商店后台资产与配置**（`/admin/game/edit/<edit_id>`）：
   - 核查 **图形资产**：4 套核心胶囊图（Header `920×430`、Small `462×174`、Main `1232×706`、Vertical `748×896`）的本地化覆盖语言，对照本地化游戏名列表揪出繁中/日/韩/德/俄等被迫回退英文图的缺口；
   - 核查 **基本信息**：海外页面开发商/发行商是否仍显示未翻译母语、外部社媒链接是否空白、最低/推荐硬件配置是否相对目标品类门槛虚高。

### Phase 4：商业与留存全链路采集（`partner.steampowered.com`）

1. 访问 `https://partner.steampowered.com/app/details/<AppID>/?dateStart=2000-01-01&dateEnd=<today>`：
   - 若触发独立二级登录 → 立即暂停请用户在浏览器中手动登录；
   - **防坑必检（多 Partner 账号切换）**：若重定向后显示 `unauthorized page`，先访问 `https://partner.steampowered.com/` 将页面 `View as:` 切换至 Phase 1 记录的对应 Partner 发行商，再重新进入 `/app/details/<AppID>/`（注意有效路径为 `/app/details/<AppID>/`，非 `/app/<AppID>`）。
2. 提取本体全历史财务与活跃总览（毛/净收入、Steam 付费销量、Key/Retail 激活、退款数与退款率、独立玩家数、DAU/峰值 CCU、中位时长、当前愿望单余额）及每日销量走势。
   - *防坑提示*：`report_csv.php` POST 表单在内置 webview 中可能触发 `net::ERR_ABORTED`，此时直接从各子页面表格与图表提取数据即可；愿望单页面的 CSV 下载通常正常。
3. 依次采集 5 份子报告：
   - **愿望单详细报告**（`/app/wishlist/<AppID>/`）：下载全历史每日愿望单 CSV 与国家/地区愿望单 CSV，记录发售前余额、发售后新增/退订/购买转化，以及发售通知邮件的发送量与 1日/7日转化率；
   - **地区销售报告**（`/region/?appID=<AppID>`）与 **Key 激活报告**（`/cdkeyreport.php?appID=<AppID>`）：提取各国付费销量、毛收入与 Key 分布；
   - **退款明细**（`/package/refunds/<PackageID>/?range=0`）：提取退款原因统计与**全部玩家退款原文留言**（高频定位漏翻、晕 3D、崩溃、操作难等核心 Bug）；
   - **游玩时长统计**（`/app/playtime/<AppID>/`）：提取中位/平均时长及 `<10m`、`>=30m`、`>=1h`、`>=2h`、`>=5h` 阶梯分布与 Steam 基准评级；
   - **关联 Demo 商业/时长页**（`/app/details/<DemoAppID>/`、`/app/playtime/<DemoAppID>/`、`/region/?appID=<DemoAppID>`）：提取免费领取数、实际启动人数与启动率、中位时长及 Top 国家领取量。

### Phase 5：Python 自动化核算 & 输出终极分析报告

1. 调用本 Skill 目录下的分析脚本 [scripts/analyze_steamworks_csv.py](./scripts/analyze_steamworks_csv.py) 对导出的 CSV 做精确交叉核算（将 `<skill_dir>` 替换为本 `SKILL.md` 所在目录）：
   ```powershell
   python "<skill_dir>/scripts/analyze_steamworks_csv.py" `
     --total "<total_traffic_csv>" `
     --pre "<pre_launch_csv>" `
     --post "<post_launch_csv>" `
     --wl-country "<regional_wishlist_csv>" `
     --wl-daily "<daily_wishlist_csv>"
   ```
2. 严格参照 [references/report_template.md](./references/report_template.md) 的 8 大模块结构与行业基准，生成完整的 Markdown 深度分析报告（作为 Artifact 或项目内报告文件保存），包含 Mermaid 每日走势图、算法死锁因果图、本体+Demo 双轨商业漏斗图、各国千次曝光收益（RPM）表以及按 P0/P1/P2 排序的可执行优化路线图。
3. 在最终聊天回复中保持简洁：给出报告及原始 CSV 链接，只提炼最紧迫的 3 个关键发现与待决策行动项，不重复复述报告全文。
