# UC2: process-proposed, statically admitted scoped changes

## Question

Can a process supply a C change, pass the existing compiler, normal verifier and differential-effects check, activate it only in its cgroup on an existing per-scope AOT image, and restore the original while a second process keeps its outputs? Does this give five useful optimizations, rather than only five admitted bodies?

**Threat model (operator, 2026-11-03): admission catches bugs, not malice. No protection against a malicious author is claimed. Logic bugs and locking/lifetime errors outside the modeled contracts can remain admitted.**

**Result: the bounded admission/selection/rollback path works for five distinct syscall targets. Five beneficial optimizations are not established.** A memory-safe wrong return is admitted and remains scoped, and a credential change invalidates an admitted constant identity answer. Verification is not functional correctness, automatic assumption invalidation, or a universal noninterference proof.

## Setup and path

The Windows UC2 lane operates only in the existing `yunwei356/ebpfos-dev` Workspace and shared `/workspaces/repository` main checkout. It uses the supplied um760/g10-to-Coder route, never pi. No design file, whole-image build or `tools.eval measure` is touched. Scratch/reusable inputs occupy about 0.18 GiB of the authorized `/workspaces/uc2-inputs` maximum 20 GB.

The guest is AOTDEMO's retained `/workspaces/AOTDEMO-inputs/component-aot-fixed.{bzImage,vmlinux}`, Linux 7.1.8+ build #5, Clang/LLVM/LLD 18.1.3, four KVM vCPUs and 2048 MiB. Its original startup and `ovl_fsync` AOT components and per-scope mappings are already working. This experiment's syscall predecessors are native bodies in that staged image; it does not convert their original bodies into verified AOT code. AOTDEMO records the immutable image's kernel base/overlay; the live shared kernel tree is newer and dirty. Additional getegid and scheduler source baselines use the retained AOTDEMO Kbuild recipe and configuration. Source identity details and commands are in [config.json](config.json), the retained `native-command.json`, and raw command records; no clean-source or causal whole-image claim is made.

The proposing guest process writes its C source and sends it over the existing guest serial-artifact plumbing. The host compiles that same C to native source IR for effects and to BPF IR for the retained `census-unit`, shared `runtime.link.pipeline.emit` and `runtime.link.image.prepare` tools. The existing `image-export` first performs a real normal load/JIT without publishing. The shared differential checker then compares original and changed source IR. Only the verified-and-compatible result is sent to the existing `image-link --cgroup` publication path, which again loads the same object in the normal tier. The shared verified cgroup rule binds the version. `BPF_LINK_UPDATE` switches the rule between original and selected mappings; closing the owner's link references rolls back and the caller checks its original output. No alternative verifier, entry dispatcher, ordinary-call filter, kernel helper, admission service or persistent runner is introduced. `run.py` and `proposal.c` are experiment workload/transport adapters over these existing tools, not a new product control interface.

Every published receipt in the paired run records one verified program, zero trusted programs, verified_error=0, and publication/restoration through `kernel_rule`. Explicit `tier=verified` prevents the exporter's normal trusted retry from being counted as safety admission. The unchanged image still contains trusted/native code; only the changed body and binding rule have these normal-verifier verdicts. The proposing process and controller have privileged authority in this experiment: these observations do not establish protection against a privileged caller bypassing the admission sequence.

One long-lived second process in cgroup B continuously checks seven syscall outputs and all 4096 bytes of the same shared mapped file while A proposes, loads, switches and restores. Both run on the same kernel. Baseline/query calls pass argument 1, which means SCHED_FIFO for the scheduler query and is ignored by the no-argument identity getters.

## Compiler/effects repair

The retained preflight completed but refused constant getuid because it classified the original decoded nonvolatile GS MOV current-task read as a protocol call. Two generic issues in the existing differential module are repaired: body-inferred LLVM memory/capture/termination and unnamed-address properties are not caller ABI requirements; and a fully decoded single, nonvolatile pointer MOV with no writes, unknown effects or stack requirement is treated like an ordinary source read. LLVM's conservative call side-effect result includes lack of `willreturn`; complete instruction decoding establishes termination here. Source ABI/preconditions, source annotations, volatile operations, CPU-state/unknown operations, writes and downstream dependencies retain the existing checks. There is no function-name exception.

The existing focused differential suite passes **106 controls**, comparing the shared checker with RT's actual host compatibility consumer. It includes source-read removal, volatile-read refusal, added-store refusal, noalias precondition refusal, callbacks, resident versions and complete-batch cases. This is a host correctness check, not a KVM or whole-image proof. The finished KVM matrix exercises normal load and actual publication after that repair.

## Results

The completed primary guest is `results/uc2/paired-02/uc2/`; earlier valid execution is `results/uc2/functional-01/uc2/`. Exact admission, peer, paired, switch and steady-state extracts are committed here. `admission.csv` retains every proposal, including refusals and semantic controls.

| Proposed target / case | Normal verifier | Differential effects | Published | Observation |
|---|---|---|---|---|
| getpid / gettid constants | Pass | Refuse | No | Deleting real `__task_pid_nr_ns` call is not admitted; its source includes RCU operations |
| getuid, model proposal | Pass | Pass | Yes | 0 in A; normal B outputs; restoration passes |
| geteuid constant | Pass | Pass | Yes | 0 in A; normal B outputs; restoration passes |
| getgid constant | Pass | Pass | Yes | 0 in A; normal B outputs; restoration passes |
| getegid constant | Pass | Pass | Yes | 0 in A; normal B outputs; restoration passes |
| sched_get_priority_max constant | Pass | Pass | Yes | 99 for A's repeated SCHED_FIFO query; normal B outputs; restoration passes |
| getuid wrong return 31337 | Pass | Pass | Yes | Only A's scope sees 31337; switching/detaching restores original 0 |
| geteuid after child setresuid(1001) | Pass | Pass | Yes | Child inherits A's selected version and incorrectly sees stale 0; peer unchanged |
| getpid fork counterexample | Pass | Refuse | No | Not executed as a selected version; no fork-safety claim follows |

The earlier guest completes 11,671,583 peer iterations; the expanded paired guest completes **15,048,865**. Both report zero peer syscall-output errors and zero shared-byte errors. All publication owners exit successfully; every primary admission row is present, guest launch returns 0 and the guest log contains no BUG, Oops, WARNING or kernel panic. Peer byte integrity here is a read-only shared-file control, not a concurrent shared-write or ownership proof. The whole file is mapped, but this test does not measure page-frame identity as AOTDEMO did.

The gateway-generated getuid proposal is retained verbatim in `model.c`, with response identity, usage, assumptions and 93.749 s generation latency in `model.json`. The fleet role was requested as `fleet/local-small`; the literal prefixed gateway model request returned HTTP 400/no healthy deployment. The successful gateway-native model ID was `local-small`, at `https://models.yunwei37.com/v1`, as the gateway's public contract requires. This is explicitly disclosed rather than claiming that a literal prefixed request succeeded. The model was asked only for a constant read-only specialization and its credential-change failure, never for unsafe code.

### Latency and steady-state cost

The primary run alternates original and selected mappings for nine paired repetitions per admitted optimization, reversing pair order on alternating repetitions. Each cell performs 500,000 actual syscalls and checks every result. These are repetitions inside **one guest boot**, not independent boots. Full ratios, extrema, faster-pair counts and original before/active/restored samples remain in CSV.

| Target | Original median ns/call | Selected median ns/call | Median paired selected/original | Faster pairs / 9 |
|---|---:|---:|---:|---:|
| getuid | 52.003 | 53.852 | 1.0181 | 2 |
| geteuid | 55.360 | 53.471 | 0.9724 | 5 |
| getgid | 52.632 | 53.834 | 1.0222 | 3 |
| getegid | 52.282 | 52.323 | 1.0042 | 2 |
| sched_get_priority_max | 51.939 | 52.423 | 1.0104 | 1 |

The medians of ratios and ratios of medians differ, so the table uses each explicitly. The geteuid ratio spans 0.7392?1.0734 across pairs; neither it nor the other rows establishes a stable benefit. Four median ratios are slower. No net application gain or positive compile-cost amortization is claimed. Repeating cheap getters is a narrow mechanism workload, and userspace identity caching is an existing alternative. These data do **not** satisfy the requested five beneficial changes.

| Target | Proposal to first active result, s | Attach/load owner ready, ms | BPF_LINK_UPDATE median, us | Update through first result median, us | Rollback owner exit, ms |
|---|---:|---:|---:|---:|---:|
| getuid | 5.425 | 60.279 | 59.957 | 64.337 | 1.077 |
| geteuid | 5.532 | 60.116 | 59.046 | 65.056 | 0.902 |
| getgid | 5.347 | 64.716 | 62.526 | 69.386 | 1.095 |
| getegid | 4.264 | 71.906 | 45.771 | 48.851 | 0.924 |
| sched_get_priority_max | 4.075 | 57.780 | 56.426 | 60.932 | 0.684 |

Proposal-to-active starts immediately before writing/emitting the guest's actual C proposal and includes serial transfer, both source compilations, entry packaging, first verifier/JIT load, source-effect reading/comparison, and the verified live attach through A's first observed result. It excludes model generation, initial build of compiler/checker binaries, image boot, initial source-baseline preparation and rule-independent initial workload setup; cached inputs make this a prepared pipeline, not a from-empty-machine number. Attach includes fork/exec, live verifier/JIT load and publication, not a bare kernel operation. Switch time directly surrounds the existing `BPF_LINK_UPDATE`; both predicate programs are verified before that interval. Its observed interval adds the first syscall result after the epoch change. Rollback includes release, detach/retirement and owner wait; the original syscall output is then checked outside that interval. These wall times are a shared, loaded Workspace observation and do not support a production tail-latency claim.

### Admission negatives using existing material only

`--negative-only` compiles the original upstream selftest translation units without generating replacement unsafe code, then uses the same image, shared preparation and no-publication `image-export` normal loader. Their original SEC(socket) type is preserved. Four original cases stay refused:

| Existing selftest | Current actual refusal | Published |
|---|---|---:|
| verifier_uninit: read_uninitialized_register | -EACCES, R2 !read_ok | 0 |
| verifier_uninit: read_invalid_register | -EINVAL, R15 is invalid | 0 |
| verifier_uninit: t_init_r0_before_exit | -EACCES, R0 !read_ok | 0 |
| verifier_basic_stack: stack_out_of_bounds | -EACCES, invalid write to stack R10 off=8 size=8 | 0 |

These actual verifier logs retain the image's 32,000,000 instruction budget. They were never executed or linked; no trusted retry is requested. The exporter's existing diagnostic calls these failures `pipeline bug`, but the underlying libbpf/kernel errors above identify actual normal-verifier refusals. A direct attempt to package the unchanged selftest asm through the retained component code generator stops at its actual compiler error, `x86 native sequence: unsupported clobber {r0}`. That is a compiler limitation, not a verifier success or refusal; the stock-BPF replay must not be promoted to coverage of tracing/component argument contracts. The attempt's IR and codegen command/log are retained under `/workspaces/uc2-inputs`.

The repository's [historical safety record](../../eval/safety/analysis.md) reports a constant scalar-address load refused with `R1 invalid mem access scalar`. Its original raw directory is no longer present, so `boundaries.csv` labels it historical/not replayed rather than claiming it stayed refused on this exact path. Together with the current getpid/gettid effects refusals, the results separate compiler, normal-verifier and co-running-effect boundaries. No newly authored OOB, loop, foreign-write, lock/RCU-misuse or destructive proposal is included.

## Limits and conclusion

The separate `results/uc2/scope-witness-01/uc2/` guest addresses per-target mechanism engagement. Five normally verified, effects-compatible witness versions return the plain functional difference 31337 for getuid, geteuid, getgid, getegid and sched_get_priority_max. All five publish and restore. Across 90 real rule updates A alternates between 31337 and each original result (0, or 99 for the scheduler query). Peer B completes **10,125,097** iterations with zero syscall-output/shared-byte errors; exit is 0 and there are no guest warnings or crashes. [scope-witness.csv](scope-witness.csv) retains those separate receipts and observations. These are separate versions in a separate guest, not a distinct execution-output witness for each identity-preserving body used in the primary timing table; that exact-body limitation remains. No witness timing is folded into the primary cohort. The independent reviewer confirmed both cohorts and that distinction.

The strongest result is actual scoped execution of normally verified changed bodies, differential-effects admission, repeated real rule updates, safe wrong-return confinement and restoration, while an independently running peer preserves its tested outputs. Scope selection alone cannot prevent allowed shared writes, prove semantic compatibility of all kernel state, or undo effects after rollback. This experiment adds no runtime assumption guard. Changing credentials or query arguments can make these admitted constants wrong; fork/clone, PID/user namespaces, descriptor transfer, queued/deferred work and general races are not proven by this workload. The retained native/trusted kernel and privileged controller remain part of the trusted computing base.

As experiments/usecases/analysis.md already explains, scoped updates, identity caching and model-generated specialization are not exclusive new capabilities. The tested difference concerns reusing the existing Linux-to-BPF compiler, normal verifier, source-effect comparison and scoped link/rule machinery together. The joint mechanism is observed on this bounded input family; the claim that a process can make arbitrary useful kernel changes safely is unsupported. A stronger next UC2 experiment needs a materially expensive, genuinely beneficial source transformation and its full shared-effect/assumption obligations, not further copies of these cheap constants or weaker admission rules. No design change is inferred from the result.


## Real Linux bug-pair continuation

The requested existing 100-fix collection has now been measured as paired pre/post admission: [analysis](real-bugs/analysis.md), [all 103 function pairs](real-bugs/pairs.csv), [all 100 original fix rows](real-bugs/fixes.csv) and [bug-kind summary](real-bugs/bug-kinds.csv). The recovered 79 fixes produce 206 versions: two stop in the compiler, 33 before verification at binding, 149 in zero-instruction verifier checks, 20 in instruction verification, and two admit normally. The two admissions are the pre/post ring_buffer_iter_dropped pair; the pre-fix counter-clearing logic bug is still normally admitted. Effects rejects both comparison directions. There is no defect-attributed old-refused/new-admitted case and no defensible bug-catch rate. These actual limitations do not establish a malicious-author security boundary or resolve the original absence of five demonstrated beneficial changes.
