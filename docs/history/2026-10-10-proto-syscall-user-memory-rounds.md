# Syscall user memory — retained report

Commands retain their original repository working-directory context.

## Original README

# User-memory reads from a compiled syscall component

Question: what does a compiled entry need to read a real user address, and
do the stock faulting and nofault helpers preserve Linux copy behavior?

Setup: a root loader admits two Clang 18 components; a native test module
enters them from an ioctl,
using `kern_sys_bpf(BPF_PROG_TEST_RUN)` for Linux's sleepable entry/exit and
context-extent check. The 32-byte context contains an address and output
value/status/task identity. Components read eight bytes with either
`bpf_copy_from_user` or `bpf_probe_read_user`. Native controls use
`copy_from_user` and `copy_from_user_nofault`; the latter is wrapped to clear
its whole output on failure, like the BPF nofault helper. No verifier change
or product entry is introduced.

Result: a four-vCPU KVM guest completed 48 cases with zero unexpected failures
and seven expected native/BPF prefix differences. Both admitted components
contain 15 BPF instructions and 87 JIT bytes, type `SYSCALL` (31), with
`BPF_F_SLEEPABLE`. Their reported task identity matches the ioctl caller.

| Input | Native faulting copy | BPF faulting helper | BPF nofault helper |
|---|---|---|---|
| Resident word | Exact 64-bit value, success | Same | Same |
| NULL, unmapped page, `PROT_NONE` page | Zero, eight uncopied bytes | Zero, `-EFAULT` | Zero, `-EFAULT` |
| 1–7 readable bytes before `PROT_NONE` | Retained prefix, zero tail, `8-prefix` uncopied | Entire result zero, `-EFAULT` | Entire result zero, `-EFAULT` |
| Untouched valid anonymous page | Success; becomes resident | Same | `-EFAULT`; stays nonresident |

Each untouched-page case starts with `MADV_DONTNEED`; `mincore` observes
residency before and after. The native nofault wrapper matches its BPF
counterpart. Native uncopied counts are recorded before translating them to
`-EFAULT`; the helpers expose no byte count (`uncopied=UINT_MAX` is the
fixture's unset marker).

Verifier logs show the loaded user address as `scalar()`, accepted by the
copy helper's `ARG_ANYTHING` contract. Direct dereference rejects with
`R1 invalid mem access 'scalar'` (`-EACCES`). A raw-tracepoint component
calling the faulting helper rejects as non-sleepable (`-EINVAL`). Supplying
only eight context bytes to the admitted program rejects at entry with
`-EINVAL`; the carrier also refuses extents beyond its real context buffer.

What it teaches: user-address bits need a faulting-access contract, not
kernel-pointer authority. Permitting sleep changes observable behavior for
valid but nonresident pages. The stock helpers cannot replace arbitrary
Linux `copy_from_user` calls: they lose both the partial prefix and the byte
count. This tests helper contracts and a native ioctl carrier; task-register
typing, compiled Linux copy closures, user writes and syscall entry cost
remain unmeasured. No source admission or whole-kernel execution is claimed.

Raw: `results/px3-syscall-user-memory-20261010-03/` contains compressed
console, complete verifier-log archive, compiler/disassembly log and summary.
`-01/` retains a C++ options-initializer warning failure before execution;
`-02/` completed the cases but printk corrupted its serial archive. The
runner now suppresses kernel console chatter and checks archive integrity.
The two negative programs are never executed.

Identity: existing image read in place at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, 2026-10-03 23:25:12 UTC,
GCC 13.3/binutils 2.42. BPF/controller compiler: Clang 18.1.3; native module:
GCC 13.3. This is the existing repository test image, not pristine upstream.
No canonical IR, BTF or image was copied; scratch files are removed and raw
logs compressed. No whole-image compiler batch runs.

Reproduce: `python3 experiments/proto/archive/native-abi/syscall-user-memory/run.py --out
results/px3-syscall-user-memory-<unique-run>`.
