# Multiple distinct callers amortized a shared effectful body's text

A shared body that adds text for one caller can save text when multiple
distinct callers use it. Count the entire loaded caller/helper closure;
smaller text does not by itself establish fewer states or faster execution.

## What happened

Evidence owner: the 2026-10-10 [d99e601f](https://github.com/eunomia-bpf/ebpfos/commit/d99e601f) control below. This lesson reviews the recorded result rather than executing it.

The 2026-10-10 [prototype and analysis](../../experiments/proto/archive/loops/loop-shared-body-reuse/analysis.md),
[eight-program results](../../experiments/proto/archive/loops/loop-shared-body-reuse/results.csv),
[paired savings](../../experiments/proto/archive/loops/loop-shared-body-reuse/savings.csv),
[64 checked batches](../../experiments/proto/archive/loops/loop-shared-body-reuse/checks.csv)
and [42 loaded functions](../../experiments/proto/archive/loops/loop-shared-body-reuse/functions.csv)
record unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM, with
Clang/LLVM 18.1.3 O2 native x86/BPF v3. Raw:
`results/proto-loop-shared-body-reuse-20261010/`.

One, two, four and eight distinct noinline recurrences control inlined
sixteen-step groups versus one shared scalar helper per program, with
remainders inline. Every step writes a volatile field; seed XOR and final
addition differ inside each caller. All eight programs loaded. All 64
aggregate batch sums and final fields matched the independent oracle;
inputs remained unchanged. No cycles were measured.

Sharing increases JIT text 900→941 bytes for one caller, but decreases it
1,709→1,436 for two, 3,312→2,411 for four and 6,546→4,389 for eight.
Each caller saves 314 JIT bytes, while one helper costs 355. Entry text is
identical within each pair. Public loaded metadata retains every distinct
caller and exactly one helper in each shared program, so the saving is not
compiler merging of identical recurrences or unused-ELF accounting.

Translated savings are −5/42/136/324 slots. Processed work falls by
257/579/1,226/2,427 instructions, with the 1,000,000 limit unchanged.
Total states stay 38 for one caller, but rise by one to 567/1,112/2,407
for two/four/eight; peak states are unchanged in each pair. Larger selector
trees also change entry proof work. These toy proof counts give no Linux
or WK admission credit.

## Root cause

Actual JIT code retains 31 static update stores in each inline recurrence,
15 in each shared recurrence and 16 in the helper. Each inline recurrence
is 789 bytes; each shared recurrence is 475, with one 355-byte helper.
Repeated group text pays for the extra helper after two tested callers.
The measured coefficients belong to this compiler/target and body.

The shared form also adds calls and machine frames when groups execute,
even though all emitted BPF stack sizes are zero. Prior single-caller
[timing controls](../../experiments/proto/archive/loops/loop-volatile-inline-remainders/analysis.md)
showed placement-dependent costs; they cannot price this untimed guest.
Resource-carrying boundaries, source faults and concurrent effects need
separate faithful treatment. Aggregate matching outputs do not establish
those properties or every individual input/store event.

Sharing here is within each loaded program, which owns its own helper.
It does not establish sharing across separately loaded entry programs;
count that boundary separately before estimating component memory.

## Options and trade-offs

Inlining retains fewer call boundaries and repeats source text. Sharing one scalar helper amortizes text over the distinct callers tested, with an added ABI/frame cost whose runtime timing is unmeasured here. Keeping helpers within each loaded program fits actual stock subprogram ownership but duplicates them across separate loads; reuse across entries needs its own measured/linking design. Source calls/effects, contexts and resource lifetimes must remain faithful rather than being removed for size. The options fit [Design P2–P6/P9](../../docs/design.md), with unchanged stock checks, compiler/linker effort and no rule selected from text savings alone. One caller loses text; two/four/eight win only for this body and compiler.

## Decision and rule location

[Design](../../docs/design.md) owns component compilation and performance;
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged verification and real evidence.
No new product rule, compiler implementation or kernel-wide speed claim
follows. This is explicit prototype C and a small measured stock control.

## Notice it early

Inspect loaded function names and lengths, include helper and entry text,
and distinguish reuse within a loaded program from reuse across entries.
Keep semantic checks, proof work, states and timing as separate evidence.

## Related lessons

[Inline remainders](px2-loop-volatile-inline-remainders.md),
[loaded subprogram boundaries](loaded-subprogram-partition.md),
[performance attribution](performance-attribution.md),
[store events versus final values](store-event-versus-final-value.md).
