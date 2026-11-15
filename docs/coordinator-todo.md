# Coordinator todo (eBPFOS)

Only open items live here; finished work is in the commits and the daily reports (operator, 2026-11-15: "旧的 todo 完全清理掉"). Read at the start of every turn, report the open items first, and work each to its end in the same turn. An item that waits on something outside the coordinator session says "(waiting: what, until when)". The coordinator session's Stop hook (~/.assistant/hooks/coordinator_stop_guard.py) blocks the end of a turn while any other open item remains.

## Open
- [ ] CORE in a fresh session works its 2026-11-15 brief (operator: "立刻换掉"). The brief:
  - AUTOBIND both ways, plus CONFIG_HIGH_RES_TIMERS and CONFIG_HZ_1000, in one night rebuild;
  - ring_buffer_iter_dropped stopped;
  - no 05-bpf or 06-full;
  - the agent case study on E7, then a real agent build workload.
  (waiting: CORE's first turns of the new session; check at the next hourly check)
- [ ] VERIFIED runs the full verify-only census with "incomplete" settled, and publishes the isolation verified count with its refusal-class histogram. KOPS opens no new family until then. (waiting: their turns on will; check at the next hourly check)
- [ ] USECASE re-measures case study 3 after CORE's rebuild with high-resolution timers: a Native single-arm check first, then pairs while the heavy group is idle. (waiting: that rebuild, in the next 00:00-08:00 UTC window)
- [ ] Hourly checks and the 2026-11-15 daily report. (waiting: the hourly cron at :17 local, the daily cron, and the end of the 11-15 UTC day; a check or report missed while this machine sleeps is made up at the next turn start)
