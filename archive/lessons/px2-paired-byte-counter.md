# An 8-bit countdown lost admission despite a 0–31 source range

A source range that fits in a byte does not guarantee that BPF code generation preserves a verifier-visible progress relation. Separate masked and carried register values can make a small countdown much harder to verify, even though the source computation remains bounded.

## What happened

On 2026-10-10 [8b98e50e](https://github.com/eunomia-bpf/ebpfos/commit/8b98e50e) retained the admitted controls and all failed byte-counter loads below. This workstream did not rerun them.

[Prototype and analysis](../../experiments/proto/archive/native-abi/paired-byte-counter/analysis.md),
[eight-row CSV](../../experiments/proto/archive/native-abi/paired-byte-counter/results.csv), raw
`results/proto-paired-byte-counter-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

A pure paired 64-bit recurrence with an odd tail compared unsigned
8/32-bit countdown counters, static/global linkage and two caller-mask
arrangements. Source count is explicitly 0–63, so either counter starts
at 0–31 and never decrements zero. Four u32 programs admitted and matched
16,384 native cases; all four u8 programs failed. No byte-counter execution
result or JIT size was obtained.

## Root cause

LLVM retained an i8 loop-carried value. The BPF backend decremented `w2`,
then copied it to `w5`, masked the copy with 255 and tested that copy for
zero. This added two loop instructions, growing callee slots 19→21 and
whole-program emitted slots 81→83. The 64-bit arguments, paired arithmetic
and odd tail stayed unchanged; caller bytes matched before relocation.
Retained rejection traces show `w2` near wrapped 32-bit values while the
continuing branch refines `w5` to nonzero low-byte ranges. Inference: this supports a
loss of the useful relation between the carried counter and the exit test;
it does not establish an unsound verifier analysis or incorrect execution.

The terminal diagnostic was `The sequence of 8193 jumps is too complex.`
The stock pending-path stack limit is 8,192, not a runtime iteration cap
or a static BPF instruction limit. Processed counts were 386,747 for
ascending static, 150,176 for descending static and 120,257 for globals;
all below the 1,000,000 instruction-processing budget. Maximum states per
instruction were four; total/peak states reached 5,532/5,531, 2,148/2,148
and 1,724/1,724 respectively. The u32 controls processed only 330/322/259.

Initial 8-MiB level-one logs saturated and returned ENOSPC. Re-loading
only the same four failed objects with stock statistics-only output
returned E2BIG, with identical instruction/state counts and complete
196–261-byte logs. Static logs additionally retained the earlier
`arg#0 reference type('UNKNOWN ') size cannot be determined: -22` warning;
the shared diagnostic helper selected it as the first diagnostic, so the
CSV also records the actual terminal jump error separately. All original
outputs remain retained. [Related logging lesson](px2-verifier-log-capacity.md).

The [32-bit counter control](px2-loop-counter-width.md#px2-paired-counter-width) saved JIT bytes
without changing proof work; narrowing further to a byte instead enlarged
code and lost admission. A compiler must inspect the generated progress
value and exit test, not choose a width solely from the source range.

## Options and trade-offs

Retaining the 32-bit internal counter preserved source work and admitted in all measured caller forms. Narrowing it to eight bits requires extra low-byte operations here and lost stock admission, so source representability alone does not justify this choice. A faithful generic canonicalization could keep the tested progress value related to the carried value, but would require its own semantic argument and code/admission controls; no such product repair was demonstrated. Raising the pending-path budget would weaken the required stock model. [Design P2/P3/P4](../../docs/design.md) requires preserving Linux work and existing verifier limits, while P6 needs execution measurements unavailable for these rejected byte programs.

## Decision and rule location

The [prototype](../../experiments/proto/archive/native-abi/paired-byte-counter/analysis.md) remains a negative control, with no product narrowing rule or WK credit. [Design Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) own failed-load scope and unchanged stock semantics.

## Notice it early

Follow the register used by the exit branch and the register carried to the next iteration, including copies, masks and spills. Retain the terminal diagnostic separately from earlier BTF warnings. Check buffer saturation and actual errno before interpreting proof budgets; a short statistics-only retry can clarify the same rejection without changing bytecode or limits.

## Related lessons

[Paired counter width](px2-loop-counter-width.md#px2-paired-counter-width), [checked index copy](truncated-index-check-copy.md), [verifier log capacity](px2-verifier-log-capacity.md), [unreadable-register diagnostics](unreadable-register-diagnostic.md).

No verifier budget or semantics changed, and no product rule/WK gain was
claimed. Single retry verification times are observations, not a benchmark.

<a id="px2-paired-byte-up-counter"></a>

<a id="px2-paired-byte-up-counter-an-admitted-byte-source-loop-actually-used-a-widened-64-bit-counter"></a>

# An admitted byte-source loop actually used a widened 64-bit counter

The source counter type does not identify the progress value that the stock verifier sees after optimization. An admitted source-byte loop can have a wider emitted counter, so its result cannot answer whether a retained byte-width loop admits.

<a id="px2-paired-byte-up-counter-what-happened"></a>

## What happened

On 2026-10-10 [cf2a02b8](https://github.com/eunomia-bpf/ebpfos/commit/cf2a02b8) published the
[Prototype and analysis](../../experiments/proto/archive/native-abi/paired-byte-up-counter/analysis.md),
[eight-row CSV](../../experiments/proto/archive/native-abi/paired-byte-up-counter/results.csv), raw
`results/proto-paired-byte-up-counter-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The earlier [byte countdown](px2-paired-byte-counter.md) retained an i8
counter, emitted a masked temporary for the zero test and exhausted the
stock pending-path budget. This follow-up counts upward with
`completed < pairs`, where the source bound is unsigned 32-bit and 0–31.
Only the source counter changes between unsigned byte and unsigned 32-bit.
Both run the same paired 64-bit recurrence and odd tail. All eight programs
loaded and matched 32,768 native cases, including odd/even/zero counts and
large raw inputs.

In the optimized byte-source callee, LLVM widened both the loop-carried
counter and comparison bound to i64. The u32-source callee retained i32.
Both emitted loops test the actual carried counter directly, without the
byte mask/copy. They have 19 callee slots and 81 whole-program slots; the
byte-source JIT is 414 bytes versus 408 for u32 source. Caller bytes stayed
equal across source widths before relocation, and loaded callee bytes
matched emitted bytes. The arithmetic and two scalar arguments stayed
64-bit. These observations identify the final optimized form, not which
individual LLVM pass performed the widening.

Proof statistics were identical across source widths: ascending static
430 processed instructions, 23/22 total/peak states, maximum four
states/instruction; descending static 382, 17/17, maximum four;
independent globals 245, 11/11, maximum two with either mask assignment.
All four named globals verified independently. No stock limit was reached;
cycles and verification time were unmeasured.

<a id="px2-paired-byte-up-counter-root-cause"></a>

## Root cause

The upward source version avoids the previous rejection after an ordinary
LLVM transformation changed the progress representation. It therefore
cannot establish that the verifier bounds a retained byte-width upward
loop, nor isolate loop direction from width. A source-level comparison
must report the actual optimized integer widths and tested registers.
The bounded source range permits widening here; this is no generic Linux
rewrite, product rule or WK admission gain.

<a id="px2-paired-byte-up-counter-options-and-trade-offs"></a>

## Options and trade-offs

Changing direction is valid for this closed pure recurrence but does not isolate source width because optimization changes the byte counter too. Forcing retained-width progress provides a different control and can increase proof work. Reading optimized IR and final registers costs host analysis but preserves the actual comparison. Wider arithmetic may cost JIT bytes without changing stock proof counters; no cycles were measured. Generic Linux rewrites must preserve every intermediate effect, fault and exit, as [Design P2–P4](../../docs/design.md) requires; no stock budget change is justified.

<a id="px2-paired-byte-up-counter-decision-and-rule-location"></a>

## Decision and rule location

The prototype records source and optimized widths separately. [Design Compilation/Measurement](../../docs/design.md) owns faithful lowering and admission scope, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verifier semantics. There is no product rewrite from this control.

<a id="px2-paired-byte-up-counter-notice-it-early"></a>

## Notice it early

Compare source widths, loop PHIs, comparison widths and actual carried/tested BPF registers before attributing admission to a byte counter. Retain the same bounded source work, native comparison and linkage/caller controls.

<a id="px2-paired-byte-up-counter-related-lessons"></a>

## Related lessons

[Byte countdown](px2-paired-byte-counter.md), [retained byte equality](px2-paired-byte-equality.md), [counter width](px2-loop-counter-width.md#px2-paired-counter-width).
