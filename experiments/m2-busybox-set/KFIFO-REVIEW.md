# Original FIFO closure review — 2026-10-07

**91/21,462 configured-image functions confirmed closure-complete (0.4240%),
in checked private caller contexts.** This adds the original `__kfifo_init`,
`__kfifo_in`, `__kfifo_out` and `__kfifo_out_peek` as one selection. The49
selections have78,912 separately run native/BPF pairs with zero differences.
None of the four new roots is in the1,012-function BusyBox trace. No complete
subsystem or runtime switch is admitted.

## Source-to-object replay

U commit0888ed23 extracts all four bodies unchanged from the saved canonical
LLVM18.1.3 linked IR, using its saved raw BTF. The source graph has four
definitions and no external source dependency. C++ LLVM MC lowers the
constructor's BSR and six dynamic copies; original memory barriers and cursor
updates remain. C++ declares13 exact source write paths: six scalar fields,
one borrowed pointer-argument store, two stores through the descriptor's
loaded byte/void `data` field and four raw output-byte stores. These paths
describe source accesses; they do not grant authority over another owner's
objects or establish pointee bounds or lifetime.

The replay freezes the committed C/C++ and checks its recorded source
identities. The whole canonical IR, raw BTF, config, image and libbpf hashes
match. Original extraction, write declarations, ordinary constructor
placement, minimum-distance range lowering and native ABI adjustment reproduce
the source, closure, final and oracle bitcode and generated header exactly.
The current shared driver is edited, so a virtual-file overlay supplies the
committed driver and regenerated header at their original paths. The first
replay omitted the recorded `P_X86_TABLE` environment; its failure is retained
as an orchestration error, then corrected from the committed command.

Standard LLVM BTF emission consults source-line files again. Supplying the
committed driver/header and canonical kernel source in an isolated file tree
reproduces the **complete original ELF object byte-for-byte**. The initial
BTF-line mismatch is retained. No shared files, instructions, verifier rule or
budget are changed.

| Artifact | SHA-256 |
| --- | --- |
| Original selected source IR | `1c42dd009708e4c6aeb0d38c2609acdf534c0e4aa6dc6ea44ec6601ca4e90e38` |
| Declared closure IR | `80e630f1574df44e35d811c0a778f42b3531e6fc111d4ccfcfe394df7ab92b64` |
| Final IR | `1c8b73687e62e0dd75f8d2f81ff80089e6f05ce3d8c7be888f851c9e15845287` |
| ABI-adjusted native oracle IR | `28f946256bb886fd6ebc3b542c86e788977a71ec608d209bdcddf0238355c067` |
| Exact BPF object | `b4942c0b173ca9c70d7dfde0eada17b7d86cf7f8cd8374af1256884384d980dd` |

A fresh canonical four-vCPU KVM load records the three consumers, the driver
and its observer in the same stock-admitted program. It analyzes25,368
instructions at the unchanged1,000,000 limit; maximum/total/peak states8/949/191.
The constructor is ordinarily inlined into its actual caller's stack frame,
with51 surviving source instruction scopes. Replay of the **whole original
extraction through the exact loaded object** qualifies that inlined root;
debug metadata alone would not. Exact final-module symbol/FUNC mapping and
same-program reachability are checked by the existing closure join.

## Independent FIFO states

The recorded native and BPF runs use separate four-vCPU guests, Linux7.1.8+
#9, execution image171cf5a0… . The native oracle retains original assembly and
copy intrinsics. [review-kfifo.py](review-kfifo.py) uses an independent queue
and physical ring model to check1,024 cases, with logical capacities16 and8,
element size1, and64 bytes of caller backing. The source constructor receives
16 or15 bytes, including the source rounding of15 down to8.

All50 reported values per case match: three observed cursor/backing/output
stages, constructor status, five consumer returns, mask/element size/borrow
identity, complete input, final backing tail and eight guards. Peeking retains
the output cursor. Per guest this is51,200 checked values;1,922 nonempty puts,
1,898 nonempty gets and910 nonempty peeks;338 wrapped puts and680 wrapped
gets/peeks. Tests reject a missing capacity bank, a corrupted backing tail,
or a false borrowed-pointer identity even when both guests would agree.

The initial16-byte backing object is retried on the canonical stock verifier:
`R9 unbounded memory access`,430 instructions and states2/15/15. Three other
distinct historical objects reject at map limits: the coarse small-buffer
range, wrapped split-copy distance, and variable-divisor range identity.
An analysis retry produces the **same object bytes** as the wide-buffer
failure, so it is retained as a repeat rather than another selection. Four
new distinct failures bring the historical load controls to28. All retain
their recorded four-vCPU failure logs,1024 native cases and zero BPF cases;
they are caller-context controls, not whole-function rejections. Compiler
attempt totals remain11 (six MC/three codegen/two write declarations).

The successful64-byte caller and generic minimum-distance identities establish
neither the16-byte caller nor arbitrary extents, element sizes, aliasing,
allocation/free, ownership transfer or concurrent producer/consumer behavior.
The source-declared paths do not make a shared kernel object writable merely
because a pointer can reach it.

## Measurement and switching scope

Original source idioms and the compiler dependency graph are unchanged. Four
roots move from closed/unverified to admitted; no untested caller is credited.
The closure-wide conditional table is recomputed, retaining every callee's
idioms and open dependencies. The original partition and pipe view census
retain their original-IR scopes. The refreshed MILESTONE compiler envelopes
count scoped leaf memberships, not admission in a candidate subsystem context.

For a FIFO migration, preserving only cursor fields is insufficient: the
occupied ring contents, capacity, element size, data-reference graph and every
permitted observation must be preserved together. The borrowed `void *` field
is not a complete storage-domain or escape proof. An inlined constructor is
part of its containing function's replacement/layout-user set, rather than a
separately replaceable loaded body. [Switching obligations](../../docs/idioms/component-switching.md#borrowed-fifo-storage-and-inlined-layout-users-2026-10-07).

Complete pipe/runtime closures, concurrent migration-and-back and two-view KVM
tests remain open and unexecuted. The34 conditional model queries and23
missing-premise controls establish no additional source premise here. No
synthetic runtime switch or native substitution is credited.

Raw:`results/m2-kfifo-round-20261007.tar.gz`: frozen C/C++, cited selected
source/closure/oracle/final IR and exact objects, successful and failed guest
logs, replay comparisons, numeric review, full refreshed closure/candidate
sets and report tests. Whole kernel IR/images remain outside results. The
removed-generator audit finds0/82 restored Python paths; none was called.
