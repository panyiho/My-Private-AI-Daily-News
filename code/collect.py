#!/usr/bin/env python3
"""统一采集：把全部新闻源汇总为当日候选池 pool_<date>.json（去重）。
用法: python3 collect.py [--hours 30]
输出摘要: 各源条数 + 总数，完整池写入 pool_<date>.json
"""
import json, subprocess, sys, os, datetime, re, hashlib, difflib

WORK = '/root/daily_brief'
NEWS = '/root/news_skills'
today = datetime.date.today().isoformat()
hours = 30
if '--hours' in sys.argv:
    hours = int(sys.argv[sys.argv.index('--hours') + 1])

def run(cmd, cwd=None):
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd, timeout=420)
    return r.stdout

items = []

def add(arr, src_default=''):
    for i in arr or []:
        if not isinstance(i, dict):
            continue
        items.append({
            'source': i.get('source') or src_default,
            'title': (i.get('title') or '').strip(),
            'url': i.get('url') or '',
            'time': i.get('time') or '',
            'summary': i.get('summary') or '',
        })

# 1) ZAKER 头条 + 科技 + 国际
try:
    import requests
    def zaker(url):
        r = requests.get(url, timeout=20).json()
        if r.get('stat') != 1: return []
        return [{'source': 'ZAKER', 'title': a.get('title',''), 'url': a.get('url',''),
                 'time': a.get('publish_time',''), 'summary': a.get('summary','')}
                for a in r['data'].get('list', [])]
    add(zaker('https://skills.myzaker.com/api/v1/article/hot?v=1.0.3'))
    add(zaker('https://skills.myzaker.com/api/v1/article/category?v=1.0.6&app_id=13'))
    add(zaker('https://skills.myzaker.com/api/v1/article/category?v=1.0.6&app_id=2'))
    add(zaker('https://skills.myzaker.com/api/v1/article/category?v=1.0.6&app_id=4'))
except Exception as e:
    print('zaker err', str(e)[:80], file=sys.stderr)

# 2) 权威媒体 RSS（中文科技/商业 + 国际科技）
try:
    out = run(['python3', f'{NEWS}/rss_feeds/fetch_rss.py', '--limit', '10', '--hours', str(hours)])
    add(json.loads(out or '[]'), 'RSS')
except Exception as e:
    print('rss err', str(e)[:80], file=sys.stderr)

# 3) news-aggregator：AIHOT / arXiv / HN / GitHub
try:
    out = run(['python3', 'scripts/fetch_news.py', '--source', 'aihot,arxiv,hackernews,github',
               '--limit', '12', '--no-save'], cwd=f'{NEWS}/news-aggregator-skill')
    add(json.loads(out or '[]'), 'AGG')
except Exception as e:
    print('agg err', str(e)[:80], file=sys.stderr)

# 跨天去重：前几天已收录推送过的新闻不再进池
try:
    with open(f'{WORK}/published_history.json') as f:
        hist = json.load(f)
except FileNotFoundError:
    subprocess.run(['python3', f'{WORK}/build_history.py'])
    try:
        with open(f'{WORK}/published_history.json') as f:
            hist = json.load(f)
    except FileNotFoundError:
        hist = []

hist_urls, hist_keys = set(), []
for h in hist:
    hist_urls.add(h.get('url'))
    if h.get('key'):
        hist_keys.append(h['key'])

def norm_title(t):
    return re.sub(r'[\s\W_]+', '', t.lower())

# 去重：URL 完全一致 或 标题相似度 > 0.85（含历史已发布）
uniq, seen_urls, titles = [], set(hist_urls), list(hist_keys)
skipped_hist = 0
for it in items:
    if not it['title'] or not it['url']:
        continue
    if it['url'] in seen_urls:
        continue
    if difflib.get_close_matches(norm_title(it['title']), hist_keys, n=1, cutoff=0.85):
        skipped_hist += 1
        continue
    if difflib.get_close_matches(it['title'], titles, n=1, cutoff=0.85):
        continue
    seen_urls.add(it['url'])
    titles.append(it['title'])
    uniq.append(it)

path = f'{WORK}/pool_{today}.json'
json.dump(uniq, open(path, 'w'), ensure_ascii=False, indent=1)
from collections import Counter
c = Counter(i['source'] for i in uniq)
print(f'POOL {path} total={len(uniq)} (跨天去重剔除 {skipped_hist} 条历史已发布)')
print(json.dumps(dict(c), ensure_ascii=False))
