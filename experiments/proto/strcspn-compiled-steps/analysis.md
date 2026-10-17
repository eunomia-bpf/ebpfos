# Result: both nested scans can be compiled into finite steps

The saved Linux `strcspn` body rejects unchanged, but an actual LLVM backedge
cut admits as an independent global under unchanged stock limits. This
answers the compiler-lowering gap left by the [hand-written nested scan
prototype](../archive/native-abi/strcspn-nested-steps/analysis.md). It does not admit a complete WK
root or execute a BPF entry.

Raw: `results/proto-strcspn-compiled-steps-20261011/`. Every attempt cited below
is retained compressed; the adjacent [attempt extract](attempts.csv) includes
host failures and completed KVM attempts. No whole-image batch, verifier change,
product edit or native/BPF timing study was run.

## Input and transformation

[WK extract](wk.csv) identifies function 20773, `strcspn`, cached compilation
`18c1ceb62c03508282aa2d71cb741edd61a3d9ea10a3af09122c9d483d9390b0`.
The earlier prototype retained its selected WK row, which this run uses after
the older whole-image raw report was retired. The exact selected unit, cache
record and driver are saved in `attempt-5/unit.bc.gz`, `cache-record.json.gz`
and `driver.gz`. This copies only a small selected unit, never canonical IR,
BTF or an image. Clang/LLVM is 18.1.3; BPF code generation uses `-mcpu=v3`.
All six KVM guests use the stock canonical Linux 7.1.8 #10 SMP PREEMPT image,
QEMU 8.2.2, four vCPUs and 4 GiB, with `-enable-kvm`.
[Guest extract](guests.csv) cites each completed serial log and actual image.

The source has an outer input-byte scan and an inner reject-byte scan. Its
first reject byte is read once before the outer header; it resets the reject
cursor between outer visits but retains it during the inner scan. Sentinel
termination gives the stock verifier no numeric bound on those cursors.

[shape.cpp](shape.cpp) demotes cross-block instruction values and PHIs, then
spills newly created header loads with cross-block users. All spill storage
becomes fields in one scalar record. Pointer-valued source addresses occupy
full 64-bit scalar slots, matching the saved source's encoded address ABI;
there is no offset narrowing or cursor packing. Original branches, source
byte-read calls, arithmetic and completion values remain in place. Both loop
backedges store their target phase and return pending. The new entry guards
null state, then dispatches to fresh entry, either header, completed state or
an invalid-phase return. It contains no loop. Groups make four or sixteen
ordinary calls, checking status between calls.

[state.csv](state.csv) records 23 eight-byte slots, 184 bytes: two original
address cells, phase, answer and nineteen spill slots. This simple scheme
retains redundant slots and does not establish the minimum live-state size.
The inherited byte-read global remains a two-slot direct byte load with its
original untrusted argument description; it is not replaced with a zero stub
or a probe helper. The native observer adds a hook after that load solely to
compare reads and stage mutation. Its native purity/capture promises are
removed because this hook writes diagnostic state. No hook enters BPF code.

## Stock load evidence

[Admission](admission.csv), [functions](functions.csv), [BTF](btf.csv) and
[named checks](named-checks.csv) distinguish root body size, translated whole
load size, independent global checks and verifier work.

| Form | Root slots | Group slots | Translated load slots | Processed | Total/peak states | First result |
|---|---:|---:|---:|---:|---:|---|
| Original | 63 | — | 69, failed object count | 143 | 11/11 | infinite loop at instruction 29 |
| Compiled step | 123 | — | 131 | 184 | 13/13 | admitted |
| Four calls | 123 | 15 | 146 | 199 | 15/15 | admitted |
| Sixteen calls | 123 | 63 | 194 | 247 | 21/21 | admitted |

The source rejection is `attempt-2/loads/0.verifier.gz`, rc -22. Successful
loads are `attempt-3/loads/{1,2,3}.verifier.gz`, rc zero, maximum states per
instruction zero. The log explicitly marks the step and inherited byte-read
global independently safe in all three; the group is independently safe in
both grouped forms. Queries retain three/four/four global FUNC records. The
loader's saved `errno=22` on success is stale and is not a rejection. All
functions have zero BPF stack bytes. The step contains 22 static memory-load
sites and 31 static memory-store sites; these are sites in emitted code,
not dynamic per-call counts or measured cycles.

The first compiled forms had no new entry null check: they failed with
`R6 invalid mem access 'mem_or_null'`, at 11/26/74 processed instructions.
The explicit null return repairs that new ABI issue without changing the
verifier or claiming an unconditional non-null field fact. A context-argument
`UNKNOWN` size diagnostic remains in successful logs; [diagnostics.csv](diagnostics.csv)
retains it. BTF is present and named independent checks succeed; no optional
BTF-drop retry is used.

The final native instrumentation correction changes none of the four BPF
ELFs. [Byte comparisons](unchanged-stock-objects.csv) compare
`attempt-5/{0,1,2,3}.o.gz` with the admitted step objects from attempt 3 and rejected original from
attempt 2. Attempts 4 and 5 rerun only the changed native diagnostic.

## Native completion and source reads

The final KVM executor is `attempt-5/native/0.csv.gz` with rc zero.
[Inputs](inputs.csv) contains 46 NUL-terminated strings, including every
length-one-to-three string over `a/b/c`, empty strings, long scans and high
bytes. Each ordered pair is tested at quanta one, four and sixteen. Separate
native objects contain the original and transformed LLVM bodies; the oracle
is an independent byte-membership set.

[Cases](cases.csv) retains all 6,348 comparisons; [summary](summary.csv)
records zero answer, read-sequence, completed-state, invalid-state and end
canary differences. The final executor compares every source read's actual address
and byte value, in order, against the original. It relocates the scalar
record through separately allocated storage after each pending return while
both input strings remain allocated. It does not resume through an interpreter.

| Quantum | Cases | Pending returns | Outer/inner pending | Maximum calls | Fresh-entry reset cycles |
|---|---:|---:|---:|---:|---:|
| 1 | 2,116 | 213,510 | 27,129/186,381 | 16,962 | 1,196 |
| 4 | 2,116 | 52,938 | 20,600/32,338 | 4,241 | 833 |
| 16 | 2,116 | 13,035 | 4,998/8,037 | 1,061 | 374 |

There are 279,483 pending returns and 656,841 checked reads across the three
forms. The wrong reset control takes a real pending state, changes phase to
fresh and confirms that another group repeats that complete record without
completion: 2,403 exact cycles, not timeout-based claims of nontermination.
The good completed state is idempotent and performs no new source reads;
invalid phase 99 returns status two with no writes or reads. Null state also
returns two. These statuses are the new step ABI, not `strcspn` return values.

[Six mutation controls](mutations.csv), raw
`attempt-5/native/mutations.csv.gz`, use 257 `d` bytes followed by `z` and a
reject string of 64 `a` bytes followed by `z`. After the first pending group,
the first reject byte changes from `a` to `d`. For the original, the observer
stages the same write immediately after the corresponding third/sixth/eighteenth
source read. Both bodies return 257 with identical read sequences; the cached
first byte survives. Forcing fresh phase rereads the changed first byte and
returns zero in all three controls. Three further controls replace the two
original argument cells after pending while old/new strings remain alive;
the retained source values preserve answer 257 and the original read sequence.
These are controlled native interleavings, not a proof for unsynchronized
kernel string mutation.

## Failures, scope and what follows

A host preflight build used a Twine where LLVM's debug member API requires a
StringRef; explicit `.str()` repaired it. The first runner tried a retired WK
raw path and failed before compilation; the selected row already retained by
the previous prototype supplied the same cache key. The first cut then failed
LLVM verification: PHI demotion creates outer-header loads whose users become
reachable directly from inner-header resumption. Spilling those newly
cross-block values repairs the missing dominance, increasing the record from
160 to 184 bytes. Failed logs and available source/work snapshots are retained in
`preflight-build.log.gz`, `initial-run.log.gz`, `attempt-1/` and their work
archives. Attempt 2 completed native tests and four loads, attempt 3 added the
null guard and six mutations with three successful loads, attempt 4 removed diagnostic hook purity promises and reran native tests only,
and attempt 5 repaired the relocation test to execute each resumed call from
a distinct allocation. All 279,483 resumed addresses differ from their
preceding addresses, with zero relocation errors. Earlier native tests copied
through heap storage but resumed at the original address; those results alone
did not establish relocation. No BPF object changed in either native retry.

This demonstrates a source-preserving C++ continuation transform on a real
nested-loop rejection, beyond a hand-written scan. It pays sixty extra root
slots, a 184-byte scalar record and frequent pending returns. It does not
measure actual re-entry cycles, execute BPF, establish the minimum frame,
prove arbitrary string bounds/lifetime or typed kernel pointer authority,
or supply runtime same-CPU/lock/IRQ/RCU preservation. Valid continuation
origin is an obligation of the compiled runtime. Stock accepts arbitrary
scalar record contents through the inherited read ABI; this does not promise
a source-equivalent answer or live native addresses. No complete
kernel-function/WK admission credit is claimed. The next useful extension is
a real pointer-rich loop cut with typed lifetime and context obligations,
rather than more timing-methodology studies.
