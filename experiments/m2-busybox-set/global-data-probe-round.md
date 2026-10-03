# Global-data feature probe on the matching BusyBox set

The matching Linux 7.1.8 image has `CONFIG_NET=n`. libbpf 1.8.0 probed
global-data support with a `SOCKET_FILTER` program, so it reported the
feature absent and skipped internal data maps, even though this image loads
`SYSCALL` components. The whole-kernel compiler driver now builds a reusable
libbpf from the pinned source with that one probe using the same `SYSCALL`
program type and component flags as the load target. The F guest runner can
link that library statically. No kernel or verifier code changed.

The complete **1,021 exact-name** set reused the same 163 BPF objects from
`results/m2-busybox-byte-write-20261003/full/`. All 163 were reloaded on the
same image (SHA-256 `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`)
in two real four-vCPU KVM guests. Both reached `F_GUEST_END`; all 163 cases
ended. The prior result was **163 compiled / 41 admitted**; this result is
**163 compiled / 47 admitted**: **+0 compiled, +6 stock-verifier admissions**,
with no admission regressions. The six new admissions are `fpstate_reset`,
`calc_global_load`, `calc_global_load_tick`, `rcu_gpnum_ovf`,
`workingset_activation`, and `count_mounts`. All previously passed objects
still pass.

The remaining 15 formerly skipped-map cases advance to normal verifier
checks: nine invalid scalar accesses, five pointer-type failures, and one
line-info failure. The generated BPF instructions were unchanged; this is a
target-capability correction in the compiler's load path. Compiler identity
remains Clang/LLVM 18.1.3; the guest uses libbpf 1.8.0 built from the pinned
kernel source with the probe correction. Raw coverage, object links, guest
logs, and inputs: `results/m2-busybox-global-data-20261003/full/`.

These are synthetic entry loads, not composed BusyBox execution. Arena
compat safety is isolation, not verification; admission is not live execution.
