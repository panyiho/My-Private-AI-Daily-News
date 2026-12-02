#!/usr/bin/env python3
"""每日简报构建器 v3：恢复卡片/报刊版式 + 无衬线字体 + 每板块 10 条 + 归档读 manifest。
用法: python3 build_report.py <content.json>
"""
import json, sys, os

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>每日简报 · {date}</title>
<script>globalThis.__LIGHTVELA_RELEASE_ID__="__LIGHTVELA_RELEASE_ID__";</script>
<style>
:root{{--bg:#f7f6f3;--paper:#fff;--ink:#1a1a1a;--ink-2:#5a5a55;--line:#e3e1db;--accent:#b4432e;--ai:#1f5c4d}}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{background:var(--bg);color:var(--ink);font-family:"PingFang SC","HarmonyOS Sans SC","Microsoft YaHei","Noto Sans SC",system-ui,sans-serif;line-height:1.75;padding:24px 16px 80px}}
.wrap{{max-width:900px;margin:0 auto}}
header{{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:28px 32px 22px;margin-bottom:20px}}
.kicker{{font-size:12px;letter-spacing:4px;color:var(--accent);margin-bottom:6px}}
h1{{font-size:32px;font-weight:800;letter-spacing:1px}}
.meta{{display:flex;justify-content:space-between;margin-top:14px;padding-top:14px;border-top:1px solid var(--line);font-size:13px;color:var(--ink-2)}}
.meta .dot{{color:var(--accent)}}
.brief,.col,.archive{{background:var(--paper);border:1px solid var(--line);border-radius:10px}}
.brief{{padding:24px 32px;margin-bottom:20px}}
.sec-title{{display:flex;align-items:center;gap:10px;margin-bottom:14px}}
.sec-title h2{{font-size:17px;font-weight:700;letter-spacing:1px}}
.sec-title .bar{{width:22px;height:3px;background:var(--accent);border-radius:2px}}
.sec-title .en{{font-size:11px;color:var(--ink-2);font-weight:400;margin-left:8px;letter-spacing:2px}}
.count{{margin-left:auto;font-size:12px;color:var(--ink-2);font-weight:400}}
ul.tl{{list-style:none}}
ul.tl li{{display:flex;gap:12px;padding:7px 0;font-size:14.5px;border-bottom:1px dashed var(--line)}}
ul.tl li:last-child{{border-bottom:none}}
.no{{font-weight:700;color:var(--accent);min-width:22px;font-variant-numeric:tabular-nums}}
ul.tl a{{color:var(--ink);text-decoration:none}} ul.tl a:hover{{color:var(--accent)}}
.stack{{display:flex;flex-direction:column;gap:20px;margin-bottom:20px}}
.col{{padding:24px 30px}}
.col.ai .bar{{background:var(--ai)}}
.item{{padding:16px 0;border-bottom:1px solid var(--line)}} .item:last-child{{border-bottom:none;padding-bottom:4px}}
.item h3{{font-size:16px;font-weight:700;line-height:1.55;margin-bottom:8px}}
.item h3 a{{color:var(--ink);text-decoration:none}} .item h3 a:hover{{color:var(--accent)}}
.fields p{{font-size:13.8px;color:#333;margin-bottom:6px}}
.lbl{{font-size:12px;color:var(--ink-2);margin-right:6px;white-space:nowrap}}
p.what .lbl{{color:var(--accent);font-weight:600}} .col.ai p.what .lbl{{color:var(--ai)}}
p.why .lbl{{color:#7a5c1e;font-weight:600}} p.next .lbl{{color:#2c4a7c;font-weight:600}}
.src{{font-size:12px;color:var(--ink-2)}}
.src a{{color:#2c4a7c;text-decoration:none}}
.opinion{{background:#151412;color:#e8e6e0;border-radius:10px;padding:24px 32px;margin-bottom:20px}}
.opinion .bar{{background:#c9a94d}} .opinion h2{{color:#fff}} .opinion .en{{color:#8f8c85}}
.opinion p{{font-size:14px;color:#cfccc4;margin-bottom:10px}} .opinion p:last-child{{margin-bottom:0}} .opinion b{{color:#fff}}
.archive{{padding:20px 28px;display:flex;flex-wrap:wrap;gap:4px 18px;font-size:13px}}
.archive a{{color:#2c4a7c;text-decoration:none}} .archive a:hover{{text-decoration:underline}}
footer{{margin-top:26px;text-align:center;font-size:12px;color:#a9a69e}}
@media(max-width:700px){{
  body{{padding:14px 10px 60px}}
  header,.brief,.col,.opinion,.archive{{padding:18px 18px}}
  h1{{font-size:26px}}
  .item h3{{font-size:15px}}
}}
</style>
</head>
<body><div class="wrap">
<header>
  <div class="kicker">DAILY BRIEFING</div>
  <h1>每日简报</h1>
  <div class="meta"><span>{date} · {weekday}</span><span><span class="dot">●</span> 热点 × 科技 × AI</span></div>
</header>
<section class="brief">
  <div class="sec-title"><span class="bar"></span><h2>今日速览</h2><span class="count">TOP {nbrief}</span></div>
  <ul class="tl">{brief_html}</ul>
</section>
<div class="stack">
  <section class="col">
    <div class="sec-title"><span class="bar"></span><h2>热点新闻<span class="en">TOP NEWS</span></h2><span class="count">{nhot} 条</span></div>
    {hot_html}
  </section>
  <section class="col">
    <div class="sec-title"><span class="bar"></span><h2>科技行业<span class="en">TECH</span></h2><span class="count">{ntech} 条</span></div>
    {tech_html}
  </section>
  <section class="col ai">
    <div class="sec-title"><span class="bar"></span><h2>AI 行业动态<span class="en">AI &amp; AGENTS</span></h2><span class="count">{nai} 条</span></div>
    {ai_html}
  </section>
</div>
<section class="opinion">
  <div class="sec-title"><span class="bar"></span><h2>编辑点评<span class="en">COMMENTARY</span></h2></div>
  {opinion_html}
</section>
<section class="archive">
  <div class="sec-title" style="width:100%"><span class="bar"></span><h2>往期日报</h2></div>
  {archive_html}
</section>
<footer>每日简报 · 自动采集整理，事实以原文链接为准 · 每日 09:00 更新</footer>
</div></body></html>"""

def item_html(it):
    return f'''<div class="item">
<h3><a href="{it["url"]}">{it["title"]}</a></h3>
<div class="fields">
<p class="what"><span class="lbl">发生了什么</span>{it["what"]}</p>
<p class="why"><span class="lbl">为什么重要</span>{it["why"]}</p>
<p class="next"><span class="lbl">后续影响</span>{it["next"]}</p>
</div>
<div class="src">来源：<a href="{it["url"]}">{it["source"]}（原文）</a></div>
</div>'''

def main():
    content_path = sys.argv[1]
    c = json.load(open(content_path))
    date = c.get('date') or os.path.basename(content_path).replace('content_', '').replace('.json', '')
    brief_html = ''.join(f'<li><span class="no">{i+1:02d}</span><a href="{u.split("|")[1]}">{u.split("|")[0]}</a></li>'
                         for i, u in enumerate(c['brief']) if '|' in u)
    # 归档：优先读 manifest（GitHub 侧保留全部期数）
    base = os.path.dirname(os.path.abspath(__file__))
    dates = []
    for p in (f'{base}/site/archive_manifest.json',):
        if os.path.exists(p):
            try: dates = json.load(open(p))
            except Exception: pass
    dates = [d for d in sorted(dates, reverse=True) if d != date][:6]
    archive_html = ''.join(f'<a href="archive/{d}.html">{d}</a>' for d in dates)
    if archive_html:
        archive_html += '<a href="archive.html">全部归档 →</a>'
    else:
        archive_html = '<span style="color:#a9a69e">今日为首期</span>'
    html = TEMPLATE.format(
        date=date, weekday=c.get('weekday', ''),
        nbrief=len(c['brief']), nhot=len(c['hot']), ntech=len(c['tech']), nai=len(c['ai']),
        brief_html=brief_html,
        hot_html=''.join(item_html(x) for x in c['hot']),
        tech_html=''.join(item_html(x) for x in c['tech']),
        ai_html=''.join(item_html(x) for x in c['ai']),
        opinion_html=''.join(f'<p>{p}</p>' for p in c['opinion']),
        archive_html=archive_html)
    print(html)

if __name__ == '__main__':
    main()
