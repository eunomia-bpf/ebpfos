# Binary-GCD source progress and stock proof cost

This analysis cites `results/proto-gcd-source-bound-20261011/`, including its
failed host build and first native KVM run. The question is whether a finite
source arithmetic loop becomes tractable through unfolding and independent
scalar calculation, without changing verifier budgets. It selects one saved
WK failure, not a new image census or product lowering.

## Source and bound

The selected `gcd`, ID 15447, comes from completed WK
`wk-20261011T002309Z`, cache key
`062f9b80dd503425775e69db95dab62dd2f7c7025f18666f91075e629bd5dd39`.
Its 303-slot body rejects for an infinite loop in that report.
[The WK row](wk.csv) retains the exact result. Source is
`lib/math/gcd.c`; its captured file matches the selected LLVM debug checksum.
The saved unit contains both efficient-FFS and shift-loop alternatives, selected
through a volatile static-key read. The complete body remains the baseline.

In the efficient branch, zero inputs return the other operand before
normalization. A nonzero operand is shifted by its trailing-zero count;
normalization leaves a positive odd integer. Operands equal to one have early
returns. At the loop header, both operands are positive odd values. Equality
returns their common value scaled by the original common power of two.
Otherwise let M be the larger and m the smaller. Their difference is positive
even. Removing its trailing zeros gives d <= (M-m)/2. The next pair is m,d,
so its sum is at most (M+m)/2. The sum here is mathematical, not wrapping u64
addition: the initial sum is below 2^65 and a nonempty positive pair has sum
at least two. Sixty-four continuing updates would make the sum less than two,
a contradiction. A conservative **65 header visits** therefore covers every
valid u64 input in this branch. This arithmetic argument is distinct from the
finite native checks and does not bound the unselected shift-loop alternative.

[shape.cpp](shape.cpp) takes 65 as a manually established experimental premise;
it does not infer or prove that bound automatically. The last backedge is
replaced by the existing exit. That extra exit cannot execute under the stated
source bound. The separate four-visit native control intentionally violates
that premise and is never offered to the verifier as a source-equivalent body.
No caller input cap is added to the 65-visit controls.

## Transformations and real guests

Five objects retain the same two-u64 physical root ABI:

1. Complete unchanged source, including the volatile static-key selection.
2. Efficient branch only, keeping its source loop and arithmetic.
3. Efficient branch unfolded for 65 visits.
4. Efficient branch with three scalar shift-count slices outlined as globals.
5. The outlined branch unfolded for 65 visits.

Selecting the efficient branch removes its source key test and unreachable
alternative in LLVM. It is a diagnostic fixed-branch contract, not a claim
that the key cannot change in the running source kernel. The separately run
native complete-source body is exercised with both key values.

Outlining follows the integer dependency slice that produces a variable
right-shift count. It clones same-block AND, constant shifts, addition,
comparison and select instructions, requiring one nonconstant input. The
three selected slices compute trailing-zero counts used in normalization.
Their helpers retain those actual LLVM instructions, use named u64 parameters
and results in debug/BTF, and are ordinary noinline globals. There is no
trusted arithmetic helper, new verifier analysis, substituted native call or
post-emission bytecode rewrite. The final common-power left-shift count stays
in the root. Outlining precedes unfolding, so repeated visits call the same
three helper bodies. [Function sizes](functions.csv) and [shapes](shape.csv)
retain the emitted boundaries and remaining loops. The helper bytes in the
outlined and combined controls agree.

Before unfolding, the corrected cloner forms loop-closed SSA: values used
outside the loop receive exit PHIs. It clones all loop blocks and remaps
carried/header and exit values for each visit, retaining early source exits
and source debug scope ownership. The original root ABI/source metadata stays;
new helper ABIs have their own retained named descriptions. LLVM verification
and BPF emission complete for all final objects.

Two final four-vCPU, 4-GiB KVM guests use canonical stock Linux 7.1.8 #10 SMP
PREEMPT, image `/workspaces/canonical/20261006-2d3e88d9f/image.bzImage` in place.
Clang/LLVM is 18.1.3; QEMU is 8.2.2. [Guest records](guests.csv) distinguish
native execution and stock loading. The saved diagnostic driver supplies
unrestricted scalar inputs. Stock level-two verifier logs preserve named
independent checks; the existing libbpf loader's 256-MiB log buffer changes
only diagnostic capacity. No BPF entry attaches or executes.

## Stock results and compiler costs

[Admission](admission.csv) records the completed recovered campaign:

| Control | Root slots | Additional helper slots | Processed instructions | Total / peak states | Verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| Complete source | 303 | 0 | 393 | 38 / 38 | infinite loop at 211 |
| Fast branch only | 263 | 0 | 390 | 38 / 38 | infinite loop at 207 |
| Fast, 65-visit unfolding | 4,545 | 0 | 140,841 | 15,052 / 3,127 | admitted |
| Fast, scalar outlining | 95 | 180 | 200 | 20 / 20 | infinite loop at 30 |
| Fast, outlining then 65-visit unfolding | 794 | 180 | 2,385 | 247 / 247 | admitted |

All root and helper LLVM stack sizes are zero. Each of the three helpers is
60 slots; their actual emitted bytes agree between the outlined and combined
objects. The entry is eight slots throughout. Loaded texts are 4,553 and 982
slots for the two admissions, versus their 4,545 and 974 root-plus-helper
slots before the entry. Failed objects have only assembled loader counts,
not successful translated-code queries. On success, errno can be stale; rc
is the success indicator. `global_functions=0` after failure means no query,
not that their emitted BTF lacks globals.

[Named checks](named-checks.csv) retain independent root successes for both
unfolded forms and all three helper successes in the combined object. The
three looping roots begin independent checks and fail. [BTF](btf.csv) retains
actual global linkage; no optional-BTF fallback occurs. Outlining alone reduces
root size but leaves an infinite-loop rejection. The source bound, rather
than an arbitrary caller range, makes the two acyclic forms admissible.

The combined object uses about 59 times fewer processed instructions and
4.7 times fewer root-plus-helper slots than unfolding alone. These are proof
work and static sizes, not execution cycles. Shared independently checked
helpers and changed root structure jointly produce the measured difference;
this control does not isolate every pruning decision or return-range effect.
The whole two-branch source remains rejected and no new WK admission is
credited. The branch premise and bound recognizer still need product work.

The unfolding-only log is 54,744,697 bytes, below the loader buffer, and the
combined log is 718,625 bytes. Both retain terminal summaries and named
successes. Log capacity and first rejection are not inferred from a preview.

## Interrupted stock transfer and recovery

The first stock campaign reaches `PROTO_RESULTS_BEGIN` after its five
sequential loader invocations. Its runner and guest then disappear before
`PROTO_COMPLETE`; no process exit record establishes why. An observed host
OOM-kill counter has no starting baseline and cannot attribute this loss.
The partial serial stream and its recoverable gzip/tar prefix remain in raw.
[Partial stock data](partial-stock.csv) retain three complete load records:
objects 2 and 4 succeed and 3 fails. Only 3 and 4 also have complete verifier
logs in that prefix. Object 2's recovered success record lacks a complete named
check/summary there; it is not substituted for the final independent result.
The two other outcomes are unavailable from that prefix.

[resume.py](resume.py) loads the unchanged saved five objects in a fresh
stock-retry guest and completes its entire output transfer. It reruns neither
compilation nor the corrected native executor. The final table above uses
this complete recovered campaign. There are ten loader invocations across
the two stock campaigns; five have complete final verifier records and three
have additional earlier small records. Recovered records for repeated objects
agree on rc and loaded counts. Incomplete evidence stays explicitly incomplete.

## Native correctness and failed attempts

[native.cpp](native.cpp) calls x86-64 builds of the exact saved original and
transformed LLVM bodies in a stock-KVM userspace process. A separately
implemented standard-library `std::gcd` reference supplies the
expected mathematical result. This libstdc++ implementation also uses binary
GCD, so the comparison does not supply an independent division-based algorithm.
These are private scalar inputs, not live calls into the kernel's exported GCD function.

[Native summary](native-summary.csv) retains four input groups: all 65,536
pairs of u8 values; 36,481 pairs of 191 unique width-edge values (zero, powers
of two, their neighbours, and u64 maxima); 8,192 deterministic random u64 pairs;
and 2,048 pairs with a common factor three. Total **112,257 pairs**, each
compared with six results: original efficient and original fallback branches,
fast-only, unfolded, outlined and combined. All **673,542 comparisons match**.
The four-visit control returns wrong answers on **12,360 pairs**.

[Visit histogram](visit-histogram.csv) records a separate native implementation
of the binary loop, checking the mathematical half-sum relation in u128.
There are zero observed violations and at most **63 header visits**; the
maximum includes `(9223372036854775809,18446744073709551615)` and the reversed
pair, whose GCD is three. These reference counts are not instrumentation of
original emitted code or a proof inferred from maximum observed visits.
[Selected cases](selected-cases.csv) contain deterministic samples plus the
largest-visit observations; complete inputs/results remain in raw.

Attempt 1 fails host C++ compilation: LLVM 18 makes BasicBlock's instruction
list private, and the initial source omits the header declaring the CFG
utilities. Public instruction insertion and `Local.h` repair those API uses.
No guest runs in that attempt.

Attempt 2 completes one native KVM guest but fails its comparison: **18,581**
pairs differ in both unfolded forms. The other four source/outlined results
remain correct. For `(9,3)`, the incorrectly unfolded exit returns nine where
source and oracle return three. The exit block directly uses the header's
value; copying incoming edges without an exit PHI leaves that definition from
the first visit dominating every copied path. Thus LLVM verification passes
while source meaning changes. Forming loop-closed SSA before cloning makes
each exit use the value from its actual visit. The full corrected native
comparison passes before any stock load starts.

[Attempts](attempts.csv), [failed counts](failed-native.csv) and
[failed examples](failed-examples.csv) retain the failure and repair separately.
The deliberately short control in the failed run has both an insufficient
bound and the exit bug; its old failures are not attributed to the cap alone.
The 12,360 cap failures above belong to the corrected cloner.

## Scope and retained evidence

There are four observed KVM guests in this raw directory: one failed native
comparison, one corrected native comparison, one interrupted stock transfer,
and one completed stock recovery. Three retain completion markers; the
interrupted guest does not. Attempt 1 is a host-only failure. Ten stock loader
invocations, with five complete final verifier records; zero BPF executions. Raw retains both attempts, original/cut IR and objects, native
input/result streams, complete verifier logs, actual BTF/stack output, source
snapshots, transport streams and work archives.

The efficient branch premise and manual source bound remain diagnostic
obligations. Any product transformation must infer the bound generically,
preserve the mutable key's alternatives and maintain all exiting values.
A native comparison is not an independently verified root or a whole-image
admission gain. No cycles or hardware costs are measured. Fourteen adjacent CSVs total 37,184 bytes and each
is below 1 MB; scratch duplicates retire only after this analysis and extracts
are pushed and their archives are compared byte for byte. Compressed raw stays.
