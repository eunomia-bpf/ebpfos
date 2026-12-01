# An interrupted incremental build left unusable kernel products

The [binding-root review](../experiments/formal/formal-f8-generic-entry-contexts/analysis.md)
repeated this with a host observer: validation began before the existing build
finished writing `source-context.so`, and Clang reported `file too short`.
Those setup failures are retained rather than treated as product verdicts.
The final selected unit and KVM checks ran only after the production builds
completed successfully. A launched build does not establish that its output
is ready for a dependent test.

L6 repeated the preserved-timestamp case when copying an edited source into
its protected build tree after the preceding build had already compiled that
file. `copy2` kept a source timestamp older than the old object. KVM reached
the new task binding but its operations lookup still ran the old body
(`results/latebind-l6/kvm-8/`). The retained
`results/latebind-l6/stale-operations-disassembly.txt` shows that body. Refresh
the changed C inputs' timestamps before the ordinary incremental build;
the repair is recorded in `kernel-task-fresh-overlay-build.log`. A successful
link alone did not establish that the intended edit was compiled.

Existing generated output is not necessarily a completed build product. Reusing an interrupted intermediate or an image without source dependencies can fail or run stale code.

The [October26 protocol-loop candidate/CSVs](../archive/experiments/u-imports/protocol-loops-20261026/analysis.md) repeats this with a truncated `vmlinux.bin.xz`: resuming Kbuild exits zero but packages a 461 KiB image that never reaches Linux. Preserve that image and remove only the owned compressed intermediate before rebuilding. The repaired stream decodes exactly to `vmlinux.bin`; its four trailing bytes are Linux's uncompressed-size suffix, so plain `xz -t` alone misleadingly reports an unexpected end even for the complete stream. The repaired image reaches the verifier. Later stalled execution is a separate updater-affinity mistake, retained alongside the successful paired KVM controls; neither failed attempt is an admission or execution result.

## What happened

The [October 14 selected-image recovery/CSV](../history/wk-runs/wk-20261014T025937Z-input-retirement.md)
finds a different stale producer: P's original image used SC's scalar-contract
archive, whereas the first reconstruction used the older CR4 archive. The
retained scalar archive identifies two retired generic BTF/verifier objects;
they are rebuilt from the recorded SC pin while original common objects are
reused in place. Recreating the owned thin archive with `llvm-ar ... r ...`
does not delete members omitted from the new list: it keeps the two old
objects alongside their replacements, growing 1,046 expected members to
1,048. LLD rejects duplicate `bpf_subprog_is_global` and other definitions
before any KVM call. Removing only that generated archive before recreation
produces the exact 1,046-member list. Failed and corrected membership tables,
commands and linker diagnostics remain compressed under
`results/wk-20261014T025937Z/selected-image-relink/scalar-archive-recovery/`.
An exact member list is still not an exact image: the existing final image/ELF
comparisons remain necessary before the frozen checkpoint can resume.

The [2026-06-13 attach-ABI report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-attach-abi-hardening.md) states that an interrupted incremental build left vmlinux.o unusable. Removing that experiment’s generated kernel output and rebuilding its committed configuration repaired the build. The image target also gained dependencies on touched source/UAPI files so it could not reuse a stale bzImage. The subsequent scoped KVM result was `results/phase1/20260613T180909Z-d82e6c0b/`; this collection did not rebuild it.

The 2026-10-04 [e2812a88 atomic-gate comparison](https://github.com/eunomia-bpf/ebpfos/commit/e2812a88) exposed a completed but stale object: restoring old source timestamps let Kbuild reuse the earlier spinlock gate in the image labelled atomic. The [S record](https://github.com/eunomia-bpf/ebpfos/blob/e2812a88/experiments/s-composed-perf/README.md#twenty-five-providers-atomic-acquisition-gate) retains the invalid result under `results/s-composed-perf-20261004/twentyfive-atomic-gate-stale-build/INVALID-COMPARISON.txt`. Refreshing the owned small L1 source directory and copying the private gate header plus all three consumers rebuilt the intended variant. Compiled BTF showed the 32-byte atomic layout rather than the 40-byte spinlock layout; disassembly showed `lock cmpxchg` rather than the IRQ-saving lock call. The corrected final ABBA guest logs and drain checks are in `twentyfive-atomic-gate-final/` and `twentyfive-atomic-gate-final-drain/`. Incremental reuse stayed in one owned build directory; no canonical IR or image copy was required. The corrected ordinary routing gain did not establish a BusyBox speedup, and IRQ fixture admission remained unvalidated.

The July 28 [service V2 attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-3.md) also records an empty generated vmlinux.unstripped before the counted guest attempt. An owned generated-output cleanup/rebuild repaired that host build boundary; it produced no guest root and supplies no service evidence. The report does not establish why this file was empty, so an interrupted or overlapping build is not a proved cause in this case.

On 2026-10-05 the [M2 6dff refresh](../history/m2-busybox-unified-rounds.md) fixed an unpatched encoder but initially deleted only stripped `vmlinux`; Kbuild recopied cached BTF from `vmlinux.unstripped`. Removing the owned unstripped intermediate regenerated native BTF. The corrected guest loaded all 143 retained objects; the failed image/BTF remained quarantined and was not published. Raw: `results/m2-repin-6dff-20261005.tar.gz`. The later dc7d refresh also invalidated the cached full-LTO object when selecting a changed native metadata plugin: deleting final BTF could not regenerate metadata absent from that object. Raw: `results/m2-repin-dc7d-20261005.tar.gz`. These are observed dependency/invalidation failures, distinct from [the skipped source patch](patch-ignored-source-snapshot.md); an incremental build needs the earliest affected producer rebuilt, rather than only its final output deleted.

On 2026-10-06 [e7a2882a](https://github.com/eunomia-bpf/ebpfos/commit/e7a2882a) recorded a second stale producer: the native-entry LLVM passes read cohort/ABI inputs from the environment, while Kbuild's unchanged command tracked neither their contents nor the changed pass inputs. `git archive` retained old source timestamps. The [whole pilot report](https://github.com/eunomia-bpf/ebpfos/blob/e7a2882a/experiments/v-verifier/LIST-PREDICATE-PILOTS.md) records **3 stock-admitted / 0 bound / 0 running**, with `ENOENT` and the previous two per-CPU binding records still in the image. The builder included the cohort, source BTF, ABI, pass binaries and supplied authority/context inputs in a content key in `KCFLAGS`, so Kbuild's existing command-change rule rebuilt the objects. Python computed configuration; C++ emitted code. The rebuilt image contained exactly three records; fresh loads and focused composition ran all three with 4,227 compiled calls, zero fallbacks and native-equal output. Raw: `results/v-list-predicates-2d3e88d-20261006.tar.gz`. This repaired the measured native-route build, not whole-kernel compilation; native coexistence is retired today. The key was a build dependency repair, not a runtime admission condition.

The 2026-10-10 [WK clean-image recovery/CSV](../history/wk-runs/wk-typed-store-image-094d11884-recovery.md)
records a different incomplete-build boundary: the tool-session controller
disappeared with no exit record, no final image and an unfinished gzip log,
while its saved state still said `building`. Zero decoded compiler error lines
and a historical cgroup OOM count do not establish a compiler rejection or a
process-specific kill. The reason for termination remains unknown. The repair
preserves the partial attempt and resumes the same committed-source Kbuild
output in a detached session with explicit stdin/output. A live resumed PID
is launch evidence only; the image transition remains conditional on completed
image production. No KVM or whole-image verdict is claimed by this recovery.

## Root cause

The [IRQ native-link differential/CSVs](../../experiments/p-asm-files/native-irq-differential-20261012.md)
again finds default PATH pahole 1.25 against configured `CONFIG_PAHOLE_VERSION=131`.
The unmodified Linux BTF script rejects its newer feature flags. Reusing the
canonical 1.31 tool in place, with configured attributes/layout flags, preserves
all thirteen existing kfunc contracts. Linux's compressor also requires exported
`XZ`/`SRCARCH`; omitting `XZ` returns 127 before packaging. Correct environment
and regenerated link/boot metadata produce the fourteen-entry image used in the
passing KVM differential. Failed setup and commands remain compressed, with no
canonical IR/BTF/image copy and no verifier change.

The 2026-10-12 [WK image refresh/CSV](../../experiments/p-asm-files/l1-image-852c2c8c4-20261012.md)
found the reusable P export missing U's committed narrow arithmetic delta.
Its default system pahole also left `CONFIG_PAHOLE_VERSION=125`, while the
canonical configuration requires 131. Restoring that one source path and
building with the existing upstream pahole 1.31 yields an empty configuration
delta and 17 passing load-only controls. Raw:
`results/p-l1-image-852c2c8c4-20261012/{source-delta.json,configuration-delta.json,call-controls}/`.
The generated output is moved to a stable WK path; prior image hashes remain
recorded and no canonical input is copied. A private family pass alone did
not establish that every other lane's committed descriptor was in its image.

The 2026-10-12 [protected-CALL check/CSV](../../experiments/p-asm-files/protected-call-20261012.md)
retains an incomplete launch whose background process produced only make's
directory-entry lines before the tool session ended. A foreground build in
the reusable owned output, awaited to exit zero, supplies the test image;
the launch log alone supplies no build or guest result. Raw:
`results/p-protected-call-20261012/kernel-build{,-awaited}.log`.

The June report identifies an incomplete intermediate and missing source dependencies. The October records identify restored timestamps and environment-only pass inputs that hid variant changes from Kbuild. Inference: an existing output was treated as evidence of a completed build of the intended inputs.

## Options and trade-offs

Incremental reuse saves considerable time and disk when outputs are complete. Rebuilding only the affected owned products costs work but repairs the actual artifact; blanket cleanup of shared outputs can destroy another lane’s work. Tracking real prerequisites is inexpensive prevention. Build completion still supplies no independent Linux equivalence, stock admission or speed claim.

The 2026-10-10 [e155f9f0 recovery](https://github.com/eunomia-bpf/ebpfos/commit/e155f9f0a011561b62ff64093470e6dbc8451b98)
chooses to preserve the unfinished attempt and reuse completed Kbuild objects
from the same committed source/configuration. That saves rebuild work and
shared disk versus starting another image build. A detached process with
explicit input/output survives tool-session separation, but a later live PID
proves launch rather than image completion. Deleting only owned corrupt
products can repair a specific stage; blanket deletion would discard useful
work and could affect other lanes. Retaining the exact interrupted log/state
costs small compressed storage and keeps the unknown termination cause honest.
No before/after OOM counter or exit record identifies this loss as a memory
kill. A completed host image would still need KVM evidence under
[design measurement](../../docs/design.md#measurement-and-testing).
[Recovery assessment/CSV](../history/wk-runs/wk-typed-store-image-094d11884-recovery.md).

## Decision and rule location

[AGENTS.md Git workflow](../../AGENTS.md) protects shared work; [design P9 and Measurement](../../docs/design.md) owns actual compiler inputs and results. The historical output was repaired without defining a new identity gate.

## Notice it early

When switching variants, inspect the actual compiled layout and instructions rather than trusting source labels or restored timestamps. After interruption, inspect the failed stage and its owned intermediates. Touch a relevant source/header and confirm the actual image consumer rebuilds. Also change a pass configuration input without changing source timestamps: confirm the affected producer recompiles and inspect its actual emitted records, as the October 6 pilot did.


For the recovered L1 build, compare final image presence and the terminal build
record with the saved `building` state; inspect gzip completion separately
from decoded error text. Keep process-loss cause unknown when only a cumulative
OOM counter survives. The transition request remains conditional on image
completion and the sole stock controller's completed named audit.
[Build state/CSV](../history/wk-runs/wk-typed-store-image-094d11884.md).

## Related lessons

[Workspace memory kills](../../docs/dev/lessons/workspace-group-oom.md),
[frozen compiler dependencies](../../docs/dev/lessons/frozen-compiler-header-layout.md),
[one whole-image batch](../../docs/dev/lessons/duplicate-image-batches.md),
[comparable cohorts](measurement-identity-drift.md).
