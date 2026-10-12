# IRQ pointer effect leaves

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Exact PUSHF/CLI/store and load/IF/STI leaves use existing IRQ descriptors | 0 originals measured; WK pending | 1,024 IF/data pairs, zero differences; missing restore rejects; 16 host controls pass |

Raw: `results/p-irq-exports-20261012/`; [key CSV](irq-exports-20261012.csv). Separate native Linux 7.1.8 #14 and fixture-free L1 #12 KVM guests; LLVM 18.1.3. Three real BPF subprograms admit at 104 processed instructions / 378 JIT bytes. Arithmetic flags are caller-clobbered.

Both real IRQ exports reach codegen with public interfaces intact; independent global entry contracts remain open. Stock requires an opaque caller-stack IRQ token and restoration. The snapshot store moves before CLI only within this private, opaque slot. Canonical inputs were read in place; failed attempts remain in raw. WK alone measures original admission/closure. `_copy_from_user` still needs its checked user-address consumer.
