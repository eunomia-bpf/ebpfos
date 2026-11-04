# Wide-division compiler prototype

The largest remaining demonstrated scheduler expansion is the nonzero-high
128-by64 divide in `cputime_adjust`. The older guard only fixes zero-high
inputs. This prototype replaces the nonfaulting arithmetic path with two
32-bit quotient digits and bounded corrections, expressed entirely as normal
BPF word operations. There are no new timings, verifier extensions, native
algorithm calls or special JIT code.

The LLVM prototype checks the exact old64-round recurrence, bit order,
subtraction, purity and sole quotient live-out. It freezes high/low/divisor
once, tests divisor!=0 and high<divisor, then computes the quotient with the
new arithmetic. Every other input follows the original loop unchanged. This
preserves the previous compiled fallback; it does not establish native DIV
fault equivalence on zero/overflow inputs. The arithmetic argument concerns
DIV's nonfaulting domain. The existing constant-small-divisor producer rule
is not changed. The real scheduler prototype selects one function by name;
product integration must use the existing generic DIV64r instruction recognizer.

[digit_quotient](helper.cpp) has three scalar arguments and no memory/native
calls. The outlined and inlined forms both pass. Inlining removes its call
and entire frame, but raises caller spills7/56B→10/80B. The outlined caller
retains7 slots and the helper adds one8-byte slot. Their static stack operands
are14+5 outlined versus27 inline. A smaller frame does not establish a faster
function. The selected inline whole object is14 JIT bytes smaller than the
outlined object, with7 more BPF slots and26 more processed instructions.

| Form | Whole JIT B | BPF slots | Processed | Reachable functions |
|---|---:|---:|---:|---:|
| Previous composition |23339|3562|43940|143|
| Digit helper |24082|3741|43304|144|
| Inlined digits |24068|3748|43330|143|

The retained IR predates the current source-stage zero-high/product shortcuts; those newer P/U stages are not rerun here. Their nonzero-high path still uses the old bit loop, but these counts are not a delta against WK's newest compiler/image.

The baseline ELF is exactly the previous binary-result integration. All137
original bodies remain;136 untouched originals plus five support bodies match
after direct-call relocation. Only the measured source body changes; the cold
load driver differs by map-address relocation. [changes.csv](changes.csv),
[identities.csv](identities.csv) and[driver-relocations.csv](driver-relocations.csv)
retain the comparison. No canonical IR, BTF or image is copied.

## Machine paths

The native whole body has61 static instructions; baseline177, outlined
caller183+helper241, inline414. The five static DIVs in each new form belong
to alternative zero-high, small-divisor and normalized paths. A normalized
wide path executes two. The original64-round loop remains only on the fallback.
[paths.csv](paths.csv) derives conservative machine-CFG bounds60 native,
1936 baseline,332 outlined(including186 helper),320 inline. These are upper
bounds over returning division paths, ignoring correlations between scalar
branches. Baseline permits63 traversals of its sole back edge; new paths
exclude that loop. External native bodies are shared and count as one call
or tail jump here. Do not interpret these bounds as actual counts on any
input or convert them to nanoseconds.

Every JIT instruction and the native function are retained in the adjacent
instruction tables. The unchanged baseline reconciles instruction by instruction
with the earlier complete ledger:38 partial-product instructions,28 per divide
round,26 protected-read instructions,14 spill/reload operands,6 NULL-path
instructions, four saved arguments and entry/frame/source control. The new
code replaces repeated divider work with normalization, quotient estimates,
corrections and word DIV setup. It keeps partial products, protected reads,
NULL failure paths and native lock operations. [origins.csv](origins.csv)
separates these categories. There is no saved loop state outside the stack.

All actual native caller functions are dumped again from the same ELF and
all selected call bytes match the earlier census. The native unlock is a tail
jump; the compiled function calls then returns. The existing binding adds
native ENDBR plus direct JMP, then the JIT entry, with no lookup, lock or
argument adapter. [call-path.csv](call-path.csv) checks both switched versions.
From the source CALL/tail-JMP, conservative bounds are61/1939/335/323. Full
caller instructions and both native lock bodies remain in raw output.

## Execution and safety scope

Separate KVM native and BPF arithmetic guests produce identical complete
65,536-record streams, not just checksums:9,980 zero-high,5,236 small-divisor
and50,320 normalized wide cases. The ordinary syscall BPF fixture admits at
879 processed instructions/223 slots, executes every case, preserves all
input words and checks both64-bit outputs. Three invalid fixture inputs are
refused without changing result words; that fixture policy is not inserted
in Linux. A prior879-instruction admission stops at an info-query mistake
before execution. [attempts.csv](attempts.csv) preserves every failed stage.
The socket fixture initially used an unavailable program type(CONFIG_NET=n),
and separate linkage/BTF setup mistakes precede any arithmetic verdict.

The million final host comparisons match native DIV. Exhaustive small-word
models cover8,454,176 cases; two corrections always match and one correction
fails130,663 cases. Those finite checks support the arithmetic argument,
not an exhaustive64-bit proof. Seven wrong bounds/bit orders/comparisons,
extra memory effects and extra live-outs refuse before emission.

Ten complete scheduler-object loads across six successful inspection/switch
KVM guests retain372 writer rows each. The inline switch has135 bindings,
93 logic/42 stubs, zero observers/errors, one closed rollback journal and
540 matching entry/prefix records. Six IR loads, four stores, two inline
assembly sites and two native calls remain in every source form. The scalar
arithmetic execution is not a differential of scheduler state or a new hit
count. No new source member or complete scheduler module becomes active.

WK's latest completed253-admission table still admits `cputime_adjust`, with
incomplete closure. This retained RT137 component is not that newer object
or RT's whole827 source unit. Its image binary still has the historical2048
subprogram cap, upstream parent256. We change no check, contract or budget;
these are diagnostic results, not a coherent upstream-limit replay or a
proof of few-ns cost. [verifier-limit.csv](verifier-limit.csv) retains the
actual comparison.

Raw: `results/proto-sched-wide-digit-division-20261016-01/`, including compressed
native/JIT/verifier output, arithmetic rows, compiler/recognizer controls and
switch evidence. Expanded build/work files are packed after readers exit;
finished raw retirement follows publication of this analysis and extracts.

After publication and zero readers, finished raw output was retired;
[cleanup.md](cleanup.md) and[cleanup.csv](cleanup.csv) retain exact totals.
The committed machine-code and result tables remain available.
