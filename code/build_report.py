#!/usr/bin/env python3
"""每日简报构建器：读取当日 content JSON，渲染成静态 index.html。
用法: python3 build_report.py <content.json> [--date 2026-11-26]
content JSON 结构:
{
  "date": "2026-11-26", "weekday": "星期四",
  "brief": ["标题|url", ...],                     # 今日速览 TOP6
  "hot": [ {"title","url","source","what","why","next"}, ... ],   # 热点新闻
  "tech": [ {...} ],                              # 科技行业
  "ai": [ {...} ],                                # AI 行业动态
  "opinion": ["段落1", "段落2"]                    # 编辑点评
}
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
.wrap{{max-width:860px;margin:0 auto}}
header{{background:var(--paper);border:1px solid var(--line);border-radius:10px;padding:28px 32px 22px;margin-bottom:20px}}
.kicker{{font-family:"PingFang SC",sans-serif;font-size:12px;letter-spacing:4px;color:var(--accent);margin-bottom:6px}}
h1{{font-size:32px;font-weight:800;letter-spacing:1px}}
.no{{font-weight:700;color:var(--accent);min-width:22px}}.meta{{display:flex;justify-content:space-between;margin-top:14px;padding-top:14px;border-top:1px solid var(--line);font-family:"PingFang SC",sans-serif;font-size:13px;color:var(--ink-2)}}
.meta .dot{{color:var(--accent)}}
.brief,.col,.archive{{background:var(--paper);border:1px solid var(--line);border-radius:10px}}
.brief{{padding:24px 32px;margin-bottom:20px}}
.sec-title{{display:flex;align-items:center;gap:10px;margin-bottom:14px;font-family:"PingFang SC",sans-serif}}
.sec-title h2{{font-size:17px;font-weight:700;letter-spacing:1px}}
.sec-title .bar{{width:22px;height:3px;background:var(--accent);border-radius:2px}}
.sec-title .en{{font-size:11px;color:var(--ink-2);font-weight:400;margin-left:8px;letter-spacing:2px}}
.count{{margin-left:auto;font-size:12px;color:var(--ink-2);font-weight:400}}
ul.tl{{list-style:none}}
ul.tl li{{display:flex;gap:12px;padding:7px 0;font-size:14.5px;border-bottom:1px dashed var(--line)}}
ul.tl li:last-child{{border-bottom:none}}
.no{{font-family:"PingFang SC",sans-serif;font-weight:700;color:var(--accent);min-width:22px}}
ul.tl a{{color:var(--ink);text-decoration:none}} ul.tl a:hover{{color:var(--accent)}}
.grid{{display:grid;grid-template-columns:1fr 1fr;gap:20px;margin-bottom:20px}}
@media(max-width:720px){{.grid{{grid-template-columns:1fr}}}}
.col{{padding:24px 28px}}
.col.ai .bar{{background:var(--ai)}}
.item{{padding:16px 0;border-bottom:1px solid var(--line)}} .item:last-child{{border-bottom:none;padding-bottom:4px}}
.item h3{{font-size:16px;font-weight:700;line-height:1.5;margin-bottom:8px}}
.item h3 a{{color:var(--ink);text-decoration:none}} .item h3 a:hover{{color:var(--accent)}}
.fields p{{font-size:13.5px;color:#333;margin-bottom:6px}}
.lbl{{font-family:"PingFang SC",sans-serif;font-size:12px;color:var(--ink-2);margin-right:6px;white-space:nowrap}}
p.what .lbl{{color:var(--accent);font-weight:600}} .col.ai p.what .lbl{{color:var(--ai)}}
p.why .lbl{{color:#7a5c1e;font-weight:600}} p.next .lbl{{color:#2c4a7c;font-weight:600}}
.src{{font-family:"PingFang SC",sans-serif;font-size:12px;color:var(--ink-2)}}
.src a{{color:#2c4a7c;text-decoration:none}}
.opinion{{background:#151412;color:#e8e6e0;border-radius:10px;padding:24px 32px;margin-bottom:20px}}
.opinion .bar{{background:#c9a94d}} .opinion .en{{color:#8f8c85}}
.opinion p{{font-size:14px;color:#cfccc4;margin-bottom:10px}} .opinion p b{{color:#e8e6e0}}
.archive{{padding:20px 28px}}
.archive a{{font-family:"PingFang SC",sans-serif;font-size:13px;color:#2c4a7c;text-decoration:none;margin-right:18px;line-height:2.1}}
footer{{margin-top:26px;text-align:center;font-family:"PingFang SC",sans-serif;font-size:12px;color:#a9a69e}}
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
<div class="grid">
  <section class="col">
    <div class="sec-title"><span class="bar"></span><h2>热点新闻<span class="en">TOP NEWS</span></h2></div>
    {hot_html}
  </section>
  <section class="col">
    <div class="sec-title"><span class="bar"></span><h2>科技行业<span class="en">TECH</span></h2></div>
    {tech_html}
  </section>
</div>
<section class="col ai" style="margin-bottom:20px">
  <div class="sec-title"><span class="bar"></span><h2>AI 行业动态<span class="en">AI &amp; AGENTS</span></h2></div>
  {ai_html}
</section>
<section class="opinion">
  <div class="sec-title"><span class="bar"></span><h2>编辑点评<span class="en">COMMENTARY</span></h2></div>
  {opinion_html}
</section>
<section class="archive">
  <div class="sec-title"><span class="bar"></span><h2>历史日报</h2></div>
  {archive_html}
</section>
<footer>每日简报 · 由 AI 自动收集整理 · 内容以来源链接为准</footer>
</div></body></html>"""

def item_html(it):
    return f'''<div class="item">
<h3><a href="{it["url"]}">{it["title"]}</a></h3>
<div class="fields">
<p class="what"><span class="lbl">发生了什么</span>{it["what"]}</p>
<p class="why"><span class="lbl">为什么重要</span>{it["why"]}</p>
<p class="next"><span class="lbl">后续影响</span>{it["next"]}</p>
</div>
<div class="src">来源：<a href="{it["url"]}">{it["source"]}（原文链接）</a></div>
</div>'''

def main():
    content_path = sys.argv[1]
    c = json.load(open(content_path))
    date = c.get('date') or os.path.basename(content_path).replace('content_','').replace('.json','')
    brief_html = ''.join(
        f'<li><span class="no">{i+1:02d}</span><a href="{u.split("|")[1] if "|" in u else u}">{u.split("|")[0] if "|" in u else u}</a></li>'
        for i, u in enumerate(c['brief']))
    hot_html = ''.join(item_html(x) for x in c['hot'])
    tech_html = ''.join(item_html(x) for x in c['tech'])
    ai_html = ''.join(item_html(x) for x in c['ai'])
    opinion_html = ''.join(f'<p>{p}</p>' for p in c['opinion'])
    # 归档：读取 site/archive/ 下已有的期数，倒序列出（不含今天），最多 6 天 + 今天 = 7 天
    import glob, json as _json
    arch_dir = f'{os.path.dirname(os.path.abspath(__file__))}/site/archive'
    mf = f'{os.path.dirname(os.path.abspath(__file__))}/site/archive_manifest.json'
    if os.path.exists(mf):
        dates = sorted(_json.load(open(mf)), reverse=True)
    else:
        dates = sorted((os.path.basename(p)[:-5] for p in glob.glob(f'{arch_dir}/????-??-??.html')), reverse=True)
    dates = [d for d in dates if d != date][:6]
    archive = [f'<a href="archive/{a}.html">{a} 期</a>' for a in dates[:7]]
    more = f'<a href="archive.html" style="color:#a9a69e">查看全部归档 ({len(dates)} 期) →</a>' if len(dates) > 7 else ''
    archive_html = (''.join(archive) + more) if archive else '<span style="font-family:PingFang SC,sans-serif;font-size:13px;color:#a9a69e">首期</span>'
    html = TEMPLATE.format(date=date, weekday=c.get('weekday',''), nbrief=len(c['brief']),
        brief_html=brief_html, hot_html=hot_html, tech_html=tech_html,
        ai_html=ai_html, opinion_html=opinion_html, archive_html=archive_html)
    print(html)

if __name__ == '__main__':
    main()
