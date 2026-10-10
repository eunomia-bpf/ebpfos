# KOperation whole-tree round 14

Two exact x86 `cmp $1,$2; sbb $0,$0` forms, with 32-bit and 64-bit
operands, now share a width-selecting KOperation. They return all one bits
when unsigned operand 2 is less than operand 1, otherwise zero. The proof
uses ordinary eBPF unsigned branches; the bound native x86 emit uses the
matching `cmp` followed by `sbb`. It has no memory effect or capability.
Kernel `0d1c2329d` was pushed before the parent gitlink.

The real 4-vCPU KVM run at `results/p-kop-20261001/round-20-cmp-mask/`
accepted both proof widths. Eighteen program runs covered equality, both
orders, the 32-bit boundary, 64-bit high-bit order, and both halves of the
64-bit result. Every JIT image contained its bound native bytes once and
returned the expected value. Prior KOperation probes passed in the same
guest. Image SHA-256:
`8a71103569afcec2639c293ce5e5b4d0b1b700bfcbc091abba52045c9b1e70dd`.
The guest reported `7.1.8-00188-g87dbe0a524a5-dirty`; the image is a
shared-checkout snapshot with concurrent uncommitted kernel work.

Clang/LLVM 18.1.3 compiled all **35 ready forms** in
`results/p-kop-20261001/compiler-smoke-round14/`. The fixed 139-candidate
whole-tree round reached **35/139 BPF codegen, 0/139 guest verifier,
0/139 takeover**. The sole gain was
`fs/autofs/dev-ioctl.c:_dev_ioctl_fops`; no previous ELF was lost.
All 35 ELFs were tried in the 4-vCPU guest at
`results/p-kop-20261001/whole-tree-round-14-kvm/`. Loader stops are
31 missing external BTF, two unsupported extern sections, one missing
program type, and one no-program object. A first guest log had an
informational kernel line inserted into a case marker; it is retained as
`guest-interleaved.log`. The same image and initramfs were rerun with
informational console messages suppressed, and all 35 markers parsed.
No class differential test ran. Arena compat isolation is not verification.
