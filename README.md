# SteamworksAuditSkill (`steamworks-game-audit`)

一个面向 **Antigravity / AI Coding Agent** 的 **Steamworks 游戏全链路曝光与商业闭环深度审计 Skill**。

安装后，只需直接告诉 Agent 一个游戏名称（或 AppID / Steamworks 链接），Agent 即可自动打开内置浏览器定位游戏（遇登录/Steam Guard 时安全交由你手动接管），串联 `partner.steamgames.com`、`store.steampowered.com` 与 `partner.steampowered.com` 三大后台，完成 CSV 量化核算、胶囊图与前 4 截图像素级视觉审查，并输出一份涵盖 **曝光 → 真实点击率 → 愿望单 → 销量 → 退款原因 → 游玩时长 → Demo 漏斗 → 优化路线图** 的 8 大模块终极分析报告。

---

## 核心能力

- **名称自动检索 + 安全登录接管**：只报游戏名即可自动定位 AppID、Partner 发行商、发售日与关联 Demo；遇登录或二次验证严格暂停由人工接管，全程复用同一浏览器会话。
- **戳穿 Steam 混合 CTR 幻觉**：内置 Python 量化引擎将全部流量细目切分为 5 大数据池，剔除“访问 > 曝光”口径失真入口与零曝光渠道，算出真实自然点击率。
- **爬虫 / 异常代理流量取证**：自动按 8 大语言区聚合全球 180 国曝光，揪出 `V/I > 20%`（甚至 `> 100%`）的异常访问国家并与干净同语种市场交叉证伪。
- **像素级商店门面与配置体检**：自动捕获主胶囊图、视频封面与前 4 张悬停截图由 Agent 亲眼视觉审查；按购得方式拆分付费评测与 Key 评测；排查 30 语种胶囊图缺口、Demo 联机标签漏勾与配置门槛虚高。
- **商业与留存 100% 闭环**：自动处理多 Partner 账号 `View as` 切换，串联愿望单、地区销量、千次曝光收益（RPM）、退款原文留言（精准捕获本地化漏翻 / 3D 眩晕等致命 Bug）、游玩时长阶梯与 Demo 转化漏斗。

---

## 目录结构

```text
SteamworksAuditSkill/
├── SKILL.md                           # 主工作流编排与 Steamworks 实战防坑手册
├── scripts/
│   └── analyze_steamworks_csv.py      # 通用 Python 量化脚本（中英文 CSV 兼容）
├── references/
│   └── report_template.md             # 8 大模块终极报告模板与 Steam 行业基准速查
├── README.md
└── .gitignore
```

---

## 安装方式（在需要的项目中安装）

### 方式一：直接克隆到目标仓库的 `.agents/skills/`（推荐）

在你的项目仓库根目录运行：

```bash
git clone https://github.com/MeowMeowZi/SteamworksAuditSkill.git .agents/skills/steamworks-game-audit
```

或使用 `git submodule` 便于同步更新：

```bash
git submodule add https://github.com/MeowMeowZi/SteamworksAuditSkill.git .agents/skills/steamworks-game-audit
```

### 方式二：全局安装（对本机所有项目生效）

```bash
git clone https://github.com/MeowMeowZi/SteamworksAuditSkill.git ~/.gemini/config/skills/steamworks-game-audit
```

---

## 使用示例

安装完成后，在对话中直接向 Agent 发送类似指令即可触发：

- `帮我完整分析一下《某某游戏》的 Steam 曝光量和转化数据`
- `分析一下 AppID 1234567 的 Steamworks 后台流量、愿望单、销量和商店页问题`
- `复盘一下我们游戏发售后的曝光衰减和退款原因`

### 独立运行量化分析脚本

如需单独对导出的 Steamworks CSV 做快速对账与分析，可直接运行：

```bash
python scripts/analyze_steamworks_csv.py \
  --total path/to/navtrafficstats_lifetime.csv \
  --pre path/to/navtrafficstats_pre_launch.csv \
  --post path/to/navtrafficstats_post_launch.csv \
  --wl-country path/to/SteamRegionalWishlists.csv \
  --wl-daily path/to/SteamWishlists.csv
```

---

## 隐私与安全说明

- 本仓库**不包含**任何账号凭据、Cookie、游戏私有数据或本机硬编码路径。
- 执行过程中涉及 Steamworks 登录与 Steam Guard 时，Skill 严格要求 Agent 停止操作并由用户本人在浏览器中手动登录。
