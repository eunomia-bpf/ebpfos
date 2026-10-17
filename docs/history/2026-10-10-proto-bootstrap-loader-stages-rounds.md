# Bootstrap loader stages — retained report

Commands retain their original repository working-directory context.

## Original README

# Loading compiled code during native Linux boot

Question: can Linux verify, JIT-compile and execute a minimal component before
normal initcalls, and what additional dependencies does its loader wrapper add?

Setup: a four-vCPU KVM test kernel contains a native boot driver. Clang 18
compiles a constant-return component and a negative control that dereferences
the integer address 4096. Their instruction bytes are embedded unchanged.
The driver calls Linux's existing `bpf_check()` at five stages, beginning in
`kernel_init_freeable()` immediately before `workqueue_init()`. The same
verifier path selects the stock x86 JIT. Only successfully admitted code is
called, with preemption disabled. A late control uses `kern_sys_bpf()` and
closes its returned descriptor.

An overlay of source symlinks, an init hook and a Kbuild entry leaves the
kernel checkout untouched. The baseline is
`.build/p-rdmsr-admission-20261009/.config`, with `CONFIG_EBPFOS=n` and
`CONFIG_DEBUG_INFO_BTF=n`. No verifier semantics or budgets change. Early
programs remain private to the native test driver, which releases their
references; they acquire no IDs, descriptors or published kernel symbols.

Result: all five direct admissions passed in KVM. Each processed two BPF
instructions, produced 27 JIT bytes and returned 74565 (`0x12345`). The
three-instruction bad-pointer component was rejected with `-EACCES` at every
stage. The first successful point was before `workqueue_init()`, in PID 1,
with one online CPU, IRQs enabled, the slab allocator available and the full
blocking-allocation mask. The other three vCPUs came online before the pure
initcall stage. Late `kern_sys_bpf()` returned descriptor 0, which closed
successfully.

| Stage | Boot clock reading | Admission duration | Bad-pointer rejection |
|---|---:|---:|---:|
| Before workqueue initialization | 88 ms | unresolved | `-13` |
| Early initcall | 112 ms | unresolved | `-13` |
| Pure initcall | 372 ms | unresolved | `-13` |
| Core initcall | 384 ms | unresolved | `-13` |
| Late initcall | 544.843 ms | 2.982258 ms | `-13`, 35.315 us |

These are single boot observations. Early duration readings were zero, before
the clocksource switched to `tsc-early`; they do not measure admission cost.
Late timing includes allocation, verification and JIT work.

The separate early descriptor control faulted at `__anon_inode_getfile`,
address `0x120`, and killed PID 1. `anon_inode_init()` runs at the filesystem
initcall stage; the inode is absent when this earlier wrapper call tries to
increment its reference count.

What it teaches: core verifier/JIT execution can work before normal initcalls
for a helper-free component; filesystem-backed descriptor publication adds
a later prerequisite. This locates one working point, not the absolute
earliest point or a compiled loader. Maps, helpers, BTF and context accesses
are untested. Native Linux's earlier architecture setup, allocator, scheduler,
RCU, timekeeping, credentials and executable-memory setup still support this
control; the required native boot closure's size remains unmeasured.

Raw: `results/px3-bootstrap-loader-20261010-02/` contains the successful
compressed console/build logs, saved config, commands and five-stage summary.
`results/px3-bootstrap-loader-20261010-01/` retains the descriptor fault and
first build. Its informational probe line was hidden by `loglevel=6`; the
fault stack identifies the boot driver and wrapper. The runner now uses
`loglevel=7`. Retained compressed logs and small reports total about 5.7 MiB.

Identity: repository test kernel at `fa4111f7e3e96f3cdccd8ddb3ad2ccadb7106695`,
with source differences captured at build start (present for `-01`, none for
`-02`). The positive guest reports Linux `7.1.8-px3-boot-stages`, build #2, Clang/LLD
18.1.3, 2026-10-10 01:23:36 UTC. Both images were built in the same scratch
directory `.build/px3-bootstrap-loader-20261010-01/`; no canonical image, IR
or BTF was copied. This is the repository kernel and a native diagnostic.

Reproduce: `python3 experiments/proto/archive/native-abi/bootstrap-loader-stages/run.py --out
results/px3-bootstrap-loader-<unique-run>`. A separate negative control uses
`--fd-before-initcalls`. `--reuse-build` may point to this prototype's own
previous scratch directory for an incremental rebuild; it does not copy a
kernel image. Builds use two jobs. Images are read in place and raw logs are
compressed. No whole-image compiler batch runs.
