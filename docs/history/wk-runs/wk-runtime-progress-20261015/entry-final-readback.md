# Current real-entry execution and costs

RT commit **be9d7d960** publishes **87 scheduler entries active together and six distinct compiled globals observed in each resident version** under continuous BusyBox: **6/827 scheduler and6/1,012 canonical BusyBox functions observed**. This is the newer `entry-kvm-04` native/compiled/failure cohort, superseding the earlier01 observer costs. No counts are pooled across cohorts.

Across the six observed functions, instrumented median differences are **0–50 ns** against native in either compiled version. The paired arms use TSC-backed `bpf_ktime_get_ns` observers, four CPUs/2GiB, with42,383 native and40,396 compiled timing samples. Their input distributions are unpaired, so these spans do **not isolate activation-jump cost**. [Every original's medians, p99, samples and explicit absences](entry-final-per-call.csv).

| Function | Native median/p99 ns | Version1 median/p99 ns | Version2 median/p99 ns |
|---|---:|---:|---:|
| `__accumulate_pelt_segments` | 40/610 | 50/601 | 50/250 |
| `arch_cpu_idle_exit` | 70/340 | 120/660 | 110/650 |
| `avg_vruntime` | 60/530 | 60/730 | 60/590 |
| `calc_global_load` | 210/430 | 260/330 | 260/400 |
| `cputime_adjust` | 70/240 | 100/310 | 80/330 |
| `vruntime_eligible` | 70/610 | 110/910 | 80/920 |

Actual same-input differential evidence now covers **263 distinct cases in two functions**,296 versioned comparisons with zero failures:262 scalar PELT cases and one empty observable result for the idle hook. The other85 active functions have no function-level differential. PELT's shared-input captured-call medians are30 ns in both native and compiled versions, at coarse single-call resolution; this does not price the jump or establish other bodies' costs. [Coverage](entry-final-differential.csv), [every shared case](entry-final-differential-cases.csv).

The real route uses stock batch direct-ftrace updates. All174 unobserved native-entry reads jump directly to the actual verified JIT globals; all174 JIT prefixes retain their original NOP patch area after observers detach. There are no per-function adapters or per-call activation locks, atomics, lookups, tickets or counters. The ordinary BPF JIT prologue remains. Both complete135-original objects load with14 checked global helpers and842 write declarations at15,517 processed instructions, with unchanged semantics and million-instruction budget. [Entry bytes](entry-final-entry-code.csv), [admissions](entry-final-admission.csv), [identities](entry-final-identity.csv).

The normal arms finish54 identical-content BusyBox blocks. Forced workload failure cancels all87 entries back to native; a stale source version preserves the active version. Publication/rollback works through one journal. The text-poke rendezvous does not establish an all-task stack drain; unchanged layouts and retained old graphs protect suspended frames, and physical reclamation remains open. [Workloads](entry-final-workloads.csv), [journal](entry-final-journal.csv), [all135 binding outcomes](entry-final-bindings.csv).

WK independently reruns RT's committed extractor against compressed raw `results/rt-scheduler-switch-20261015-05/`. All **ten published CSVs reproduce byte-for-byte**, without a compiler or guest. [Equality receipt](entry-final-readback.csv), [counts](entry-final-counts.csv). Extractor/readback source, complete extraction output and receipt are compressed under the existing `results/wk-20261015T143402Z/rt-entry-final-readback/`. [RT's primary analysis](../../../../experiments/rt-live/entry-analysis.md) retains the withdrawn impossible per-CPU timer spans and task/context repair; those earlier costs are not reused here. P's later110-candidate preparation is a separate image/check with zero activation credit.

The raw ten-table equality above preserves RT's original CRLF bytes compressed. WK's staged whitespace check rejects those endings before commit; the committed derived copies normalize only CRLF to LF and retain identical parsed cells. The receipt records raw and committed hashes separately. The original refusal and before-normalization reader/receipt remain in the same raw directory. The newer [110-entry cohort](entry-callback-readback.md) supersedes this87-entry cohort's headline.
