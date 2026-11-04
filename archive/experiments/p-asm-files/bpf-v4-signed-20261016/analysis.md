| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Use standard BPFv4 signed loads in new L1 code generation | Original admission pending WK; family2/2 loads admit | 131,084 KVM BPF/native comparisons,393,252 full result words,0 differences |

One family covers signed byte, halfword and word loads: all i8/i16 bit
patterns and65,536 deterministic i32 values plus6 edges. Its JIT drops
**22→16 instructions,83→60 bytes**: six shifts disappear, signed MOVSX loads
replace zero-extending loads. Both ISAs still reject the scalar-pointer
negative with `invalid mem access 'scalar'`. No new timing study ran.

The actual audited `prio_changed_stop` body drops10→8 BPF slots; its NULL
and source failure paths remain. It is code-generated, not newly loaded or
activated. The shared WK/RT backend flags apply the ISA to the whole class.
Canonical and legacy resumed/frozen runners keep v3; an explicit CPU choice
is recorded, and changing it invalidates only terminal ELF cache reuse.
Forty-nine pipeline/image/cache tests and both RT command-line checks pass.

[Counts](checks.csv), [every JIT instruction](jit-instructions.csv),
[JIT totals](jit-counts.csv), [original/family code](bpf-code.csv),
[identities](identities.csv). Raw `results/p-bpf-v4-signed-20261016/` contains
compressed KVM serial/verifier/JIT output, emitted objects, CPU-attribute
probe and host checks. Images/IR/BTF are borrowed; only the touched original
is extracted. The borrowed image retains its historical2,048-subprogram cap;
this one-function family does not exercise that cap. No budget, verifier,
JIT implementation, KOperation, full batch or activation was changed/run.

After `2bbc2a389` was pushed, retired this step's raw, empty build subtree and scratch: 90 files / 30220288 allocated bytes, zero active readers. [Removal record](retirement.csv).
