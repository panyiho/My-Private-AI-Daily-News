#!/usr/bin/env python3
"""每日简报构建器 v2 —— 去AI味版式。
用法: python3 build_report.py <content.json>
content JSON: {date, weekday, brief:[标题|url], hot/tech/ai:[{title,url,source,what,why,next}], opinion:[...]}
"""
import json, sys, os, glob

TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{date} 简报</title>
<script>globalThis.__LIGHTVELA_RELEASE_ID__="__LIGHTVELA_RELEASE_ID__";</script>
<style>
:root{{
  --ink:#10161b; --ink-soft:#4a5560; --ink-faint:#6f7a83;
  --bg:#ffffff; --wash:#f4f6f7;
  --rule:#dfe3e6; --rule-strong:#c3cad0;
  --signal:#a2412a; --calm:#1f5f57;
}}
*{{margin:0;padding:0;box-sizing:border-box}}
html{{-webkit-text-size-adjust:100%}}
body{{
  background:var(--bg); color:var(--ink);
  font-family:"PingFang SC","Hiragino Sans GB","HarmonyOS Sans SC","Microsoft YaHei","Noto Sans SC",system-ui,sans-serif;
  font-size:15px; line-height:1.72; letter-spacing:.006em;
}}
a{{color:inherit}}
.shell{{max-width:1040px;margin:0 auto;padding:0 20px}}
.masthead{{padding:36px 0 18px}}
.masthead .date{{font-size:13px;color:var(--ink-soft);font-variant-numeric:tabular-nums}}
.masthead h1{{font-size:30px;font-weight:700;letter-spacing:-.01em;margin-top:4px}}
.masthead .strap{{margin-top:10px;font-size:13.5px;color:var(--ink-soft);max-width:46em}}
.masthead hr{{border:none;border-top:2px solid var(--ink);margin-top:20px}}

.grid{{display:grid;grid-template-columns:188px minmax(0,1fr);gap:44px;padding-top:26px}}
@media(max-width:820px){{.grid{{grid-template-columns:1fr;gap:0}}}}
aside{{font-size:13px;color:var(--ink-soft)}}
aside .blk{{padding:14px 0;border-top:1px solid var(--rule)}}
aside .blk:first-child{{border-top:none;padding-top:0}}
aside dt{{color:var(--ink-faint);margin-bottom:4px}}
aside dd{{color:var(--ink);font-variant-numeric:tabular-nums}}
aside nav a{{display:block;padding:5px 0;color:var(--ink-soft);text-decoration:none;border-bottom:1px solid transparent;width:fit-content}}
aside nav a:hover{{color:var(--ink);border-bottom-color:var(--rule-strong)}}
@media(max-width:820px){{aside{{display:none}} .masthead{{padding:26px 0 14px}} .masthead h1{{font-size:25px}} article{{padding:17px 0}} .note{{font-size:13.8px}}}}

section{{margin-bottom:40px}}
.sect{{display:flex;align-items:baseline;gap:12px;border-bottom:1px solid var(--rule-strong);padding-bottom:7px;margin-bottom:4px}}
.sect h2{{font-size:18px;font-weight:700;letter-spacing:-.005em}}
.sect .n{{font-size:12.5px;color:var(--ink-faint);font-variant-numeric:tabular-nums;margin-left:auto}}

/* 速览：这是排行榜，编号表达次序 */
ol.brief{{list-style:none;counter-reset:b}}
ol.brief li{{counter-increment:b;display:flex;gap:14px;padding:9px 0;border-bottom:1px solid var(--rule);font-size:14.5px}}
ol.brief li:last-child{{border-bottom:none}}
ol.brief li::before{{content:counter(b);font-size:12.5px;color:var(--ink-faint);min-width:16px;padding-top:4px;font-variant-numeric:tabular-nums}}
ol.brief a{{text-decoration:none}}
ol.brief a:hover{{text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:1px}}

/* 条目：不用卡片，用留白与细线分组 */
article{{padding:20px 0;border-bottom:1px solid var(--rule)}}
article:last-child{{border-bottom:none}}
h3{{font-size:16.5px;font-weight:600;line-height:1.5;letter-spacing:-.002em}}
h3 a{{text-decoration:none}}
h3 a:hover{{color:var(--signal)}}
h3 a::after{{content:"";}}
.byline{{margin-top:5px;font-size:12.5px;color:var(--ink-faint)}}
.byline a{{color:var(--ink-soft);text-decoration:none;border-bottom:1px solid var(--rule-strong)}}
.byline a:hover{{color:var(--signal);border-bottom-color:var(--signal)}}
.note{{margin-top:9px;font-size:14px;color:#243039}}
.note p{{margin-bottom:5px}}
.note p:last-child{{margin-bottom:0}}
.note p b{{font-weight:600;color:var(--ink-soft);font-size:12.5px;margin-right:8px}}

/* 点评：一条左侧色线，不是黑盒子 */
.commentary{{border-left:3px solid var(--calm);padding:2px 0 2px 20px;margin:8px 0 0}}
.commentary p{{font-size:14.5px;color:#1c2a26;margin-bottom:12px}}
.commentary p:last-child{{margin-bottom:0}}

.archive{{display:flex;flex-wrap:wrap;gap:8px 18px;font-size:13.5px;padding-top:6px}}
.archive a{{color:var(--ink-soft);text-decoration:none;border-bottom:1px solid var(--rule-strong)}}
.archive a:hover{{color:var(--ink)}}

footer{{border-top:1px solid var(--rule);margin-top:8px;padding:18px 0 60px;font-size:12.5px;color:var(--ink-faint);display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap}}
</style>
</head>
<body>
<div class="shell">
  <header class="masthead">
    <div class="date">{date} {weekday}</div>
    <h1>今日简报</h1>
    <p class="strap">热点、科技与 AI 三个方向，按当日信息价值排序；每条附原文链接，可直接回溯。</p>
    <hr>
  </header>
  <div class="grid">
    <aside>
      <div class="blk"><dt>本期收录</dt><dd>{total} 条</dd></div>
      <div class="blk"><dt>板块</dt>
        <nav>
          <a href="#brief">今日速览 · {nbrief}</a>
          <a href="#hot">热点新闻 · {nhot}</a>
          <a href="#tech">科技行业 · {ntech}</a>
          <a href="#ai">AI 动态 · {nai}</a>
        </nav>
      </div>
      <div class="blk"><dt>归档</dt><dd>{arch_label}</dd></div>
    </aside>
    <main>
      <section id="brief">
        <div class="sect"><h2>今日速览</h2><span class="n">按重要程度排序</span></div>
        <ol class="brief">{brief_html}</ol>
      </section>
      <section id="hot">
        <div class="sect"><h2>热点新闻</h2><span class="n">{nhot} 条</span></div>
        {hot_html}
      </section>
      <section id="tech">
        <div class="sect"><h2>科技行业</h2><span class="n">{ntech} 条</span></div>
        {tech_html}
      </section>
      <section id="ai">
        <div class="sect"><h2>AI 行业动态</h2><span class="n">{nai} 条</span></div>
        {ai_html}
      </section>
      <section>
        <div class="sect"><h2>编辑点评</h2></div>
        <div class="commentary">{opinion_html}</div>
      </section>
      <section>
        <div class="sect"><h2>往期</h2><span class="n">保留最近 7 天</span></div>
        <div class="archive">{archive_html}</div>
      </section>
      <footer>
        <span>自动采集整理，事实以原文链接为准</span>
        <span>每日 09:00 更新</span>
      </footer>
    </main>
  </div>
</div>
</body></html>"""

def item_html(it, link_text="原文"):
    return f'''<article>
<h3><a href="{it["url"]}">{it["title"]}</a></h3>
<div class="byline">{it["source"]} · <a href="{it["url"]}">{link_text}</a></div>
<div class="note">
<p><b>发生了什么</b>{it["what"]}</p>
<p><b>为什么重要</b>{it["why"]}</p>
<p><b>后续影响</b>{it["next"]}</p>
</div>
</article>'''

def main():
    content_path = sys.argv[1]
    c = json.load(open(content_path))
    date = c.get('date') or os.path.basename(content_path).replace('content_', '').replace('.json', '')
    brief_html = ''.join(f'<li><a href="{u.split("|")[1]}">{u.split("|")[0]}</a></li>'
                         for u in c['brief'] if '|' in u)
    arch_dir = f'{os.path.dirname(os.path.abspath(__file__))}/site/archive'
    dates = sorted((os.path.basename(p)[:-5] for p in glob.glob(f'{arch_dir}/????-??-??.html')), reverse=True)
    dates = [d for d in dates if d != date][:6]
    archive_html = ''.join(f'<a href="archive/{a}.html">{a}</a>' for a in dates) or '<span>首期</span>'
    html = TEMPLATE.format(
        date=date, weekday=c.get('weekday', ''),
        total=len(c['hot']) + len(c['tech']) + len(c['ai']),
        nbrief=len(c['brief']), nhot=len(c['hot']), ntech=len(c['tech']), nai=len(c['ai']),
        arch_label=(f'{len(dates)} 期可查' if dates else '今日为首期'),
        brief_html=brief_html,
        hot_html=''.join(item_html(x) for x in c['hot']),
        tech_html=''.join(item_html(x) for x in c['tech']),
        ai_html=''.join(item_html(x) for x in c['ai']),
        opinion_html=''.join(f'<p>{p}</p>' for p in c['opinion']),
        archive_html=archive_html)
    print(html)

if __name__ == '__main__':
    main()
