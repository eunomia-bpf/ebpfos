# Coordinator todo (eBPFOS)

Operator, 2026-11-15: "你要不要自己设置 goal / todo 之类的?"; earlier: "以后禁止这样不说", "必须立刻去做, 以后记住"; "为啥非停下来?", "是不是要看看怎么解决一下, 不是要你说". Read at the start of every turn; every reply and report opens with the open items and their true state; work an item to the end in the same turn; strike it when done. A report never ends a turn. An item that waits on something outside the coordinator session carries "(waiting: what, until when)". The Stop hook of the coordinator session (~/.assistant/hooks/coordinator_stop_guard.py on the coordinator machine) reads this file and blocks the end of a turn while any other open item remains.

## Open
- [ ] Audit 2026-11-15 05:00 follow-through. Done by 08:36 UTC: the label-only isolation rows went in with verified empty and the per-object build under its own configuration (CORE adb50cbd57); USECASE runs case study 3 (real-time loop, PostgreSQL load); KOPS orders families by the verify-only histogram; CORE gave the function checks recipes from the one tree (a398761271). Open (waiting: next lane turns, check at the 09:40 UTC hourly check): VERIFIED label fix and the verify-only measurement (job 706 failed at 08:05; told again at 08:45 with the brief); CORE stops ring_buffer_iter_dropped and makes per-object and per-task replacement compile together.
- [ ] Hourly checks and daily report (waiting: the hourly and daily crons of the coordinator session fire them).

## Done
- [x] Cleanup of what contradicts the design or misleads lanes (operator, relayed 2026-11-15: "旧的会误导的不要关闭, 要拆掉丢掉. 你看看有啥不符合设计的都要删掉. 免得误导.", "你来拆.", "不需要编译通过, 先清理不干净的东西"), done 2026-11-15 06:00-08:10 UTC from the inventory /workspaces/.agent-state/coordinator/research/cleanup-list.md: commits 4abfd8fbd9 a84fb835cf 1be66c32dd a608e8d41c 5e0584b893 b44e7e83a6 39e34d761a 32d85fdc13 41f6535da4 cb496dc13e 3c7ef65f30 506191be94 21516de92b; stale lane prompts deleted on both Workspaces and locally; superseded coordination.md parts moved to stopped/ on both Workspaces. Handed on: item 5 (tier table out of the image bytes) and function-check recipes from the persistent tree, both to CORE.
- [x] Archive: raw run live-20261113c moved to um760 (540,042 files, 19,824,646,802 bytes, 2026-11-15 06:29 UTC); the pahole source clone on will moved (00:35 UTC); three extra images on phobos-vt (/tmp/net.bzImage, /tmp/iso.bzImage, /var/tmp/configs-net-failed) moved (06:08 UTC).
- [x] Real-world problem survey, five batches, 33 items (docs/real-world-problems.md, last 168c7c5673); case study 5 evidence (items 27-30).
- [x] One contributor and one assistant lane per Workspace on the cluster assistant (2026-11-15 00:28 UTC); the hourly skill reads each lane's newest run log for refusals.
- [x] Stop guard; misread rules corrected; operator words "禁止问我", "所有都不能问我", "你原话里要你同意的东西…保持原样" recorded and in AGENTS.md line 11.
- [x] Withdrawn: "propose the revised case-study list" (operator 2026-11-15 "所有都不能问我").
- [x] Case-study standard recorded (docs/evaluation.md, 792d790c); five case studies written (docs/case-studies.md, 196ebd20); operator rule "不新建 worktree, 不能 clone, 不能有多个编译产物" in AGENTS.md (f24cf9c7).
