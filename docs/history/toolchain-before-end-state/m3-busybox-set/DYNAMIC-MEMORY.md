# Dynamic memory intrinsic lowering, 2026-10-03

The generic arena ABI pass lowers runtime-length `llvm.memcpy` and
`llvm.memset` to counted byte loops. It preserves the intrinsic length,
fill byte, volatility, and zero-length behavior. Pointer indices are
zero-extended to their address-space index width. No length is clamped,
and the verifier and kernel are unchanged.

The exact 993 BusyBox-executed functions use Clang/LLVM 18.1.3 LTO IR
SHA-256 `e62ea36ce95b9306b0a4be10a388e8fde1e7f8d3a5b000737ccbce7917a1552f`
and matching image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The paired runs pin every other pass to `90eb351a` and use the same
generated x86 table and KOperation IDs. Only the candidate ABI source
differs (SHA-256 `8607ef37dbea5c8cfbc84821f98b45c0f44d957f2f16fcd5d1e8f6b22fe59d75`).
All three guest batches in each arm completed in real four-vCPU KVM,
reached `F_GUEST_END`, and exited QEMU with code 0.

| Same-image set | Control | Candidate | Observed change |
| --- | ---: | ---: | ---: |
| BPF objects | 236/993 | 239/993 | +3 |
| Stock-verifier admissions | 74/993 | 76/993 | +2 |

The rule emitted `prepend_name`, `prepend`, and `prepend_path`, none of
which compiled in the control. `prepend` is the new admission.
`prepend_name` reaches a pointer-access rejection, and `prepend_path`
reaches an unresolved external BTF symbol. `d_path` still stops at an
indirect-call assembly operation. `get_fs_type` gained an object while
`uprobe_munmap` lost one; neither closure had a dynamic memory intrinsic
lowered. `sane_fdtable_size` gained admission with zero dynamic memory
operations lowered. These unrelated differences are included in the
observed totals but are not attributed to the memory rule.

Raw coverage, compiler logs, BPF objects, pass-source snapshots, and
guest logs: `results/m3-dynmemory-20261003/{control-full,full-final}/`.
Generated assembly and guest images were removed to conserve disk.
These are synthetic-entry load probes, not BusyBox calls executed in
compiled form. Arena compatibility isolates state; it is not verification.
