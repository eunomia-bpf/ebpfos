# Native bindings in AOT data pools

## Question

Can separately emitted constant pools bind private native data and compiler-encoded native function addresses while retaining their original allocation and compiled entry?

## Setup

Corrected rung4 A passed and MEASURE published its pre-B comparison before the first production B invocation. That B failed during the final vmlinux link, before boot. The referenced pools are used by actual JIT bodies; removing them would change the program. Native37 contains the reported private data (for example page00 and i830_early_ops), but ordinary ELF linking cannot bind a separate input’s extern to a local native definition. Function-address sidecars also retain the compiler identity defined by nativeFunctionAddressName in kernel_symbol_addresses.h.

The existing AOT linker now binds those undefined data relocations after pooling and new-text seeding, before function replacement. It retains the native symbol’s section, offset, extent and kind. Compiler-encoded function addresses bind to that same named entry, so ordinary replacement retargets their aliases with the compiled body. Ambiguous private definitions remain unresolved for the real final linker. No function is excluded or sent to native fallback, and no executable bytes, stub, runtime check, compiler rule or verifier verdict is changed.

The existing host subprogram-link control now executes a sidecar pointer to private native data and a callback to the replaced entry; a second private definition must cause a final-link failure. The existing source-pool KVM control is extended with native weak oracle pointers and strong data-sidecar references to a private object and compiler-encoded root address. It exports real BPF through the existing Native49 verifier/JIT and executes both native and linked artifacts. config.json records the exact tools and raw command.

## Results

| Check | Result |
| --- | --- |
| Original rung4 production B | Final link fails; no guest started; 316.369984 s |
| Focused host link/execution and ambiguous-private negative | Pass, 1.27 s |
| Actual focused KVM export and native/linked execution | Pass; native and JIT return0 and identical stdout; 39.89 s pytest, 40.347779 s outer |
| Complete rung4 production link and paired B retry | Pass: link0/294.139568 s; B0/308.088780 s; native/AOT workload outputs and console agree |

## Limits

The first B failure is observed on the fresh complete cohort; no preceding passing rung4 B or breaking production commit is established. Focused execution covers the scalar pool/private-data/callback behavior and the real linker, not whole-kernel boot or semantic equivalence of every function. Ambiguous or absent native targets keep their actual link failure. MEASURE’s existing publication supplies the pre-B totals; none are recomputed here. Rung4 Source and the passed KVM export remain unchanged and need no replay.

## Conclusion

The shared linker resolves the observed native data/address binding class without altering code or adding a call path. Focused host and real KVM execution pass. The repaired production image also completes B with native/AOT workload and console agreement.
