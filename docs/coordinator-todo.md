# Coordinator todo (eBPFOS)

Operator, 2026-11-15: "你要不要自己设置 goal / todo 之类的?"; earlier: "以后禁止这样不说", "必须立刻去做, 以后记住"; "为啥非停下来?", "是不是要看看怎么解决一下, 不是要你说". Read at the start of every turn; every reply and report opens with the open items and their true state; work an item to the end in the same turn; strike it when done. A report never ends a turn. An item that waits on something outside the coordinator session carries "(waiting: what, until when)". The Stop hook of the coordinator session (~/.assistant/hooks/coordinator_stop_guard.py on the coordinator machine) reads this file and blocks the end of a turn while any other open item remains.

## Open
- [ ] Real-world problem survey: three batches done (docs/real-world-problems.md, last 5a1a2026); still thin: a.out users today, rr/determinism, GKI instance, shared-lock interference instance, a stateful upstream change livepatch cannot do.
- [ ] Case study 1 and 5 evidence: 1 now supported (overcommit, init_on_alloc, mmap_min_addr, vsyscall); 5 has its exploits (CVE-2024-1086, CVE-2023-2598, CVE-2024-0582); still needed: which kernel versions they target, how the vulnerable version is placed outside the verified view (with VERIFIED and CORE), and the verified share on the paths common services use.
- [ ] Archive retry: the pahole source clone on will (one-file mismatch, source kept).
- [ ] Archive retry: raw run live-20261113c on phobos-vt (runtime part times out over kubectl; source kept).
- [ ] Hourly checks and daily report (waiting: the hourly and daily crons of the coordinator session fire them).

## Done
- [x] Case-study standard recorded (docs/evaluation.md, 792d790c).
- [x] Five case studies written (docs/case-studies.md, 196ebd20).
- [x] Operator rule "不新建 worktree, 不能 clone, 不能有多个编译产物" in AGENTS.md (f24cf9c7); build-output copies moved to the archive except the two retries above.
- [x] Stop guard: the coordinator session cannot end a turn while open items remain (2026-11-15).
- [x] Withdrawn: "propose the revised case-study list". Operator 2026-11-15 "禁止问我", "所有都不能问我": the list in docs/case-studies.md stays as it is unless the operator asks; survey results serve as evidence for the listed cases.
- [x] Misread rules corrected: hourly and daily skills (report never ends the turn, no questions), coordinator memory (wait-for-yes limited to the list, a question asking to look starts the investigation at once).
