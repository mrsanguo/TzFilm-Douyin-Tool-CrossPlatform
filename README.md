# TzFilm-Douyin-Tool (CrossPlatform / Playwright 版)

> 抖音创作者数据自动抓取 + 飞书同步 + 评论自动回复。
> **跨平台**：macOS / Windows / Linux 均可用（Playwright 驱动，不依赖 AppleScript）。

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

## 🚀 一键安装（推荐，AI 工具自动完成）

把本仓库链接发给任意 AI 编程工具（**Claude Code / Trae / Cursor / OpenCode / Hermes** 等），对它说：

> 帮我安装并配置这个项目：https://github.com/mrsanguo/TzFilm-Douyin-Tool-CrossPlatform

AI 工具会自动：克隆代码 → 检查环境（Python/Node/Chrome）→ 安装依赖 → 引导扫码登录 → 教你使用。

也可以手动执行：

```bash
python install.py          # 一键装依赖（自动检查环境）
python douyin_hourly.py --login   # 扫码登录（只需一次）
python douyin_hourly.py    # 开始抓取数据
```

> AGENTS.md 已为 AI 工具写好完整安装/使用指南，工具会自动读取。
> 无需手动安装 Playwright 浏览器（自动使用系统 Chrome）。

---

## 与原 Mac 版的关系

- 原仓库：[TradingAi666/TzFilm-Douyin-Tool](https://github.com/TradingAi666/TzFilm-Douyin-Tool)（MIT，仅 macOS，数据抓取依赖 AppleScript）
- Mac 增强版：`mrsanguo/TzFilm-Douyin-Tool`（在原作者基础上修复增强，仍仅 macOS）
- **本仓库**：用 Playwright 重写数据抓取，一套代码跨平台运行

## 功能

- ✅ 自动导出视频数据（播放/点赞/评论/分享/收藏/完播率/CTR 等 16 项指标）
- ✅ 粉丝数自动抓取（历史快照，可追踪增长）
- ✅ 飞书多维表格同步 + 飞书群机器人推送
- ✅ 评论自动回复（导出 → 模板/AI 生成 → 批量发送 + 回复记录）
- ✅ 登录态持久化，一次登录长期使用
- ✅ 定时运行（Mac: launchd / Windows: 任务计划程序）

## 快速开始

### 1. 安装依赖

```bash
# Python 3.9+
pip install playwright openpyxl

# 无需 playwright install 下载浏览器：使用系统 Chrome（channel=chrome）
```

### 2. 登录（首次）

```bash
python3 douyin_hourly.py --login
```

会打开独立 Chrome 窗口，扫码登录抖音创作者后台，登录后关闭窗口即可。
登录态保存在 `playwright-profile/` 目录（每台电脑独立，账号数据不共享）。

### 3. 抓取数据

```bash
python3 douyin_hourly.py
```

自动完成：导出作品数据 → 解析入库（`~/.hermes/douyin_stats_cross.db`）→ 抓粉丝 → 飞书同步。

### 4. 飞书配置（可选）

编辑 `~/.hermes/.env`：

```
FEISHU_APP_ID=你的应用ID
FEISHU_APP_SECRET=你的应用密钥
FEISHU_BASE_TOKEN=多维表格token
FEISHU_TABLE_OVERVIEW=表ID_视频数据总览
FEISHU_TABLE_TRACKING=表ID_最新作品追踪
FEISHU_TABLE_ACCOUNT=表ID_账号总览
FEISHU_WEBHOOK=飞书群机器人webhook
```

> 应用需开通 `bitable:app:readonly` 等权限并发布版本；表格需把应用添加为协作者。

### 5. 评论自动回复

```bash
# 首次安装（Node.js >= 18，自动使用系统 Chrome）
python3 auto_reply.py setup

# 手动模式：导出 → 模板填充 → 审核 → 发送
python3 auto_reply.py export "视频标题关键词"
python3 auto_reply.py template
python3 auto_reply.py reply "视频标题关键词" --dry-run   # 预览
python3 auto_reply.py reply "视频标题关键词"             # 发送

# 自动模式：一条龙
python3 auto_reply.py auto "视频标题关键词"
```

模板库：`templates/comment-replies.json`（关键词 → 话术，可自行增改）。

## 定时运行

**macOS（launchd）**：参考 `com.hermes.douyin-tracker.plist`（改 plist 后 `launchctl load`）。

**Windows（任务计划程序）**：
1. 打开「任务计划程序」→ 创建基本任务
2. 触发器：每天/每小时
3. 操作：启动程序 → `python.exe douyin_hourly.py`（工作目录设为项目目录）
4. 注意：需保持电脑开机，且任务以登录用户身份运行（有桌面会话才能驱动 Chrome）

## 多账号

每个账号使用独立的 `playwright-profile/` 目录：
```bash
# 账号A（默认）
python3 douyin_hourly.py
# 账号B（复制项目目录，或改 PROFILE_DIR 常量后运行）
```

飞书同步会按数据库区分（`DOUYIN_DB` 环境变量可指定独立库）。

## 注意事项

- 🔴 运行时弹出 Chrome 窗口约 1 分钟（抓取过程可见，非后台静默）
- 🟢 运行频率建议 ≥ 1 小时一次，太频繁可能触发风控（页面显示 Good afternoon 即被风控，等待后恢复）
- 🟡 抖音创作者中心 DOM 偶尔变动，抓取失败先看 SKILL.md 调试方法

## License

MIT — 保留原作者归属（TradingAi666），欢迎 PR。
