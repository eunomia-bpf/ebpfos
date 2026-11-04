# Checked native calls on CPU storage

WK's largest completed U group, **17 ownership failures**, has **0 → 1
own-body/full-program admissions: newly admitted 1, lost 0**, in a complete
**34-load paired KVM scope**. `mlock_drain_local` now admits, with its actual
per-CPU storage producer and native consumers. `perf_event_task_tick` clears
its first native call and rejects the later loaded pointer at instruction
**57**, `R1 must be referenced or trusted`. Sixteen group members remain
unadmitted. [Group counts](groups.csv), [membership](membership.csv),
[all verdicts](verdicts.csv). These are scoped admissions, with no original
mutator execution or BusyBox replacement/closure claim.

The stock `bpf_this_cpu_ptr` helper supplies the actual original-layout CPU
object with its BTF type. The direct native call nevertheless refuses its
ordinary typed pointer. The compiler now expresses the native input
requirement through a separately checked compiled global function. Its caller
must supply the exact BTF record/member under the existing `arg:trusted`
contract; its unchanged native call is checked independently. Both sides
remain verifier obligations. No compiled function is registered as a native
function, and no cast, map substitute, native entry, KOperation, kernel rule
or verifier budget is added.

The C++ [rule](../../../../tools/componentizer/native_set/cpu_storage_calls.h)
selects only direct `bpf_this_cpu_ptr` results from the existing external,
typed CPU-area binding, through checked constant nonnegative byte offsets.
**Every pointer argument** must have this origin. It validates the actual
registered native name, FUNC/prototype, physical signature and calling
convention. Only ordinary complete structure pointers and scalar arguments
participate; optional/size/context/reference/RCU contracts, qualified outer
pointers, pointer returns, exceptional calls and KOperations stay excluded.
The native call retains the original attributes, operands and metadata.
Loaded pointers, incoming formals, arbitrary integers and maps receive no
trust or lifetime fact. Native parameter requirements remain on every caller;
this is no inference that mutable fields hold live pointers.

The normal final compiler pass runs the rule after pointer predicates and
before code generation. It selects exactly two calls in this group. The
`perf_event_task_tick` call on the direct CPU record clears; its subsequent
call uses a pointer loaded from storage and is deliberately unchanged.
`irq_exit_rcu` and `invoke_rcu_core` likewise still need the lifetime of their
loaded task pointers. The remaining formal/callback producers and mutable
links retain their existing failures. V retains these pointer-provenance
classes; this step only connects directly produced typed CPU storage to the
existing checked call interface.

The compiler snapshot is `86811a295` plus this rule, with its complete relative
header layout frozen before builds. The complete group reuses the previous [final prepared units](../native-forwarding-20261015/analysis.md),
including the ABI pass, native IDs and real retained support bodies. Each
baseline ELF is hash-checked against that pushed study. The final candidate
runs the **normal WK subprogram pass before the unchanged load-caller driver**,
not the diagnostic adapter. Its instruction bytes match the adapter for all
17 functions. A final debug-allocation refinement reproduces all 17 measured
candidate ELFs byte for byte. [Integration checks](integration.csv).

Only two original ELF files change; the other fifteen remain byte-identical.
For each candidate a diagnostic inverse replaces only the newly introduced
single-call global boundary with its original native target. LLVM then finds
**zero original instruction differences in all 17 units**; the inverse never
feeds code generation or a guest. All writer tables are identical across the
pair, and no storage write is added. [Operation checks](operations.csv).

**20 host selector controls** cover the direct producer, repeated/no-op module
identity, loaded/formal/selected pointers, maps, NULL/scalars, variable,
negative and overflowing offsets, the wrong helper, missing/mismatched
bindings, exceptional calls, KOperation markers and name collisions. Existing
memory-call requirements pass seven controls; the scalar-argument extension
suite retains masks, call-site extensions, native ABI and idempotence.
The standalone CLI build links its new BTF dependency and reproduces the
measured `mlock_drain_local` ELF byte for byte. [Controls](controls.csv). These host checks are diagnostics, not execution
proofs.

Five modified callers using the final normal-pipeline body substitute **NULL,
a nonzero scalar, map storage, an interior address and the wrong CPU record**.
All reject at the checked global boundary before execution
([invalid callers](invalid-callers.csv)). No admitted original mutator is
executed, and no behavioral differential is claimed for this step. The
instruction-preserving comparison and real caller/native checks have their
stated scopes.

Raw output is retained under **`results/u-cpu-storage-calls-20261015/`**:
final `scope-*-serial.log.gz`, load receipts and complete verifier logs,
`invalid-*`, compiler commands, original/candidate bitcode, comparison logs,
and compressed frozen compiler/study/derived artifacts. The earlier adapter
scope and invalid callers are retained separately; final counts use the
normal pipeline. LLVM **18.1.3**; unchanged L1 image **`51a53f1c3344`**, ELF-BTF
**`8390e5cc1ae1`** and matching libbpf; scope guests four CPUs /4 GiB, invalid
caller guest four CPUs /1 GiB. [Artifact identities](identities.csv).

Regression review still has two published walk losses,
`legitimize_links`/`terminate_walk`, at the generated step's trusted
`nameidata` input. The stronger check stays; their real source-typed producers
and callback transport are V/U work, not supplied here. WK `003254Z` remains
pending on frozen inputs, and the latest completed BusyBox headline remains
704 compiled /91 own-body /78 closed; no headline gain is inferred.

The two older allocator stops are unchanged and **not rechecked**:
`pcpu_next_md_free_region` has scalar R0 access at instruction **76**;
`pcpu_chunk_refresh_hint` has a scalar-only native `pcpu_chunk` pointee at
**35**. The current open-boundary storage group takes priority. Handwritten
safety annotations **+0, total 1**; test-only safety annotations +0. No
whole-image batch was run. After evidence commit `a72d0fe95` reached `origin/main`, all compressed
archives were hash-checked and the sole U build was deleted: **89,799,917
bytes** retired. Raw evidence stays. [Retirement record](retirement.csv).
