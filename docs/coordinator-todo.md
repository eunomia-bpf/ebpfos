# Coordinator todo (eBPFOS)

Only open items live here; finished work is in the commits and the daily reports (operator, 2026-11-15: "旧的 todo 完全清理掉"). Read at the start of every turn, report the open items first, and work each to its end in the same turn. An item that waits on something outside the coordinator session says "(waiting: what, until when)". The coordinator session's Stop hook (~/.assistant/hooks/coordinator_stop_guard.py) blocks the end of a turn while any other open item remains.

## Open
- [ ] (waiting: CONFIGS's configuration jobs 1092-1097, queued right after 1075; check at the next hourly check) CONFIGS publishes the minimal, network and file systems six numbers with their live transactions, from one clean commit of main.
- [ ] (waiting: VERIFIED's next turn; check at the next hourly check) The verifier's dead-branch, dead-code and nop passes still run on verified compiled definitions (skip keyed only on trusted_kernel and native_frame, verifier.c about line 26736), against changes.md 2026-11-14; handed to VERIFIED 14:20 UTC: key the skip on the compiled-component flag.
- [ ] (waiting: CORE's turn started 23:22 UTC; check at the next hourly check) CORE: E7 runs as job 1099 now; the isolation rebuild with AUTOBIND both ways and the 1 kHz high-resolution tick is job 1098 after CONFIGS's jobs; commit or delete the uncommitted versions.py and 04-isolation rung rows; then the agent build workload and the composition experiment (M10, due 11-19).
- [ ] (waiting: VERIFIED's job 743 and the census after it, about 15 hours; check at the next hourly check) VERIFIED publishes the isolation verified count with its refusal-class histogram. KOPS works the inline-assembly family proofs beside it since 23:25 UTC.
- [ ] (waiting: job 1098, after CONFIGS's configuration jobs) USECASE's case study 3 pairs on the 1 kHz image, queued with --after 1098; meanwhile use case 1, the compiler overhead and case study 4 preparation.
- [ ] Hourly checks and the 2026-11-15 daily report. (waiting: the hourly cron at :17 local, the daily cron, and the end of the 11-15 UTC day; a check or report missed while this machine sleeps is made up at the next turn start)
