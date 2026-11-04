# Preserve each native call's attributes

The complete **17-function WK ownership cohort retains one original-body
and full-program admission: 1 → 1, newly admitted 0, lost 0**, in a fresh
**34-load paired KVM scope**. All 17 complete ELF files and writer tables
are byte-identical across the pair and to the [preceding CPU-call result](../cpu-storage-calls-20261015/analysis.md).
`mlock_drain_local` retains admission; the other 16 remain rejected.
[Counts](groups.csv), [membership](membership.csv), [all verdicts](verdicts.csv).
This step fixes a compiler contract error, with no new original admission,
execution, closure or BusyBox replacement claim.

The new host counterexample is valid LLVM IR with two calls to the same
native function, one carrying an additional alignment attribute. The old
CPU-call rule chooses one compiled forwarder by native function alone and
copies the first call's attributes into its body. The other call therefore
inherits facts from a different call site. The regression fails on the old
compiler at the exact inner/outer attribute comparison; this is an observed
IR contract mismatch, **not an observed corrupting guest execution**.

The C++ [rule](../../../../tools/componentizer/native_set/cpu_storage_calls.h)
now shares a forwarder only when **both the native target and the complete
LLVM call-site attribute list agree**. Different attributes create separate
compiled forwarders; each retains the attributes of its own source call.
Matching calls still share one body. Original call operands, attributes,
calling convention, native prototype checks and typed CPU-origin selection
stay intact. No loaded-pointer fact, native registration, KOperation, kernel
rule, budget or handwritten annotation is added.

All **22 compiler controls pass**, including the new equal/different-attribute
cases, exact repeat/no-op module identity and the preceding producer, offset,
NULL, map, exceptional-call and KOperation exclusions. The old compiler passes
the equal-attribute control, then fails the distinct-attribute control.
[Controls](controls.csv). The full normal subprogram pass and unchanged load
caller produce all 17 original ELF hashes exactly, not merely equal instruction
counts. Neither candidate nor baseline uses a stale load receipt.

Four additional **load-only** diagnostic programs retain two native calls:
equal attributes share one compiled body in both versions; distinct attributes
use one body before the fix and two afterward. All four full programs admit
in the same scoped KVM run. They modify the original control body and receive
**zero original-body admission credit**. The correction is established by the
host attribute comparisons; successful loading of the old diagnostic program
does not validate its LLVM promises. No original or diagnostic native mutator
is executed. [Sharing controls](sharing.csv).

The frozen compiler starts at `dc828bd92`; only this header differs between
its before/after sources. The group reuses the exact pre-driver typed/ABI
units and source-derived writer tables from the earlier ownership study,
then runs both normal compiler passes and the unchanged driver. Each complete
ELF is hash-checked against the prior measured candidate. LLVM18.1.3,
unchanged L1 image **51a53f1c3344**, ELF-BTF **8390e5cc1ae1**, matching libbpf,
four CPUs /4 GiB, original verifier limits.
[Compiler/image identities](identities.csv).

Compressed raw output is **`results/u-cpu-call-attributes-20261015/`**:
`counterexample.gz`, `controls-after.gz`, both compiler builds and source
snapshots, per-function bitcode and objects, three final `scope-*` guest
serial/command archives, all 38 load receipts and complete verifier logs.
An initial diagnostic selector looked for the encoded BTF name in an LLVM
function definition, stopped before producing the sharing objects, and a
partially launched scope completed 18 original loads before encountering
those missing objects. That attempt is archived separately in
`initial-partial-scope.tar.gz` and is excluded from final counts. Correcting
the host selector yields the complete final 38-load run; no product source
or verifier semantics changed for that setup repair.

The remaining ownership obligations are real producers and lifetimes:
five stored-pointer cases, two callback containers, eight formal/embedded
inputs, and `add_wait_queue`'s later nullable linked-pointer access. In
particular, `perf_event_task_tick` still rejects its loaded context at57.
The two published walk regressions remain V/U source-input and callback
transport work; their stronger trusted-input checks stay. V is working on
those before another provenance class. Latest completed WK totals remain
704 compiled /91 own-body /78 closed, with the newer frozen run pending.
No scoped gain is transferred into that headline.

The older allocator stops remain unchanged and **not rechecked**:
`pcpu_next_md_free_region`, scalar R0 access at **76**;
`pcpu_chunk_refresh_hint`, scalar-only native `pcpu_chunk` pointee at **35**.
Safety annotations +0, cumulative handwritten total1. No whole-image batch.
After evidence commit `7b3b98f70` reached `origin/main`, the archives and
all34 archived original ELF hashes were checked and the sole U build was
deleted: **90668393 bytes** retired. Raw evidence stays compressed.
[Retirement record](retirement.csv).
