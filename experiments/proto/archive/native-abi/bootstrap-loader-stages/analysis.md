# Loading compiled code during native Linux boot

**Native boot diagnostic; zero image-function admission credit.** Four-vCPU
KVM repository kernel `fa4111f7e3e96f3cdccd8ddb3ad2ccadb7106695`; positive
Linux `7.1.8-px3-boot-stages`, build #2, Clang/LLD 18.1.3,
2026-10-10 01:23:36 UTC. Symlink overlay/init hook/Kbuild entry leave checkout
untouched. Baseline `.build/p-rdmsr-admission-20261009/.config`;
`CONFIG_EBPFOS=n`, `CONFIG_DEBUG_INFO_BTF=n`; verifier semantics/budgets unchanged.

Clang 18 compiles constant-return and bad-pointer (integer address 4096)
controls, embedded unchanged. Native driver calls existing `bpf_check()`/
stock x86 JIT at five stages; only admitted code executes, preemption disabled.
Private early programs acquire no IDs/descriptors/published symbols; driver
releases references. Late `kern_sys_bpf()` returns descriptor 0, closed successfully.

| Stage | Boot clock | Admission duration | Bad-pointer rejection |
|---|---:|---:|---:|
| Before `workqueue_init()` in `kernel_init_freeable()` | 88 ms | unresolved | `-13` |
| Early initcall | 112 ms | unresolved | `-13` |
| Pure initcall | 372 ms | unresolved | `-13` |
| Core initcall | 384 ms | unresolved | `-13` |
| Late initcall | 544.843 ms | 2.982258 ms | `-13`, 35.315 µs |

All five admissions process two instructions, emit 27 JIT bytes and return
74565 (`0x12345`); every three-instruction bad pointer rejects with `-EACCES`.
First success: PID 1, one online CPU, IRQs enabled, slab/full blocking-allocation
mask available; other vCPUs online before pure initcall. Single-boot observations;
early zero durations precede `tsc-early` and do not measure cost. Late timing
includes allocation/verification/JIT.

Separate early descriptor publication faults at `__anon_inode_getfile`,
address `0x120`, killing PID 1: `anon_inode_init()` is a later filesystem
initcall. Helper-free verifier/JIT execution works at this point, while
descriptor publication requires initialized filesystem state.

**Open:** absolute earliest load, compiled loader, maps/helpers/BTF/context
accesses, early timings, required native boot-closure size. Architecture setup,
allocator, scheduler, RCU, timekeeping, credentials and executable-memory setup
support this control; it proves no all-eBPF bootstrap.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Native boot-stage admission control | 0 image functions | Constant result checked; bad pointer rejects at five stages |

[Passing logs/config/commands/summary](../../../../../results/px3-bootstrap-loader-20261010-02);
[descriptor fault/first build](../../../../../results/px3-bootstrap-loader-20261010-01).
Source differences captured at build start (`-01` present, `-02` none);
`loglevel=6` hid the first informational line; runner uses 7.
Compressed records total about 5.7 MiB. Both images built/read in
`.build/px3-bootstrap-loader-20261010-01/`; no canonical image/IR/BTF copy.
[Full reproduction/options](../../../../../archive/history/2026-10-10-proto-bootstrap-loader-stages-rounds.md).
[Descriptor lesson](../../../../../archive/lessons/bootstrap-file-descriptor-publication.md);
[clock lesson](../../../../../docs/dev/lessons/early-boot-timing-resolution.md).
[Preservation audit](../../../../../results/docs-cleanup-bootstrap-loader-stages-20261010.tar.gz).
