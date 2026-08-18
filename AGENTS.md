# AGENTS.md — 给 AI 编程工具（Claude Code / Trae / Cursor / OpenCode / Hermes 等）的指南

你是被要求安装/配置/使用本项目的 AI 工具。按下面流程执行，不要自由发挥跳过步骤。

## 项目简介

抖音创作者数据自动化工具（Playwright 跨平台版）：
- 自动导出抖音创作者中心视频数据（播放/点赞/评论/收藏/完播率等 16 项指标）→ SQLite → 飞书多维表格
- 自动抓取粉丝数（历史快照）
- 评论自动回复（导出评论 → 模板话术 → 批量发送 + 回复记录）
- 支持 macOS / Windows / Linux（Playwright + 系统 Chrome，无需下载浏览器）

## 一键安装（用户说"安装"时执行）

1. 先运行 `python install.py --check` 检查环境（Python 3.9+ / Node.js 18+ / Chrome）
2. 环境缺失时：指导用户安装缺失软件（Python: python.org，Node.js: nodejs.org，Chrome 官网），装完重试
3. 运行 `python install.py` 完成全部依赖安装（pip install playwright openpyxl + npm install）

> Windows 下用 `python`，macOS 下用 `python3`，以实际环境为准。
> Playwright 使用系统 Chrome（channel=chrome），**不要**执行 `playwright install` 下载浏览器。

## 登录（用户说"登录"或安装完成后）

```bash
python3 douyin_hourly.py --login
```

- 会弹出 Chrome 窗口，引导用户扫码登录抖音创作者后台
- 登录后用户在终端按回车，登录态保存到 `playwright-profile/`（每账号独立）
- 登录完成后提示用户已就绪

## 日常使用命令

| 需求 | 命令 |
|------|------|
| 抓取数据+同步飞书 | `python3 douyin_hourly.py` |
| 导出评论 | `python3 auto_reply.py export "标题关键词"` |
| 模板填充回复 | `python3 auto_reply.py template` |
| 预览回复（不发） | `python3 auto_reply.py reply "关键词" --dry-run` |
| 发送回复 | `python3 auto_reply.py reply "关键词"` |
| 自动回复一条龙 | `python3 auto_reply.py auto "关键词"` |
| 查看回复记录 | 读 `auto-reply/comments-output/reply-history/` 下最新的 md 文件 |

## 飞书配置（可选，用户要求时）

编辑 `~/.hermes/.env`（Windows: `C:\Users\<用户名>\.hermes\.env`）：

```
FEISHU_APP_ID=...
FEISHU_APP_SECRET=...
FEISHU_BASE_TOKEN=...
FEISHU_TABLE_OVERVIEW=...
FEISHU_TABLE_TRACKING=...
FEISHU_TABLE_ACCOUNT=...
FEISHU_WEBHOOK=...
```

- 应用需开通 `bitable:app:readonly` 等权限并在开发者后台发布版本
- 多维表格需把应用添加为协作者（full_access）
- 数据库路径可用环境变量 `DOUYIN_DB` 覆盖（默认 `~/.hermes/douyin_stats_cross.db`）

## 评论回复模板

`templates/comment-replies.json`：关键词 → 话术 规则表。用户要改回复话术时编辑此文件（enabled 控制规则开关）。

## 注意事项 / 常见问题

- ⏰ 抓取频率 ≥ 1 小时一次，频繁会触发抖音风控（页面显示 "Good afternoon"，等 10-30 分钟恢复）
- 🔐 登录态仅本机有效，提醒用户不要把 `playwright-profile/` 和 `.env` 提交到 git 或外发
- 🔧 抖音创作者中心 DOM 偶尔变动导致抓取失败：检查 `downloads/` 目录是否有导出文件、页面是否正常加载
- 💬 自动回复发送前必须让用户过目文案（dry-run 预览）
