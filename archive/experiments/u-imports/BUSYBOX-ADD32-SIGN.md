# Matching-image BusyBox atomic add sign flag, 2026-10-03

The exact x86 `lock addl $2, $0` form with a `{@ccs}` output now uses the
existing generic 32-bit atomic-add KOperation. That operation returns the old
value. The compiler reconstructs x86's sign flag from bit 31 of the wrapped
32-bit sum of the old value and increment. The form and constraints must match
exactly; other atomic forms keep their existing treatment. This uses the
stock verifier and the already pinned kernel, with no verifier change.

The controlled arms use the same 993 selected BusyBox-executed functions,
Clang/LLVM 18.1.3, linked IR, and image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Each arm completed three batches in a real four-vCPU KVM guest; all six guest
logs end with `F_GUEST_END`. Only the KOperation form and its compiler rule
changed in the candidate.

| Arm | BPF compiled | Stock verifier admitted | Pipe-write slice compiled/admitted |
| --- | ---: | ---: | ---: |
| Baseline | 241/993 | 61/993 | 4/16, 1/16 |
| Candidate | 245/993 | 61/993 | 4/16, 1/16 |

The four new BPF objects are `atime_needs_update`, `inode_update_time`,
`current_time`, and `inode_set_ctime_current`. Two fail verifier access checks
and two stop on unresolved external BTF imports. No verifier admission or
pipe-write slice function was gained. Raw coverage, compiler failures, and
guest logs: baseline `results/u-busybox-ptr-xchg-20261003/candidate-full/`,
candidate `results/u-busybox-addsign-20261003/candidate-full/`.

These admissions use synthetic entries, not live component replacement.
Arena compatibility provides isolation, not verifier admission.
