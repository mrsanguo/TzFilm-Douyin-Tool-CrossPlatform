#!/usr/bin/env python3
"""
抖音评论自动回复 — Python 封装

封装了 auto-reply/ 目录下的 Node.js Playwright 脚本，
用一行命令完成评论导出和批量回复。

用法:
    python3 auto_reply.py export "视频标题关键词"     # 导出未回复评论
    python3 auto_reply.py reply "视频标题关键词"      # 发送 AI 生成的回复
    python3 auto_reply.py setup                       # 首次安装

前置:
    - Node.js >= 18
    - Chrome 浏览器
    - 已登录 creator.douyin.com
"""

import subprocess
import sys
import os
import json
from pathlib import Path

AUTO_REPLY_DIR = Path(__file__).parent / "auto-reply"


def _check_node():
    """检查 Node.js 是否可用"""
    try:
        subprocess.run(["node", "--version"], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("❌ 未找到 Node.js，请先安装: https://nodejs.org")
        sys.exit(1)


def _npm(cmd: str, *args) -> subprocess.CompletedProcess:
    """在 auto-reply 目录下执行 npm 命令"""
    return subprocess.run(
        ["npm", cmd] + list(args),
        cwd=str(AUTO_REPLY_DIR),
        check=False,
    )


def _run_script(script: str, *args, timeout: int = 600) -> subprocess.CompletedProcess:
    """运行 Node.js 脚本"""
    cmd = ["node", f"src/{script}"] + list(args)
    return subprocess.run(
        cmd,
        cwd=str(AUTO_REPLY_DIR),
        timeout=timeout,
        check=False,
    )


def cmd_setup():
    """首次安装：装依赖 + 登录"""
    _check_node()

    print("📦 安装 Node.js 依赖...")
    result = subprocess.run(
        ["npm", "install"],
        cwd=str(AUTO_REPLY_DIR),
        check=False,
    )
    if result.returncode != 0:
        print("❌ npm install 失败，请检查网络或手动进入 auto-reply/ 目录执行")
        sys.exit(1)

    print("🌐 使用系统 Chrome（Playwright channel=chrome，macOS 12 无需下载 chromium）")
    # macOS 12 不支持 playwright install chromium，改用系统 Chrome（douyin-browser.mjs 已配 channel: chrome）

    print("\n🔑 接下来会打开浏览器，请在浏览器中登录抖音创作者后台，")
    print("   登录完成后回终端按回车保存登录态。\n")
    input("   按回车开始...")

    subprocess.run(
        ["npm", "run", "auth"],
        cwd=str(AUTO_REPLY_DIR),
        check=False,
    )
    print("\n✅ 设置完成！现在可以用 export / reply 命令了。")


def cmd_export(title: str, limit: int = 300):
    """导出指定视频的未回复评论"""
    _check_node()

    print(f"🔍 扫描视频 «{title}» 的评论...")
    result = _run_script(
        "export-douyin-comments.mjs",
        title,
        "--limit", str(limit),
        "--timeout", "120000",
    )

    if result.returncode != 0:
        print("❌ 导出失败，可能是标题没匹配或登录已过期")
        print("   试试换一个更长的关键词，或重新运行 python3 auto_reply.py setup")
        sys.exit(1)

    # 读取结果
    output_file = AUTO_REPLY_DIR / "comments-output" / "unreplied-comments.json"
    if output_file.exists():
        with open(output_file, encoding="utf-8") as f:
            data = json.load(f)
        comments = data.get("comments", [])
        work = data.get("selectedWork", {})
        print(f"\n✅ 导出成功！")
        print(f"   作品: {work.get('title', title)}")
        print(f"   评论: {len(comments)} 条")
        print(f"\n   AI 生成回复后，保存到 auto-reply/comments-output/auto-reply-plan.json")
        print(f"   然后运行: python3 auto_reply.py reply \"{title}\"")
    else:
        print("⚠️ 导出完成但找不到输出文件")


def cmd_reply(title: str, limit: int = 30, dry_run: bool = False):
    """执行批量回复"""
    _check_node()

    plan_file = AUTO_REPLY_DIR / "comments-output" / "auto-reply-plan.json"
    if not plan_file.exists():
        print("❌ 未找到回复计划文件")
        print(f"   请先创建: {plan_file}")
        print("   格式: { \"selectedWork\": {...}, \"comments\": [{\"username\":\"...\", \"commentText\":\"...\", \"replyMessage\":\"...\"}] }")
        sys.exit(1)

    with open(plan_file, encoding="utf-8") as f:
        plan = json.load(f)

    total = len(plan.get("comments", []))
    print(f"📨 准备回复 {total} 条评论...")

    args = [
        "--limit", str(limit),
        "--timeout", "600000",
        str(plan_file),
    ]
    if dry_run:
        args.insert(0, "--dry-run")
        print("   🔍 试运行模式（不会真正发送）")

    result = _run_script("reply-douyin-comments.mjs", *args)

    if result.returncode != 0:
        print("❌ 回复执行失败")
        sys.exit(1)

    # 读取结果
    result_file = AUTO_REPLY_DIR / "comments-output" / "reply-comments-result.json"
    if result_file.exists():
        with open(result_file, encoding="utf-8") as f:
            res = json.load(f)
        results = res.get("results", [])
        replied = sum(1 for r in results if r.get("status") == "replied")
        print(f"\n✅ 本轮发送: {replied} 条")
        if replied < total:
            print(f"   剩余: {total - replied} 条（不在当前页面，再次运行继续发送）")
    else:
        print("✅ 回复完成")


def show_reply_log():
    """展示回复记录：读 reply-comments-result.json，生成可读列表并保存历史"""
    result_file = AUTO_REPLY_DIR / "comments-output" / "reply-comments-result.json"
    if not result_file.exists():
        print("⚠️ 未找到回复结果记录")
        return
    with open(result_file, encoding="utf-8") as f:
        res = json.load(f)

    results = res.get("results", [])
    if not results:
        print("⚠️ 结果记录为空")
        return

    print("\n📋 回复记录列表:")
    print("-" * 60)
    lines = []
    for r in results:
        status = r.get("status", "?")
        name = r.get("username", "?")
        comment = r.get("commentText", "")
        reply = r.get("replyMessage", "")
        lines.append(f"[{status}] {name}: 「{comment}」")
        lines.append(f"    → 回复: {reply}")
        lines.append("")
    print("\n".join(lines))

    # 保存历史记录
    from datetime import datetime
    log_dir = AUTO_REPLY_DIR / "comments-output" / "reply-history"
    log_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    work_title = (res.get("selectedWork") or {}).get("title", "未知作品")
    log_path = log_dir / f"reply-log-{ts}.md"
    with open(log_path, "w", encoding="utf-8") as f:
        f.write(f"# 评论回复记录\n\n")
        f.write(f"- 时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"- 作品: {work_title}\n")
        f.write(f"- 共 {len(results)} 条\n\n")
        f.write("| 状态 | 用户 | 原评论 | 回复内容 |\n")
        f.write("| --- | --- | --- | --- |\n")
        for r in results:
            status = r.get("status", "?")
            name = (r.get("username", "") or "").replace("|", "\\|")
            comment = (r.get("commentText", "") or "").replace("|", "\\|").replace("\n", " ")[:60]
            reply = (r.get("replyMessage", "") or "").replace("|", "\\|").replace("\n", " ")[:60]
            f.write(f"| {status} | {name} | {comment} | {reply} |\n")
    print(f"📁 历史记录已保存: {log_path}")


def cmd_auto(keyword):
    """自动模式：导出评论 → 模板填充 → 直接发送 → 输出回复记录"""
    print("=" * 50)
    print("⚡ 自动回复模式")
    print("=" * 50)
    cmd_export(keyword)
    cmd_template()
    cmd_reply(keyword, limit=30, dry_run=False)
    show_reply_log()


def cmd_template():
    """用预设模板库自动填充回复文案：读 unreplied-comments.json → 关键词匹配 → 写 auto-reply-plan.json"""
    comments_file = AUTO_REPLY_DIR / "comments-output" / "unreplied-comments.json"
    template_file = Path(__file__).parent / "templates" / "comment-replies.json"
    plan_file = AUTO_REPLY_DIR / "comments-output" / "auto-reply-plan.json"

    if not comments_file.exists():
        print("❌ 未找到导出的评论，请先运行: python3 auto_reply.py export \"标题关键词\"")
        sys.exit(1)
    if not template_file.exists():
        print(f"❌ 未找到模板库: {template_file}")
        sys.exit(1)

    with open(comments_file, encoding="utf-8") as f:
        comments_data = json.load(f)
    with open(template_file, encoding="utf-8") as f:
        templates = json.load(f)

    rules = [r for r in templates.get("rules", []) if r.get("enabled", True)]
    fallback = templates.get("fallback", "")

    def match_reply(text):
        for rule in rules:
            for kw in rule.get("keywords", []):
                if kw.lower() in text.lower():
                    return rule.get("reply", "")
        return fallback

    comments = comments_data.get("comments", [])
    matched, filled = 0, 0
    for c in comments:
        reply = match_reply(c.get("commentText", ""))
        if reply:
            c["replyMessage"] = reply
            filled += 1
        else:
            c["replyMessage"] = ""
            matched += 1  # 未匹配，留空待人工补

    plan = {
        "selectedWork": comments_data.get("selectedWork", {}),
        "comments": comments,
    }
    with open(plan_file, "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=2)

    print(f"📝 模板匹配完成: 共 {len(comments)} 条评论")
    print(f"   ✅ 模板命中: {filled} 条")
    print(f"   ⚠️  未匹配留空: {len(comments) - filled} 条（请人工补文案）")
    print(f"   已写入: {plan_file}")
    print("   确认文案后运行: python3 auto_reply.py reply \"标题关键词\" --dry-run 预览")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        print("命令:")
        print("  setup                      首次安装")
        print("  export <标题关键词>         导出未回复评论")
        print("  template                   用预设模板库自动填充回复文案")
        print("  auto   <标题关键词>         自动模式：导出+模板+发送一条龙")
        print("  reply  <标题关键词>         执行批量回复（手动模式）")
        print("\n示例:")
        print("  python3 auto_reply.py setup")
        print("  python3 auto_reply.py export \"API中转站\"")
        print("  python3 auto_reply.py reply \"API中转站\"")
        sys.exit(1)

    cmd = sys.argv[1]

    if cmd == "setup":
        cmd_setup()
    elif cmd == "export":
        if len(sys.argv) < 3:
            print("用法: python3 auto_reply.py export <标题关键词>")
            sys.exit(1)
        cmd_export(sys.argv[2])
    elif cmd == "template":
        cmd_template()
    elif cmd == "auto":
        if len(sys.argv) < 3:
            print("用法: python3 auto_reply.py auto <标题关键词>")
            sys.exit(1)
        cmd_auto(sys.argv[2])
    elif cmd == "reply":
        if len(sys.argv) < 3:
            print("用法: python3 auto_reply.py reply <标题关键词>")
            sys.exit(1)
        # 支持 --dry-run 和 --limit
        dry_run = "--dry-run" in sys.argv
        limit = 30
        for i, arg in enumerate(sys.argv):
            if arg == "--limit" and i + 1 < len(sys.argv):
                limit = int(sys.argv[i + 1])
        cmd_reply(sys.argv[2], limit=limit, dry_run=dry_run)
    else:
        print(f"未知命令: {cmd}")
        sys.exit(1)


if __name__ == "__main__":
    main()
