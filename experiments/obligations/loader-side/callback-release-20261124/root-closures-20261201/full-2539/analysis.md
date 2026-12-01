# Job 2539: per-entry Native reference closures

RQ2/RQ4/RQ5, todo 1. Host job 2539 reads all 842 retained Native 2470
entry objects against application run 2528's original load records. Every
entry's predicted local function count equals its load log's stack-depth
entry count. There are 15,986 predicted code-position occurrences across
the entries, compared with 119,411 transaction member occurrences.
These are different inventories; the prepared member copies are not a
per-program JIT function inventory.

| Observation | Result |
|---|---:|
| Retained entries read | 842 |
| Entry errors / reference diagnostics / missing type IDs | 0 / 0 / 0 |
| Entries with a retained stack-depth list | 842 |
| Predicted count equals stack-depth entry count | 842 / 842 |
| Predicted function/code-position occurrences | 15986 |
| Transaction member occurrences | 119411 |
| Explicit call / function-address edges | 32361 / 771 |
| Complete actual type-ID snapshots available | 4 |
| Predicted type-ID sets equal captured sets | 4 / 4 |
| Actual loaded tier | 842 trusted |
| Published entries / entries with null publication | 800 / 42 |
| Ended worker CC / LD / AR lines | 0 / 0 / 0 |

The job returns 0 in 3.746923 seconds. It starts no guest, producer,
compiler or loader. Count comparison uses the original verifier log,
not a fresh load. Frozen `kernel/kernel/bpf/verifier.c:25229` prints one
stack-depth value for each `env->subprog_cnt` entry. Matching these counts
is independent count evidence; it does not supply each entry's complete
runtime function identities or executed-call count.

The four captured identity comparisons remain the two selected programs,
alloc 164 and destroy 162, at live and rollback. All 56/26 predicted type
IDs match, with zero missing or extra IDs. Type IDs are compared within
their object/program context. No runtime identity capture is inferred
for the other 840 roots. Printed-name canonicalization and clone suffixes
are not used to manufacture matches.

All duplicate load copies agree. Every predicted node has a BTF function
type ID, and all 33,132 explicit reference edges end at recorded closure
nodes. Counts range from 1 to 291 functions per root, with median 9.
The 800 published roots contain 15,810 predicted function occurrences;
the 42 roots with null publication contain 176. Neither total is a count
of unique physical functions, pages or retained objects. The original
transaction's 2300 verified function labels, actual trusted tier and
published/unpublished observations stay unchanged.

## Source transport sites within the predicted roots

Join the earlier 1,500 instruction-terminal records to entries sharing
their original logical IR input, then compare the containing-function
and callback names with each entry's predicted ELF closure. This creates
4,705 root/site pairs. Of these, 971 have the containing function in the
predicted local closure; 3,734 do not. The latter is a local membership
observation, not proof of global execution absence, dead code or an
unneeded lifetime obligation. A source operation may execute through
another published root or a native/API path.

| Terminal kind | Containing function present | Containing function absent |
|---|---:|---:|
| store value | 570 | 2186 |
| call argument | 354 | 1281 |
| integer comparison | 43 | 267 |
| derived indirect callee | 4 | 0 |

For the 570 store pairs with a containing function, 390 refer to a
callback defined in that source module and present in the predicted
closure; 180 refer to a source declaration, absent as a local callback
body. Declarations are retained per occurrence rather than assigned a
private code owner. The declaration category does not rule out another
component or the resident native definition supplying that address.
The analogous call-argument split is 333 source-defined/local and 21
source-declaration/nonlocal occurrences. All source-defined callbacks
whose containing function is present also have a local predicted callback
body in this finite dataset. This is not an alias or escape proof.

The concrete RSV example illustrates the distinction: the transaction
lists ext4_end_io_rsv_work in 14 source-member copies, while its predicted
body is reachable in only the ext4_alloc_inode root. Alloc's actual JIT
metadata contains it; destroy's actual metadata does not. Earlier finite
inode/work callback observations remain separate evidence. This join adds
neither another observed callback nor an observed constructor/store event.

The 800 published roots account for 950 root/site pairs with containing
functions; the 42 null-publication roots account for 21. The latter are
not silently turned into published callback obligations. Full row-level
membership is in source-site-membership.csv, with source module, node and
CSV record ordinal pointing to the retained 2538 transport dataset.
Names are matched exactly; there is no guessed suffix removal. Callback
declaration flags, local callback membership and BTF type-ID sets remain
separate columns. The grouped tables preserve both publication categories.

## Retained data and boundaries

root-closures.jsonl.gz retains every entry's object hash, reachable code
positions, original symbols, BTF type IDs, local call/address edges,
diagnostics, exact stack-depth strings, actual load fields and original
transaction member names. roots.csv keeps all 842 entries; the four
captured type-ID comparisons are separate. The queue receipt, ended worker
log, source hashes, input hashes and byte-for-byte report-copy comparisons
remain beside the small result tables. No ELF object or build is copied.

The standalone source join passes its CLI dry run and actual host read.
Its independent data checks find 842 closure records, 15,986 nodes,
33,132 closed references, zero stack-count disagreements, zero missing
IR modules and zero source-defined callback misses where the containing
function is present. These checks describe retained observations and are
not connected to admission, publication or any acceptance gate.

This result resolves the per-entry static membership/count question for
the retained Native inputs. Body bytes, execution, memory aliases, calls
through APIs, object-instance leases, callback composition inheritance,
all-CPU quiescence and physical reclamation remain separate questions.
It does not transfer Native body or ABI conclusions to the AOT package.
Existing retained programs, callback observations, Native 2520 OOM,
AOT 2530 OOM/partial capture, images, settings and paper stay unchanged.
