# Scheduler publication contracts, 2026-10-15

**Functions active together: 0.** The complete 135-original scheduler object
now checks 132 original bodies and 14 support bodies before its next refusal,
up from 113 originals in the [previous step](component-analysis.md).
The pointer publisher's missing checked input is repaired generically. The
next missing array write declarations are also emitted, but the complete
842-record table hits the existing L1 one-page metadata transport limit
before instruction verification. No partial set is activated.

Raw evidence is `results/rt-scheduler-publication-20261015-02/`.
[Counts](../../archive/experiments/rt-live/publication-data/counts.csv), [attempts](../../archive/experiments/rt-live/publication-data/attempts.csv),
[every source function](../../archive/experiments/rt-live/publication-data/functions.csv),
[actual write declarations](../../archive/experiments/rt-live/publication-data/write-authority.csv) and
[caller controls](../../archive/experiments/rt-live/publication-data/caller-controls.csv) are committed.
Regenerate with `publication_extract.py --raw
results/rt-scheduler-publication-20261015-02 --baseline
results/rt-scheduler-component-20261015-01 --out
archive/experiments/rt-live/publication-data`.

## A checked publication input

An ordinary pointer input stored directly into a matching real native pointer
cell requires a trusted-or-NULL compiled interface. The common C++ BTF argument
classifier now recognizes that source effect. It requires the exact source
argument, whole-pointer width, matching native pointee, unique persistent VAR
and a fixed field address. Loaded pointers, interior/arithmetic addresses,
qualified pointers, unrelated fields and other argument contracts remain
excluded. The actual store still checks destination authority, pointee,
nullability, address space and modeled lifetime.

The explicit metadata-only `ebpfos-btf-publication-arguments` stage also
handles retained units with the old ordinary `arg:untrusted` profile. It
strengthens that **compiled** interface and rechecks every BPF caller; it
does not turn a caller's untrusted value into a trusted pointer. The ordinary
type pass preserves existing explicit profiles, alongside V's new inferred
reader marker from `08559f17c`. The linked-framework stage adds a restriction
when publishing through native storage. Native-entry callers have not been
proved compatible with this stronger interface merely by loading it.

The same framework stage processes the entire selected library, without
function names or per-function configuration. This cohort changes one input,
`set_sched_topology`'s pointer argument. Its unchanged body passes the actual
global-store check in `kvm-01`; the complete object reaches `wait_bit_init`
and rejects missing field authority at 13,724 processed instructions.
The source set remains WK's exact retained `093420Z/sched` 135, with 17 existing
support bodies. No later admissions or failed-member substitutions are mixed in.

Two load-only KVM controls use the unchanged extracted publisher:

* A trusted/nullable global caller loads successfully, 13 processed
  instructions. Neither the diagnostic entry nor publisher executes.
* A caller with a valid untrusted/non-NULL input interface receives an actual
  native pointer under a source NULL check. The outer call validates, but its
  independent body rejects the inner call into the trusted publisher:
  `R1 type=untrusted_ptr_ expected=ptr_, trusted_ptr_, rcu_ptr_`, 10 processed
  instructions. This checks the intended caller boundary, not an invalid
  outer prototype or NULL actual.

The initial control objects retained `.init.text` and failed ELF opening;
normalizing diagnostic placement corrects that host setup. An intermediate
untrusted/nullable control is rejected for that unsupported tag combination
at the outer call and does not establish the intended inner-call result.
Those raw attempts remain separate from the corrected control.

## Complete array destinations, unchanged value facts

LLVM expresses the initializer's stores as an element-typed first GEP on
`bit_wait_table`, whose real storage shape is `{ [256 x wait_queue_head] }`.
The old exporter recognized an explicit array-address GEP but missed this
equivalent source shape. C++ now recovers the explicit array from the native
VAR's complete matching LLVM storage description, through embedded records
only, and matches its full native array extent. A pointer/element size alone
does not establish an array.

This enumerates possible destinations; it does not bound or rewrite the
index. The original BPF bounds, stored pointer types and lifetime checks
remain. All 768 source writes are described: three spans in each of 256
elements. There are no lost earlier rows. Scalar facts, site diagnostics,
pointer-writer facts and nullability output compare byte-for-byte unchanged.
The source array controls have four positive and nine excluded shapes.

`kvm-02` supplies all 842 unique declarations to the same object. It returns
`E2BIG` before instruction verification. The current kernel's
`bpf_prog_load` rejects `ebpfos_field_access_cnt > PAGE_SIZE /
sizeof(struct bpf_ebpfos_field_access)`; this guest uses a 4-KiB page and
16-byte records, hence 256 records. The existing `kvmemdup_bpfptr` path is not
reached. This is the complete table's transport refusal, not 842 admitted
writes or a new proof failure in the initializer. The remaining three
original bodies are not established by this attempt.

The cap and instruction/state limits are unchanged. No table truncation,
permission union between functions, private global map, verifier bypass,
bytecode rewrite, extra KOperation or native fallback is used. The next
whole-set load needs a representation/transport that retains every exact
source write under the approved memory model; the current one-page interface
cannot carry this component. Set-wide binding/rollback remains unexecuted.

## Validation and retained inputs

The 152 library bodies compare unchanged after contract and ELF preparation.
Their `.text` section is byte-identical, 21,376 bytes. The load-only root's
7,128-byte `syscall` section changes its input construction to satisfy the
stricter interface; it is never the real call path and is never executed.
The full object still has 3,476 BPF slots. There is no source-call overhead
measurement from these facts.

Ten publication controls check three stricter inputs and seven exclusions,
idempotence and unchanged executable sections. The existing object-contract
suite passes 37 controls. Compiler-produced annotation tuples initially hit
LLVM's typed-array assertion; raw `MDOperand` validation fixes it. Two initial
array-control builds fail on C++ type deduction and a one-element LLVM
constructor overload; the corrected 13-case control passes. These failures
are retained, not counted as verifier failures.

The initial compiler/header snapshot is committed `c80835910` plus the owned
changes. After V's overlapping header change lands, the complete compiler
closure is rebuilt from committed `1bf653682` plus the owned changes.
`current-preparation` produces a byte-identical final BPF object and identical
842-row table; both host suites pass again. This preserves V's committed
changes without mixing archived and live headers. The storage lowering,
135 original units, load-only input builder, field authority loader and native
image are reused from the previous checked archives. New binaries, source
closures, generated objects and commands are retained before build retirement.

All guests use four KVM vCPUs and 2 GiB, read back `tsc` before/after and have
no kernel fault. A fresh separate native BusyBox workload exits 0 on that
same image and clock. The compiled component is refused, so there is no
compiled workload differential, per-function median/tail or real-entry
execution count. Zero differential failures observed means zero trials here,
not successful comparisons. One owned build tree is retired after the step
is pushed; raw evidence and its checked dependency archives remain.
