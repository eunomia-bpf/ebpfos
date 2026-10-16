# Ordinary pool, BusyBox and OS benchmark costs

Two ordinary native/compiled guest pairs reverse order. Each native guest runs
two fixed rounds; each compiled guest runs one round per original/revised
memory body. A round includes BusyBox, round-robin workers, pipe/syscall work,
CPU accounting and the eight guarded-pool cases. Separate counted guests
establish entry use and results, with no timings credited as ordinary costs.

| Fixed command | Original/native, two pairs | Revised/native, two pairs |
|---|---:|---:|
| BusyBox | 1.017–1.148x | 0.998–1.152x |
| CPU accounting | 0.983–1.013x | 0.994–1.054x |
| Round-robin workers | 0.698–2.448x | 0.653–2.752x |
| Pipe/syscalls | 1.036–1.250x | 1.010–1.035x |
| Entire guarded-pool command | 1.084–1.775x | 0.842–0.862x |

[All command times](pool-workloads.csv), [native comparisons](pool-job-ratios.csv),
[loop costs against native](pool-case-ratios.csv). The whole pool command includes
allocation, COW and probes; its ratio cannot substitute for an individual timed
loop. Ordinary original/revised loop comparisons keep both gains and regressions
in [usefulness](../usefulness/pool-analysis.md). Same-image native controls do
not remove shared-host variation; one body sample per case/pair and large worker
variation do not establish a causal compiler tax or stable benefit.

No new per-call timing is collected in this run. Earlier
[complete-source memory per-call costs](current-state-analysis.md) and the
[separate changed-policy native oracle](native-oracle-analysis.md) retain their
own methods. An application loop's ns/update is not ns per kernel function.

Raw: `results/ev-eval-20261016-27/`. Six serial real KVM guests use four vCPUs,
2 GiB and the retained Linux 7.1.8 #6 image
`results/rt-export-symbol-20261016-01/execution-image/bzImage`, SHA256
`44ee138af79de0913260cba55b81eeabef9fd217b5b9eb14e459f16c5e1c8540`.
All clock readbacks before/after execution are TSC; this does not prove
cross-CPU synchronization. This is the earlier memory-policy image, not the
later proc/driver cohort image. Kernel/source-body tools are Clang/LLD 18.1.3.
Original/revised full-source BPFv3 bodies remain EV16's 508/720 JIT bytes and
220/279 processed instructions, freshly admitted in all compiled guests.
[Admission observations](../safety/pool-admissions.csv).

The C client uses GCC 13.3.0 and the unchanged Ubuntu libsodium
1.0.18-1ubuntu0.24.04.1 library, libc, loader and headers retained from EV22.
The prebuilt library's compiler is not established by its stripped ELF. No
host package is installed. The C++ evaluation controller is rebuilt with
Clang 18.1.3 against frozen EV19 RT implementation/headers and retained static
libbpf/field-authority objects; EV22's manager and selected policy bodies are
unchanged. This enables the already-committed optional counter export and fresh
post-restoration workload. Source snapshots and all compiler-discovered
dependencies for the three new builds are in `built-source.tar.gz`; build
argv, warnings, methods and raw guest outputs remain under this run.

The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
are unchanged. This is selected-entry execution in partial native Linux with
the open native boundary. No kernel, product-runtime, verifier/JIT, authority,
budget or new source-policy change; no whole-image batch. Graphs remain retained.
[Runner](../pool_run.py), [reader](../pool_report.py).
