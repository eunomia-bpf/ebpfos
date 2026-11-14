# Coordinator todo (eBPFOS)

Operator, 2026-11-15: "你要不要自己设置 goal / todo 之类的?"; earlier: "以后禁止这样不说", "必须立刻去做, 以后记住". Read at the start of every turn; every reply and report opens with the open items and their true state; work an item to the end in the same turn; strike it when done.

## Open
- [ ] Real-world problem survey: second batch done (docs/real-world-problems.md); still thin: a.out users today, rr/determinism, GKI instance, shared-lock interference instance, a stateful upstream change livepatch cannot do.
- [ ] Case study 1 and 5 evidence: 1 now supported (overcommit, init_on_alloc, mmap_min_addr, vsyscall); 5 needs two public CVE exploits that run in our guests and the verified share on the paths common services use.
- [ ] Propose the revised case-study list to the operator from the survey; docs/case-studies.md changes only with the operator's yes.
- [ ] Archive retry: the pahole source clone on will (one-file mismatch, source kept).
- [ ] Archive retry: raw run live-20261113c on phobos-vt (runtime part times out over kubectl; source kept).
- [ ] Hourly checks every hour; daily report.

## Done
- [x] Case-study standard recorded (docs/evaluation.md, 792d790c).
- [x] Five case studies written (docs/case-studies.md, 196ebd20).
- [x] Operator rule "不新建 worktree, 不能 clone, 不能有多个编译产物" in AGENTS.md (f24cf9c7); build-output copies moved to the archive except the two retries above.
