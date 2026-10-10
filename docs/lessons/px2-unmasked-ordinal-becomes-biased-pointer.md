# An unmasked wide ordinal became an advancing pointer with a different bias

The [unmasked-ordinal prototype](../../experiments/proto/bpf-loop-paired-unmasked-ordinal/README.md)
compares explicit volatile command-pointer progress with unsigned long
unmasked command indices around the same odd-first paired countdown loop.
Bounds 31/32/33 keep every command access within the 256-byte array.
Clang 18.1.3/LLVM 18 BPF v3 code runs in one real KVM guest reporting Linux
7.1.8 #10 with unchanged stock verifier, JIT and budgets. Native variants
execute separately in the same guest, untimed.

Optimized IR retains an i64 ordinal PHI and indexed addresses in the ordinal
source form. Code generation emits an advancing map pointer instead, carrying
it one byte ahead of the current command and loading offsets -1/0. Explicit
pointer source carries the current command address and loads offsets 0/1.
Both advance by two per group. Initialization differs too, as recorded in
[the loop extract](../../experiments/proto/bpf-loop-paired-unmasked-ordinal/loop-code.csv).
The ordinal form therefore acquires pointer progress without producing
identical bytecode: entries grow from 153 to 155 slots and 727 to 732 JIT
bytes. Both retain 16-byte frames and two static stack loads/stores. Native
entry sizes agree at 657 bytes, without establishing byte identity or speed.

[All six stock loads admit](../../experiments/proto/bpf-loop-paired-unmasked-ordinal/admission.csv).
Ordinal source adds eight processed instructions at bound 31, with identical
reported state totals and peaks. At 32/33 it adds 2,259 processed instructions,
reduces total states by 184 and maximum states per instruction by two, and
raises peak states by 17. Successful logs retain only final statistics;
source, pointer bias, initialization and layout changes do not isolate one
pruning cause. Different state counters cannot replace one another.

All 3,168 BPF and 3,168 native valid-domain checks match the independent
4,096-case oracle. This establishes no intermediate-write proof, Linux
equivalence or runtime gain. An unmasked index can obtain pointer progress
here, but the bounded source domain is essential to removing a circular
index mask. This is no general mask-removal rule or WK admission gain.

Raw: `results/proto-bpf-loop-paired-unmasked-ordinal-20261010/`. The cited README
and adjacent CSVs analyze the KVM run; compressed sources, compiler output,
stock logs, public dumps and generated work remain. No full-image batch,
canonical input copy, kernel/product change or bytecode rewriting.
