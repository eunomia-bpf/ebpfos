# User-memory reads from a compiled syscall component

**Native carrier diagnostic; zero image-function admission credit.** Four-vCPU
KVM repository test image `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
2026-10-03 23:25:12 UTC, GCC 13.3/binutils 2.42; Clang 18.1.3
compiles BPF/controller, GCC 13.3 the module. This is not pristine upstream.

Root loader admits two 15-instruction/87-JIT-byte `SYSCALL` (31) components
with `BPF_F_SLEEPABLE`. Native ioctl uses `kern_sys_bpf(BPF_PROG_TEST_RUN)`
for sleepable entry/exit and context bounds. A 32-byte context carries address,
output/status/task identity. Eight-byte reads use `bpf_copy_from_user` or
`bpf_probe_read_user`; native controls use `copy_from_user` and a
`copy_from_user_nofault` wrapper clearing its whole output on failure.
Task identity matches the ioctl caller; no verifier change/product entry.

| Input | Native faulting copy | BPF faulting helper | BPF nofault helper |
|---|---|---|---|
| Resident word | Exact value, success | Same | Same |
| NULL/unmapped/`PROT_NONE` | Zero; eight uncopied bytes | Zero, `-EFAULT` | Zero, `-EFAULT` |
| 1–7 readable bytes before `PROT_NONE` | Prefix retained, tail zero; `8-prefix` uncopied | Entire output zero, `-EFAULT` | Entire output zero, `-EFAULT` |
| Untouched valid anonymous page | Success; becomes resident | Same | `-EFAULT`; stays nonresident |

All 48 cases complete with zero unexpected failures and seven expected prefix
differences. Untouched pages start with `MADV_DONTNEED`; `mincore` checks
residency before/after. Native nofault wrapper matches BPF. Record native
uncopied counts before converting to `-EFAULT`; helper `uncopied=UINT_MAX`
is the fixture's unset marker, not a returned byte count.

Verifier accepts scalar user addresses through helper `ARG_ANYTHING`.
Direct dereference rejects `R1 invalid mem access 'scalar'`/`-EACCES`;
faulting helper in raw tracepoint rejects non-sleepable/`-EINVAL`.
Eight-byte context rejects at entry/`-EINVAL`; carrier also rejects extents
beyond its real buffer. Both negative programs are never executed.

**Open:** task-register typing, compiled Linux copy closures, user writes,
entry cost and whole-kernel execution. User-address bits require faulting access,
not kernel-pointer authority; sleep changes residency behavior. Stock helpers
lose partial prefixes/uncopied counts and cannot replace arbitrary Linux copies.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Stock user-copy helper control | 0 image functions | 48 native/BPF cases; seven expected prefix differences |

[Passing compressed console/verifier/compiler/disassembly logs and summary](../../../../../results/px3-syscall-user-memory-20261010-03);
[initial options-initializer warning](../../../../../results/px3-syscall-user-memory-20261010-01);
[completed cases with printk-corrupted serial archive](../../../../../results/px3-syscall-user-memory-20261010-02).
Runner suppresses console chatter/checks archive integrity. Image read in place;
no canonical IR/BTF/image copy; scratch removed/raw compressed; no whole-image batch.
[Full record and command](../../../../../archive/history/2026-10-10-proto-syscall-user-memory-rounds.md).
[Prefix lesson](../../../../../archive/lessons/user-copy-partial-prefix.md);
[residency lesson](../../../../../archive/lessons/user-memory-residency-and-sleeping.md).
[Preservation audit](../../../../../results/docs-cleanup-syscall-user-memory-20261010.tar.gz).
