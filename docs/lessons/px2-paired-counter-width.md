# Narrowing a paired-loop counter saved six JIT bytes with unchanged proof work

A smaller source counter type can reduce native instruction size without reducing BPF slots or stock verifier work. Its range must justify narrowing the internal progress value while retaining the original arguments and full source work.

## What happened

On 2026-10-10 [2fc4c436](https://github.com/eunomia-bpf/ebpfos/commit/2fc4c436) recorded this control; this lane did not rerun it.

[Prototype and analysis](../../experiments/proto/archive/native-abi/paired-counter-width/README.md),
[eight-row CSV](../../experiments/proto/archive/native-abi/paired-counter-width/results.csv), raw
`results/proto-paired-counter-width-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU KVM. No product compiler change
or WK admission gain.

A paired unsigned 64-bit recurrence with an odd tail was tested with
32/64-bit local countdown counters. Both function arguments, source count,
recurrence and odd-tail arithmetic remained 64-bit. The count was explicitly
masked to 0–63, so the paired counter begins at 0–31 and is decremented only
when nonzero. All eight programs loaded and matched 32,768 native cases,
including odd, nonzero even and zero counts and large raw inputs.

LLVM kept the i32 loop-carried counter. The BPF body replaced the counter's
move, right shift, mask, two zero tests and decrement with 32-bit forms.
The paired recurrence still folded to multiply 2770643475625 and add
1687669940693298, with two 64-bit constant loads and register arithmetic;
the odd tail retained the original 64-bit immediate operations.
Caller bytes stayed equal across widths before relocation, and loaded
callee bytes matched emitted bytes. Both widths used 19 callee slots and
81 whole-program slots; JIT size fell 414→408 bytes.

Every recorded verifier statistic stayed equal across widths. Ascending
static: 330 processed instructions, 22/22 total/peak states, maximum five
states/instruction. Descending static: 322, 19/19, maximum four. Independent
globals: 259, 11/11, maximum three with either mask assignment. No limit
was reached. These aggregate counts do not establish the exact pruning
reason; code size does not measure execution cycles.

## Root cause

This extends the [single-step width control](px2-loop-counter-width.md):
narrowing only the counter still reduced native code size around fused
64-bit arithmetic, saving six bytes here. Range and wrap behavior justify
this fixture's local narrowing; they do not justify truncating arbitrary
Linux work or narrowing a public scalar argument.

## Options and trade-offs

Keeping the 64-bit internal counter directly retains the source width. Narrowing only the proven 0–31 paired countdown to 32 bits preserves this fixture's work and arguments, saves six JIT bytes and requires a range/wrap argument. Those bytes provide no measured cycle or load-time gain. Narrowing further to eight bits can add masks and lose useful verifier relations, as the separate byte-counter control demonstrates. Altering the public inputs or masking arbitrary Linux work would change source semantics. These options fit [Design P2/P3/P4](../design.md) only through faithful generic analysis; stock rules stayed unchanged and whole-image gain was not measured.

## Decision and rule location

The [prototype and CSV](../../experiments/proto/archive/native-abi/paired-counter-width/README.md) retain width, code and proof-work observations. No product pass was adopted; [Design Measurement](../design.md) owns admission and performance claims. The local source range establishes fixture narrowing, not a new API contract.

## Notice it early

Check the actual loop-carried width after optimization, its nonzero decrement condition, and the widths of public arguments and recurrence arithmetic. Compare loaded bytes and all recorded verifier statistics, then measure cycles separately before calling a smaller JIT faster.

## Related lessons

[Byte-counter admission loss](px2-paired-byte-counter.md), [single-step width](px2-loop-counter-width.md), [pairing recurrence steps](px2-loop-pairing.md), [source caller observations](source-caller-observations.md).
