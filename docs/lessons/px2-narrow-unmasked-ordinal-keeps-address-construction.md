# Narrowing an unmasked ordinal retained command-address construction

The [unmasked-width prototype](../../experiments/proto/bpf-loop-paired-unmasked-width/README.md)
changes only an unmasked command ordinal and its inlined helper parameter
from unsigned long 64-bit to unsigned 32-bit. Both make an odd first visit
and count down two-visit groups at bounds 31/32/33. Valid command indices
0–32 neither overflow nor wrap. Clang 18.1.3/LLVM 18 BPF v3 code runs in one
real KVM guest reporting Linux 7.1.8 #10, with unchanged stock verifier,
JIT and budgets. Native variants execute separately, untimed.

[Saved code](../../experiments/proto/bpf-loop-paired-unmasked-width/loop-code.csv)
retains i32 ordinal PHIs and zero extensions before command addresses in
narrow optimized IR. Wide code generation emits an advancing map pointer
with group loads at offsets -1/0; narrow BPF retains scalar `w9`, constructs
the two group command addresses with map bases, and advances the scalar
with 32-bit arithmetic. Mask removal alone did not obtain pointer progress.
Unsigned wrap semantics differ outside this bounded source domain, but the
measurements do not identify a particular LLVM pass decision.

[All six stock loads admit](../../experiments/proto/bpf-loop-paired-unmasked-width/admission.csv).
Narrowing adds 32,406 processed instructions at bound 31 and 55,775 at 32/33.
Total states fall by 167/19 and peak states by 81/34 respectively. Maximum
states per instruction rise by two at 31 and fall by one at 32/33. Successful
logs contain final statistics only; lower state counts did not mean lower
processed work, and the comparison does not isolate one pruning mechanism.

Narrow entries grow from 155 to 159 BPF slots and from 732 to 750 entry JIT
bytes, while native entries shrink from 657 to 625 bytes. Both retain 16-byte
frames, two static stack loads/stores and 24 direct call sites, with eight
shared recurrence bodies having zero-byte BPF frames. No cycles were measured.
All 3,168 BPF and 3,168 native valid-domain checks match a 4,096-case independent
oracle, without proving intermediate writes or Linux equivalence. Smaller
source integer width and smaller native text did not predict BPF text or
verification cost. This supplies no generic lowering, speedup or WK gain.

Raw: `results/proto-bpf-loop-paired-unmasked-width-20261010/`. The cited README
and adjacent CSVs analyze the KVM run; compressed sources, compiler output,
stock logs, public dumps and generated work remain. No full-image batch,
canonical input copy, kernel/product change or bytecode rewriting.
