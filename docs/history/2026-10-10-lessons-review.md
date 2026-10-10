# Lessons review, 2026-10-10

This lane reviews the project from the first commit, `4918f885` (2026-06-12),
through the 2026-10-10 checkout. The current review is in progress; this record
will receive the complete source inventory and coverage before final delivery.
Historical result paths are citations to earlier runs, not new executions or
claims that all raw artifacts remain available.

## Original index

The starting `docs/lessons.md` contained 15 process entries and 19 toolchain
entries (34 total, despite the requested starting count of 28). All are being
preserved as separate lessons, with the combined infrastructure entry split.
Original exact-text assembly entry: “moved 0–3 functions per rule.” Original
infrastructure entry attributes Workspace group kills to cgroup v2 kubelet
`memory.oom.group`, records the `singleProcessOOMKill` fix in spark-manage
`398111ce`, and says restart rebuilds take one to two hours. Original agent
session entry records a “cybersecurity risk” flag on kernel-takeover wording.
These are inherited reports; this documentation lane has not reproduced them.

## Method

Read repository rules, current design, plan and original lessons; enumerate and
scan every history and idiom file; inspect the chronological parent Git log
from the first commit, the design changes, stopped-lane records and detailed
failure/decision passages. Large repeated tables are reviewed as data, rather
than repeated verbatim. Inferred causes and prospective trade-offs are labelled
in each lesson. No compiler, verifier or KVM experiment is claimed by this lane.
