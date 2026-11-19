# Coordinator todo (eBPFOS)

Only open items live here; finished work is in the commits and the daily reports (operator, 2026-11-15: "旧的 todo 完全清理掉"). Read at the start of every turn, report the open items first, and work each to its end in the same turn. An item that waits on something outside the coordinator session says "(waiting: what, until when)". The coordinator session's Stop hook (~/.assistant/hooks/coordinator_stop_guard.py) blocks the end of a turn while any other open item remains.

## Open
- [ ] (waiting: lane write-ups, assigned 2026-11-19 14:00 in each prompt) Write-ups from runs already made (no image is built again; table "State on 2026-11-19 14:00" in docs/paper-milestones.md): CORE M10 and case study 2; CONFIGS the configuration table and the Rung 1 row (isolation claimants, eight old stage labels), then function-status regenerated; USECASE case studies 3 and 4 and the pairs; KOPS case study 5. Each claim names its run, kernel and image, labelled where it ran on an earlier kernel.
- [ ] (waiting: the write-ups) Duplicate framework code per the operator (11-05: "减少 70% 重复的"): the 11-19 clean-up moved code but lines rose (356,797 to 364,747); the reduction itself comes after the write-ups.
- [ ] (waiting: the write-ups; operator 11-18 "论文不重要") The 12-01 paper version in docs/paper-1201/; results go in from the published rows.
- [ ] Hourly checks and the 2026-11-19 daily report (11-18 report 73cb0b2851). (waiting: the hourly cron, the daily cron and the end of the 11-19 UTC day)
