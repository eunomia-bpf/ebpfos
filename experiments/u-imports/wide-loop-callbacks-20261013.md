# Finite loops with wider source interfaces

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Use the existing checked scalar argument packet ABI for finite-loop steps with more than four source arguments | **Original `__zone_watermark_ok`: 8,193-jump rejection before; admission at 446 processed after. One isolated gain; containing WK and BusyBox measurement pending.** | **2,048 complete calls match the unchanged Linux body built natively and run in a separate KVM guest.** |

WK assigns this common-core predicate a jump-limit failure; its common closure
appears in 14,348 image closures (overlapping). Both loops already have source
bounds. The previous loop rule rejected the six-argument interface even though
the compiler's existing scalar packet pass supports it. The generic C++ rule
now checks that same layout for the step's additional state pointer. All
pointers and checked byte-count relations must stay in argument registers;
only scalar arguments may enter a packet. Unsupported interfaces keep their
source bodies. No function names select the rule. The packet layout and the
source size-tag reader now live in shared LLVM-only headers; their existing
semantics are unchanged.

The original call uses 96 bytes of private state and saved arguments, including
48 bytes of independently checked scalar state. Two synchronous helper levels
cover the entire proved bound: 6,442,450,977 visits. The retained source exits
stop the helper composition when the ordinary call finishes. This number is
a source bound, not a work allowance; no Linux operation is truncated. The
source pointer, scalar widths, nullability and writer contracts remain checked.
The [existing rule argument](../../docs/idioms/constant-loop-counts.md) records
the ABI conditions and selection limits.

One final group checks both zone objects and all six requested BusyBox
functions in a four-CPU/4,096-MiB KVM guest:

| Original | Emitted slots before / after | Result |
|---|---:|---|
| `__zone_watermark_ok` | 178 / 304 | Before: 323,447 processed, 3,854 total/peak states, 8,193 jumps. After: 446 processed, 31 total/peak states; all six globals checked. |
| `_find_last_bit` | 242 / 242 | Prior admission retained at 505 processed, 56 total/55 peak states. |
| `_find_next_zero_bit` | 147 / 147 | Infinite loop at 66 processed. |
| `pcpu_chunk_refresh_hint` | 341 / 341 | Infinite loop at 53 processed; real child bodies retained. |
| `ktime_get_coarse_real_ts64_mg` | 56 / 56 | Infinite loop at 57 processed. |
| `strcmp` | 37 / 37 | Infinite loop at 37 processed. |
| `__lookup_mnt` | 70 / 70 | Infinite loop at 117 processed. |

The six regenerated objects and field-authority tables are byte-identical to
the preceding short-loop checkpoint. Their verdicts are unchanged. This is one
scoped gain, with no claim to have closed the remaining five BusyBox loops.

The before diagnostic filled all 8/16/32/64-MiB level-2 logs and the old
8-MiB level-1 fallback. The generic measurement loader now retains incomplete
level-1 attempts and retries with more diagnostic storage, up to 256 MiB.
Here 8 and 16 MiB fill; 32 MiB records the complete jump rejection. All attempt
records retain their capacity, level and full flag. Neither the verifier's
1,000,000-instruction work limit nor its jump limit changes. The final after
verdict uses an ordinary 8-MiB level-2 log with every named global success.

Execution uses the selected original Linux function, not a rewritten predicate.
The test layout tool reads its actual LLVM zone/free-area layouts; a private
1,216-byte buffer supplies reserved pages, low-memory reserves and free-order
counts. The source function remains public through ordinary specialization;
the test adapter matches its actual calling convention. All eleven valid
orders, three classes and nine flag combinations are covered; 788 calls return
true and 1,260 false. Native and eBPF results, unchanged inputs, a once-only
prefix increment and both guard words match in all 2,048 records. List heads
are NULL, representing nonempty lists for this comparison-only predicate.
Empty linked lists and live kernel zone ownership are outside this fixture;
the original independent body check retains those paths.

The first fixture internalized the predicate, causing optimization to capture
its private map and remove the pointer argument. The resulting independent
step rejects an unbounded map offset before execution. That refused
specialization is retained in `first-fixture/`; preserving the measured public
boundary fixes the experiment's scope without adding source checks. The final
fixture independently checks the original source and step at 508 processed.
Host diagnostics also cover 384 complete wider-interface calls with observable
stores, three positive interfaces, two refused pointer/size layouts, and the
existing argument-packet and bounded-loop regression controls. Host results
are diagnostics; the execution claim comes from the separate KVM boots.

Raw evidence: `results/u-wide-loop-callbacks-20261013/`, including compressed
filled logs, complete verdicts, first fixture, final execution records,
commands, selected inputs and `compiler-and-selected-inputs.tar.gz`.
[CSV](wide-loop-callbacks-20261013.csv) has 2,064 rows, below 1 MB. The frozen
compiler rebuild reproduces the checked original object, field-authority
table and executed fixture object byte for byte.
[Replay](wide-loop-callbacks-20261013.py): restore the archive under
`.build/u-wide-loop-callbacks`, then run `build --frozen`, `controls`, `prepare`,
`group_prepare`, `fixture`, `native`, `bpf`, `scope`, `readback`. Canonical IR,
BTF and images remain in place; no whole-image batch is run.

Compiler: LLVM 18.1.3, retained `025513Z` lowering recipe and frozen products,
with only this loop/packet refactor replacing its two passes. Original zone
input comes from WK's prepared `084455Z` unit. Scoped verifier: Linux L1 image
SHA256 `11d33b167c3eff45a75a9aaeae7329227c53f093c60fb1d7ebb2984477d41ab2`,
with the approved generic typed-store/argument contracts and unchanged stock
analyses and limits. Separate native image:
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
This is no all-eBPF boot or BusyBox execution claim. The active `084455Z` WK
compiler predates this rule; whole-image acceptance remains pending. Manual
annotations added **0**, existing total **1**. New KOperations **0**.
