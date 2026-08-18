#!/usr/bin/env python3
"""
抖音数据抓取（Playwright 跨平台版）v1

用 Playwright + 系统 Chrome 自动从抖音创作者中心导出视频数据，
不再依赖 AppleScript，支持 macOS / Windows / Linux。

流程:
  1. 打开创作者中心（首次需扫码登录，登录态持久化到 playwright-profile/）
  2. 切「投稿列表」→ 点「导出数据」→ 捕获下载
  3. 解析 Excel 存入 SQLite
  4. 抓取首页粉丝数
  5. 同步飞书多维表格（调用 feishu_sync.py）

用法:
  python3 douyin_hourly.py            # 完整抓取
  python3 douyin_hourly.py --login    # 仅打开浏览器登录（单独登录用）

依赖:
  pip install playwright openpyxl
  （浏览器使用系统 Chrome，无需 playwright install）
"""

import os
import sys
import json
import time
import sqlite3
import subprocess
from datetime import datetime

# ---------- 配置 ----------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROFILE_DIR = os.path.join(BASE_DIR, 'playwright-profile')      # 登录态目录（独立）
DB_PATH = os.path.expanduser("~/.hermes/douyin_stats_cross.db") # 独立 DB，避免与 Mac 版冲突
LOG_PATH = os.path.expanduser("~/.hermes/logs/douyin_hourly_cross.log")
DOWNLOAD_DIR = os.path.join(BASE_DIR, 'downloads')

CREATOR_HOME = "https://creator.douyin.com/creator-micro/home"
CREATOR_CONTENT = "https://creator.douyin.com/creator-micro/data-center/content"

os.makedirs(PROFILE_DIR, exist_ok=True)
os.makedirs(DOWNLOAD_DIR, exist_ok=True)


def log(msg):
    ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    line = f"[{ts}] {msg}"
    print(line)
    os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
    with open(LOG_PATH, "a") as f:
        f.write(line + "\n")


# ---------- 浏览器与登录 ----------
def ensure_logged_in(page):
    """等待登录：URL 停留在创作者中心 + 页面出现导航栏即视为已登录"""
    page.goto(CREATOR_CONTENT, timeout=60000, wait_until="domcontentloaded")
    logged_in = False
    for attempt in range(72):  # 最多等 6 分钟
        try:
            if "creator.douyin.com" in page.url:
                # 创作者后台导航栏有「内容管理」等入口（登录页无此元素）
                page.locator('text=内容管理').first.wait_for(state="visible", timeout=3000)
                logged_in = True
                break
        except Exception:
            pass
        if attempt == 0:
            log("🔑 检测到未登录，请在打开的浏览器窗口中扫码登录抖音创作者后台...")
        elif attempt % 12 == 0:
            log(f"   等待登录中... {attempt * 5}s")
        time.sleep(5)
    if not logged_in:
        raise RuntimeError("登录超时（6分钟），请重试")
    log("✅ 已登录")


def click_by_text(page, text, timeout=30000):
    """按文本点击元素（Playwright 处理中文无编码问题）"""
    loc = page.locator(f'text={text}').first
    loc.wait_for(state="visible", timeout=timeout)
    loc.click()
    return True


# ---------- 数据导出 ----------
def export_works_list(page, download_dir):
    """切投稿列表 → 点导出数据 → 捕获下载，返回 xlsx 路径"""
    # 等待页面加载（Garfish 渲染慢）
    page.locator('button').first.wait_for(state="visible", timeout=30000)
    time.sleep(3)

    # 切「投稿列表」
    click_by_text(page, "投稿列表", timeout=30000)
    log("已切换投稿列表")
    time.sleep(2)

    # 点「刷新数据」确保最新
    try:
        click_by_text(page, "刷新数据", timeout=8000)
        log("已点刷新数据")
        time.sleep(4)
    except Exception:
        log("刷新数据按钮未找到（跳过）")

    # 点「导出数据」并捕获下载
    log("点击导出数据...")
    with page.expect_download(timeout=60000) as dl_info:
        click_by_text(page, "导出数据", timeout=30000)
    download = dl_info.value
    # 建议文件名可能带 (1)，用服务器文件名
    filename = download.suggested_filename or "作品列表.xlsx"
    save_path = os.path.join(download_dir, filename)
    download.save_as(save_path)
    log(f"✅ 下载完成: {filename}")
    return save_path


# ---------- 解析与入库 ----------
def parse_xlsx(filepath):
    """解析 Excel，返回所有视频数据（列结构同 Mac 版）"""
    try:
        import openpyxl
    except ImportError:
        subprocess.check_call([sys.executable, '-m', 'pip', 'install', 'openpyxl', '-q'])
        import openpyxl

    wb = openpyxl.load_workbook(filepath)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        log("❌ Excel 文件为空")
        return []

    headers = [str(h).strip() if h else '' for h in rows[0]]
    log(f"Excel 表头: {headers}")
    data_rows = [r for r in rows[1:] if any(r)]

    def col(keywords):
        for kw in keywords:
            for i, h in enumerate(headers):
                if kw in h:
                    return i
        return None

    title_idx   = col(['作品名称', '名称', '标题']) or 0
    date_idx    = col(['发布时间', '时间']) or 1
    play_idx    = col(['播放量', '播放']) or 4
    finish_idx  = col(['完播率'])
    ctr5s_idx   = col(['5s完播'])
    ctrcov_idx  = col(['封面点击'])
    bounce_idx  = col(['2s跳出', '跳出'])
    dur_idx     = col(['平均播放时长', '时长'])
    status_idx  = col(['审核状态', '状态'])
    like_idx    = col(['点赞量', '点赞'])
    share_idx   = col(['分享量', '分享'])
    comment_idx = col(['评论量', '评论'])
    fav_idx     = col(['收藏量', '收藏'])
    profile_idx = col(['主页访问量', '主页访问'])
    follower_idx= col(['粉丝增量', '涨粉'])

    def safe_float(row, idx, default=0.0):
        if idx is None:
            return default
        try:
            v = row[idx]
            if v is None or str(v).strip() in ('-', '', 'None'):
                return default
            return float(str(v).replace('%', '').replace(',', '').strip())
        except Exception:
            return default

    def safe_int(row, idx, default=0):
        return int(safe_float(row, idx, default))

    videos = []
    for row in data_rows:
        title = str(row[title_idx]).strip() if row[title_idx] else 'Unknown'
        pub_date = str(row[date_idx]).strip() if row[date_idx] else ''
        plays = safe_int(row, play_idx)
        ctr5s = round(safe_float(row, ctr5s_idx) * 100, 2) if ctr5s_idx and safe_float(row, ctr5s_idx) < 1 else safe_float(row, ctr5s_idx)
        ctrcov = round(safe_float(row, ctrcov_idx) * 100, 2) if ctrcov_idx and safe_float(row, ctrcov_idx) < 1 else safe_float(row, ctrcov_idx)
        bounce = round(safe_float(row, bounce_idx) * 100, 2) if bounce_idx and safe_float(row, bounce_idx) < 1 else safe_float(row, bounce_idx)
        finish = round(safe_float(row, finish_idx) * 100, 2) if finish_idx and safe_float(row, finish_idx) < 1 else safe_float(row, finish_idx)
        duration = round(safe_float(row, dur_idx), 1)
        likes = safe_int(row, like_idx)
        shares = safe_int(row, share_idx)
        comments = safe_int(row, comment_idx)
        favorites = safe_int(row, fav_idx)
        status = str(row[status_idx]).strip() if status_idx is not None and row[status_idx] else ''
        profile_visits = safe_int(row, profile_idx)
        follower_gain = safe_int(row, follower_idx)

        videos.append({
            'title': title, 'pub_date': pub_date, 'status': status,
            'plays': plays, 'ctr5s': ctr5s, 'ctrcov': ctrcov,
            'bounce': bounce, 'duration': duration, 'finish': finish,
            'likes': likes, 'shares': shares,
            'comments': comments, 'favorites': favorites,
            'profile_visits': profile_visits, 'follower_gain': follower_gain,
        })

    log(f"解析到 {len(videos)} 条视频")
    return videos


def save_to_db(videos):
    """存入 SQLite（结构同 Mac 版）"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS video_stats (
            timestamp DATETIME,
            title TEXT,
            publish_date TEXT,
            plays INTEGER,
            avg_duration_sec INTEGER,
            ctr REAL,
            finish_rate REAL,
            likes INTEGER,
            comments INTEGER,
            shares INTEGER,
            favorites INTEGER,
            danmaku INTEGER,
            status TEXT,
            profile_visits INTEGER,
            follower_gain INTEGER
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS account_stats (
            timestamp DATETIME,
            total_fans INTEGER,
            today_new_fans INTEGER
        )
    """)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    inserted = 0
    for v in videos:
        cursor.execute("""
            INSERT INTO video_stats (timestamp, title, publish_date, plays,
                avg_duration_sec, ctr, finish_rate, likes, comments, shares,
                favorites, danmaku, status, profile_visits, follower_gain)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)
        """, (now_str, v['title'], v['pub_date'], v['plays'],
              int(v['duration']), v['ctrcov'], v['finish'],
              v['likes'], v['comments'], v['shares'], v['favorites'],
              v['status'], v['profile_visits'], v['follower_gain']))
        inserted += 1
    conn.commit()
    conn.close()
    log(f"已入库 {inserted} 条")
    return inserted


def save_account_stats(fans):
    """保存粉丝快照"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # 今日新增 = 当前粉丝 - 上次粉丝
    prev = cursor.execute(
        "SELECT total_fans FROM account_stats ORDER BY timestamp DESC LIMIT 1"
    ).fetchone()
    today_new = max(fans - (prev[0] if prev else 0), 0)
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cursor.execute(
        "INSERT INTO account_stats (timestamp, total_fans, today_new_fans) VALUES (?, ?, ?)",
        (now_str, fans, today_new))
    conn.commit()
    conn.close()
    log(f"💾 粉丝数据已入库: {fans} (+{today_new})")


def scrape_fans(page):
    """导航到首页，读取粉丝数（statics-item 里的「粉丝 xxx」）"""
    page.goto(CREATOR_HOME, timeout=60000, wait_until="domcontentloaded")
    page.locator('[class*=statics-item]').first.wait_for(state="visible", timeout=30000)
    # 遍历 statics-item 找「粉丝」项
    items = page.locator('[class*=statics-item]').all()
    for it in items:
        text = (it.inner_text() or "").strip()
        import re
        m = re.search(r'粉丝\s*([\d.,]+)\s*(万)?', text)
        if m:
            n = float(m[1].replace(',', ''))
            if m[2]:
                n *= 10000
            log(f"粉丝: {int(n)} | {text[:30]}")
            return int(n)
    log("⚠️ 未找到粉丝数据")
    return None


# ---------- 主流程 ----------
def main():
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    log("=" * 50)
    log(f"🚀 开始抓取抖音数据（Playwright 版）- {now_str}")

    # 并发锁：防止重复运行
    lock_file = os.path.join(BASE_DIR, '.scrape.lock')
    import fcntl
    try:
        lock_fd = open(lock_file, 'w')
        fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except (BlockingIOError, OSError):
        log("⚠️ 已有抓取进程在运行，跳过本次")
        return

    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            # 用系统 Chrome（channel=chrome），macOS 12 无需下载 chromium
            context = p.chromium.launch_persistent_context(
                PROFILE_DIR, channel="chrome", headless=False, viewport=None)
            page = context.pages[0] if context.pages else context.new_page()

            try:
                ensure_logged_in(page)

                # 1. 导出作品数据
                xlsx_path = export_works_list(page, DOWNLOAD_DIR)

                # 2. 解析入库
                videos = parse_xlsx(xlsx_path)
                if videos:
                    save_to_db(videos)
                try:
                    os.remove(xlsx_path)
                except Exception:
                    pass

                # 3. 粉丝抓取
                try:
                    fans = scrape_fans(page)
                    if fans is not None:
                        save_account_stats(fans)
                except Exception as e:
                    log(f"粉丝抓取跳过: {e}")

                # 4. 飞书同步（独立 DB 路径，通过环境变量传给 feishu_sync）
                try:
                    env = dict(os.environ, DOUYIN_DB=DB_PATH)
                    result = subprocess.run(
                        [sys.executable, os.path.join(BASE_DIR, 'feishu_sync.py')],
                        timeout=300, capture_output=True, env=env)
                    if result.returncode == 0:
                        log("飞书同步完成")
                    else:
                        log(f"飞书同步失败(exit={result.returncode}): {result.stdout.decode(errors='ignore')[-200:]}")
                except Exception as e:
                    log(f"飞书同步跳过: {e}")

            finally:
                context.close()

        log("✅ 完成")
    except Exception as e:
        log(f"❌ 抓取失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            lock_fd.close()
        except Exception:
            pass


if __name__ == '__main__':
    # --login: 只打开浏览器登录
    if '--login' in sys.argv:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            context = p.chromium.launch_persistent_context(
                PROFILE_DIR, channel="chrome", headless=False, viewport=None)
            page = context.pages[0] if context.pages else context.new_page()
            page.goto(CREATOR_CONTENT, timeout=60000)
            print("请在浏览器中登录抖音创作者后台，登录完成后关闭浏览器即可")
            input("按回车关闭浏览器...")
            context.close()
    else:
        main()
