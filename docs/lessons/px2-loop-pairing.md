# Paired recurrence steps reduced proof work but enlarged code

[Prototype and analysis](../../experiments/proto/loop-pairing/README.md),
[eight-row CSV](../../experiments/proto/loop-pairing/results.csv), raw
`results/proto-loop-pairing-20261010/`. LLVM 18.1.3/O2/BPF v3, stock Linux
7.1.8 #10 in one-vCPU KVM; no product compiler change or WK gain.

An explicitly bounded 0–63-step unsigned recurrence was grouped into pairs
plus an odd final step. All eight programs loaded and matched 32,768 native
cases, covering odd, nonzero even and zero counts. Both scalar arguments
and the caller bytes before relocation stayed unchanged. Loaded callee
bytes matched emitted; static/global callee pairs matched.

Processed instructions fell from 509 to 330 for ascending static, 480 to
322 for descending static and 442 to 259 for globals with either mask
assignment. Total/peak states changed 24/20 to 22/22, 20/17 to 19/19 and
14/14 to 11/11 respectively. Maximum states/instruction stayed five/four
for the statics and fell four to three for globals. All four named globals
verified independently; no stock limit reached.

The paired callee instead grew from nine to nineteen BPF slots, the whole
program 71 to 81 and JIT text 372 to 414 bytes. LLVM composed two steps into
`x * 2770643475625 + 1687669940693298`, requiring two 64-bit constant loads
and register arithmetic; an odd tail retained the original immediate
operations. The experiment therefore includes arithmetic fusion and extra
tail control flow, rather than isolating loop-iteration count alone.

Smaller loop counts, smaller code and cheaper verification are separate
properties. This grouping reduced aggregate proof work while increasing
static peak states and code size. It establishes no execution speedup or
general lowering proof; applying grouping to a real Linux loop must retain
all observable effects, early exits and ordering. Here the recurrence is
pure and the complete source-defined step count was preserved.
