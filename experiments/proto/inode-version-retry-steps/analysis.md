# Conditional updates retain the failed-CAS observation

The question is narrower than a general continuation compiler: does the
core inode-version retry implement an ordinary atomic add, and what source
state separates a pending retry from a completed false result?

The existing WK row names `inode_maybe_inc_iversion`, prepared ID 13952,
38 own-body BPF slots and 45 loaded slots, with `infinite loop detected at
insn 32`. It has no blocking callee. This historical verdict comes from the
saved `results/wk-20261011T002309Z/per-function.jsonl.gz`, whose cached load
origin is `results/wk-20261010T201109Z`. [wk.csv](wk.csv) preserves the selected
row; this experiment did not rerun WK or transform that saved body.

## Source operation and controls

The source in `fs/libfs.c` reads `i_version`. If neither the original `force`
argument nor its queried bit is set, it performs `smp_mb()` and reads again.
At every retry it tests the current expected word; with no force and no
queried bit it returns false. Otherwise it tries to store
`(expected & ~1ULL) + 2`. A failed `atomic64_try_cmpxchg` writes the observed
word into `expected`; a successful attempt returns true. Thus source
completion depends on another writer, and a failed attempt can remove the
reason to increment. Neither object extent nor numeric word range bounds
the number of failed attempts.

[probe.c](probe.c) builds against archived Linux headers at `b809cfaaf37b`
and calls the matching existing native kernel's exported function. The
selected source body is obtained with `git show b809cfaaf37b:fs/libfs.c` and
saved as `source-function.c.gz`. The source-style reader preserves that
body's control flow, native `smp_mb()` and native atomic operation, with
instrumentation at reads and CAS attempts. Its staged writer runs in the
same thread immediately before a selected read or CAS. It is not a real
concurrent writer or a filesystem workload.

The step reader separates INITIAL, RECHECK and TRY. One dispatch permits
1, 4 or 16 phases; the outer native harness continues until DONE. Each pending
return copies the cursor out, zeroes its storage and copies it back. This
checks retained scalar state, not relocation of a live kernel object or a
compiled runtime transport. The original inode and immutable `force` remain
in the harness. Every phase call occurs with preemption disabled on the same
CPU; sampled CPU and preempt count agree at all returns. This is a direct C
call boundary, not a scheduler, tail-call, IRQ or RCU-boundary proof.

The input grid is eight raw words (0, 1, 2, 3, signed boundary values, and the
two largest unsigned words), both force values, six writer schedules,
0/1/5/65 scheduled writes, and three phase budgets: 1,152 comparisons.
Writers respectively add two, add two and clear the queried bit, add two
and set it, add two and toggle it, toggle the high bit, or set the queried
bit before the prelude's second read and subsequently add two. Raw setters
operate only on private inodes; none is published to a filesystem.
When the source returns before all scheduled writes, later writes do not
occur: for example, clearing the queried bit can stop after the first
failed CAS even when 65 writes were requested.

The four readers see separate private inodes and the identical schedule.
Source versus step compares return value, final raw word, event count and
the complete event arrays, including read values, writer changes, explicit
barriers, CAS expected/new/observed words and success, and final answer.
The arrays hold 1,024 events; the longest measured source has 136, so no
recorded comparison truncates its trace. Linux's uninstrumented exported
function additionally runs on each original stable input, compared with
the independent flag-and-increment formula. It does not supply an oracle
for the staged intermediate mutations.

Two explicit negative implementations establish why the cursor matters:

- `stale_expected` resets expected to the initial/prelude word before every
  attempt. Its diagnostic watchdog stops after 256 attempts and reports
  -2, a lack of source completion. It is never installed as Linux behavior.
- `add_substitution` keeps the initial checks, then replaces the retry by
  atomic add of two. It cannot clear the queried bit and cannot re-evaluate
  the CAS failure observation. This tests an actual wrong implementation,
  rather than deriving a counterfactual from the correct result alone.

## Native measurements

[cases.csv](cases.csv) records every comparison; [summary.csv](summary.csv)
has the aggregate and each force/writer group.

| Observation | Cases / count |
|---|---:|
| Source/step answer, word or event mismatch | 0 / 1,152 |
| Final true / false | 840 / 312 |
| Failed CAS followed by final false | 72 |
| Pending returns, summed over the grid | 6,760 |
| Cases with pending then final true | 484 |
| Maximum phase calls / CAS attempts / failed attempts | 68 / 66 / 65 |
| Wrong stale-expected answer or final word | 684 |
| Stale-expected diagnostic watchdog expirations | 612 |
| Wrong add answer or final word | 744 |
| Wrong add Boolean answer alone | 72 |
| Exported Linux stable-control mismatch / context mismatch | 0 / 0 |

The finite writer schedule bounds this experiment, not Linux retry counts.
Repeated phase budgets intentionally repeat each underlying input. The
16-byte native cursor stores expected word, phase and answer; the full
reader harness is 33,384 bytes because it includes the private inode and
trace array. Neither size measures product stack use or a complete typed
continuation ABI. [shapes.csv](shapes.csv) keeps these scopes explicit.

## Stock scalar progress control

[progress.bpf.c](progress.bpf.c) uses one 32-byte private `.bss` map record,
including the word under test, expected value, force, phase and answer.
One build has the source-style unbounded CAS loop. The other performs only
one INITIAL, RECHECK or TRY phase per entry and returns -1 for pending.
There is no added source exit, loop budget or new verifier semantic.

| Fixture | Loaded BPF slots | Processed | Total / peak states | Result |
|---|---:|---:|---:|---|
| Source-style unbounded | 40 | 196 | 9 / 9 | infinite loop at instruction 30 |
| One phase | 67 | 76 | 7 / 7 | admitted |

[admission.csv](admission.csv) preserves the libbpf result and full verifier
statistics. The successful row's errno 22 is stale; rc 0 reports admission.
Its one global function is the entry itself, not a separately verified
typed inode export. Both load controls use the same unchanged canonical
stock image and fixed map extent. No BPF entry executes in this prototype.

This C fixture checks scalar progress and atomic-CAS admission, not a C++
transformation of the saved WK body. Its barrier is an empty compiler
barrier; it does not represent the native source's full SMP barrier.
Consequently the admission cannot establish faithful inode code generation
or ordering. The native reader executes the source's real barrier. A product
lowering still needs its complete ordering, typed inode reference, original
immutable arguments, legal context and compiled re-entry until completion.

## Guests, failures and raw paths

[guests.csv](guests.csv) records actual uname strings: native Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63`, built October 3, one vCPU and 1 GiB;
canonical stock Linux `7.1.8 #10`, built October 6, four vCPUs and 4 GiB.
GCC is Ubuntu 13.3.0; Clang/BPF is Ubuntu LLVM 18.1.3, `-mcpu=v3`.
The libbpf loader uses canonical `libbpf-current-cc0b.a` and a 256 MiB,
level-2 diagnostic buffer. Only diagnostic storage changes; budgets do not.

Raw root: `results/proto-inode-version-retry-steps-20261011/`:

- `native-output.tar.gz` and `native/kernel.log.gz`: all executed comparisons,
  completed module load/unload, source/event mismatch counters and state sizes.
- `stock-load-guest-output.tar.gz`, `loads/{0,1}.verifier.gz` and corresponding
  JSON files: two actual stock load controls. Their bytecode is in `work.tar.gz`.
- `native-serial.log.gz`, `stock-load-serial.log.gz`, native config/compile header,
  guest commands, compiler/build/disassembly logs and source snapshots: setup.
- `wk-row.json.gz`: selected historical WK row, not a new whole-image run.
- `attempt-0.json.gz`, failed native/BPF build logs and initial/failed source
  snapshots: preparation failures preserved separately from completed guests.
- `work.tar.gz`: compressed source/build scratch, modules, loaders, objects and
  small initramfs contents; it contains no copied kernel image, IR or BTF.

[attempts.csv](attempts.csv) retains three host preparation errors: the header
archive has no `fs/libfs.c`, the initial CSV printk lacked a conversion, and
the BPF variable `license` collided with its section name. The selected git
source, corrected format and `_license` symbol fix those setup errors.
Exactly two KVM guests ran; the stock-only correction reused the completed
native measurement. All raw is compressed and retained; analysis and CSVs
must be pushed before retiring any own scratch.

The useful compiler conclusion is to distinguish a recoverable supported
atomic operation from a conditional source retry. A finite step makes the
submitted scalar proof tractable, but pending work retains the updated
expected value and source decision. An add or silent false-on-exhaustion
cannot substitute for that protocol. This prototype makes no whole-image
admission gain, performance, SMP correctness or product-fix claim.
