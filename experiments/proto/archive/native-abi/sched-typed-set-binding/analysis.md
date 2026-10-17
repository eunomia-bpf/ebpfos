# Typed storage exposes the next complete-object obligation

Raw evidence: `results/proto-sched-typed-set-binding-20261015-01/`, with three
real four-vCPU/2-GiB KVM load guests, `04-load`, `06-load`, `10-load`.
All finish without a kernel fault; actual clocksource is `tsc` before and
after. No target body executes. This is admission feedback for continuing the
set-wide switch, not a new performance comparison or replacement count.

## Source and build

The source set is the exact retained 135-member WK `093420Z/sched` selection,
not a union with later admissions. Input units and names are borrowed in place
from `.build/rt-scheduler-component-20261015-01/{units,entries}`; the preceding
prototype's `whole-cohort.csv` identifies every member. The new `members.csv`
records only the final independent-check prefix. Entries not marked completed
include the first failure and later unchecked bodies, not 22 demonstrated
body failures. No member is removed to obtain a successful subset.

U's image is borrowed at
`.build/u-scheduler-image-storage-20261015/image/`:

- bzImage SHA256 `2ce9c4a2248f673f11f0e8f1f6ea1b131f481d064b09faf52c2714591de4ac4d`;
- vmlinux SHA256 `b81f9c58e26f90035151af4f75fb0d5385c3e403e49e8a55709923bb0badf767`;
- guest Linux7.1.8, build#6 SMP PREEMPT, Clang/LLD18.1.3.

This is U's registered image, not the previous prototype's RT image or its
separate scalar timing image. It includes the project's documented typed
memory/global-function checks; it is not pristine upstream Linux. Semantics
and verifier limits are unchanged by this prototype. The canonical IR, BTF
and images are never copied. Small selected derived units are reused.

The compiler uses LLVM18.1.3 and the libbpf C API. C++ performs every IR/BTF
transformation. Python orchestrates commands and extracts reports. The exact
shared-checkout compiler source, including concurrent changes, is frozen in
`compiler-source.tar.gz` and `attempts/08-fields-refresh/compiler-source.tar.gz`;
source diffs and tool build commands are retained. These are source snapshots,
not claims that every consumed change belonged to a clean named commit.
U's published changes `02e3cac51`, `55500676d` and `243a38327` supply the typed
image/source-write path. RT's current caller builder supplies the complete
linked entry and reusable actual object inputs. This run also consumes the
concurrent writer-typedef change; no product file is included in this commit.

## Exact build shape

For each of the135 retained lowered units, run the normal
`ebpfos-native-kernel-globals,globaldce,verify` passes with
`EBPFOS_TYPE_BTF` pointing to U's vmlinux. All135 logs report typed storage
enabled. `storage.csv` retains the62 actual bindings across units; repeated
references to one symbol are not separate allocations. Link with LLVM, then
construct load-only callers against this same BTF. The builder emits one
`__wk_load_component` entry containing calls to every selected member, retaining
void calls with `optnone`. It does not inline the Linux bodies.

`link.cpp` retains that already-combined entry, confirms135 member calls and
relocates79 uses of five already registered operations by compiler binding
name. Old → actual-image IDs are: atomic32 33059→34370, CPU-add64
33154→34465, CPU-read32 33177→34488, CPU-read64 33178→34489, terminal
33266→34577. Descriptor recipe/offset bits and existing proof instructions
are retained; unsupported encodings refuse. These are symbol relocations,
not new operations or hidden bytecode structure.

The final object contains153 function definitions:135 selected bodies,
17 support bodies and the reachability entry. `inspect.cpp` describes actual
IR allocations/arguments without changing them. It finds36 `.ksyms`
declarations and zero private mutable source definitions. Private `__wk_*`
measurement-input storage remains distinct from source storage. In particular:

```c
rq = bpf_this_cpu_ptr(&runqueues);  /* existing helper154 */
calc_global_load_tick(rq);
/* another generated caller obtains its own current-CPU pointer */
update_rq_avg_idle(rq);
```

`runqueue-arguments.csv` preserves those actual LLVM producers. This replaces
the old byte-map arguments; it does not cast a map or assign type to pointer
bits. The verifier proceeds beyond caller validation into independent body
checks. Admission alone would still not make arbitrary measurement inputs
safe execution contexts for scheduler initialization or mutation.

## Three checks of the same bytecode

All three guest copies have object SHA256
`65d21d04faabc8f8c94efb96bcfbb7917b7b25d777d9f56b0b7856e3edf16307`,
3,476 slots. Actual guest writer tables are retained beside each attempt.
The loader process exits0 after recording a failed load; the actual BPF
return is **-EACCES**, never a successful admission. Logs are complete.

1. `04-load`: rediscovery after physical ABI lowering produces66 writer rows.
   The complete caller no longer fails on a runqueue map. Two global bodies
   complete; `__init_swait_queue_head` rejects its offset0/four-byte write for
   missing authority,1,082 processed. Rediscovery cannot recover every source
   write from the native prototype with unused formals removed.
2. `06-load`: retain RT's existing59 source rows from
   `results/rt-scheduler-component-20261015-01/joined-fields.tsv.gz`.
   `authority.cpp` joins both BTFs in memory and uses the existing complete
   `sameGraph` comparison: names, layouts, qualifiers, pointer targets and
   declaration annotations must agree. It translates14 type IDs uniquely and
   checks retained write extents; no permission is inferred from layout alone.
   Union with rediscovered rows gives74. Seventy global checks complete,
   including67 selected bodies. `calc_global_load_tick` then rejects its
   atomic-global write,2,002 processed: metadata names stripped record228,
   but the real `calc_load_tasks` VAR retains typedef33715, `atomic_long_t`.
3. `10-load`: the current writer compiler separates its stripped layout root
   from the exact native VAR type used in pre-load writer declarations.
   The sole table difference is replacing that function's `(228,0,8)` row
   with `(33715,0,8)`; `writer-delta.csv` records it. No BPF instruction changes.
   The final prefix completes127 independent global checks,113 selected and
   14 support, before `set_sched_topology` rejects at instruction3133:

```text
R1=untrusted_ptr_sched_domain_topology_level
3131: r2 = ... ; ptr___btf_global_storage_4155
3133: *(u64 *)(r2 +0) = r1
pointer store: stored value is untrusted or expired
processed 13243 insns (limit 1000000)
```

The destination is now the actual `sched_domain_topology` pointer cell.
Its write authority is present. The stored argument's provenance/lifetime
remains insufficient. This is a different safety obligation from the old
private-map caller or omitted writer row. A NULL check cannot supply it, and
renaming the argument or treating pointer bits as an integer would not fix it.
No whole-object admission or publication follows from the113 completed checks.

## Failures retained and handoff scope

`01-build` finishes typed binding and caller generation but the older prototype
linker expects135 separate entry names. The current builder already emits one
entry. `02-finalize` then fails host compilation of the read-only inspector
because its Module include is missing. `03-finalize` fixes those preparation
errors and emits the tested object. An initial report extraction assumed all
binding rows shared one schema; CPU rows have additional fields. The corrected
extract uses the union of columns. These are host failures, not verifier
verdicts or executions. Their diagnosis and original commands are retained.

The concurrent RT report `experiments/rt-live/component-analysis.md` reaches
the same final class through its own image preparation. That report appeared
while this focused rebuild was running. The results agree; do not count the
agreement as a second replacement gain or repeat the same question again.

RT receives the complete-object build and actual next refusal in `handoff.md`.
U receives the retained-source/nominal-VAR writer requirement; V receives the
stored-value producer obligation. Set-wide publication remains blocked by
ordinary admission. The earlier63-body direct-binding/timing demonstration
remains its own scope; it is not upgraded to135. No new native comparison,
call-cost ranking, quiescent-point execution or real-entry coverage is claimed.
