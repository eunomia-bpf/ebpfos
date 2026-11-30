# Bootstrap btf kfunc — retained report

Commands retain their original repository working-directory context.

## Original README

# Early BTF and kernel-call registration

**Question.** Can an early boot component call a BTF-typed kernel function
as soon as the kernel's BTF is parsed, or does it need another initialization
step? This follows the helper-free
[boot loader control](../../experiments/proto/archive/native-abi/bootstrap-loader-stages/analysis.md).

**Setup.** One real KVM boot with four vCPUs and 512 MiB. Four tiny Clang
18.1.3 BPF v3 components return 74565: a constant, a balanced
`bpf_rcu_read_lock`/`unlock` pair, an unowned unlock, and an unfinished scope.
A native built-in carrier binds their ELF call relocations using this image's
link-resolved `BTF_ID_LIST`, then calls the existing `bpf_check` and JIT.
It runs admitted programs directly, without publishing file descriptors.

The native test kernel observes seven points: before `workqueue_init`, early,
pure and core initcalls, immediately before and after the stock `kfunc_init`
registration, and a later late initcall. Registration stays in its existing
position. A print-only observer captures the verifier formatter's text without
a userspace buffer; verifier analyses, admission rules and budgets are unchanged.
The source overlay uses symlinks and small local overrides; canonical source,
IR, BTF and images are not copied or changed.

**Result.** All 28 admission observations passed their controls:

| Point | Constant | Balanced RCU | Unowned unlock / unfinished scope |
|---|---|---|---|
| First five points, through immediately before registration | Returns 74565 | `-EACCES` (-13), call not allowed | `-EACCES` (-13), call not allowed |
| Immediately after registration and later late initcall | Returns 74565 | Returns 74565 | `-EINVAL` (-22), RCU ownership/scope rejection |

BTF parsing succeeded at all seven points, including before workqueue
initialization: 2,418,571 bytes, `btf_nr_types=55957`, lock/unlock IDs
33442/33443. The constant is two instructions and 27 JIT bytes; the balanced
pair is four instructions and 37 JIT bytes. All nine admitted executions
preserved IRQ and preemption state. The invalid scopes were never executed.
After registration, the recorded reasons are `unmatched rcu read unlock` and
`BPF_EXIT instruction in main prog cannot be used inside bpf_rcu_read_lock-ed region`.
No kernel warning, oops or panic appeared. Console diagnostics make the boot
timestamps unsuitable as a latency comparison.

**What it teaches.** Resolved types and symbol IDs do not make a kernel call
available to the verifier. Bootstrap must initialize the allowed-call
registrations as well as the allocator, verifier, JIT and type data. Registering
the call leaves its ownership rules intact. These native multi-instruction RCU
functions are witnesses for that dependency, not proposed KOperations. This
test leaves the rest of Linux boot native; it does not compile the verifier/JIT
or establish the complete bootstrap dependency set.

**Identity and raw path.** Source kernel
`c8da94d597d1d356fc3af0563133a1d0b33c5308`; guest
`Linux 7.1.8-px3-boot-btf #1 SMP PREEMPT`, built October 10 at 02:55:29 UTC
with Clang/LLD 18.1.3 and pahole 1.25. BTF, full native Clang LTO and
`BPF_JIT_ALWAYS_ON` are enabled; `CONFIG_EBPFOS=n`, with the existing
`CONFIG_EBPFOS_KOPERATION=y` substrate present but unused by these components.
Passing evidence is in `results/px3-bootstrap-btf-kfunc-20261010-02/`:
compressed serial diagnostics, bytecode, ELF relocations, native overlay patch,
config and build output, plus `summary.json` and the KVM command.
`results/px3-bootstrap-btf-kfunc-20261010-01/build.log.gz` retains an initial
native build failure from using the classic instruction member instead of
`insnsi`; that attempt did not run a guest.

Reproduce from the repository root:

```sh
python3 experiments/proto/archive/native-abi/bootstrap-btf-kfunc/run.py --out results/px3-boot-btf-new
```

The runner builds only this native test kernel and the four tiny components.
