#!/usr/bin/env python3
"""
一键安装脚本（跨平台，Windows/macOS/Linux 通用）
AI 工具（Claude Code / Trae / Cursor / OpenCode / Hermes 等）读取 AGENTS.md 后
会自动执行本脚本完成安装。

用法:
  python install.py            # 安装全部依赖
  python install.py --check    # 只检查环境
"""
import os
import sys
import subprocess
import platform

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def run(cmd, cwd=None):
    print(f"\n>>> {' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=cwd)
    if r.returncode != 0:
        print(f"❌ 命令失败: {' '.join(cmd)}")
        sys.exit(1)
    return r


def check_env():
    """检查 Python / Node / Chrome"""
    ok = True
    try:
        v = subprocess.run([sys.executable, "--version"], capture_output=True, text=True)
        print(f"✅ Python: {v.stdout.strip() or v.stderr.strip()}")
    except Exception:
        print("❌ 未找到 Python，请先安装: https://www.python.org/downloads/")
        ok = False

    try:
        v = subprocess.run(["node", "--version"], capture_output=True, text=True)
        print(f"✅ Node.js: {v.stdout.strip()}")
    except Exception:
        print("❌ 未找到 Node.js，请先安装: https://nodejs.org")
        ok = False

    # Chrome 检测（各平台常见路径）
    chrome_paths = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome", "/usr/bin/chromium-browser",
    ]
    found = any(os.path.exists(p) for p in chrome_paths)
    print(("✅ Chrome: 已找到" if found else "⚠️ Chrome: 未在常见路径找到，请确认已安装 Chrome"))
    return ok


def install_python_deps():
    print("\n📦 安装 Python 依赖 (playwright, openpyxl)...")
    run([sys.executable, "-m", "pip", "install", "playwright", "openpyxl"])
    print("✅ Python 依赖安装完成")


def install_node_deps():
    print("\n📦 安装评论回复模块依赖 (npm install)...")
    node_dir = os.path.join(BASE_DIR, "auto-reply")
    run(["npm", "install"], cwd=node_dir)
    print("✅ Node 依赖安装完成")


def main():
    print("=" * 50)
    print("抖音数据工具 — 一键安装")
    print(f"系统: {platform.system()} {platform.release()}")
    print("=" * 50)

    if "--check" in sys.argv:
        check_env()
        return

    ok = check_env()
    if not ok:
        print("\n❌ 环境不完整，请先安装缺失软件（Python / Node.js / Chrome）后再运行本脚本")
        sys.exit(1)

    install_python_deps()
    install_node_deps()

    print("\n" + "=" * 50)
    print("🎉 安装完成！")
    print("=" * 50)
    print("下一步：登录抖音账号（只需一次）")
    print(f"  {sys.executable} {os.path.join(BASE_DIR, 'douyin_hourly.py')} --login")
    print("\n然后开始使用：")
    print(f"  抓取数据:  {sys.executable} {os.path.join(BASE_DIR, 'douyin_hourly.py')}")
    print(f"  评论回复:  {sys.executable} {os.path.join(BASE_DIR, 'auto_reply.py')} setup")
    print("\n详细说明见 README.md")


if __name__ == "__main__":
    main()
