# Retire completed scheduler build parents

Six inactive scheduler build parents were left with logs, borrowed-image links or queued metadata after their generated `sched/` directories had retired. Their current analyses and CSVs are all pushed, and no running process uses a command path inside them. The old parents are now removed; only the active `161029Z` parent remains under the shared scheduler build root. The shared read-only source reader stays available to the active run and its queued successor. [Every removed parent and compressed archive](wk-parent-build-retirement-20261015.csv).

Each parent was compressed without dereferencing symlinks before deletion. Thus borrowed images/BTF/IR were never copied, followed or deleted. Raw verdicts, typed-source archives, active build trees and the whole-image controller remain untouched. Three older retirement receipts no longer matched later corrections to their reports; the current complete analysis/CSV set was checked against pushed bytes before retiring those parents. Stale receipt hashes were not used to authorize deletion.

Metadata-only archives and the deletion receipt are under the existing `results/wk-20261015T143402Z/build-parent-retirement/`. This is host disk maintenance, with zero compiler, KVM, admission or execution credit. No new results root is created, and no active kernel image tree is removed.
