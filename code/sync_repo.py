#!/usr/bin/env python3
"""把日报相关代码与 skills 同步到 GitHub 仓库 (每次发布日报时自动调用)
- 内容不变则跳过 (对比 sha), 有更新才提交
- 映射表在 SYNC_FILES
"""
import base64, json, os, subprocess

TOKEN = open(os.path.expanduser("~/.gh_token")).read().strip()
API = "https://api.github.com/repos/panyiho/My-Private-AI-Daily-News"
SKILL_DIR = "/root/.hermes/profiles/0c57620ed75eb45fea695d30e306d8442ddb35928dfcda81a18a2aa49d996d19/skills"
BASE = os.path.dirname(os.path.abspath(__file__))

SYNC_FILES = [
    # (本地文件, 仓库路径)
    (f"{BASE}/build_report.py", "code/build_report.py"),
    (f"{BASE}/publish_gh.py", "code/publish_gh.py"),
    (f"{BASE}/collect.py", "code/collect.py"),
    (f"{BASE}/sync_repo.py", "code/sync_repo.py"),
    (f"{SKILL_DIR}/productivity/github-pages-publishing/SKILL.md", "skills/github-pages-publishing.md"),
    (f"{SKILL_DIR}/productivity/douyin-live-recording/SKILL.md", "skills/douyin-live-recording.md"),
    (f"{SKILL_DIR}/productivity/weekly-review-planning/SKILL.md", "skills/weekly-review-planning.md"),
    (f"{SKILL_DIR}/productivity/google-workspace/SKILL.md", "skills/google-workspace.md"),
    (f"{SKILL_DIR}/productivity/powerpoint/SKILL.md", "skills/powerpoint.md"),
    (f"{SKILL_DIR}/productivity/maps/SKILL.md", "skills/maps.md"),
    (f"{SKILL_DIR}/research/arxiv/SKILL.md", "skills/arxiv.md"),
    (f"{SKILL_DIR}/research/competitor-news-monitor/SKILL.md", "skills/competitor-news-monitor.md"),
    (f"{SKILL_DIR}/email/email-inbox-triage/SKILL.md", "skills/email-inbox-triage.md"),
]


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
        return {"raw": out[:150]}


def sync(local, repo_path):
    if not os.path.exists(local):
        print(f"SKIP (missing) {repo_path}")
        return
    content = base64.b64encode(open(local, "rb").read()).decode()
    r = gh("GET", f"contents/{repo_path}")
    if r.get("content"):
        if r["content"].replace("\n", "") == content:
            print(f"UNCHANGED {repo_path}")
            return
        body = {"message": f"sync {repo_path}", "content": content, "sha": r["sha"]}
    else:
        body = {"message": f"add {repo_path}", "content": content}
    r2 = gh("PUT", f"contents/{repo_path}", body)
    print(("SYNCED " if r2.get("commit") else "FAIL ") + repo_path)


if __name__ == "__main__":
    for local, repo_path in SYNC_FILES:
        sync(local, repo_path)
