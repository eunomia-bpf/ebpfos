# Separate functions for attribute-lookup resume phases

## Question

Does giving each resume phase of `xattr_resolve_name` its own independently
verified function reduce proof work compared with one shared step function?
The [earlier prototype](../../loops/xattr-resolve-verified-steps/README.md) already
measured the two generic loop cuts. Those cuts are controls here; the new
variable is the verification boundary after cutting.

WK STATUS's BusyBox blockers and next layer were checked first, then the
remaining BusyBox worklist and existing prototype READMEs. WK's scoped
`181433Z` row records this executed function as **verifier_limit**, compiled
but neither own-body admitted nor closure-complete. The earlier scoped
selection counted 209 overlapping BusyBox root closures. That historical
reach is not an admission prediction. [Priority](priority.csv).

## Setup

Use the complete canonical Linux function, whose prefix comparison and
bad-inode check are already inlined. Reuse its small, compressed selected
extraction; canonical IR, BTF and images stay in place. The native original
runs separately in KVM. A native observation clone matches its result and
final source bytes and records accesses. The two compiled forms execute in
a second KVM boot through libbpf's C API and the kernel JIT. C++ performs
LLVM transformations and controls execution; Python orchestrates and reports.

The 302 cases cover 0–31 handlers, namespace prefixes and exact names,
early/late matches, mismatches, partial exact-name matches, empty suffixes,
long equal prefixes, reversed physical storage, disabled/bad inodes and NULL
handler arrays. Checked private storage supplies the original inode,
superblock, handler table, strings and caller's name-pointer cell. The
`bad_inode_ops` address is an identity comparison, bound consistently in
native and compiled fixtures; it is never called.

LLVM/BPF is 18.1.3, target v3. The reused image is Linux 7.1.8 #6,
Clang/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It includes the already approved generic checker extensions; analyses and
budgets are unchanged. It differs from WK's scoped image. These are selected
source executions with private objects, not live attribute operations or a
BusyBox run. No new KOperation, native registration or product change.

## Exact transformation for U

First apply the existing generic SSA demotion and back-edge cut unchanged.
All source reads, writes, exits and predecessor PHI stores remain in order.
The two original edges are:

| Saved phase | Original edge | Work completed before pending; next entry |
| ---: | --- | --- |
| 1 | `xattr_resolve_name.bb.14` → `.bb.5` | The current handler failed, and the next table cell has been read and found non-NULL. Copy loaded next handler **21 → 22** and next cell address **12 → 23**, then return pending. Resume that next handler's comparison from the original sampled query **11**. |
| 2 | `xattr_resolve_name.bb.9` → `.bb.8` | Equal bytes have advanced both cursors and prefetched the next non-NUL key byte. Copy advanced query **17 → 27**, key **18 → 26**, byte **19 → 25**, then return pending. Resume by reading the query byte and comparing it with saved byte **25**, without rereading the key. |

Diagnostic `source.edge.1/2` blocks mark only taken back edges. The generic
cut redirects their header branches to pending returns **after** the PHI
copies. Both forms retain these same edges and stores. Word numbers above
are physical record indices, not LLVM's automatically suffixed SSA names.
[Boundaries](boundaries.csv), [all stored definitions](saved-state.csv).

The common **34-word / 272-byte** record has 28 conservative saved cells:

| Words | Meaning |
| --- | --- |
| 0 / 1 | Entry inode pointer bits / address of caller's name-pointer cell |
| 2–3 | Unused |
| 4 / 5 | Phase / final handler or signed error-pointer bits |
| 6–7 | Captured copies of the two source arguments |
| 8–11 | Disabled-inode error choice; handler-array pointer; first handler; once-sampled original query pointer |
| 12–16 | Next table cell; sampled prefix pointer; NULL-prefix decision; fallback exact-name pointer; initial key byte |
| 17–21 | Advanced query cursor; advanced key cursor; prefetched key byte; suffix-empty predicate; loaded next handler |
| 22–24 | Current-handler PHI; table-cell PHI; selected key-pointer join |
| 25–29 | Inner byte/key/query PHIs; completed suffix-pointer PHI; handler/error return PHI |
| 30–33 | Cross-block reloads of current handler, query cursor, key cursor and completed suffix pointer |

Phase 0 captures arguments and samples `*name` once after finding a nonempty
table. Phases 1/2 resume as above; phase 3 is complete. Pending returns 0
and retains the result sentinel; completion writes word 5, phase 3 and
returns 1. Done re-entry returns 1 unchanged; NULL or invalid phase returns
2. The fixture backs the record with 256 words; words 34–255 stay zero.

**Variant 1** keeps all three active entries in one `xattr_resolve_step`.
**Variant 2** changes only that generated dispatcher's function boundaries:

1. For each active dispatch arm, clone the entire already-cut step.
   Replace that clone's phase switch with an unconditional branch to the
   selected original arm. Remove unreachable blocks and trivially dead
   instructions. Keep its NULL guard and every surviving source/record
   access. Do not replace saved values with assumptions about their contents.
2. Publish `xattr_phase_0`, `xattr_phase_1`, `xattr_phase_2`, each with
   signature **`i64 (pointer to the same 272-byte record)`**. Restore external
   linkage, default visibility, C calling convention, `noinline` and matching
   debug/BTF function information after cloning. The actual logs independently
   check every phase, the dispatcher and memory-access helpers.
3. Replace the original step body with a NULL guard and switch on word 4.
   Values 0/1/2 make one ordinary call to the matching phase function and
   return its status. Value 3 returns complete; other values return invalid.
   The caller selects the source entry; a phase helper checks memory safety
   for any record matching its prototype without assuming a phase value.
4. Each helper keeps **all forward-reachable paths** from its entry through
   a source exit or the next cut. It can enter a different loop on a forward
   edge and return a different saved phase. It has no separate record and
   completes its ordinary call before the next invocation. No source work
   limit, extra cut or recursive dispatcher call is added.

For example, phase 2 can finish a string comparison, reject a partial exact
name, and return phase 1 after reading the next handler. It must retain the
original query, handler and prefix-mode decision while suspended. Namespace
matches with an empty suffix return `-22`; partial exact-name matches skip
that handler. Only a validated match writes the completed suffix pointer
through the captured caller cell. Every error leaves that cell unchanged.
[Phase functions](phase-functions.csv), [actual transitions](transitions.csv),
[emitted function sizes](function-sizes.csv).

## Result

| Form | Processed instructions | Total BPF slots | JIT bytes | Record bytes |
| --- | ---: | ---: | ---: | ---: |
| Uncut | Rejects: infinite loop at instruction 123; 296 processed | — | — | 48 |
| Shared step | 710 | 512 | 2,615 | 272 |
| Separate phase functions | 1,089 | 755 | 3,941 | 272 |

The processed-instruction limit remains 1,000,000. Both cut forms admit.
The shared step itself is 208 slots; separate bodies are dispatcher 18,
phase 0 **195**, phase 1 **139**, phase 2 **99**, totaling **451**. Thus a
slightly smaller largest source body duplicates enough paths to increase
whole-object proof work and code size. These static body sizes are not
per-function processed-work measurements. Map storage stays 274,848 bytes;
all step/dispatcher/phase bodies have zero backend stack allocation.

**302 native originals / 604 compiled comparisons, zero errors.** Across
both compiled forms, 100,528 ordered reads and 304 source writes match.
Each form returns pending 21,858 times: 1,508 table advances and 20,350
prefix advances, maximum 2,200 per case. The report independently reconstructs
every native access and source result. The controller compares every
compiled source-access prefix and all source bytes against replayed native
writes after every return. All 150 error cases per form leave `*name`
unchanged; done/invalid re-entry changes no storage.

The **44,320 pending/completed record snapshots** match across forms,
including all 256 backing words and four control words. Common fields,
unused tail, phase and result are additionally checked directly. This is
full representation equality between forms, not an independent source model
of every compiler spill. [Measurements](measurements.csv),
[record comparisons](record-comparisons.csv), [short analysis](analysis.md).

## What it teaches

Outlining every resume phase is valid under this private memory contract,
but is a poor default for this lookup: entries share their forward paths to
subsequent cuts and exits. Duplicating those paths outweighs the dispatch
simplification. Keep the shared step here. Other functions may need selected
large-region boundaries; this experiment does not measure that choice.

Live typed object bounds, lifetime, table mutation, locking and compiled
runtime resumption remain open. There is no original WK admission gain,
whole-image run or cycle-performance claim. WK's recorded complexity failure
and this fixture's uncut loop failure are retained separately.

```sh
python3 experiments/proto/archive/native-abi/xattr-phase-functions/run.py --out results/<fresh-run>
python3 experiments/proto/archive/native-abi/xattr-phase-functions/extract.py --raw results/<fresh-run>
```

Raw: `results/proto-xattr-phases-20261014-preflight/` and
`results/proto-xattr-phases-20261014-01/`, all compressed. The default source
is the retained selected extraction from `results/proto-xattr-resolve-20261014-01/source.bc.gz`;
`--source` accepts a path to that selected compressed module. This
consumed input must remain available. No workstream build tree is created.
