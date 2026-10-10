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
Forty of the 53 register-constraint stops first fail on `{ax}`; all forty
contain the same pointer-valued `lock cmpxchgq` asm form. Another stop
contains that form but first fails elsewhere. Its pointer storage needs a
typed handle or admitted state representation before a scalar atomic proof
can preserve verifier semantics. The source form and its 50 affected
components remain in the strict table as an explicit stop.

The transformed LLVM IR contains unsigned division/remainder in place of
all four 32/64-bit signed operations. A host comparison of pass-transformed
IR against native C passed 400,200 deterministic edge and generated input
pairs (`results/p-kop-20261001/signed-div-check/`). This host check is
semantic diagnostic evidence, not KVM execution of the thermal function.

A separate unmodified C socket filter was compiled through this same IR pass
and BPF backend. In a real 4-vCPU KVM guest, the stock verifier accepted it,
and test runs at input lengths 64, 70, 100 and 127 returned the native signed
division/remainder results (`results/p-kop-20261001/signed-div-kvm-end-to-end-fixed/`).
The socket-filter test-run removes the 14-byte Ethernet header before the
program reads `skb->len`; the first trial exposed that harness expectation
error and is retained at `signed-div-kvm-end-to-end/`. This verifies the
arithmetic probe, not any of the 139 whole-tree closures.

Raw codegen, guest logs, image hash, and kernel commit:
`results/p-kop-20261001/{whole-tree-sdiv-trial,whole-tree-sdiv-trial-kvm}/`.
Arena compat isolation is not verification.
