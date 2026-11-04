# Check existing non-NULL obligations before pointer stores and atomics

**Scheduler232/827 linked (+1),274 bindings together.** Core90/331,
fair24/87, rt5/42, deadline17/76. New entry: `set_cpus_allowed_common`.
[Every file](files.csv), [all827 functions](functions.csv). No file is complete.
Raw evidence: `results/sch-nonnull-transport-20261016-01/`.

Core's affinity update loads a nullable `cpumask` pointer and publishes it into
`task_struct.cpus_ptr`, whose existing image contract requires non-NULL.
The old compiler checked the destination but missed the stored value. Normal
preparation with only the old NULL pass substituted still refuses:
`pointer store: nullable value for nonnull field`. The new pass checks that
same SSA value before publication; the verifier then admits the actual body.
A two-snapshot old/new replay reproduces rejection followed by linking in both
normal and injected-failure KVM arms. [Before/after](before-after.csv),
[controlled arms](controlled-arms.csv). Repeated versions share verifier-log
filenames, so a separate old-only boot retains the old raw diagnostic. That
boot exits1 with zero eligible entries and one controller error; it receives
no workload or execution credit.

The generic C++ change identifies complete pointer cells from the matching
image's existing non-null tags and stock read-side schemas. It reconciles the
actual constant address and typed root with the access description; ambiguous
unions, partial cells, unknown roots and stale descriptions grant nothing.
The same pass now checks mandatory atomic/locked memory operands identified
by the existing instruction decoders. Fault-recovering memory operations keep
their source failure paths. These checks grant no pointer type, trust, lifetime,
field write authority or read promotion. Literal NULL conflicting with a store
or call contract retains the source operation and refusal, rather than becoming
an always-trapping substitute. No kernel, verifier, budget or export changes.

Twenty field controls pass both contract lookup and the full NULL pass. They
cover nullable versus required fields, schema/pointee mismatch, fixed arrays,
unions, bitfields, stale metadata, unknown roots, partial/atomic stores, an
existing source check and an optimizer-only annotation. The deliberately NULL
store remains in the output. All16 existing NULL controls pass. Both full-pass
suites add zero checks on repetition. [Field controls](field-controls.csv),
[counts](control-counts.csv). Two initial fixture attempts retained actual
pointer-size/descriptor refusals before corrected inputs passed;
[diagnostics](diagnostics.csv). Rebuilding after a comment edit reproduces the
identical tested plugin bytes.

A scoped diagnostic scan of410 retained emitted modules succeeds throughout.
Eleven root bodies receive new checks: four refused scheduler entries and seven
residents. Forty-six modules change including synthetic load drivers/helpers.
[Scan](scan.csv). This is a compiler scan, not a fresh admission claim. All273
existing bindings keep their tested artifacts; the four new candidates are
prepared from original typed source through the normal pipeline, without an
already-generated driver. Only the core affinity function newly links.

P/SC/RT: `sched_put_rd` now passes its atomic check and reaches
`call_rcu`'s actual function-pointer requirement. `__wake_up_pollfree` retains
the native wake routine's opaque key argument. U/V: `destroy_sched_domain`
receives map storage where its typed global requires a kernel object in the
load test; its later body is unproved. [Arrivals](arrivals.csv). Earlier core,
fair, RT and deadline refusals retain the
[preceding handoff](../../../archive/experiments/sch-file-link/provider-abi-20261016/analysis.md); no class authority or
callback binding is fabricated.

Two final owned four-CPU/2GB KVM boots admit/link/restore274, preserving all273
residents, with zero cold-link/controller errors. The positive workload passes;
injected workload failure restores274 as intended. All4144 entry-byte
observations match. [Arms](arms.csv), [bytes](entry-bytes.csv). The separate
native oracle remains `results/sch-native-link-20261016-01/baseline-kvm/native/`.
Execution retains Linux7.1.8 build6, LLVM18.1.3/BPFv4 and the unchanged historical
2048-subprogram cap. No whole-image batch was run. Individual execution hits,
Linux return/state equivalence and costs remain unmeasured.

Compilation columns reuse WK's committed
[807/827 census](../../../archive/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/sched-compile/analysis.md),
not new SCH experiments. The function CSV marks this step's host/guest scope.
The274-function `current-functions.json.gz` handoff uses stable artifact triples;
the new one is under `artifacts/set_cpus_allowed_common/`. Three archives retain
the frozen compiler/binaries, source inputs/intermediates and orchestration.
[Archives](archives.csv). The producer image and prior artifacts remain at their
cited stable paths. After feature commit `344981c98` was pushed, all three archives passed
readback and the owned build tree was removed. All822 artifact paths remain
for274 functions; zero SCH build trees remain. [Retirement](retirement.csv).
Borrowed artifacts remain in place; no reclaimed-byte claim is made.
