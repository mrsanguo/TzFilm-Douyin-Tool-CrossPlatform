(function(){
    var result = {fans: 0};

    // 方案1（新页面）：创作者中心首页顶部 statics-item 里有「粉丝 xxx」文本
    // 注意：AppleScript 读 JS 文件会损坏中文字面量，必须用 \u 转义（SKILL.md 坑#3）
    try {
        var items = document.querySelectorAll('[class*="statics-item"]');
        for (var i = 0; i < items.length; i++) {
            var t = (items[i].innerText || '').trim();
            var m = t.match(/\u7c89\u4e1d\s*([\d.,]+)\s*(\u4e07)?/);
            if (m) {
                var n = parseFloat(m[1].replace(/,/g, ''));
                if (m[2]) { n = n * 10000; }
                result.fans = Math.round(n);
                result.after = t;
                break;
            }
        }
    } catch (e) {
        result.err1 = String(e);
    }

    // 方案2（旧页面兜底）：body 文本正则「粉丝 x.x万」
    if (!result.fans) {
        var body = document.body.innerText;
        var m2 = body.match(/\u7c89\u4e1d\s*([\d.]+)\s*\u4e07/);
        if (m2) {
            result.fans = Math.round(parseFloat(m2[1]) * 10000);
            result.after = m2[0];
        }
    }

    result.bodyHead = document.body.innerText.substring(0, 200);
    return JSON.stringify(result);
})()
