# Compiler storage relocations

The question was whether missing typed storage descriptions could stop a compiled Linux function before its verifier or linker decision. The production compiler now emits the remaining global references as ordinary original-symbol relocations. It keeps successful typed descriptions, removes Linux initializers from the BPF object and preserves generated BPF storage. Native owners bind before their private side fields. Optional native externs retain weak ELF binding.

The setup uses the configured Linux image, retained LLVM inputs and current upstream BPF backend named in [config.json](config.json). The focused guest runs in KVM. Its compiled reader accesses the actual `init_top_pgt` allocation through a normal native-symbol relocation; a native C oracle reads that same allocation. The raw commands, verifier output and guest output remain under `results/p-c5/native-relocations-guest-current-backend/`.

| Control | Result |
| --- | --- |
| Missing descriptions, statics, aliases and weak externs reach ELF emission | Pass |
| Private BPF storage and side-field keys survive binding | Pass, host control |
| Full `make test` with the current backend | Pass |
| Ordinary verification of a scalar native address | Rejected, as expected |
| Trusted compiled reader against native C in KVM | Pass |

The untyped relocation grants no pointer type, bounds, lifetime or write authority. The guest result establishes trusted compiled execution for this control; it is not a static safety proof. Side-field ordering and optional weak-symbol behavior have host controls, without a guest execution claim. Exporting and binding every native symbol remains COMPILE2's item. There is no whole-image measurement or coverage claim here, and C5 remains open.

The compiler storage-refusal milestone is implemented and tested. The actual verifier, JIT and linker decide whether the emitted function can run; failure to construct a typed storage description no longer forces it to remain native. Detailed tests and earlier failed attempts are retained in the [workstream CSV](../results.csv) and the [relocation configuration](../c5/native-relocations-config.json).
