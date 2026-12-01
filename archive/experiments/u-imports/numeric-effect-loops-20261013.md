# Allocator restart passes its independent loop check

**`pcpu_chunk_refresh_hint` now passes its named global-function check with
its real callees retained.** Its full load still rejects in
`pcpu_next_md_free_region` on nullable `md_blocks` arithmetic at682, after877,432
processed instructions. The standalone scan remains byte-identical and
rejects at63, after60 processed instructions. Both closure blockers now stop
at the metadata-pointer contract. There is one scoped original own-body gain,
zero new complete loads or closure gains. WK's containing measurement remains
pending; U ran no whole-image batch or registration work.

## Generic compiler rule

[`finite_memory_loop_iterators.h`](../../tools/componentizer/idioms/finite_memory_loop_iterators.h)
recovers a source bound for ordinary mutable effects. It requires the original
loop's progress contract, a nonsynchronizing source function, a single natural
loop and predecessor/latch, ordinary initialized sequential memory, and a
closed deterministic instruction/call graph. Direct helpers retain their real
bodies and exact prototypes during analysis. Each write must be an integer
store of at most64 bits to a fixed address relative to an invariant argument,
caller stack object or global. Formal noalias never separates aliased actual
arguments. Duplicate cells count once; overlapping cells deliberately overcount.

Volatile/atomic accesses, synchronization, assembly, opaque or recursive calls,
variable/loaded write addresses, pointer stores, address conversions, freeze,
explicit undefined/poison values and unsupported instructions refuse. Only
specified deterministic integer intrinsics are accepted. No pointer, extent,
initialization, lifetime, concurrency, metadata-range or non-null read contract
follows from this source bound. Existing read-only and already source-bounded
loop forms retain their representations.

At a header, the carried SSA values and all memory cells the loop or its
helpers can change contain at most w bits. Invariant inputs and unchanged
ordinary memory are fixed for a defined sequential call. Repeating that state
would repeat the same computation forever without an environmental event;
the original progress contract excludes it. There are at most2^w header
states, so2^w-1 backedges suffice. This is our finite-state inference from
LLVM's [progress contract](https://releases.llvm.org/18.1.7/docs/LangRef.html#llvm-loop-mustprogress-metadata),
not a recovered metadata range or a new verifier analysis.

For this allocator caller, the source state is320 bits: seven32-bit chunk
fields, two32-bit output locals, and one32-bit header value. Fourteen existing
stock numeric iterators cover that complete bound. Each has at most2^23 values;
the highest digit uses the remaining width. Taken source backedges advance
the lowest iterator; exhaustion destroys it and carries to the next, resetting
lower digits only after a successful carry. This admits at least2^w advances.
The source leaves before counter exhaustion on every defined execution.
Even that impossible edge retains the source's outside cleanup rather than
introducing an early function return. Every original instruction, branch
condition, helper call and ordinary source effect remains in place.

Iterator storage is112 private stack bytes for the caller; the stock verifier
still checks stack, context and resource lifetimes. These existing helpers add
no scheduling or asynchronous boundary. No verifier budget, source cap,
KOperation descriptor, native-set entry or kernel implementation changes.

## Scoped KVM results

The four-original group checks both cores and their actual callers together.
Source IR, other compiler products, BTF, loader authority and image match
between arms. Only the numeric-loop rule changes the allocator caller object;
the other three objects and all four authority tables are byte-identical.

| Original | Before | After |
|---|---|---|
| `_find_next_bit` | full load,430 processed | identical full load |
| real `find_next_clump8` | full load,433 | identical full load |
| `pcpu_next_md_free_region` | nullable arithmetic63,60 | identical rejection |
| `pcpu_chunk_refresh_hint` with real helpers | infinite loop40,53 | named caller check passes; real scan rejects nullable arithmetic682,877,432 |

The retained verbose diagnostic contains the explicit caller verdict:
`Func#1 ('__wk_btf_706370755f6368756e6b5f726566726573685f68696e74') is safe for any args that match its prototype`.
Calls merely assumed valid receive no admission credit. The failed callee
remains a closure obligation and neither rejected source body executes.
877,432 instructions is close to the unchanged1,000,000 limit; no claim is
made that this broad bound cheaply closes every mutable search.

The first verbose group timed out while the loader retried full logs. A
labeled retry retained the caller verdict and final nullable failure, but its
8MiB attempt returned diagnostic ENOSPC before another retry was interrupted.
A separate compact-log group completes with semantic rc-13 and the same
877,432 count. Logging changes no program, authority or verifier work limit.
Both incomplete attempts remain compressed; no timeout is called admission.

## Differential and compiler controls

All28 new source-bound controls pass and leave their input modules unchanged.
The existing callback suite retains108 full/2 NULL matches,4 nested-effect
matches,256 branching-effect matches,8 refused source bodies and the large
source-count/static-callback controls. An initial attempt to run that suite
from the compiler snapshot missed its test source directory; running the
repository test against the same frozen plugin completed it.

The representative source has an odd-increment byte cursor, seven mutable
scalar words, and a second byte scan. Both loops call their real deterministic
step bodies. The compiler infers232 and8 state bits, without substituting a
256-iteration cap. The untransformed fixture rejects at8,193 jumps after335,867
instructions; its verbose diagnostic also fills and returns ENOSPC. The
candidate fully loads at205,794 instructions. A test-only radix of8 exercises
the byte scan's carry/reset paths and fully loads at206,067. Production keeps
the stock2^23 radix; the test choice is not a field or function annotation.

The native Linux guest runs the ordinary source loops. Both eBPF variants
match all2,048 complete records:4,096 comparisons against that separate oracle.
The source independently checks every mutable word, final cursor, byte scan,
result and surrounding record/input bytes. The earlier19-level numeric pilot
also loads and completes2,048 records, but receives no original or causal
compiler credit.

Another workstream concurrently extended callback integer storage. Those live edits
were preserved. The final compiler snapshot isolates this rule against HEAD;
regression controls were rerun with the isolated plugin. Every measured core
object/authority table and both normal fixture objects remain byte-identical
after isolation, so their guest evidence applies to the isolated change.
The small-radix arm uses the same separately tested lowering helper.

Production annotations added:0; U's existing total remains1. Test type/field
annotations added:0. No all-eBPF boot or BusyBox execution claim.

Raw compressed evidence: `results/u-numeric-effect-loops-20261013/`.
[Key CSV](numeric-effect-loops-20261013.csv):4,140 rows,768,118 bytes.
LLVM18.1.3/BPFv3, four-vCPU/1GiB KVM. L1 image SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`;
separate Linux SHA256
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
Only selected small inputs/products and source receipts are archived; canonical
IR, BTF and images are read in place.

Next on this same pair: establish the metadata-array field's checked
construction, linked and deleted contracts. The caller's loop proof grants
no exemption from the standalone scan's nullable pointer check.
