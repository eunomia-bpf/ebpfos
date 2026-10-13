# Private operand storage preserves the source progress promise

The original `iter_div_u64_rem` now admits in a same-image KVM compiler pair.
Before rejects its infinite loop at instruction15; after the named original
body passes. Both inputs have24 BPF slots and process19 instructions at
unchanged limits. **One focused original admission gain; next containing WK
acceptance pending.** All **2,050/2,050** completed results and output guards
match the original source on separate native Linux, including two actual
32-bit quotient wraps after more than four billion iterations.

[24-row CSV](private-loop-progress-20261013.csv),
[orchestration](private-loop-progress-20261013.py),
[extractor](private-loop-progress-extract-20261013.py).
Raw is compressed under `results/u-private-loop-progress-20261013/`:
before/after objects and plugins, selected source, verifier/serial logs,
native/BPF outputs and artifact hashes. The canonical IR, BTF and images are
read in place; only one selected function unit is extracted. No whole-image
batch ran.

## Generic compiler rule

The existing early source-progress audit was too conservative about private
stack operands. This source subtraction loop keeps its dividend in one local
word and uses an empty tied operand binding. That binding has no machine
instruction or side effect, but may transfer its input into its private
output storage. Normal private loads/stores also supply no observable
iteration progress. The original loop's `llvm.loop.mustprogress` therefore
excludes an infinite zero-divisor execution, as it does for scalar SSA loops.

`source_loop_progress.h` now recognizes single fixed scalar allocations
whose every address use is known and nonescaping. Empty bindings are checked
through LLVM's constraint parser: indirect private operands, exactly typed
tied outputs, no side effect, unwind, stack alignment or memory clobber.
The audit runs before assembly/effect lowering. The existing late subtraction
rule still requires pure arithmetic, the source no-underflow entry, invariant
divisor and final-only accumulator uses before forming quotient/remainder.
No function-name condition, source exit, loop cap or new KOperation is added.

For source-defined positive division, the complete quotient controls the
64-bit remainder and its conversion controls the original 32-bit counter.
The output store remains after source completion with its existing checked
nonnull, writable eight-byte argument contract. Zero is not executed in the
differential: an infinite private zero path violates the original promise.
An effectful, escaping or unpromised loop receives no new fact, so its
existing zero behavior remains. The rule and exclusions live in
[subtraction-loops.md](../../docs/idioms/subtraction-loops.md).

## Executed evidence

WK's completed `163930Z` row already records this original body's loop-bound
failure at instruction15. The comparison uses its selected source from WK's
prepared `212637Z` input, the same frozen remaining compiler consumers,
source argument permissions and Linux L1 image. Only the loop plugin changes.
Actual four-CPU/1-GiB KVM checks use LLVM18.1.3, BPF v3 and libbpf's C API.
The verifier instruction limit stays1,000,000.

| Actual KVM input | Verdict | Processed | States |
| --- | --- | ---: | ---: |
| Original body, prior source audit | Reject: infinite loop at15 | 19 | 2 |
| Original body, private-word audit | Named original body admits | 19 | 2 |
| Successful differential object | Original global independently checked; execution passes | 22 | 2 |

The L1 image SHA256 is
`537ff702503673968d16bad4a5c1b271692e0a2e397764b04bde88f31aa7a9b6`;
the separate native image is
`b068d04e3e74e261e0965cd01ffe4f54b0ce3c3b590388b64130ab5476a0cba3`.
The native executor calls the unmodified extracted x86 LLVM body. The BPF
executor calls the compiled original body on private output storage. Inputs
cover bypasses, positive divisors1/2/3/7 and upper 32-bit values, quotient
counts through1,023, maximum64-bit dividend, and the two long wrap cases.
Returned quotient, full remainder, input bits and both adjacent guards match.
This is not installed clock/CPU execution, a timing result or a BusyBox run.

Thirteen source controls pass: private memory and its tied empty binding
qualify; escaped, volatile, atomic, shared, side-effecting, nonempty,
memory-clobber, unmatched-output, leaked-register, unpromised and function-only
cases refuse. Four earlier source-progress controls pass, including an erased
source effect whose zero loop must remain. Mixed-width and guard tests each
match4,096 host arithmetic outputs, with their existing exclusions and zero
paths retained. The repaired `tk_xtime_add` object is byte-identical to its
previous actual KVM input; no repeated execution is claimed for that control.

The diagnostic wrapper initially failed to link because its `wchar_size`
module flag differed. Matching the canonical `-fshort-wchar` repairs it;
`diff-link-wchar-failure.log.gz` retains the failed attempt. Source module
flags were preserved.

Manual annotations **+0, total1**; inferred original loop-progress facts
**1**; new KOperations **0**; kernel changes **0**. Field nullability,
typed-pointer storage, zone/ring producers and compiled completion remain
unchanged obligations. WK owns whole-image admission, closure and BusyBox
counts; no whole-image gain is reported from this scoped pair.
