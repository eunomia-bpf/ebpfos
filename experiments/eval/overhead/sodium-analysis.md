# Guarded-memory workload cost and ordinary controls

The changed memory policy lowers explicit-unlock guarded-update batch cost by
61.2–62.5% across two ordinary pairs. Default locked batch ratios are
1.005–1.022x and the selected predicate is unreached in those batches;
no default-library policy speedup is established.
[All costs/sample counts](../usefulness/sodium-benefit.csv),
[per-batch measurements](../usefulness/sodium-batches.csv).
Each original/revised stable median uses 3 batches of 16,384 updates; counted
cases and extra after-refusal batches do not supply this ordinary benefit.
Allocation, free, protocol waits and report-time access probes are outside
batch timers; fork/COW snapshots inside each batch are included. Results are
costs of this custom public-API driver, not bare mprotect or cryptographic
operation costs. The API bytes, process and allocation stay the same across
publication. State and loaded-copy/run history remain part of the experiment.

Across both configurations, both policies and both ordinary pairs,
whole-command ratios to same-image native are BusyBox 0.981–1.048x,
accounting 0.997–1.049x, round-robin 1.077–1.581x
and pipe 1.000–1.074x. [Every ratio](sodium-ratios.csv),
[all 384 jobs](sodium-workloads.csv). One entry is selected;
these are not the larger272-entry cohort's costs. Shared-host variation remains;
favorable ratios do not establish a stable compiler price or isolated
scheduling/cache cause.

The stream records one transaction per 64 and each block's exact maximum.
[Stream costs](sodium-streams.csv), [sampled distributions](sodium-samples.csv)
keep systematic sampling distinct from a distribution of all transactions.
Counted-arm costs retain removable observation and stay separate. No new
per-call measurement is made. The prior
[filesystem entry spans](statx-analysis.md) and
[complete-source memory entry spans](current-state-analysis.md) retain their
separate observers and scopes; these throughput ratios cannot be converted
into a per-call compiler penalty.

Raw: `results/ev-eval-20261016-22/`. Twelve real serial KVM guests (six per
configuration) use the same retained Linux 7.1.8 #6 image, four vCPUs/2 GiB
and actual TSC readbacks. Image SHA256:
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`.
Kernel/source tools are Clang/LLD 18.1.3; the C client uses GCC 13.3.0.
The selected original/revised memory objects are EV16's complete-source
BPFv3 emissions (220/279 processed instructions, 508/720 JIT bytes). The
controller, manager and those bodies are retained EV19 inputs, with only the
manifest narrowed to one entry. New C client/removable counter use the public
API of unmodified Ubuntu libsodium 1.0.18-1ubuntu0.24.04.1 binary/header packages;
no packages are installed on the host. The prebuilt library's compiler is not
established by its stripped ELF. Actual packages, loaded library, dependencies,
build commands, frozen binaries and guest inputs are retained.

The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
are unchanged. No whole-image batch, new native registration, kernel,
verifier/JIT/budget/authority or runtime-product change. This remains partial
native Linux with the open native boundary, not a complete eBPF subsystem.
[Runner](../sodium_run.py), [reader](../sodium_report.py),
[C client](../usefulness/sodium_live.c). The guarded API's
[primary documentation](https://doc.libsodium.org/memory_management) describes
its page protections, locking and public unlock operation.
