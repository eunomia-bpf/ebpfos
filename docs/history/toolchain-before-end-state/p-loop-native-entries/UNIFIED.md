# Unified loop recipe and exit-PHI repair (2026-10-05)

R's driver accepts an optional `lowering.loops` plugin. It runs
`p-loop-iterators,p-loop-steps,verify` after section/machine/MC lifting and
before indirect linking or ABI packing. The actual C++ typed entry and source
root are already present; `EBPFOS_ROUTE_SYMBOL` selects the root. The standard
lowering build script now builds `loops.so`. No Python produces source, IR,
contracts or objects; Python orchestrates LLVM and records results.

Two new orchestration tests compile real C++ typed entries through this
recipe, checking that both iterator and resumable-step kfuncs reach the sole
BPF object. These are compiler diagnostics, not admission results.

## Full pinned compiler comparison

Both arms use R's frozen 20556063 plugins, native ABI dictionary, original
1,031-function cut and matching canonical source/BTF. Each candidate is emitted
once per arm. The final arm adds the loop plugin with the PHI fix below and
the [DIV64 static-slot fix](DIV-SLOT.md). No assembly/ELF repair is used.

| Outcome | R baseline | Final P recipe | Change |
| --- | ---: | ---: | ---: |
| Compiled | 778 | **779** | **+1** |
| Codegen failure | 209 | 208 | -1 |
| Entry failure | 42 | 42 | 0 |
| Lowering failure | 2 | 2 | 0 |
| Stock admitted | Unmeasured | Unmeasured | Unmeasured |
| Composed/running | Unmeasured | Unmeasured | Unmeasured |

The sole outcome change is `cputime_adjust`: codegen failure to compiled,
from the DIV64 slot fix. No baseline object is lost. The loop passes transform
**18 iterator roots** (12 compile, six retain their earlier codegen stops)
and **10 resumable roots** (all compile). All those roots were already in
their respective compiled/codegen classes; loop lowering adds no compiler
count here. Its stock-admission effect awaits the real direct-entry guest.

The resumable roots are `deactivate_super`, `down_read_trylock`, `free_pid`,
`handle_edge_irq`, `legitimize_links`, `set_dumpable`, `terminate_walk`,
`tlb_remove_table_rcu`, `try_release_thread_stack_to_cache` and `wait_for_space`.
Their original native ABI remains validated by I's C++ pass. Resumable
execution requires L1's same-CPU re-entry scope; it cannot run correctly on
an image lacking that service.

Raw final counts and per-root comparison:
`results/p-unified-loops-20261005/fixed/{summary,comparison}.json` and
`build.tsv`. Baseline: `results/r-unified-preserved-20261005/`. Source units
are reused; one P work directory retains the final objects. Large completed
LLVM diagnostic logs are compressed in place as `.log.gz`.

## Observed SSA regression and repair

The first complete loop-enabled arm compiled 776 roots: `folio_batch_move_lru`
and `folios_put_refs` regressed to invalid LLVM modules. `SplitEdge` creates
LCSSA PHIs in the iterator cleanup block. Adding the exhaustion edge requires
an incoming value from that edge too; the compiler now supplies the same
last-iteration value carried by the original latch. The source's exit values
and the proven iterator span remain unchanged. Both actual folio roots emit
objects again in the final full rerun.

The native differential now forces LCSSA and observes a value after the loop:
**4,000 inputs pass**, including input-dependent termination and decreasing
affine state. The paired four-vCPU KVM test also forces LCSSA: the original
million-iteration body rejects at 1,000,001 verifier instructions; lifted child
and parent admit at 72/87, completing **four parent and four nested child
calls**, one entry each, with exact results, memory, CPU, leases and statistics.
This uses the same Linux 7.1.8 image hash as [ITERATORS.md](ITERATORS.md).
These private fixture calls add zero BusyBox substitutions.

Raw native: `results/p-unified-loops-20261005/iterators-lcssa-native.log`;
real KVM: `lcssa-kvm/console.log`; retained original SSA failures:
`11107-4.log`, `11113-4.log`. No verifier rule or budget changed.

## Remaining operation class

LLVM API inspection of the original cuts confirms that another first-failure
class is native caller-state access, not an unparsed x86 template:

| Operation | Sites | Affected roots |
| --- | ---: | ---: |
| `llvm.returnaddress(0)` / SelectionDAG `RETURNADDR` (22) | 14 | 12 |

Raw: `results/p-unified-loops-20261005/returnaddr-residue.tsv`. These need the
original native caller's return address; substituting a BPF frame address or
a constant would change behavior. Remaining section/IRQ/control/TLB asm forms
stay with U/Q. Next: measure these final objects through R's matching
direct-entry guest, and lower native caller-state access through a generic L1
service/KOperation with the correct call context.
