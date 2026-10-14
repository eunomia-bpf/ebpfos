# Original caller nullability on the current completed WK image

The complete largest U group is **19 ownership failures** in WK163005.
A fresh paired KVM check on that run's matching image confirms **one body
and one complete load gained**, `has_pid_permissions`, with **zero losses**.
This confirms the [previous source-nullability repair](../boundary-nullability-20261014/analysis.md)
on the newer image: **zero additional distinct repairs** are claimed. WK's
containing run remains pending; its headline stays U51 and 78/1,012 closed.

| Scope | Size | Paired gains | Result |
|---|---:|---:|---|
| Current ownership group | 19 | 1 body / 1 complete load | `has_pid_permissions`, 26 processed instructions |
| Other group members | 18 | 0 | Still unadmitted; no losses |
| Invalid NULL/scalar callers | 4 | — | All reject, load only |
| Baseline representative | 1 | — | Rejects before execution |
| Fresh separate-native comparisons | 2,048 | — | All results match |

Raw: `results/u-current-ownership-20261014/`. The [2,093-row extract](data.csv)
records all 38 paired loads, the two retained source facts, five load-only
refusals and every representative result. No new product or kernel rule,
native binding, KOperation, source NULL check, budget change or whole-image
batch is introduced by this verification step. Annotations **+0, total 1**.

## Compiler and source scope

The rule uses original caller NULL checks to describe checked global pointer
arguments before native-boundary preparation removes those callers. Extracted
pointer members of ordinary source call results remain eligible for their
exact source checks. These are address facts; every verifier call still checks
type, extent, address space and modeled lifetime. Neither field reloads nor
callback containers acquire a lifetime from this inference.

The retained C++ source query reads the canonical image in place, finding the
same 1,224 candidates in twelve rounds. Its checked source-parameter mapping
transfers exactly two facts into the selected derived prefixes: `unshare_fd`'s
output address and `has_pid_permissions`' task argument. This diagnostic replay
checks the physical argument and original debug identity; production carries
the facts in preparation. The output-address fact does not fix `unshare_fd`'s
separate task-files reload.

Both arms restore all nineteen **current WK163005 prefixes before typing**
from its shared cache. They use the retained before/after U compiler pair,
with the same current supporting stages, loader, typed-task caller generator,
image and BTF. The pair's frozen compiler sources and binaries are retained
in the raw archive. This is a controlled rule replay, **not the current shared
checkout compiler and not a byte-identical replay of WK's original ELFs**.
Eighteen paired ELFs are byte-identical; all nineteen paired source-authority
tables match, and every paired typed original body passes `llvm-diff`.

An initial overstrong comparison against the prefix before typing stops at
`do_truncate`: ordinary typing lowers its scalar-tail read through the existing
checked reader. The retained `12741-before-body.gz` records that refusal.
The final comparison checks the two typed bodies, isolating this rule from
their shared ordinary lowering. No rejected body is executed.

The synthetic load callers and retained actual callees establish independent
body admission. The original four callers supplying the task argument are
source-analysis evidence; their complete Linux closures are **not loaded or
executed** here. In particular, `free_uid`'s measurement caller fails its typed
input requirement before independent body analysis in both arms. This earlier
failure is not a new original-body result or a recovered closure.

## Fresh execution and identities

The representative retains an aggregate-return pointer, its source NULL guard,
and a conditional task-owner call or priority read. The stock current-task
helper supplies the live task. Its named `guarded_owner` body verifies at
43 processed instructions. A fresh separate native Linux guest and compiled
guest produce identical 2,048-record outputs, including the NULL exit.
Original group bodies are **load-only**. Four separate NULL/scalar calls into
the repaired original or representative reject before execution. The unchanged
baseline representative rejects its insufficient typed-write contract.

The matching L1 image is
`.build/p-trace-bindings-bulk-20261014/image/arch/x86/boot/bzImage`, SHA256
`1a673131a445353f2de666662e90f5970b475288385fb250b829fd95f3652083`;
its BTF is `80c46fc79ff1757cacb54294ef133dc6d225ebbaede89ee74973508c06dff9a8`.
It retains the approved generic checker at kernel `215e4ffe8` and unchanged
budgets. Separate native Linux uses `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Every guest uses real KVM and four CPUs: the group uses 4,096 MiB; the two
execution guests and load-only controls use 1,024 MiB. Recorded launch arguments
are checked, and packed guest objects/authority are compared with final files.
Canonical IR, BTF and images are read in place and never copied.

## Remaining stops

The largest group's remaining inputs need actual typed caller producers,
stored-pointer lifetimes and live callback enclosing objects. The preceding
conditional-NULL controls still apply: a source address check does not supply
these properties, and an interface with a real NULL caller cannot be declared
unconditionally non-null.

Both allocator functions remain unadmitted in the latest completed WK run:

- `pcpu_next_md_free_region`: scalar memory access through R0 at instruction76.
- `pcpu_chunk_refresh_hint`: native `pcpu_chunk` argument rejected because its
  pointee is not a scalar-only record, instruction35.

These are the current V pointer/type stops. No new allocator or BusyBox-path
admission is claimed. The older nullable-pointer and loop receipts do not
replace these current failures. WK has queued the containing U compiler check;
this scoped replay does not change that queue's pending status.
