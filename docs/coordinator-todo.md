# Coordinator todo (eBPFOS)

Only open items live here; finished work is in the commits and the daily reports (operator, 2026-11-15: "旧的 todo 完全清理掉"). Read at the start of every turn, report the open items first, and work each to its end in the same turn. An item that waits on something outside the coordinator session says "(waiting: what, until when)". The coordinator session's Stop hook (~/.assistant/hooks/coordinator_stop_guard.py) blocks the end of a turn while any other open item remains.

## Open
- [ ] (waiting: CONFIGS's isolation live run 1141, running since 10:16 UTC; check at the next hourly check) CONFIGS publishes isolation live-replaceable; then each configuration once at the end with boot, live and census (1105-1108 and 1134 stashed; minimal published for 11-16).
- [ ] (waiting: USECASE's turns; check at the next hourly check) USECASE: case study 3 pinned pairs published (ratio median 1.1175, +561.5 us) and application pairs (e1b16098ed); next the compiler overhead and case study 4.
- [ ] (waiting: CORE's turns; check at the next hourly check that it writes cont.md and commits) CORE: the composition experiment (M10, due 11-19) and the agent case study on the 1125 isolation image.
- [ ] (waiting: VERIFIED's census 826 with the new settings (1 s CPU per load budget, per-batch checkpoints, 4 GiB guests; KOPS ec5ed89a1b); check at the next hourly check, and that KOPS finished its rebase in will's checkout, unmerged coordination.md at 10:47) VERIFIED publishes the isolation verified count with its refusal-class histogram; KOPS queues Native rebuilds after the census.
- [ ] (waiting: um760 move-any.sh moving will's nums, rung1, uc1 and uc2 input folders to the archive, started 09:38 UTC; check move.log at the next hourly check) will headroom is back (279 GiB free, Longhorn 28%, setting back to 10 at 10:37, spark-manage 04f77bed); the move finishes the retirement of those folders.
- [ ] Hourly checks and the 2026-11-16 daily report (11-15 report pushed as e36c37ac74). (waiting: the hourly cron at :17 local, the daily cron, and the end of the 11-16 UTC day; a check or report missed while this machine sleeps is made up at the next turn start)
