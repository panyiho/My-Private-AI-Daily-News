---
name: github-pages-publishing
description: Use when publishing generated HTML to GitHub Pages.
version: 1.0
author: 小L
license: internal
metadata:
  hermes:
    tags: [github, pages, static-site, publishing]
    related_skills: [website-builder, daily-news-briefing]
---

# Publishing static sites to GitHub Pages

## When to Use

- User wants a shareable public URL for generated HTML content (daily digests, dashboards) that others can open without logging into any platform.
- Prefer this over platform-hosted builders (which gate visitors behind the platform's auth) when the audience is "anyone with the link".

## Setup (what the USER does, minimal permissions)

1. User creates ONE new PUBLIC repo (public is required for Pages to be viewable without auth).
2. User generates a **Fine-grained** personal access token: Repository access = "Only select repositories" → just the new repo; Permissions → **Contents: Read and write**. Everything else unchecking is the point — the token can then only touch that one repo and cannot delete it (deletion needs Administration).
3. Token creation alone does NOT grant Pages management — enabling Pages via API needs **Pages: Read and write** on top. Ask for either the extra permission OR have the user flip Settings → Pages manually. The Contents-only token still pushes all files fine.
4. Store the token on the server as `~/.gh_token` (chmod 600), never inside the repo or a script.

## Procedure

1. Push files with the Contents API, NOT git clone/push — no credential plumbing, works from any box: `PUT /repos/<owner>/<repo>/contents/<path>` with `{"message", "content": <base64>}`; include the existing `sha` from a prior `GET` when overwriting.
2. Enable Pages once: `POST /repos/.../pages` with `{"source":{"branch":"<default-branch>","path":"/"}}`. Pitfalls: an EMPTY repo has no branch — push files first; the default branch may be `master`, not `main` — list branches (`GET /branches`) before naming it; missing Pages permission returns 403 "Resource not accessible".
3. Site URL: `https://<owner>.github.io/<repo>/`. After the first push or enable, the build takes ~1–2 min — a fetch returning the OLD page is build lag, not a failed push; re-check with a cache-busting query param.
4. Size/budget: each HTML page is tens of KB; even 90 days × ~35KB ≈ 3MB against a 1GB repo / 100GB monthly-traffic budget — retention-by-deletion is fine, size is never the constraint.
5. RETENTION POLICY (user decision, 2026-11-30): do NOT auto-delete old issues — GitHub keeps ALL history forever. The user explicitly reversed an earlier 90-day-retention design ("不是说不清理吗"); size is irrelevant (~35KB/issue) and archive.html grows unbounded by month-grouping, which is fine. Never add retention/cleanup logic unless the user asks again. Server keeps NO copy of published HTML: delete local files only AFTER a confirmed successful push.
6. If the server must not keep page backups but the generator needs the historical list (e.g. "previous issues" links): maintain a tiny manifest JSON (dates only) pushed to the repo alongside the pages, and make the generator read the manifest. Build the manifest APPEND-ONLY: merge (existing manifest ∪ remote `archive/` Contents listing ∪ today's date) — never rebuild it from a locally emptied directory, because after delete-after-push the local list is empty and the manifest collapses to one date. Delete local HTML only AFTER a confirmed successful push (both files OK) — a failed push must leave local files for the next retry.
7. Multi-page index strategy: home page lists only the most recent N (7 works well) plus a "view all" link to an `archive.html` generated fresh at publish time (grouped by month) — keeps the home page fixed-size no matter how many issues accumulate.
8. Wire into a daily cron: generate → push index + archive page + today's file → sync companion code/docs → deliver the public URL to the user. No deletion step unless a retention policy is explicitly in force. Verify with `curl -o /dev/null -w "%{http_code}"` after the build delay before reporting success, and re-check any .md path AFTER the Jekyll-disable commit has built.

## Pitfalls

- Parse GitHub API responses with `curl` + `json.loads`, not curl_cffi `.json()` — the client intermittently returns bodies that fail its parser on 404/empty responses.
- `api.github.com` is reachable from CN cloud boxes directly (no gh-proxy needed) for API calls; gh-proxy matters for cloning releases, not for the Contents API.
- Pushing the same path twice without the `sha` creates a 422 — always GET-then-PUT.
- A "public" repo whose Pages was never enabled still serves 404 at the github.io URL — pushing files is not enabling Pages; check the Pages API state before telling the user the link works.
- Add an empty `.nojekyll` at the repo root on first push — Pages runs Jekyll by default and transforms `.md` into `.html`, so raw `.md` paths 404 even though the file exists in the repo. `.py`/`.json` are unaffected but keep it uniform.
- Code/docs that accompany the published content can live in the same repo (`code/`, `skills/` subdirs) and be synced at publish time with a skip-if-unchanged compare (GET content vs local base64) — identical files produce zero commits, keeping the history clean.
- Stale user-visible copy is a bug: when a policy changes (e.g. retention removed), grep the generated-page templates for leftover wording of the old policy, not just the logic.
