---
name: douyin-live-recording
description: Use when scheduling Douyin live checks and stream recording.
version: 1.1
author: 小L
license: internal
metadata:
  hermes:
    tags: [douyin, livestream, recording, cron]
---

# Douyin live monitoring & recording

## When to Use

- User asks to monitor a Douyin (抖音) streamer's live status on a schedule and record the stream when live.
- Debugging Douyin stream URL extraction, ttwid/cookie issues, or ffmpeg recording failures.

Workflow to set up scheduled "watch a streamer and record when live" jobs on the LightVela cloud instance. Reference working implementation: `/root/douyin_rec/` (check script `douyin_check.py`, guard `douyin_guard.py`, upload `douyin_upload.py`, login `bili_login.py`).

## Setup steps

1. Install deps (apt install ffmpeg python3-pip; `pip install --break-system-packages curl_cffi` — pypi.org times out on this host, use `-i https://pypi.tuna.tsinghua.edu.cn/simple`).
2. Write a single check script that: gets a `ttwid` cookie → fetches the user page → regexes the live `web_rid` → fetches the stream URL → spawns detached ffmpeg. All in one file.
3. Schedule with cronjob_manage as an AGENT-driven job (not `no_agent`/`script` — the scheduler's script validation fails on this script with an opaque ValueError; instead the prompt tells the agent to run `python3 <script>` and relay stdout). Cron expression gates the time window; the script itself gates the exact start minute (e.g. accept 22:00–23:59 ticks, no-op before 22:50).
4. Set `deliver: 'origin'` explicitly — default delivery may be `local` (saved but never shown to the user).
5. Validate the full chain BEFORE relying on it: find any currently-live room (via the real browser — see pitfalls), run ffmpeg for 10 s with `-c copy -t 10`, confirm a non-zero file. Page fetches alone do not prove recording works.

## B站自动投稿 (self-built upos uploader)

PRODUCTION UPLOADER is the self-built Python upos uploader `bili_upos.py` (curl_cffi chrome124 + cookies.json). biliup-rs hangs forever on large files — small-file/interactive fallback only; pypi biliup 1.2.9 breaks on the new preupload API. Full upload protocol, merge-incident rules, risk-control code table, TV-QR login recipe and season API live in `references/bilibili-auto-upload.md` — read it before touching the uploader. Always-on rules:

- RISK-CONTROL DISCIPLINE (user explicit): on a 403/WAF response abort immediately — no retries, no status probes, every request prolongs the block. 601 (upload-too-fast, fires on VOLUME ~30GB/half-day even at strict pacing) → stop, user completes verification in their own browser, then just rerun. 21564 (24h submission throttle) → keep uploaded state, submit later; never re-upload because submission was refused. Test submissions: max 1–2 tiny uploads per day.
- MERGE SAFETY: the upos merge step must use the official JSON-parts protocol and its response MUST be `OK:1`; never enable delete-on-upload until the full upload→submit chain has succeeded on a REAL multi-chunk file (a tiny single-chunk test passes even with broken merge — this destroyed a night's recordings once).
- DELETE-ON-UPLOAD (user choice): unlink each local file the moment its upos upload succeeds, NOT after submission; unsubmitted upos objects survive on B站 for days. Persist per-file state INCREMENTALLY to `upos_videos_{day}.partial.json` after each file; rename to the final json only when ALL files of the day are done (the pickup must never submit a partial batch). On restart, seed from the partial json.
- ONE MANUSCRIPT PER NIGHT: all parts of one live session go into one submission as分P (never one submission per file — that trips 21564). Submission default `visible=0` (公开, user's choice).
- THROTTLE (user-set policy, all uploads): sequential, one file at a time, sleep ~40 min BETWEEN FILES; NO parallel uploads and NO duplicate concurrent runs; NO daily volume cap — finish each day's own stream every day, never let backlogs accumulate (accumulated backlogs + duplicate uploads are what trip 601, not any single day's volume). Uplink ~1.2MB/s; a 3h stream (~25GB) takes 5–6h with gaps. Re-encoding to save bandwidth is not worth it on this 2-core box (H.265 saves 40–55% but encode time exceeds the upload time saved) — record and upload as-is.
- DEAD SESSION vs IP BAN: account-level security operations can silently invalidate all sessions — check `api.bilibili.com/x/web-interface/nav` (-101 = dead session → re-run TV-QR login via `bili_login.py`) BEFORE assuming an IP ban; a >24h "403 block" once vanished immediately after a fresh login. Diagnose IP-level vs account-level with ONE anonymous preupload request; recovery probing via a ONE-SHOT cron that fires exactly 1 request — never repeated retries (the retry storm itself triggered the IP ban).
- Restart hygiene: kill ALL matching PYTHON processes by explicit PID and verify with `ps -p` — killing the bash wrapper leaves the python child racing the restarted uploader (duplicate submissions, halved bandwidth).
- Restart cost math: chunk-level resume WITHIN a file is impossible (uploadId is session-bound) — restarting the uploader mid-file re-uploads that file from 0. Before restarting to pick up a code change, compare the lost progress (~min per 40% of a 4GB file) against what the restart saves (e.g. killing a stale 40-min throttle). And NEVER add date-scoped temporary exemptions (e.g. "skip throttle on 2026-11-26") to the throttle condition — they silently linger past their date; when the running process keeps old code, only a restart applies the change, so prefer restarting over editing-then-hoping.
- Log hygiene: when truncating upload.log/watch.log or deleting old state files during cleanup, also reset notify.state (offset-based tail) to 0 — an offset beyond the truncated file silently skips notifications; before deleting ANY file in the pipeline dir, grep *.py for its name first (stale references crash pickup runs with FileNotFoundError).
- 601 cooldown behavior: the throttle usually auto-expires in ~4h; one anonymous preupload probe confirms release (200/OK:1) before resuming. Do not blast retries during cooldown.
- Verify public visibility via `api.bilibili.com/x/web-interface/view` after fetching `www.bilibili.com` first (no buvid cookie → HTTP 412). A fresh submission returning -404 means still in review/transcode — not a failed submission.
- 21588 "该视频时长不足 1 秒" = B站 server-side probe sees one分P object as <1s, almost always a CORRUPT upos object from CONCURRENT duplicate uploaders (two douyin_upload.py instances racing: one unlinks a file, the other errors, merges interleave). Reproducible on every resubmit — identify+exclude the bad P, submit the rest (upos state json makes this trivial), then fcntl.flock at main() start (added 2026-11-28 alongside the STAMP lock, which alone raced). A P excluded this way can be submitted as a supplementary archive the next day.
- 21612 "稿件已成功投稿，请勿重新提交哦" = a PREVIOUS submission attempt actually succeeded (the API returned an error/no confirmation at the time, e.g. mid-retry). NEVER retry the submission after 21612 — the title is already taken and a new title would create a duplicate manuscript. Mark the day's state json as submitted instead, and verify the existing manuscript in 创作中心 (member archive APIs 404 via script; ask the user to check). Consider the submission path at-most-once: a "failed" submit may still have landed.

## Cron notification discipline

- Agent-driven cron jobs deliver the agent's final response EVERY tick — to stay silent, the prompt must instruct: "stdout 为空 → 最终回复留空，一个字都不要发". Otherwise the agent fills the silence with filler like "今晚未开播" every 5 minutes.
- Only notify on real events: 🔴 recording started / ✅ uploaded (BV link) / ❌ failure.
- Uploads finish after midnight (recording ends ~00:00), so the tick-based job can't see results — use a separate daily report job (e.g. 00:40) that greps upload.log for today's 成功/❌ lines and stays silent otherwise. BUT the result/watchdog job's cron WINDOW must cover the whole day (e.g. */30 0-23), not just the night window: with throttle pacing a submission can land mid-afternoon, and a window-limited job never fires the ✅ — the user reads silence as failure. Silent-unless-event prompts make all-day ticks cost nothing.
- Manuscript title format (user-set): `{prefix} {date}` only — e.g. 「青衫～直播回放 20261130」. Never append the recording filename's time segment to the title. Editing an already-published manuscript's title via script is blocked (member edit/detail APIs 404 through the WAF) — have the user edit it manually in 创作中心.
- Events handled by MANUAL terminal runs during repairs bypass cron delivery entirely — the user sees nothing. After manually starting a recording or fixing a failure, deliver the corresponding 🔴/✅/❌ notification to the user in chat yourself before ending the session; never assume the cron told them.
- WeChat scheduled delivery can fail SILENTLY with `delivery_failed: iLink session not ready — the user must send the bot a message first` when the chat session goes stale; the job still runs and produces output. When a user reports a missed scheduled message, check the job's last_status/last_delivery_error first — the content was likely generated but undelivered. Fix: have the user send ANY message to the bot in WeChat (re-activates the session), then re-run the job. A manual `cronjob run` can be skipped by the change-detector gate (`wakeAgent=false — agent skipped`) if the monitor thinks its output is unchanged since the failed run — generate and deliver the content in-chat instead of fighting the gate.

## Watchdog (断流续录)

- On live detection, the check script spawns a detached guard (`douyin_guard.py <web_rid>`, initial flv via `GUARD_FLV` env or `initial_flv.txt` file — never argv, the `&` in the URL splits shell args) that owns the pidfile; the check script only starts the guard once.
- Guard: checks ffmpeg every 30 s; on death, re-fetches the stream via the headless-browser chain (pw_extract) and restarts recording; ALSO detect "假活": ffmpeg alive but output file mtime >45 s old means the CDN stalled — kill and refetch, don't wait for real death. On"主播下播"判定 or 6 consecutive fetch failures, enter the 15-min wait_reconnect grace BEFORE exiting (streamers restart to adjust equipment); only grace expiry ends the guard and triggers upload. 10-hour safety cap (NOT midnight — a midnight deadline kills ongoing cross-midnight streams). Refuse to record when free disk < 15GB (log DISK_FULL so cron notifies).
- PIDFILE MUST NOT hold the ffmpeg pid for external gating: during stream-fail/restart gaps ffmpeg is dead while the guard is alive, and a check that reads only that pidfile spawns DUPLICATE guards every tick (each firing a 🔴). Fix (added 2026-11-29): guard writes its OWN pid to guard.pid at startup (removes it on exit); the check treats "ffmpeg alive OR guard.pid alive OR pgrep douyin_guard.py" as RECORDING, and 🔴 notifications are rate-limited to one per 15 min via notify_gate.txt. Restarted ffmpeg always get a fresh timestamp-based pattern (start_ffmpeg derives ts per call), so restarts never overwrite existing parts — multiple part000 files with different prefixes are expected, not corruption.
- CRITICAL: detect process death via `/proc/<pid>/stat` state (`Z` = zombie), NOT `os.kill(pid, 0)` — a killed ffmpeg child stays a zombie of the guard and looks "alive". Also reap with `os.waitpid(-1, WNOHANG)` each loop.
- NOTIFICATION DEDUP: when stream extraction fails while detection still succeeds, the check script restarts the guard every 5-min tick and each restart fires a 🔴 — flooding the user. Fix the extraction filter first (auth-token rule above), and only deliver 🔴 when a guard ACTUALLY starts producing a growing file (or rate-limit the notification, e.g. suppress repeats within 15 min). Multiple overlapping guards also fight over the same stream (「连续取流失败」cascades) — after killing strays, keep exactly ONE guard and delete only the duplicate partial files of dead guards.
- Guard accepts `GUARD_SEC_UID` env override for testing against an unrelated live streamer.
- Test a kill→restart cycle end-to-end: start guard with a live room's flv, kill the ffmpeg pid, confirm a part2 file appears within ~40 s.

## Recording pipeline (final architecture)

User-specified order: detect → record → wait for stream end (+15 min grace) → upload → notify. NEVER upload while recording is in progress.

1. **Detect** (check script, cron */5 22-23,0 * * *): curl fast-path → headless-browser fallback → spawn guard. Gate allows hour 0 (post-midnight rescue).
2. **Record** (guard, stream-copy): `ffmpeg -c copy -f segment -segment_time 1800 -segment_format flv -reset_timestamps 1` — NEVER live-transcode: the 2-core CPU runs 720p60 at 0.49x and 1080p60 at 0.2x realtime, encoder falls behind → freeze-then-jump gaps in output (the reported 卡顿 bug). Stream-copy is 9.5x and zero-CPU; quality = exactly the source. 30-min segments keep each file under B站's 8GB limit (B站 limits: 8GB/file, 10h/P, 1024 parts/manuscript).
3. **15-min grace after下播** (wait_reconnect): when the streamer looks offline, poll every 60 s for 15 min before concluding the stream ended — streamers sometimes restart to adjust equipment, and a restart resumes recording into the same day-group (one manuscript). Also apply to consecutive-fetch-failure exits. Only after the grace expires: kill ffmpeg, spawn upload.
4. **Upload** (douyin_upload.py): only when recording is NOT in progress — check recorder.pid (`/proc/<pid>/stat`, zombie-aware) at main() start and bail silently otherwise. Groups finished flvs by date in filename → uploads FLV directly (no remux — see below) → self-built upos uploader → each file unlinked as soon as its upload succeeds; submission follows once all parts are up. A periodic pickup cron catches files missed by the one-shot guard-exit trigger (last part still hot at that moment); the pickup must ALSO respect the recording-in-progress gate.
5. **Notify**: 🔴 start / ✅ BV link / ❌ failure only; silent otherwise.

- pw_extract.get_flv prefers the `_or4` origin (1080p) authed URL (token = `sign=` or `auth_key=`), falls back to flv_pull_url FULL_HD1 (may actually be 720p60) → HD1 → SD1 → SD2. Bare `_ld`/`_sd`/expire-only URLs are page-shell decoys that 403 instantly. Never pass flv URLs through shell argv (the `&` splits the URL) — use env GUARD_FLV or initial_flv.txt. (See Known-good extraction chain below for the escaping and source-order rules that supersede this summary.)
- ffmpeg input flags: `-reconnect 1 -reconnect_streamed 1 -reconnect_on_http_error 4xx,5xx -reconnect_delay_max 5 -rw_timeout 15000000`.
- Stall (假活) detection: newest recordings/*.flv mtime >45 s while ffmpeg alive → kill and refetch. Residual short gaps are upstream loss; copy-mode cannot invent missing frames.
- Diagnosing stutter: test real content encode speed with `ffmpeg -i <real clip> ... speed=` from the log; testsrc is trivial and misleadingly fast (795x).

## Upload robustness & disk

- PICKUP LEAK: the guard-exit trigger fires exactly once, and `finished_flvs()` skips files whose mtime is <2 min old — the last recording part is still hot at that moment and gets silently skipped forever. Run `douyin_upload.py` periodically (e.g. a 30-min cron during the night window; it is idempotent via the stamp lock) as a leak-catching pickup.
- NEVER delete the lock (`rm -f uploading.stamp`) in the cron pickup's launch command — that destroys the only concurrency guard and lets a fresh pickup overlap a live run; the overlapping run's file listing goes stale and it crashes with FileNotFoundError when the other run unlinks a file mid-batch (plus duplicated upload work). Let the script's own stale-lock takeover (>3h) handle dead processes instead; the cron command should be just `python3 douyin_upload.py`.
- The upload process can die SILENTLY mid-run and its stamp lock then blocks every future pickup. Defense in depth: (1) a lock older than 3h is a dead process — unlink and take over; (2) the periodic pickup alerts (⚠️) when it takes over a stale lock; (3) alert ONLY on progress-freshness: if the LAST upload.log business line (上传进度/已删除/上传完成/投稿成功/❌) is older than ~3h AND no uploader process exists AND files remain in recordings/. NEVER alert on total elapsed time since「处理 N 个分P」— throttle pacing makes a 6-part stream legitimately take ~8h (1h/file + 40-min gaps), so a total-duration threshold fires false alarms on every healthy night. Also gate 601 reporting on the retry loop actually exhausting (3/3), not on each attempt.
- DISK BUDGET: origin recordings are 1080p60 H.264 at ~20Mbps ≈ 4GB per 30-min segment (~8GB/h; verify with ffprobe — earlier estimates of 5GB/h were low). Before spawning the guard, check `shutil.disk_usage` and refuse to record when free space < ~15GB — a full disk fails silently and kills both recording and upload.
- REMUX IS OPTIONAL AND OFF BY DEFAULT (user's decision): upload FLV directly. B站 re-transcodes every upload regardless of container; moov/faststart only affects local streaming playback. Remux only if the user explicitly wants locally-playable mp4s. Remuxing with <1×file-size free fails mid-write with 'No space left' and leaves junk partial mp4s — clean those before retrying anything.
- ORPHAN MP4S: finished_flvs() must ALSO collect mp4 files whose matching flv no longer exists — otherwise the previous session's transcode products silently never upload. Skip files that still have a flv sibling; never re-run ffmpeg on already-mp4 entries. When remuxing, pickup runs must REUSE an existing mp4 newer than its flv and >1MB — otherwise every 30-min pickup re-remuxes all parts.

## B站投稿与合集

- `bili_season.py` is called after each successful投稿; silently skips when `SEASON_ID` is empty. Creation is BLOCKED for low-level accounts (API 20082 even with total=0); at Lv2+ create it (创作中心 or season API), then fill `SEASON_ID`/`SECTION_ID` at the top of `bili_season.py`. Season API details: see `references/bilibili-auto-upload.md`.

## Known-good extraction chain (updated 2026-11)

- ⚠️ Douyin now serves the www.douyin.com user page as an EMPTY JS shell (no RENDER_DATA/__pace_f/web_rid) to non-browser clients, even when the user IS live — curl-based live detection is UNRELIABLE. Mobile share page (iesdouyin.com/share/user) redirects to the same shell. The webcast/room/web/enter API returns empty bodies for non-browser sessions. Conclusion: browser-based detection is the only reliable path; curl script is only a fast-path that reports CURL_NO_RID for browser fallback.
- Reliable browser path: open the user page → live link `live.douyin.com/<rid>` + 直播中 badge in DOM; open the room page → read `performance.getEntriesByType('resource')` for the player's .flv URL (origin, e.g. 1080p60). The cron agent does browser detection + stream extraction, then spawns the guard with (rid, flv).
- Guard fallback re-fetch via curl usually fails too — guard now runs its own headless Playwright fallback (pw_extract.py): detect_live_rid (user page DOM) and get_flv. Stream drop → guard re-fetches within one 30s cycle, no cron round-trip needed.
- pw_extract.get_flv: try sources in this ORDER — (1) page-context fetch '/webcast/room/web/enter/?...&web_rid=<rid>', parse JSON: scan the whole response for a signed `_or4` FLV URL (true origin 1080p) first, then stream_url.flv_pull_url FULL_HD1→HD1→SD1→SD2, then any signed FLV. (2) player performance resource entries LAST — the player may have pulled only a lower-quality/_sd stream, so trusting entries first yields a 403 decoy. Note: the enter JSON often contains NO origin FLV at all (`_or4` appears only in hls_pull_url m3u8); FULL_HD1 is then the ceiling and may actually be 720p60 — accept it rather than over-engineering an HLS pipeline mid-stream.
- ⚠️ Unescape HTML/JSON entities in EVERY stream URL before use: enter JSON and room HTML return URLs with `&amp;` AND `\u0026` (Douyin has switched encodings mid-stream) — clean with `data.replace('&amp;', '&').replace('\\u0026', '&')` on dict values and regex targets, or the URL regex truncates at the escape and every candidate silently fails the auth check. Every extracted URL MUST carry an auth token — `sign=` or `auth_key=` (Douyin migrates streams between the two; hard-coding only `sign=` made extraction fail 100% overnight while detection still worked, producing a guard restart loop and a notification storm); the guard's curl branch additionally requires `_or4`/`_uhd` to avoid grabbing decoy SD URLs from the page shell. Never pass flv URLs through shell argv (the `&` splits the URL) — use env GUARD_FLV or initial_flv.txt.
- pkill -f patterns that match the tool's own shell command line kill the shell itself (silent rc=255); use pkill -x ffmpeg or distinct patterns.
- douyin_check.py time gate must allow hour 0 (post-midnight rescue); cron is */5 22-23,0 * * *.
- Playwright install needs mirror: PLAYWRIGHT_DOWNLOAD_HOST=https://cdn.npmmirror.com/binaries/playwright (ms CDN blocked).

- LEGACY curl chain (only works if Douyin reverts the JS-shell change): ttwid registration → user page → `"web_rid":"<digits>"` regex → room HTML/enter-API flv regex. Keep as fast-path that falls through to the browser chain on any miss; never treat its failure as "not live".
- Recording: `ffmpeg -y -headers 'Referer: https://live.douyin.com/\r\nUser-Agent: <UA>\r\n' -i <flv> -c copy -f flv out.flv`, spawned with `start_new_session=True` and a pidfile so it survives the tick and the next tick can check and re-record if the process died.

## Pitfalls

- Douyin APIs rate-limit HARD from one IP: the same request returns `Access Denied` (HTTP 444) or empty 200-bodies intermittently minutes apart. Retry with exponential backoff, rebuild the session on block, and treat empty responses as retryable, not fatal.
- Plain `urllib`/requests gets a captcha page (`验证码中间页`); `curl_cffi` with `impersonate="chrome124"` passes.
- Douyin pages are client-rendered: live home/partition HTML contains almost no room ids. To find a currently-live room for testing, open `live.douyin.com` in the real browser and read `performance.getEntriesByType('resource')` (the player's `.flv` URL is right there) or the DOM for `/\d{10,}` room links.
- Validate response bodies before parsing: reject markers `Access Denied` / `验证码中间页` / `<!DOCTYPE`, and require a `{`-prefixed body before `.json()` — a 200 with an HTML error page crashes json parsing.
- Space requests ~3 s apart and never loop tight against partition/enter APIs — that is what triggers the IP-level block.
