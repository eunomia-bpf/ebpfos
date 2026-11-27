# C memset zero-range version: decision before timing

RQ7/RQ5; coordinator12:41Z coding-agent task. Version page-zero-bulk-memset
changes only kernel_init_pages for the reviewed valid contiguous allocator
range in the frozen direct-map configuration. Producer2057 completed0;
ordinary2058 verified the candidate (processed2077 instructions, last PC28,
one body, native_sequence=false). Standalone site review2059 is OPEN with
0 failures/14 unresolved premises, including source/guard and write-set
correspondence. This is not a complete static equivalence proof. The original
counterfactual BPF body rejects helper0; the running Native control is the
unchanged working image. No verifier/grant/provider change or trusted fallback.

Question: does fewer per-page address/dispatch work outweigh the cost of the
actual BPF memory-store loop on the full Linux kernel build? The producer did
not retain a Native memset call. A slower result would bound this version's
benefit rather than contradict the paper's overall thesis.

One five-pair cohort through run-zero-memset-five.sh, the1875 command form.
The existing switch-pairs driver alternates image/candidate and candidate/image
order and retains all ten cells even on failed outcomes. Both variants use the
same2048MiB/four-vCPU guest, host CPUs0-3, exact nested build cgroup,
official7.1.8 tinyconfig then make-j4 vmlinux disk, and normal nginx/Redis/PG
peer workload/diagnostics. The admitted package is held through the original
scoped build lifecycle; no profiler, debugger, new observer or setting change
is enabled for timing. This is a new version's cohort, not a repetition of
coordinator1875/kernel2011, LLVM2026 or npm2048.

KEEP RULE (written before this cohort): keep if the median of five paired
candidate-minus-control build wall seconds is below0 and existing integrity
and publication/restoration checks pass. Otherwise withdraw or retain an
incomplete verdict, as supported by the actual rows. Report service p99,
request errors, host load/runqueue and every failed/partial row beside build
seconds. No all-pairs, percentage, quiet-host or extra request-error gate.
One cohort; any rerun needs a named bug and keeps its original evidence.

Command: sh experiments/usecases/uc2-agent-self-change/will-agent-20261124/linux-kernel-agent-20261127/run-zero-memset-five.sh
Queue: VERIFY/kvm,8GiB reference,12GiB inherited AS, existing sampler disabled.
Raw: tree/raw/usecase-applications/20261127-verify-linux-agent-zero-memset-five-pairs.
Time-to-first-kept-gain anchor remains the original profile2049 actual start,
2026-11-27T12:52:56.768135562Z (setup included). No gain is claimed before the
complete cohort and review. Each binding is restored; a kept decision is not
a claim of permanent installation or statistical significance.
