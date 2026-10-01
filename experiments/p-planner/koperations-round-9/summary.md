# KOperation whole-tree round 9

The x86 IR pass now lowers signed integer division and remainder through
unsigned magnitudes and sign correction. This is a generic IR arithmetic
lowering, not a KOperation: the generated eBPF arithmetic remains visible to
the stock verifier. The measured KOperation catalog stays at 30 ready forms.
Defined signed results are preserved; source-level undefined division by
zero and signed overflow are not given a new contract.

Clang and LLVM 18.1.3 compiled all 139 candidates. **27/139 reached BPF
codegen, 0/139 reached verifier acceptance, and 0/139 reached takeover.**
The one codegen gain is `drivers/thermal/intel/x86_pkg_temp_thermal`;
its `sys_set_trip_temp` previously stopped at signed division and now emits
a 66-instruction BPF function. The 27 objects were tried in a real 4-vCPU
KVM guest running kernel `c96ad6a5a`. The new object stops during libbpf
open because external BTF for `thermal_zone_device_priv` is missing, before
the verifier. In total 24 objects stop at missing external BTF, one lacks
a program type, one has an unsupported extern section, and one has no
recognized program. Remaining codegen stops are 53 x86 register constraints,
29 unmapped asm, 26 call ABI, three memcpy builtin, and one return ABI.

The transformed LLVM IR contains unsigned division/remainder in place of
all four 32/64-bit signed operations. A host comparison of pass-transformed
IR against native C passed 400,200 deterministic edge and generated input
pairs (`results/p-kop-20261001/signed-div-check/`). This host check is
semantic diagnostic evidence, not KVM execution of the thermal function.

Raw codegen, guest logs, image hash, and kernel commit:
`results/p-kop-20261001/{whole-tree-sdiv-trial,whole-tree-sdiv-trial-kvm}/`.
Arena compat isolation is not verification.
