# Lessons review ordered by the current end state, 2026-10-10

This continues [the first review](2026-10-10-lessons-review.md) and
[the second review](2026-10-10-lessons-review-continuation.md), from
[220aef4f](https://github.com/eunomia-bpf/ebpfos/commit/220aef4f) through
[bce656d72f0b10b80adae44ef50228a17ddad818](https://github.com/eunomia-bpf/ebpfos/commit/bce656d72f0b10b80adae44ef50228a17ddad818). The source cutoff
is frozen because other lanes continue committing in the shared checkout.
The [grouped index](../../docs/dev/lessons.md) contains **188 complete lesson
files**, **37 more than the previous delivery**. All 34 starting
entries remain represented. Delivery commits after the cutoff publish this
review; source findings after it belong to the next continuation.

## Scope and order

Rechecked Git status first and reread AGENTS.md, design.md, implementation.md
and the index. Followed the operator's order: current compilation/lifting,
verification, switching, measurement and infrastructure findings first;
then short individual files for earlier unrelated workloads. The index
puts compilation first and retains all six requested kinds.

Reviewed the full parent chronology from the first commit through the cutoff
(**4631 commits**), including **27 intervening commits** since
the previous source cutoff. Re-scanned every tracked history/idiom blob:
**785 history files**, **393
Markdown history records**, and **30 idiom files**. Read all
**44 design-file revisions** in the retained history; there is
no design-file change between these two cutoffs. The initial review's phase
and design-change tables remain the historical architecture inventory.
Stopped-lane source, tables and compressed manifest were inspected in Git,
with the manifest expanded only in memory. Archive moves and report
condensation were checked against their retained history documents.

Inspected current corrective compiler/test diffs and committed prototype
reports: ELF PCs, inactive exception edges, direct-branch register facts,
nested immutable addresses, loop-selection regressions, undefined scalar
operands, source alignment, work reopening and wait-entry rebinding. Updated
the existing native tail-call comparison with its paired control. Split the
hot-function timing prerequisite from the entry-frequency metric. Repeated
APIC/clock dependency evidence remains in
[barrier dependency closure](../lessons/barrier-dependency-closure.md).
Current compile-stage counts remain pending stock verdicts, as the committed
WK reports say; neither structural dependencies nor compiled bodies earn
admission credit.

The additional early pass read actual repair records/diffs for FUSE callback
selection, nginx paths and ownership, helper-key pointer classes, DMTCP scan
bounds/activation/shared mappings, Bazel and Spindle packaging, readdir
retries/collection, pytest JUnit, ConfigMap credentials/cleanup, tracing
attachment, policy ownership, Make expansion, clean status files and PTY
launching. These short lessons preserve the original modified-kernel or host
scope and do not reintroduce any retired workload into the current plan.

No canonical IR, BTF or image was copied. No compiler, verifier, KVM or
application experiment was executed by this lane. Historical observations
are attributed to their commits, reports and raw paths; host dependency
controls, native KVM, stock load-only checks and actual differential execution
remain distinct. Root causes inferred from a corrective diff without a raw
failure are explicitly labelled; prospective alternatives are design options,
not implemented or measured results.

## Current end-state findings delivered first

Every lesson has a problem paragraph, dated evidence, root cause, options
with semantic/verifier/performance/effort trade-offs, decision and rule
location, early recognition and related lessons. Existing appended findings
were moved into separate files instead of duplicating the same trap.

| Kind | Lesson | Summary |
| --- | --- | --- |
| Compilation and lifting | [Linked MC branches needed virtual instruction addresses](../lessons/linked-mc-pcs.md) | Section-relative branch evaluation lost cross-section targets once object relocations were resolved. |
| Compilation and lifting | [An inactive exception record made dead recovery code reachable](../lessons/inert-exception-records.md) | A configured NOP or internal direct branch no longer had the original fault edge. |
| Compilation and lifting | [A resolved branch erased valid register facts](../lessons/mc-branch-register-facts.md) | MC’s broad unmodeled-effect flag discarded facts that the known direct CFG edge preserved. |
| Compilation and lifting | [Canonicalizing unselected loops broke a later field proof](../lessons/unselected-loop-canonicalization.md) | LCSSA introduced pointer PHIs even when the effect pass unrolled nothing. |
| Compilation and lifting | [An undefined LLVM integer argument still needed a BPF scalar](../lessons/undefined-integer-call-operands.md) | Optimization left a literal undefined operand while the call prototype still required a scalar register. |
| Components and switching | [Equal BTF layouts did not establish a native call convention](../lessons/btf-layout-versus-call-alignment.md) | Over-alignment changed register, hidden-return and stack placement without changing printed BTF layout. |
| Compilation and lifting | [Nested table indices describe one modular address](../lessons/nested-table-modular-addresses.md) | Flattening immutable arrays must preserve row-crossing and wrapped addresses, rather than bound each index separately. |
| Compilation and lifting | [Source alignment and verifier storage rules are different obligations](../lessons/source-alignment-versus-verifier-storage.md) | Unlocked x86 word instructions allow addresses that the stock BPF stack rules can still reject. |
| Components and switching | [Retained requests were stranded by a stale reopening check](../lessons/px1-work-reopen-empty-check.md) | Preserving a request FIFO did not resume work whose scheduling decision used an obsolete empty check. |
| Components and switching | [Re-adding a wake entry did not wake its already sleeping task](../lessons/px1-wait-rebind-wakeup-gap.md) | A readiness condition survived replacement while its absent notification entry lost the wakeup. |
| Infrastructure | [Callback-field initialization did not initialize wait-entry links](../lessons/px1-wait-entry-initialization.md) | The prototype’s wait helper left NULL list links that later detachment dereferenced. |
| Measurement | [Emitting frequently called bodies did not make their JIT cost measurable](../lessons/hot-functions-without-executable-closures.md) | Seven hot-function objects stopped at unresolved real callees before verification or timing. |
| Measurement | [Function-entry frequency did not identify time spent in the kernel](../lessons/trace-frequency-versus-cpu-time.md) | A complete entry trace ranks calls for one workload, not their cycle cost. |

The paired native tail-call update remains in
[its existing lesson](../lessons/px2-native-tailcall-comparison.md).
The moved archive citation in
[BTF layout versus call alignment](../lessons/btf-layout-versus-call-alignment.md)
was corrected before final validation.

## Earlier workload findings, delivered afterward

These files are short historical records. Repeated occurrences of the same
relative-path trap share one file; distinct cleanup predicates and distinct
notification/state obligations have separate files.

| Kind | Lesson | Summary |
| --- | --- | --- |
| Measurement | [A regular-file mknod reached FUSE create rather than mknod](../lessons/regular-file-create-callback.md) | The engagement check expected the userspace syscall name to identify the filesystem callback. |
| Infrastructure | [Relative artifact paths changed meaning inside workload children](../lessons/workload-artifact-path-bases.md) | Bazel, nginx and Spindle setup used artifact paths under a different directory or prefix. |
| Infrastructure | [Nginx’s default worker owner did not fit the mapped guest filesystem](../lessons/nginx-mapped-guest-ownership.md) | Physical validation failed on chown before pathname selection was exercised. |
| Verification model | [A context field address was not an allowed map-key pointer](../lessons/context-field-as-helper-key.md) | The policy needed a scalar copy whose stack address the helper contract permitted. |
| Measurement | [A passing unchanged-mapping test missed DMTCP’s restart scan bug](../lessons/dmtcp-restart-buffer-scan.md) | A pointer-sized scan bound concealed the changed restart environment from PathTranslator. |
| Measurement | [Readdir policy invocations exceeded the names returned](../lessons/readdir-candidate-retries.md) | A buffer-full candidate was observed before the actor rejected it and retried it. |
| Infrastructure | [Skipping a test suite did not make its unreadable fixtures disposable](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/spindle-write-only-fixtures.md) | Spindle’s serial workload still needed regular-file existence to distinguish EINVAL from ENOENT. |
| Measurement | [The oracle parser required a JUnit attribute pytest did not emit](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/optional-junit-file-attribute.md) | Exact expected test outcomes were rejected because their optional file field was absent. |
| Measurement | [Root reads did not test ConfigMap’s permission behavior](../lessons/configmap-consumer-credentials.md) | Mapped ownership and retained supplementary groups invalidated the initial permission oracle. |
| Infrastructure | [The collector looked for direct boot observations at nested depth](../lessons/readdir-observation-depth.md) | All guest cells completed but a mistaken optional argument blocked publication. |
| Infrastructure | [BTF did not imply an fexit attachment site existed](../lessons/tracing-btf-without-ftrace-site.md) | The retirement probe loaded but could not install a trampoline in the configured kernel. |
| Components and switching | [Inherited execution did not make the child the policy owner](../lessons/cgroup-registration-owner-order.md) | Exact-parent registration needed the attached program and registry to share an owner. |
| Measurement | [A missing preload library did not identify the plugin doing translation](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/dmtcp-internal-plugin-activation.md) | DMTCP’s internal PathTranslator worked while an obsolete launcher option tried to preload absent code. |
| Infrastructure | [DMTCP private state could not use the host-shared result filesystem](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/dmtcp-shared-result-mapping.md) | MAP_SHARED failed before checkpoint when runtime backing files lived beside retained logs. |
| Infrastructure | [A remaining process-group member did not establish a live Spindle process](../lessons/process-group-zombie-completion.md) | The source command finished but a process-group existence check rejected cleanup. |
| Infrastructure | [A fresh ext4 filesystem was not an empty directory](../lessons/ext4-lost-found-cleanup.md) | The cleanup predicate rejected mkfs’s expected lost+found after all workload files were removed. |
| Infrastructure | [Unmount success was rejected by the wrong mountpoint exit code](../lessons/mountpoint-exit-status-contract.md) | The harness expected 1 where util-linux reports 32 for an existing non-mountpoint. |
| Measurement | [An unused post-destroy lookup had disabled the baseline’s normal cache](../lessons/sandboxfs-baseline-cache-ttl.md) | Immediate disappearance was outside the Bazel workload but forced sandboxfs metadata caching off. |
| Infrastructure | [A clean Git status produced an empty report file](../lessons/clean-status-empty-file.md) | The report required content where file existence was the valid condition. |
| Infrastructure | [Parsing the guest Makefile eagerly queried source Git](../lessons/eager-make-guest-identity.md) | A deferred variable avoided identity lookup until the value was actually needed. |
| Infrastructure | [A PTY put the VM launcher into a stopped process group](../lessons/pty-background-guest-launch.md) | The timeout expired without guest execution because QEMU inherited a controlling terminal. |
| Measurement | [The FUSE baseline cached more than the focal policy objects](../lessons/fuse-cache-scope-confound.md) | Alternating boots could not remove a systematic lower-filesystem and page-fault asymmetry. |
| Infrastructure | [The guest root did not provide a writable mountpoint parent](../lessons/guest-mountpoint-parent.md) | The portal preflight failed before either controller when it tried to create a directory under /mnt. |
| Measurement | [Recording teardown did not establish when it happened](../lessons/continuation-teardown-event-order.md) | The descriptor-continuation oracle needed teardown between directory open and the first relative operation. |

## Intervening committed work

| Commit | Date | Reviewed work |
| --- | --- | --- |
| [285cb5c1](https://github.com/eunomia-bpf/ebpfos/commit/285cb5c1) | 2026-10-10 | docs: expand request accounting across coalesced work scheduling |
| [5dc91a3a](https://github.com/eunomia-bpf/ebpfos/commit/5dc91a3a) | 2026-10-10 | SC: audit APIC and clock target dependencies against WK verdicts |
| [f24d234c](https://github.com/eunomia-bpf/ebpfos/commit/f24d234c) | 2026-10-10 | PX2: measure admission blockers for twenty frequent native kernel functions |
| [cdc9a60f](https://github.com/eunomia-bpf/ebpfos/commit/cdc9a60f) | 2026-10-10 | docs: publish the continued historical review and 151-lesson index |
| [9de2c9cb](https://github.com/eunomia-bpf/ebpfos/commit/9de2c9cb) | 2026-10-10 | proto: measure request arrivals racing with callback reopening |
| [47971776](https://github.com/eunomia-bpf/ebpfos/commit/47971776) | 2026-10-10 | WK: measure phase costs of the single-pass incremental replay |
| [37b6cc4d](https://github.com/eunomia-bpf/ebpfos/commit/37b6cc4d) | 2026-10-10 | P: preserve configured branch targets and inert exception records |
| [989a12d7](https://github.com/eunomia-bpf/ebpfos/commit/989a12d7) | 2026-10-10 | docs: explain linked MC instruction addresses before other lesson work |
| [1b3446cc](https://github.com/eunomia-bpf/ebpfos/commit/1b3446cc) | 2026-10-10 | docs: give inactive exception edges their own lifting lesson |
| [994ec92d](https://github.com/eunomia-bpf/ebpfos/commit/994ec92d) | 2026-10-10 | WK: publish current compilation-stage dependency blockers |
| [d16581d1](https://github.com/eunomia-bpf/ebpfos/commit/d16581d1) | 2026-10-10 | docs: separate resolved branch facts from ELF address interpretation |
| [abe004d0](https://github.com/eunomia-bpf/ebpfos/commit/abe004d0) | 2026-10-10 | V: fold nested immutable tables with modular GEP offsets |
| [f7597828](https://github.com/eunomia-bpf/ebpfos/commit/f7597828) | 2026-10-10 | docs: extract loop selection and argument ABI traps relevant to compilation |
| [de8cd38e](https://github.com/eunomia-bpf/ebpfos/commit/de8cd38e) | 2026-10-10 | proto: measure native dispatch tail-call cost in paired KVM runs |
| [b28d53b1](https://github.com/eunomia-bpf/ebpfos/commit/b28d53b1) | 2026-10-10 | proto: measure wait callback rebinding with an existing sleeper |
| [a19ff96a](https://github.com/eunomia-bpf/ebpfos/commit/a19ff96a) | 2026-10-10 | docs: separate nested address semantics and repair an archive citation |
| [38d9fdb6](https://github.com/eunomia-bpf/ebpfos/commit/38d9fdb6) | 2026-10-10 | docs: condense v-nested-report report and preserve full record |
| [e228b793](https://github.com/eunomia-bpf/ebpfos/commit/e228b793) | 2026-10-10 | docs: distinguish source alignment and callback reopening progress |
| [23494793](https://github.com/eunomia-bpf/ebpfos/commit/23494793) | 2026-10-10 | WK: expose current compiler failure clusters before stock admission completes |
| [4cf10824](https://github.com/eunomia-bpf/ebpfos/commit/4cf10824) | 2026-10-10 | docs: condense work-reopen-race report and preserve full record |
| [68d2dcff](https://github.com/eunomia-bpf/ebpfos/commit/68d2dcff) | 2026-10-10 | docs: condense work-request-coalescing report and preserve full record |
| [4f2db6a8](https://github.com/eunomia-bpf/ebpfos/commit/4f2db6a8) | 2026-10-10 | docs: separate missed wait wakeups from wait-entry construction |
| [de1dabf5](https://github.com/eunomia-bpf/ebpfos/commit/de1dabf5) | 2026-10-10 | docs: condense wk-active-report report and preserve full record |
| [75cd52e0](https://github.com/eunomia-bpf/ebpfos/commit/75cd52e0) | 2026-10-10 | docs: condense wait-entry-rebind report and preserve full record |
| [8872b90c](https://github.com/eunomia-bpf/ebpfos/commit/8872b90c) | 2026-10-10 | docs: separate executable timing prerequisites from entry frequency |
| [fd77d177](https://github.com/eunomia-bpf/ebpfos/commit/fd77d177) | 2026-10-10 | docs: ground the native tail-call comparison in its paired control |
| [bce656d7](https://github.com/eunomia-bpf/ebpfos/commit/bce656d7) | 2026-10-10 | docs: distinguish completed M2 verdicts from active compilation |

## Changed history and idiom records

All retained blobs were scanned; this table identifies prose changed since
the previous cutoff. The earlier reviews retain the baseline source inventory.

| Changed source | Relevant lessons |
| --- | --- |
| [archive/history/2026-10-10-lessons-review-continuation.md](2026-10-10-lessons-review-continuation.md) | [whole-image-course-correction](../lessons/whole-image-course-correction.md), [transitional-removal](../lessons/transitional-removal.md) |
| [archive/history/2026-10-10-m2-busybox-set-rounds.md](2026-10-10-m2-busybox-set-rounds.md) | [measurement-identity-drift](../lessons/measurement-identity-drift.md), [source-less-admissions](../lessons/source-less-admissions.md), [whole-image-course-correction](../lessons/whole-image-course-correction.md) |
| [archive/history/2026-10-10-proto-wait-entry-rebind-rounds.md](2026-10-10-proto-wait-entry-rebind-rounds.md) | [px1-wait-rebind-wakeup-gap](../lessons/px1-wait-rebind-wakeup-gap.md), [px1-wait-entry-initialization](../lessons/px1-wait-entry-initialization.md) |
| [archive/history/2026-10-10-proto-work-reopen-race-rounds.md](2026-10-10-proto-work-reopen-race-rounds.md) | [px1-work-reopen-empty-check](../lessons/px1-work-reopen-empty-check.md) |
| [archive/history/2026-10-10-proto-work-request-coalescing-rounds.md](2026-10-10-proto-work-request-coalescing-rounds.md) | [px1-work-enqueue-not-request](../lessons/delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request) |
| [archive/history/2026-10-10-v-verifier-rounds.md](2026-10-10-v-verifier-rounds.md) | [nested-table-modular-addresses](../lessons/nested-table-modular-addresses.md), [global-verification-attribution](../lessons/global-verification-attribution.md) |
| [archive/history/2026-10-10-wk-whole-kernel-rounds.md](2026-10-10-wk-whole-kernel-rounds.md) | [global-verification-attribution](../lessons/global-verification-attribution.md), [per-function-compilation](../lessons/per-function-compilation.md), [failure-cause-clustering](../lessons/failure-cause-clustering.md) |
| [archive/history/README.md](README.md) | [whole-image-course-correction](../lessons/whole-image-course-correction.md), [transitional-removal](../lessons/transitional-removal.md) |
| [docs/idioms/constant-tables.md](../idioms/constant-tables.md) | [immutable-table-bounds](../lessons/immutable-table-bounds.md), [nested-table-modular-addresses](../lessons/nested-table-modular-addresses.md) |

## Validation and limits

Validation checks every indexed file's six required sections, dated evidence,
unique index membership, local links/anchors, Git commit references and exact
Git blob paths used as historical citations. Checks passed for all 188
indexed files, 3,106 local links/anchors, 194 Git commit references and 16
exact historical Git paths. One incorrect historical test-directory link was
found and corrected. The index covers every lesson tracked at the frozen source
cutoff. Later committed and uncommitted prototype lessons are outside this
review; other lanes' edits remain untouched.

These checks validate documentation structure and references, not compiler
semantics or safety. Raw paths identify historical evidence; present artifact
availability is not assumed. A probe result is not a whole-image gain,
performance prediction or general proof. Rules stay in AGENTS.md, design.md,
implementation.md or the idiom arguments; this lane adds no product policy.
