# Reader-count acquisition with exact failed-exchange exits

## Question

Can the count-acquisition region of Linux `down_read_trylock` become separately
verified steps while preserving the distinction between a failed exchange
that may retry and a failed exchange that has observed blocking bits?

Current WK `163005Z` lists the full function as `loop_bound`, blocking **125
overlapping BusyBox paths**. Current STATUS/next layer and 631 existing
prototype READMEs were checked first. The earlier source-only inspection,
cited by the inode-query prototype, stopped at four missing preemption/current-task
bindings. It executed no count loop. This experiment measures that loop,
**not admission or execution of the complete `down_read_trylock` function**.
The declared native set remains responsible for surrounding low-level work;
no native entry or KOperation is added.

## Setup and source region

C++ clones three actual canonical LLVM blocks, preserving their instructions:

| Selected source | Contents |
| --- | --- |
| `down_read_trylock.bb.0`, from its volatile count load onward | Load i64 count and test `old & 0x8000000000000007` |
| `.bb.1` | Expected-word PHI, `add nuw i64 old, 256`, actual LOCK CMPXCHG64 and success test |
| `.bb.2` | Test the failed exchange's returned word against the same mask |

The selected region starts after the preemption increment/barrier. Its original
success destination `.bb.3` becomes return 1, and failure destination `.bb.4`
becomes return 0 in the standalone region interface. These are the original
full caller's success/failure choices. This interface is created for the
prototype; it is not a new Linux implementation or native registration.

The caller's preemption increment, current-task read, owner-field update,
result join, preemption decrement and possible scheduling call are **outside
this region**. They must remain around the acquisition in a full compiler
lowering. A full-function continuation must also preserve its execution
context; region admission supplies no such integration proof. No missing
binding is supplied by a substitute implementation.

The selected canonical input is reused from
`results/proto-down-read-trylock-20261014-preflight/source.bc.gz`. Native code
runs the extracted source region with its actual volatile i64 read and actual
LOCK CMPXCHG64. A zero-instruction label permits ptrace to insert interfering
eight-byte writes immediately before each exchange and check its expected
operand. An observed native clone retains the read/exchange and supplies the
ordered history only after agreeing with the original and independent model.
The compiled region uses the existing MC lowering and a checked private
binding of the standard BPF i64 compare/exchange instruction. No new assembly
or primitive semantics are implemented.

Separate real four-vCPU KVM guests use the existing WK `093522Z` image:
Linux 7.1.8 #6, LLVM/LLD 18.1.3, SHA-256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
Its existing approved generic checker extensions, normal verifier/JIT and
budgets are unchanged. It differs from current WK's scoped image and the
historical full-run image. These are private counter objects in diagnostic
entries, not live semaphores or an executed BusyBox closure.

The 1,152 cases combine sixteen initial words, failure counts 0/1/2/7/17/31,
four writer schedules and three eight-byte-aligned addresses. Initial values
include zero, allowed low flags, reader counts near the sign boundary, each
low blocking bit, combinations and high-bit states. Writers supply new allowed
counts, set a low blocking bit on the final failure, set the high bit on that
failure, or toggle high/count bits that remain allowed. Every write changes
the current expected word. Full 2,048-byte input images include untouched
neighbors and an owner-field position; only the selected count may change.

## Exact compiler shape for U

1. Initial entry reads the count **once** and tests the full 64-bit mask.
   Any masked bit completes with 0 and no exchange. Zero count is allowed
   and can become 256 on success; zero is not a failure sentinel.
2. The header PHI selects that initial word, or the failed exchange's returned
   word from the taken retry edge. Compute source `old + 256`, retaining
   `nuw`. On reachable source paths the mask establishes `old < 2^63`, so
   this addition cannot overflow unsigned i64. It can set bit 63.
3. A successful exchange completes with 1 immediately. **Do not apply the
   blocking mask to the desired/new count.** A failed exchange first tests
   its returned old word. If masked bits are present, complete with 0,
   leaving the interfering writer's word intact and making no source write.
4. Split only **`.bb.2 -> .bb.1`**, after that failed-observation test has
   selected retry. In the renamed region this is `rwsem.bb.2 -> rwsem.bb.1`.
   At `source.edge.1`, record the edge, copy the returned old word (word 8)
   into expected-PHI word 9, then write phase 1 and return pending (0).
5. Resume directly at `.bb.1`: load word 9 as expected, compute its increment
   and exchange at saved address word 6. Do not repeat the initial volatile
   read or replay an earlier exchange. The blocking-bit check already ran
   before suspension. Another failure is checked before another cut.
6. Source completion stores the region result 0/1 in word 5, sets phase 2
   and returns complete status 1. Pending leaves word 5's sentinel unchanged.
   Phase 2 re-entry returns unchanged complete; phase 99 returns unchanged
   invalid status 2. A sixteen-call group stops on the first non-pending
   status and imposes no total source retry limit. The controller's 4,096-call
   guard is diagnostic only.

The existing generic cut uses **ten eight-byte words / 80 bytes**, with four
conservative spills. No saved-value encoding is refined:

| Word | Value |
| --- | --- |
| 0 | Count/semaphore argument, encoded as a private fixture address |
| 1–3 | Unused |
| 4 | Phase: 0 initial, 1 retry, 2 complete |
| 5 | Region result 0/1; sentinel while pending |
| 6 | Captured count address |
| 7 | Initial volatile i64 count |
| 8 | Latest exchange's observed i64 word |
| 9 | Expected-word PHI: word 7 initially; word 8 copied before pending |

[saved-state.csv](saved-state.csv), [boundaries.csv](boundaries.csv) and
[region.csv](region.csv) retain these definitions and the full-caller boundary.
Every pending snapshot checks all 32 captured words, including unused words.
These scalar addresses establish only the checked fixture's access contract.

## Result

| Form | Admission | Verifier work | BPF slots | JIT bytes | Pending returns |
| --- | --- | ---: | ---: | ---: | ---: |
| Uncut count region | infinite loop at instruction 27 | 56 | — | — | — |
| One step | accepted | 383 | 233 | 1,211 | 5,994 |
| Sixteen ordinary calls | accepted | 440 | 296 | 1,489 | 216 |

The work limit remains 1,000,000. Named global checks include the step and
private access/atomic helpers. The 15,392-byte map includes excess frame/input/
trace capacity and is not continuation size. No timing claim is made.

All **1,152 original region executions / 2,304 compiled comparisons match**,
zero errors. The independent report reconstructs all **67,428 compiled events**,
full final input images and **6,210 pending records**. Native coverage has
504 initial blocked exits, 270 failed-observation blocked exits, 378 successful
acquisitions, 6,642 exchanges and 6,264 staged writes. The only 378 source
writes are successful exchanges. There are 135 failed observations setting
the high bit, 243 successes preserving nonzero allowed low flags, and **30
successful increments that set the high bit**. Moving the mask onto the
incremented value would change those 30 results; this is a classification of
the measured cases, not an executed alternative compiler. Done/invalid entries,
expected operands, pending sentinels and all neighboring input bytes pass.

## What it teaches

The failed exchange supplies both the next expected value and an immediate
failure decision. The cut belongs after that decision. Checking the original
old count before addition is different from checking the desired value;
retaining the full i64 mask also matters. A finite step makes each program
acyclic without pretending that an interfering writer supplies a finite total
retry bound.

This is a measured source-region transformation, with zero full-function,
WK admission or replacement credit. Preemption/current-task bindings,
owner updates, legal continuation context, live object authority/lifetime,
simultaneous SMP and compiled runtime completion remain open. Canonical
IR/BTF/images are reused in place; there is no product edit, new native entry,
new KOperation, changed checker limit or whole-image batch.

[Analysis](analysis.md), [measurements](measurements.csv),
[coverage](coverage.csv), [native](native.csv), [cases](cases.csv),
[attempts](attempts.csv), [code comparison](code-comparison.csv).
Raw attempts are `results/proto-rwsem-count-20261014-01/` through `-03/`,
compressed with temporary work removed. C++ performs all IR transformations
and libbpf control; Python orchestrates and reports.

```sh
python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/run.py --out results/<fresh>
python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/extract.py --raw results/<fresh>
# Historical cleanup comparison:
python3 experiments/proto/archive/native-abi/rwsem-count-acquisition-steps/compare.py --before results/proto-rwsem-count-20261014-02 --after results/proto-rwsem-count-20261014-03
```
