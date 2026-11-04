# Analysis of the finite-mask unfolding experiment

This analysis and the five adjacent CSVs cite
`results/proto-core-mask-unfold-20261011/`. Four real one-vCPU, 4-GiB KVM guests
ran: stock admission; two unsupported canonical execution attempts; and a
successful native/BPF comparison on the existing L1 test image. No whole-image
compile/load batch ran. The result is one scoped core-body admission under the
stock verifier, with a separate bounded execution comparison.

## Selection and frozen input

WK's completed `222602Z` report has 222 jump-complexity and 193 infinite-loop
messages, rather than the coordinator's historical 215/187 cohort. Its CORE
row for `hrtimer_bases_first` still has 139 slots and an infinite-loop failure.
This timer function is small, but directly represents a source shape in the
critical core-loop cluster. The earlier U experiment had already tried exact
population-count progress and a SWAR scan, with zero admissions. This
prototype asks a different question: full source-bounded unfolding after the
normal recipe, rather than another arithmetic counter before O2.

The actual comparison input is the preserved single-body
`u-bit-iteration-20261010/payload/baseline/types.bc` inside
`results/u-bit-iteration-20261010.tar.gz`, from WK's `035509` recipe. The native
oracle uses that archive's `payload/source.bc`, retaining the original Linux
body and native `bsfl` assembly. These are derived units, not copies of the
canonical full IR. No live dirty product pass was compiled or imported.
Consequently this is not a replay of the current WK compiler or a current WK
admission-count update.

`baseline.bc.gz`, `native-source.bc.gz` and the source snapshots retain those
inputs. Ubuntu Clang/LLVM 18.1.3 and `llc-18 -mtriple=bpf -mcpu=v3` generate all
three BPF objects. The ordinary WK entry and its real read helper remain;
there is no callee stub. No program bytes are rewritten after code generation.

## Source bound and transformation

The Linux `for_each_active_base` macro scans the active word, selects its
lowest set bit, visits that clock base, clears that same bit, and repeats
while the word is nonzero. The carried word is `unsigned int`, 32 bits here.
For a nonzero word, clearing its selected set bit reduces population count by
one. Initially it is at most 32; zero skips the body. Thus no defined mask
walk can take a 33rd visit. The bound follows from word width and selected-bit
removal, not a chosen work cap or an assumption that all callers pass eight
bits. The real eight-clock-base object contract remains a separate question.

`unfold.cpp` implements generic CFG cloning for one loop with one latch and
no nested loops. It takes a function and an **externally established maximum**;
it does not implement a generic recognizer or prove arbitrary supplied bounds.
For this manually inspected source shape, it clones the three loop blocks into
32 visits, remaps every instruction and carried PHI, reconnects successive
visits, and preserves all original early exits and exit PHI values. The final
backedge becomes the exit because its source condition cannot be true after
32 selected-bit removals. All reads, stores and calls in each reachable visit
retain their source order. There is no runtime range guard or truncated retry.
The root has 102 blocks and zero loops immediately after unfolding, as
[transform.csv](transform.csv) records. Ordinary `instcombine,simplifycfg`
produces the cleanup control; no O2 loop rerolling follows this late transform.

The mathematical rank argument and structural cloning explain preservation
for this source shape. The bounded execution comparison below checks concrete
values and writes; it is not a whole-domain proof. Any future product pass
must establish the complete scan/mask relation automatically, preserve that
fact across earlier transformations, and decline unrelated loops. The
experimental CLI premise is not a safe generic product interface.

## Stock verification

[admission.csv](admission.csv) records every load, body/program slot count,
state summary, stack size and exact raw members. The ordinary libbpf loader
uses the guest's unmodified BPF_PROG_LOAD path and a 256-MiB level-2 diagnostic
buffer. This changes log storage only. It retains the independent named-body
checks; successful logs explicitly mark `hrtimer_bases_first` safe for its
prototype. The source read helper also verifies independently.

The original 139-slot body stops at instruction 68 with an infinite-loop
message after 151 processed instructions, 12 total/peak states and `rc=-22`.
The 2,717-slot unfolded body admits after 21,908 processed instructions,
1,259 total states and 925 peak states. Cleanup uses 2,693 slots, 20,170
processed instructions, 1,380 total states and 933 peak states. Maximum states
per instruction is four for both accepted controls. All use 24 stack bytes.
Total loaded program sizes are 156, 2,734 and 2,710 slots respectively.

Both accepted logs are complete, approximately 9.7/9.9 MB, below the diagnostic
buffer. Neither reaches the unchanged 1,000,000-instruction work limit or the
8,193 pending-jump stop. The loader's observed `errno=22` persists on successful
loads; it is stale library state, not an error from a successful syscall.
`rc=0` and independent safe-body diagnostics determine those verdicts.

The code-size price is 19.55 times original before cleanup and 19.37 times
after cleanup. These are static costs, not JIT timing or throughput results.
Unlike the earlier basic-block arithmetic cuts and exact-count controls, this
representation removes the verifier's need to track mask progress around a
backedge. It does not establish that all 193 loop failures have such a bound,
or that full unfolding is economical for large bodies.

## Execution comparison and unsuccessful attempts

[guests.csv](guests.csv) identifies every guest and its command/serial path.
Canonical stock is Linux 7.1.8 #10, image hash `b068d04e...`, read in place.
Both unfolded objects load there, but **neither executes there in this study**.
The first comparison harness passed `repeat=1`, an option the syscall test API
would reject on a test-run-enabled kernel; it also failed to record individual
API errnos. Its controller recorded 4,096 failed invocations per variant and
zero completed comparisons. The provisional diagnosis attributing that run
to `repeat` alone is withdrawn: its actual individual errno was not recorded.

After removing `repeat`, the same canonical image reports actual test-run
`rc=-524, errno=524`, again for all 4,096 requested cases per variant. The
canonical NET-disabled configuration lacks a usable syscall test-run method.
This is the already documented [test-run limitation](../../../../../archive/lessons/test-run-not-execution.md),
not a verifier rejection. Both attempts, frozen harness versions and output
archives remain. The initial LLVM helper build also failed because LLVM 18's
`LoopInfo` lacks `size()`; its compressed log precedes the corrected build.
The first CSV extraction failed on terminal escape bytes before `uname`; the
corrected report locates the uname substring without altering raw serial.

The final comparison uses the existing
`.build/wk-typed-store-094d11884/image/arch/x86/boot/bzImage`, Linux 7.1.8 #1,
image hash `2c012576...`. This is the L1 test image, including the landed generic
typed-store checks and working syscall test API, **not the canonical stock
admission image**. There is no kernel modification by this prototype. The
same two objects load and execute there; no bytecode or function substitution
is used to make the comparison work.

`oracle.cpp` adds only a standard C ABI wrapper to the archived native
function; its original instructions, including `bsfl`, remain. The C++
controller supplies private clock-base records, invokes the native body on a
separate copy, then invokes the BPF entry and reads its map outputs. The real
LLVM source layout supplies the offsets in [layout.csv](layout.csv): CPU base
640 bytes, clock array at 64, clock stride 64, expiry/offset at 24/56 and next
timer pointer at 48 within each clock base. The BPF entry's globals retain
640 bytes of input, the mask and two full-width outputs. Map extent and symbol
offsets agree with the actual object; no 32-bit return channel stands in for
the 64-bit expiry or pointer.

Each variant completes all 256 masks of the real eight-clock array against
16 deterministic patterns, 4,096 cases each. Patterns include equal expiry,
negative expiry, NULL next pointers, an already earlier/equal result, and
varied signed offsets without overflow. All have zero expiry/pointer
mismatches, zero changes to input clock records, zero nonzero entry returns
and zero test-run errors. The case table is [differential.csv](differential.csv),
including the unsuccessful attempts. It covers finite private records, not
concurrent live timers, arbitrary lifetime facts, the full 32-bit mask domain
as a valid eight-clock object, or a booted compiled kernel.

## What remains

This is a measured way to admit one actual finite core mask walk at unchanged
stock budgets. It is not an installed rule, an automatic matcher, a whole-image
closure gain, or a performance result. Source-derived unfolding can be
considered alongside independently verified function splitting when small
finite bounds exist. External retries, parking loops and tree traversals need
other progress/context arguments. The canonical list/tree phase study is
already published; its unresolved write/lifetime facts remain with U. The
next prototype should address another concrete critical-path shape before
moving to the outstanding per-CPU typed KOperation question.

Raw objects, full logs, serial streams, both failed comparison archives,
source versions, layout header and generated work are compressed under the
single cited run root. Only byte-exact archived scratch may be retired after
this analysis and all CSVs are pushed; compressed raw remains.
