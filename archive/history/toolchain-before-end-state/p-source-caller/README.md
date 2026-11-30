# Source caller observations through bounded entries (2026-10-05)

## Change

LLVM `returnaddress(0)` in a selected native root now observes that root's
original caller through a generic L1 invocation query. It is an address
observation, not pointer authority. Native bindings capture the original PC,
retain it through same-CPU bounded re-entry and nested scopes, and use a
musttail native fallback to preserve it when unbound or faulted.

The C++ lifter guards the source body before its effects. Missing legacy
caller context faults instead of inventing a BPF frame or zero. Only the
selected root is supported: helpers, ordinary callers, recursion and deeper
frames retain their unsupported intrinsic. The implementation is private and
uses the existing entry-only composition contract; a static caller cannot
reuse another root's invocation PC.

The loop pass keeps fixed prelude allocas in the actual checkpoint entry,
preventing inlining from creating dynamic stack allocation. Initializers and
source effects remain first-entry-only; live borrowed storage is still
excluded. Native binding physical calls drop source progress/effect promises:
a bounded step may return even for a logical source that never returns.

Kernel commit **6b53d9253** was pushed first. Native bindings must be rebuilt
from the updated runtime BTF: the opaque invocation scope now includes caller
state and the new entry service. Old images do not supply this query.

## Main measurement

The paired matching-source **d93da09c4**, LLVM **18.1.3**, C++ recipe
**bf607796** cut cohort has **1,028 executed functions**. Full compilation and
matching-image stock KVM reload remain **147 compiled / 12 admitted**:
**compiled +0, admitted +0**. Composed/exercised counts are **unmeasured**;
the load diagnostic installs zero bindings and does not establish composed
execution. The caller-PC roots stop earlier at extraction in this cut. Of
147 objects, 146 are byte-identical; the other has identical disassembled
instructions/relocations. The full reload tests its metadata too.

Raw: `results/p-source-caller-20261005/current/{cohort,load}/`,
`current/comparison.json`. The paired matching-source baseline is M2's
`results/m2-fresh-d93-bf607-20261005/`.

M2 has since pinned **6566d5b6e**, a **1,020-function** cohort still lacking
a fresh matching-source round. Its latest completed c58/I composed result is
**10/1,016**, 637 compiled calls, zero fallbacks; that run predates this change
and is not a measured effect of it. See `experiments/m2-busybox-set/STATUS.md`
and `results/m2-repin-6566-20261005/i-composed/report/`. Old objects are not
composed across descriptor-ID drift.

## Older independent-cut diagnostic

The de109 matching-source 1,015-root recipe rises **780 to 787 compiled
(+7)**. A full rebuild was followed by a final 12-root overlay with the
entry-only metadata; the combined manifest is `final-build.tsv`. All twelve
clear ISD::RETURNADDR (LLVM backend opcode 22, not an X86 MC opcode).

| Root | Final compilation |
| --- | --- |
| __resched_curr | built |
| __smp_call_single_queue | built |
| add_interrupt_randomness | built |
| kfree | built |
| kick_process | built |
| kmem_cache_free | built |
| memdup_user | built |
| __kvmalloc_node_noprof | too many arguments to __do_trace_kmalloc |
| kstrdup | unsupported memcpy |
| uprobe_copy_process | unsupported memcpy |
| sched_balance_rq | dynamic stack allocation |
| vfs_parse_fs_qstr | dynamic stack allocation |

775 prior objects are byte-identical; five differ. Stock admission is checked
against the old de109 image separately; it cannot resolve the newly added
caller service. Stock matching-image admission remains **7 to 7 (+0)**. All prior admission
outcomes remain unchanged. The seven new objects fail BTF resolution: two
first miss the caller query; five first miss tracepoint/CPU-mask globals.
The older image also lacks the caller service needed by all seven. No older-cut compilation gain is assigned to the current
cohort or claimed as a BusyBox substitution.

Raw: `results/p-source-caller-20261005/{cohort,final-overlay,de109-load}/`,
`de109-comparison.json`. Completed large LLVM logs are compressed intact;
objects and images remain outside results.

## Execution and regressions

- **100,000 full-width native comparisons** use the same original call
  instruction for the reference and compiler-produced binding. Tests also
  exercise 100 unbound fallbacks, missing context before source effects,
  three-entry re-entry, nested restoration, LLVM verification and BPF emission.
- **Seven native binding regressions** pass, including a logical noreturn
  source whose first two physical steps return before a test escape.
- **11,000 loop native comparisons** pass.
- A real **four-vCPU KVM** guest compiles the same source through actual C++
  typed/published entry producers, caller lowering and bounded steps, without
  changing its public ABI or choosing a diagnostic raw-tracepoint section.
  Stock verification processes **589 instructions**. A **24-byte checkpoint**
  limits each physical entry to **64 iterations**. **10,000 calls** on four
  CPUs match the native source's low-32-bit caller observation and complete
  loop result, with **zero fallbacks**, drained active invocations and one
  lease per logical call. Full-width caller comparisons are the native test.

Final fixture image SHA-256:
`5f2b208461b55636abc4a96eaf4aa85dc183de89fdb7de25b971383cef24acdd`.
Kernel HEAD **a306306fe**; recorded config, head, working diff and guest/QEMU
exit status are in `results/p-source-caller-20261005/kvm/`. Guest runner and
QEMU both exit zero. This proves the fixture's execution, not BusyBox
composition.

Reproduce with compiler plugins under `.build/p-source-caller/compiler/`:

```sh
python3 tools/componentizer/plan/test_source_caller.py
ROUTE_PLUGIN_DIR=.build/p-source-caller/compiler python3 tools/componentizer/function_route/test_route_binding.py
python3 archive/history/retired-experiments/p-planner/source-caller/run-kvm.py .build/p-loop-kernel results/p-source-caller-recheck/
```

## Remaining x86 residue

The prior de109 MC diagnostic inventory remains in
[`../x86-tied-move.md`](../x86-tied-move.md#diagnosed-residue): CLI 38 sites /
34 roots; STI 41 / 32; RDFSBASE64, LDMXCSR, FNINIT, STAC and LFENCE each 1 / 1;
CLAC 2 / 1. Those are diagnostic sites, not whole-tree counts. IRQ/control
instructions stay Q's, section and user-access conventions stay U/Q's.
The current d93 first failures include two section-wrapped shifts, fixed
CX/RSP/AX constraints and architectural state. Their compiler diagnostics do
not establish new MC identities or justify relabelling numeric opcode IDs.

Next: consume R's next actual native-binding round with updated runtime BTF;
then rank P's remaining compiler and verifier failures by exercised roots.
