# Full RCU barriers and ordered counters, 2026-10-07

The compiler now lowers the full barriers used by the smaller SRCU read-side
pair. Its complete original two-body group still stops at **two GS-relative
counter increments**; it has no scheduler or hidden assembly callees.
The requested read-side pilot is not completed.

The same lowering admits the complete original `rcu_segcblist_init` and
`rcu_segcblist_add_len` group with both source exports retained as named
subprograms. **2,048 paired returns and forty-word states have zero
differences** in separate four-vCPU native and eBPF KVM guests. The exact
object also passes canonical stock admission and the unchanged source/body/
execution join. This adds two confirmed configured-source functions and
2,048 confirmed pairs: **V totals 25 accepted/running, eight traced, 44,096
paired cases**. Neither function is in the canonical BusyBox trace.
This is an ordered scalar-field and source-constructor result, not an RCU
read-side, callback execution, grace-period or reclamation result.

## Compiler lowering

`tools/componentizer/idioms/hardware_fences.cpp` supplies two generic passes.
`ebpfos-hardware-fences` uses LLVM MC opcodes and operands, together with the
LLVM constraints, to recognize a full x86 `mfence` or Linux's
`lock addl $0,-4(%rsp)` scratch-stack barrier. The latter changes no bits
and returns no flags or address. Both become system-scope sequentially
consistent LLVM fences. Register outputs, unknown clobbers, extra
instructions, different accesses and nonzero adds remain original assembly.
In particular, `lfence` and `sfence` are not treated as full barriers;
`lfence`'s execution/speculation semantics are not supplied by an exchange.

LLVM 18.1.3's BPF backend cannot select a plain LLVM fence. After all IR
optimization, `ebpfos-bpf-fences` implements each system SC fence with one
sequentially consistent exchange of zero into an initialized, aligned,
uncaptured four-byte stack word. Empty memory-clobber assembly on both sides
preserves the compiler ordering through instruction selection. The scratch
word is private compiler storage; it grants no authority over another field.
The stock verifier checks its initialization and bounds under the normal
stack and instruction limits. No native function, verifier exception,
kernel change or post-codegen rewriting is introduced.

The emitted instruction is `BPF_STX | BPF_ATOMIC | BPF_W` with
`BPF_XCHG` (`0xc3`, immediate `0xe1`). The exchange retains the fetching
opcode even when its result is unused. A dead-result add can instead emit
a non-fetching add, whose JIT ordering differs on other architectures.
The selected x86 JIT's memory exchange is implicitly locked and provides
the full hardware barrier; the empty clobbers preserve full compiler
ordering. This is a late target-emission rule, not a claim that an arbitrary
SC fence can be replaced by a private C++ atomic before optimization.
Cross-architecture JIT ordering is not tested by this x86 pilot.

The passes remove incompatible `nosync` attributes and conservatively widen
memory effects on changed functions, their call sites and transitive callers.
Unknown indirect callers are conservative when an affected function's address
escapes. Other source accesses, widths, ordering, signatures and BTF layouts
are preserved. Weaker and single-thread fences remain explicit.

## Original source closure and owned inputs

The original group has two leaf bodies, no source storage, no external or
indirect calls and two full-barrier assembly statements. The frozen BTF
supplies the full **120-byte `rcu_segcblist`** layout. The test driver owns
one 136-byte map-backed allocation containing that list and two guards.
`rcu_segcblist_init` constructs its head, four self-addressed tails, segment
lengths, total length and flags. `rcu_segcblist_add_len` constructs the
initial count and applies two opposite deltas, followed by source reinitialization.
The driver does not directly seed those fields.

The two groups reverse the signed delta order. Seeds produce initial counts
0..255 and delta magnitudes 1..32, including defined negative intermediate
counts; no signed overflow occurs. The export permits signed length changes
and can intentionally disagree with callback population. No callbacks are
created, queued or invoked. Counts, head/tail identities, segment lengths,
flags, unchanged GP words, trailing padding and guards are observed through
actual volatile loads. Pointer reloads are used only to format identities;
they are never dereferenced or made into access capabilities.

The named source exports remain direct callees. Canonical admission records
all four bodies: the entry, fixture and both Linux exports. Both stock loads
process **361 instructions**, maximum zero accumulated states per instruction,
21 total/peak states, at the unchanged **1,000,000** limit. Paired scalar/state
tests check effects but do not prove every concurrent schedule; the barrier
argument rests on compiler clobbers and the full-order target opcode. The
source/body/execution join and byte-identical frozen-BTF extraction replay
both succeed unchanged.

## Smaller read-side selection and controls

Original `__srcu_read_lock` and `__srcu_read_unlock` have two bodies, no source
storage, four assembly sites and no machine callees. Native original-IR
emission independently has no external symbols. BTF layouts are
`srcu_struct` 32 bytes, `srcu_data` 384 bytes and `srcu_ctr` 16 bytes; the
`percpu` tags remain. Both full barriers now become LLVM fences. Only the
two GS-relative `incq` statements prevent BPF emission. This smaller SRCU
flavor avoids the ordinary RCU selection's scheduler dependency without
discarding any source call or reader update.

Those statements still need genuine current-CPU storage from compiled owner
and runtime context. A static SRCU domain's source initializers establish its
domain pointers, but do not implement that context mapping. No synthetic
private counter or native RCU wrapper is used. No SRCU driver, admission or
execution is claimed; protected-pointer lifetime and the owner/context
construction closure remain open. The ordinary read-side attempt and
user-memory transfer attempt remain incomplete.

Compiler regression compares original x86 assembly with the lowered target
IR on **200,000 host inputs with zero state or return differences**. Eleven
unsupported assembly forms and four weaker/single-thread fences stay
explicit; repeat passes are idempotent. A plain-fence BPF code-generation
control retains LLVM's raw rejection. LLVM 18's disassembler prints the
exchange as `<unknown>`; its raw output is preserved, and the test reads
the unchanged instruction bytes to confirm both `0xc3`/`0xe1` exchanges.
These host checks add no KVM cases or ordering proof.

## Reproduction and evidence

```sh
python3 experiments/v-verifier/run-list-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --results results/v-rcu-ordered-count-barriers-20261007 \
  --build .build/v-rcu-ordered-count-barriers \
  --fixture rcu-ordered-count --retain-members --hardware-fences \
  --btf /workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
  --image .build/kernel-x86_64/arch/x86/boot/bzImage
python3 experiments/v-verifier/run-type-contract-closures.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --out results/v-srcu-read-side-fences-20261007 \
  --build .build/v-srcu-read-side-fences --fixture srcu-read-side
python3 tools/componentizer/idioms/test_hardware_fences.py \
  --plugin .build/v-rcu-ordered-count-barriers/hardware_fences.so \
  --out results/v-hardware-fences-readonly-unit-20261007
```

Linux source `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Source IR SHA256 `d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`;
raw BTF `2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
Execution image Linux `7.1.8-00303-g48cdc9785170`, SHA256
`7ed994436eaea0a6cc4859b5eb10d71cccf3710da2972cf20d7b70f3b094821b`;
retained verifier source SHA256
`54413fe458bf1b579af78b76415fb27935aab82f41e4c794847dce63da1bb8b1`.
Canonical admission image SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Exact object SHA256
`8fddba9ebd8490a369653ae9f98027ca2bdc865611ca65f72500e44e810683b2`.

Raw runs retain original source, final IR, objects, producer versions, commands,
all guest outputs, stock logs, failed SRCU compilation, host tests and the
successful unchanged join. The earlier 2,048-case exchange-only candidate
is retained separately and superseded after explicit compiler clobbers were
added; these overlapping inputs are counted once through the final run.

| Archive under `results/` | Payloads | SHA256 |
| --- | ---: | --- |
| `v-rcu-ordered-count-20261007.tar.gz` | 54 | `94657eb6963d576d66b41c3c27273b1868ab362cd4dc20fab855ff9ccef9f081` |
| `v-rcu-ordered-count-barriers-20261007.tar.gz` | 55 | `7f139f425c608a00c862b8bc8c73fe329cb738efdca92c7abd480c51bffc3e95` |
| `v-rcu-ordered-count-canonical-20261007.tar.gz` | 9 | `45434816f6ac355d59411e2f6cea709ba77c978f882e50b7e7373385f71ff110` |
| `v-srcu-read-side-fences-20261007.tar.gz` | 42 | `8c9798518920cba177f1c97d90518949b8995374ffbf300bbc794cc4938e3788` |
| `v-hardware-fences-readonly-unit-20261007.tar.gz` | 32 | `fe3cbb02bd7c542e342fd05091aaf9b13bed7979bf160008c5ddd73e42edbe90` |
| `v-rcu-ordered-count-btf-recheck-20261007.tar.gz` | 11 | `222b488a7610bfd59e4edd7ac9537d300039339d06939b03333a457f17933fd4` |

Every payload was read back and compared with its raw file. The readback
record is `results/v-rcu-fences-archives-20261007.json`; the successful join
is `results/v-rcu-ordered-count-join-20261007.json`.

## SRCU input-construction dependency audit

The reader pair alone is not the input-construction closure. The existing
C++ source-contract audit walks original configured IR with roots
`init_srcu_struct`, `__srcu_read_lock`, `__srcu_read_unlock`. Its conservative
source/storage/address-reference expansion has **5,065 defined functions,
221 declarations, 1,052 unresolved indirect sites, 6,121 referenced storage
objects and 11,744 assembly sites**. This is a dependency inventory, not a
minimal or complete machine-callee graph: indirect targets and hidden
assembly dependencies still need resolution. No compilation or admission of
that expansion is claimed.

The static `console_srcu` domain retains its original initializer and two
associated source storage definitions. Its `srcu_data` is zero-initialized
in `.data..percpu`; the domain's two counter pointers refer to that object.
Its usage object's delayed-work timer retains `delayed_work_timer_fn`.
The separate inventory rooted at that callback and both reader exports has
**5,064 defined functions**, with the same declaration, indirect-site, storage
and assembly counts. Static initialization thus does not by itself provide
a small closed owner or a current-CPU instance capability. Neither the timer
binding nor the per-CPU mapping is discarded to manufacture a driver.

Raw commands, inventories, the original static initializer projection and
pinned source headers are in `results/v-srcu-owner-audit-20261007.tar.gz`;
SHA256 `20e6e406ab52526596832b1ef4bc592034c24e9e450e075581a8741afb022793`. All **17 payloads** were read back and compared
with their raw files. These are read-only diagnostics: **zero new admissions
and zero KVM pairs**. Totals above are unchanged.
