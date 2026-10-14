# Embedded typed inputs — 2026-10-14

| Rule / WK cause group | Size | Newly admitted | Differential |
|---|---:|---|---|
| Checked by-value record inputs from stock task producer | 118 | **cputime_adjust recovered**; paired own/full 6→7, no losses | 4,096 unchanged-body calls match native thread CPU-time snapshots; separate native guest completes 4,096 records |

The largest V group is WK's completed `163005Z` typed-entry mismatch table.
One paired scoped KVM run checks all 118 exact cached units (236 loads).
Ten entry objects change; every original body compares unchanged in both arms.
The rule follows ordinary embedded struct fields with checked byte offsets,
complete matching source layouts and unchanged caller-side BTF checks. It
refuses pointer, array, union, qualified and out-of-bounds edges. No casts,
new contracts, KOperations, kernel change or budget change. Thirteen host
path controls pass. Image `1a673131a445`, checker `215e4ffe8`, four CPUs/4,096 MiB.
WK's next containing-run confirmation remains **pending**.

The differential executes the original compiled `cputime_adjust` on the
current task's real `prev_cputime`, with zero incoming runtime, after native
`/proc/thread-self/stat` calls `task_cputime_adjusted`. Output counters prove
4,096 completed calls; user/system times match after Linux clock-tick
conversion. This covers the non-mutating stale-runtime path; the arithmetic
update paths and original compiled callers are not executed by this test.

Earlier harness loads bind the correct two authority rows but link stock
libbpf, which drops L1 options. Matching L1 libbpf fixes the load. The first
executed case then mismatches `/proc/self/stat`, which uses the signal's
thread-group record, not this task record; the thread-specific oracle fixes
that comparison. All failed attempts remain, with zero successful pairs
credited. The older four regressions remain blocked as recorded in
[the preceding table](TYPED-FIELD-INPUTS-20261014.md).

[Key CSV](EMBEDDED-INPUTS-20261014.csv) records all 118 pairs, failed/final
execution counts and actual tool/image/library identities. Raw:
`results/v-embedded-inputs-20261014/` (compressed KVM records, observer outputs,
commands and `checks.tar.gz`). No whole-image run or canonical input copy.
