# Whole-kernel baseline, 2026-10-01

- Pinned kernel `596e8f0f5` built with upstream `CONFIG_LTO_CLANG_FULL=y`; matching 4-vCPU KVM image and optimized linked LLVM IR saved. Build and input hashes: `results/m2-whole-kernel-20261001/lto-inputs.txt`.
- Optimized IR contains 50,286 vmlinux functions plus 299 functions in seven configured module link units: 50,585 total. Module source bitcode was recovered from exact Kbuild Clang commands and optimized with LLD.
- P x86 preflight found 18,562 directly unmapped functions and 38,997 affected vmlinux direct-call closures. Cross-check against the full 299-function module compile found no BPF-compiled function excluded by preflight.
- Seven modules compiled 222/299 functions to BPF and 14 passed the matching-image stock verifier. Generic native lifetime section translations for function and data definitions raised a fixed 12-object vmlinux KVM probe from 3/12 to 12/12 passes; raw logs are in `results/m2-whole-kernel-20261001/vmlinux-probe*`.
- Vmlinux compilation completed: 10,105/50,286 functions produced BPF objects. Matching-image stock-verifier guest loads are in progress with a 60-second per-case bound. One interrupted 200-case guest batch is marked for retry. Raw evidence is at `results/m2-whole-kernel-20261001/` (symlink to the larger `/tmp` run volume). Next: finish and retry guest loads, aggregate counts and ranked failure patterns, commit the table.
- Arena compat isolation is not verification. A synthetic-entry verifier pass is load admission, not a live takeover.
