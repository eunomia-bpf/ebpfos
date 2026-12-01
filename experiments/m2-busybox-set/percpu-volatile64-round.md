# Volatile per-CPU read audit, 2026-10-03

**Correction to `df0bce05`:** its 127→129 compilation claim compared a
candidate that also contained another workstream's in-progress per-CPU add rule
against a control without that rule. The volatile-read change is reverted.

A clean paired 1,021-function matching-image run used Clang/LLVM 18.1.3,
image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and the stock Linux 7.1.8 verifier. Both arms used the committed per-CPU add
source from `a4d4280d` with the same F/P/U/arena passes, form table, and
run options. The candidate differed only in allowing side-effecting
`movq %gs:$1, $0` to use the existing typed per-CPU load. Each arm finished
two real four-vCPU KVM guest batches, all reaching `F_GUEST_END` with QEMU
exit status 0.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Committed add control | 129 | 20 |
| Add plus volatile read | 129 | 20 |
| **Volatile-read change** | **0** | **0** |

The control `coverage.tsv` says 19 admissions because guest clocksource
output split its `PROGRAM f_probe_entry PASS` line for `d_flags_for_inode`.
The raw control case has `LOAD_RESULT 0` and `F_CASE_RC ... 0`; its object is
byte-identical to the candidate object, whose undisturbed log says `PASS`.
Thus both arms have 20 actual stock-verifier admissions. The earlier
127→129 object gain belongs to the committed per-CPU add rule. No live
BusyBox replacement was run; arena compat isolation is not verification.

Raw source snapshots, coverage, objects, and guest logs:
`results/m2-busybox-percpu-volatile64-clean-20261003/{control,candidate}/`.
