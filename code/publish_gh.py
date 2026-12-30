#!/usr/bin/env python3
"""每日日报发布到 GitHub Pages (panyiho/My-Private-AI-Daily-News)
用法: publish_gh.py [content_json]  (缺省用最新的 content_*.json)
- 生成当日 HTML → 推送 index.html + archive/日期.html
- 自动删除 90 天前的归档
"""
import base64, glob, json, os, subprocess, sys
from pathlib import Path

TOKEN = os.environ.get("GH_TOKEN") or open(os.path.expanduser("~/.gh_token")).read().strip()
API = "https://api.github.com/repos/panyiho/My-Private-AI-Daily-News"
BASE = os.path.dirname(os.path.abspath(__file__))


def gh(method, path, body=None):
    cmd = ["curl", "-s", "-m", "30", "-X", method,
           "-H", f"Authorization: Bearer {TOKEN}",
           "-H", "Accept: application/vnd.github+json"]
    if body:
        cmd += ["-d", json.dumps(body)]
    out = subprocess.run(cmd + [f"{API}/{path}"], capture_output=True, text=True).stdout
    try:
        return json.loads(out)
    except Exception:
        return {"raw": out[:200]}


def push(path, local_file):
    content = base64.b64encode(open(local_file, "rb").read()).decode()
    r = gh("GET", f"contents/{path}")
    body = {"message": f"publish {path}", "content": content}
    if r.get("sha"):
        body["sha"] = r["sha"]
    r2 = gh("PUT", f"contents/{path}", body)
    return r2.get("commit") is not None


def main():
    files = sorted(glob.glob(f"{BASE}/content_*.json"), key=os.path.getmtime)
    content_path = sys.argv[1] if len(sys.argv) > 1 else files[-1]
    # 1) 渲染
    html = subprocess.run(["python3", f"{BASE}/build_report.py", content_path],
                          capture_output=True, text=True).stdout
    if not html.startswith("<!DOCTYPE"):
        print("BUILD_FAIL:", html[:200]); sys.exit(1)
    c = json.load(open(content_path))
    date = c.get("date") or os.path.basename(content_path).replace("content_", "").replace(".json", "")
    arch = f"{BASE}/site/archive"
    os.makedirs(arch, exist_ok=True)
    open(f"{arch}/{date}.html", "w").write(html)
    open(f"{BASE}/site/index.html", "w").write(html)
    # 2) 推送 index + 当日归档
    ok1 = push("index.html", f"{BASE}/site/index.html")
    ok2 = push(f"archive/{date}.html", f"{arch}/{date}.html")
    print(f"PUSH index={ok1} archive/{date}={ok2}")
    # 生成全量归档页 (按月分组), 首页只列最近 7 期
    mf = Path(f"{BASE}/site/archive_manifest.json")
    all_dates = sorted(set(json.loads(mf.read_text())) | {date}) if mf.exists() else [date]
    months = {}
    for d in all_dates:
        months.setdefault(d[:7], []).append(d)
    body = ["""<!DOCTYPE html><html lang="zh-CN"><head><meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>历史日报归档</title><style>body{background:#111;font-family:PingFang SC,sans-serif;color:#ddd;max-width:720px;margin:40px auto;padding:0 20px}
h2{color:#e8e6e0;margin-top:34px} a{display:block;color:#7aa2e3;text-decoration:none;font-size:14px;padding:6px 0}
a:hover{text-decoration:underline} .top{color:#a9a69e;font-size:12px}</style></head><body>
<h1 style="color:#e8e6e0">历史日报归档</h1><p class="top">共 {n} 期 · <a href="index.html" style="display:inline;padding:0">返回今日日报</a></p>"""]
    for m in sorted(months, reverse=True):
        body.append(f"<h2>{m}</h2>")
        for d in sorted(months[m], reverse=True):
            body.append(f'<a href="archive/{d}.html">{d} 期</a>')
    body.append("</body></html>")
    arch_page = "\n".join(body)
    arch_page = arch_page.replace("{n}", str(len(all_dates)))
    Path(f"{BASE}/site/archive_page.html").write_text(arch_page) if False else None
    import tempfile
    tmp = tempfile.NamedTemporaryFile("w", suffix=".html", delete=False)
    tmp.write(arch_page); tmp.close()
    ok3 = push("archive.html", tmp.name)
    os.remove(tmp.name)
    print(f"PUSH archive.html={ok3}")
    # 服务器不留备份: 推送成功即删本地 HTML, 用 manifest 记录期数供下次渲染归档链接
    if ok1 and ok2:
        # manifest 只增不减: 以现有 manifest + GitHub 归档为准, 绝不从(已清空的)本地目录重建
        existing = set()
        if mf.exists():
            existing |= set(json.loads(mf.read_text()))
        try:
            listing = gh("GET", "contents/archive")
            if isinstance(listing, list):
                existing |= {x["name"][:-5] for x in listing if x["name"].endswith(".html")}
        except Exception:
            pass
        dates = sorted(existing | {date})
        Path(f"{BASE}/site/archive_manifest.json").write_text(json.dumps(dates, ensure_ascii=False))
        push("archive_manifest.json", f"{BASE}/site/archive_manifest.json")
        for f in glob.glob(f"{arch}/*.html"):
            os.remove(f)
        os.remove(f"{BASE}/site/index.html")
        print("LOCAL_CLEANED (服务器端 HTML 已删, 内容在 GitHub)")
    # 不做清理: GitHub 永久保留全部日报 (用户要求, 内容体积极小无压力)
    # 同步代码与 skills 到仓库 (有变化才提交)
    subprocess.run(["python3", f"{BASE}/sync_repo.py"])
    # 发布成功后刷新已发布历史清单，供次日 collect.py 跨天去重
    subprocess.run(["python3", f"{BASE}/build_history.py"])
    print("DONE" if (ok1 and ok2) else "PARTIAL")


if __name__ == "__main__":
    main()
