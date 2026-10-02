# PKRU read effect, 2026-10-02

- Generic x86 L1 effect: exact `rdpkru` form with zero ECX lowers to `bpf_ebpfos_effect_pkru_read()`; the kfunc uses the kernel's `read_pkru()` and returns the EAX value with zero EDX. No verifier policy changed.
- Matching image: SHA-256 `e6e42c44886d3186652bac733e4a9a252453098a0ec135a7ae0cecdc3fb8f98e`, Clang/LLVM 18.1.3, kernel parent `7eb7f3613`. A real four-vCPU KVM BusyBox trace joined all 1,015 executed names to that image's LTO IR, with zero trace drops.
- Paired full-set KVM result on the same image, IR, selection, and pinned pass revision `91639706`: control **129/1,015 BPF compiled, 19/1,015 stock-verifier admitted**; PKRU candidate **130/1,015 compiled, 19/1,015 admitted**. Delta **+1 compiled, +0 admitted**.
- The sole changed function is `check_vma_flags`: its first stop moves from `unmapped_x86_operation` to an emitted BPF object. libbpf rejects that object before verifier analysis because `init_top_pgt` has no external BTF. Thus this run establishes no PKRU kfunc load or compiled execution.
- The traced 16-function pipe-write slice remains at one compiled and admitted function; this effect does not clear its current blocker chain.
- Raw evidence: `results/p-pkru-20261002/{trace,control,candidate}/`, especially paired `coverage.tsv` and candidate `guests/0/guest.log`. The 132 MiB matching LTO IR is `/tmp/p-pkru-lto-20261002/lto-vmlinux.o.0.4.opt.bc`.
- Next: move a blocker shared by multiple slice functions with a generic compiler rule or typed KOperation, then rerun this same-image set. Arena isolation is not verification; synthetic load admission is not live function execution.
