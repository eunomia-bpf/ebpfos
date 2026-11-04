# Scheduler native-call preflight, 2026-10-15

**Functions active together: 0.** The complete 135-original object that
[loads in syscall context](reemit-analysis.md) does not yet load in the
non-sleepable context needed by native scheduler callers. In four-CPU KVM,
the unchanged object fails at zero processed instructions because existing
terminal UD2 is not registered for that context. This is a context/registration
failure, not a source differential failure. No function is switched or timed.

Raw evidence: `results/rt-scheduler-switch-20261015-05/`, particularly
`context-kvm-01/preflight/`. The actual guest clock remains `tsc` before and
after loading. The native image is the previous matched image, SHA-256
`1e7b550a4476b75d38c22a97a600f6c6182c818b8647bcab0eae54693f945e96`.
The component remains SHA-256
`c88914d1ef381b3154c3c9dc25e90c2b617942f0887058c8e861e24576fbd264`,
with its complete 842-row source-write declaration table. Root execution is
never requested. All instruction/state budgets remain unchanged.

[Every ABI verdict](../../archive/experiments/rt-live/native-context-data/abi.csv),
[typed cell candidates](../../archive/experiments/rt-live/native-context-data/cells.csv),
[KVM failures](../../archive/experiments/rt-live/native-context-data/loads.csv) and
[counts](../../archive/experiments/rt-live/native-context-data/counts.csv) are extracted by
`native_context_extract.py --raw results/rt-scheduler-switch-20261015-05
--out archive/experiments/rt-live/native-context-data`.

## Binding preparation

`entry_abi.cpp` audits the retained LLVM definitions against native BTF and
their original logical C declarations. It changes no code, formals or metadata.
120 entries have compatible register ABIs. Ten need register/packet lowering,
three have incompatible logical argument layouts, and two lack a unique
source/native BTF entry. An unused pointer formal erased to a scalar word
acquires no pointer capability; used pointer inputs and pointer results retain
pointer formals. Aggregate and excess used arguments refuse. These are host
ABI checks, not evidence that the functions ran or that their contexts are safe.

`call_cells.cpp` discovers read-only native BTF variables and their typed
function-pointer leaves directly from ELF storage. Exact cell/native prototype
matching produces 20 candidates: 18 scheduler-class callbacks and two syscall
table cells. Linux's linked ELF marks its `.rodata` writable; runtime linker
boundaries establish protection, so ELF's writable flag is not a sufficient
classifier. This scanner only reads ELF bytes. A binding substrate must validate
actual runtime bounds, cell contents, compiled prototypes and program lifetime.

Existing native callback calls can reach a resolved JIT body without an adapter,
lookup, ticket or counter added to each call. Publishing typed cells alone does
not redirect direct function calls or copied callback aliases. In particular,
a syscall-table candidate does not establish that the architecture's dispatcher
uses that cell. Count bindings and actual executions separately.

## Withdrawn ABI rewrite

An earlier diagnostic changed erased formals to logical pointer formals and
replaced their physical debug descriptions. KVM rejected the constructor
`__init_swait_queue_head`: its caller supplied map storage where the changed
formal required a typed kernel object, after 13 processed instructions. That
rewrite lost an existing checked input contract. It has been withdrawn; its
artifacts and raw rejection remain under `abi-kvm-01/` and `native-abi*`.
The current audit is read-only. No result from that modified object is promoted
to admission or execution evidence.

The next step is to retain the existing instruction proofs while allowing their
component use in the native replacement context, then recheck the whole object.
Set-wide publication still needs one CPU quiescence point and one inverse
journal. The available image uses the guessing unwinder; stopping CPUs does not
prove all suspended old frames or copied callbacks have drained. Published code
must retain references while such aliases remain. Physical retirement remains
open. Kernel binding and context-filter drafts are not verified by this report.

PX2 separately [measured 63 scalar globals](../../archive/experiments/proto/archive/performance/sched-linked-body-cost/analysis.md)
from this exact full object. Those diagnostic callers establish body costs,
not real Linux entry execution or BusyBox call-path costs. This report adds no
per-call timing claim and does not mix those measurements with native-context
load failures.
