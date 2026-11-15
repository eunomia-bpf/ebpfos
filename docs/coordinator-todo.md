# Coordinator todo (eBPFOS)

Operator, 2026-11-15: "你要不要自己设置 goal / todo 之类的?"; earlier: "以后禁止这样不说", "必须立刻去做, 以后记住"; "为啥非停下来?", "是不是要看看怎么解决一下, 不是要你说". Read at the start of every turn; every reply and report opens with the open items and their true state; work an item to the end in the same turn; strike it when done. A report never ends a turn. An item that waits on something outside the coordinator session carries "(waiting: what, until when)". The Stop hook of the coordinator session (~/.assistant/hooks/coordinator_stop_guard.py on the coordinator machine) reads this file and blocks the end of a turn while any other open item remains.

## Open
- [ ] Remove material that contradicts the design or misleads lanes (operator, relayed from kprog 2026-11-15: "旧的会误导的不要关闭, 要拆掉丢掉. 你看看有啥不符合设计的都要删掉. 免得误导.", "你来拆.", "不需要编译通过, 先清理不干净的东西") (waiting: cluster assistant inventory /workspaces/.agent-state/coordinator/research/cleanup-list.md, started 2026-11-15 ~01:25 UTC, at most 2 h; then the coordinator removes the listed items; raw data stays).
- [ ] Archive retry: raw run live-20261113c on phobos-vt (waiting: um760 ~/move-ebpfos-raw-deep.sh live-20261113c runtime, started 2026-11-15 01:20 UTC, 15,070 runtime entries in compressed groups of 200; check /srv/archive/backups/ebpfos-raw/phobos-vt/move.log for "moved live-20261113c").
- [ ] Hourly checks and daily report (waiting: the hourly and daily crons of the coordinator session fire them).

## Done
- [x] Case-study standard recorded (docs/evaluation.md, 792d790c).
- [x] Five case studies written (docs/case-studies.md, 196ebd20).
- [x] Operator rule "不新建 worktree, 不能 clone, 不能有多个编译产物" in AGENTS.md (f24cf9c7); build-output copies moved to the archive except the two retries above.
- [x] Real-world problem survey, five batches, 33 items (docs/real-world-problems.md, last 168c7c5673); case study 5 evidence: commits, version ranges, public exploits and the configuration each needs (items 27-30); the current minimal, network and isolation configurations build neither IO_URING nor NETFILTER.
- [x] Archive: the pahole source clone on will moved on the third try with a compressed stream (508 files, 24,187,618 bytes, 2026-11-15 00:35 UTC).
- [x] First cluster assistant turns of KOPS (will) and USECASE (phobos-vt) run; CONFIGS's open items (job 891 network rebuild, 892 queued, restore isolation before 08:00 UTC) handed to CORE's inbox.
- [x] Stop guard: the coordinator session cannot end a turn while open items remain (2026-11-15).
- [x] Withdrawn: "propose the revised case-study list". Operator 2026-11-15 "禁止问我", "所有都不能问我": the list in docs/case-studies.md stays as it is unless the operator asks; survey results serve as evidence for the listed cases.
- [x] Local assistant out of quota until 11-19 (the three assistant lanes failed unnoticed from about 11-14 20:00 UTC): moved to the cluster assistant in the Workspaces, one contributor and one assistant per Workspace (2026-11-15 00:50); the hourly skill now reads each lane's newest run log for refusals.
- [x] Misread rules corrected: hourly and daily skills (report never ends the turn, no questions), coordinator memory (wait-for-yes limited to the list, a question asking to look starts the investigation at once).
