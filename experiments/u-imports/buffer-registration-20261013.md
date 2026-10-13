# Existing buffer-service registration

The existing buffer move family now registers through the same common hook
used by the landed MSR/window repair, with an exact syscall-only filter. The
paired KVM check isolates the result: `buffer_mov_register` changes from
**-E2BIG (-7)** on P's current image to **0**, and all **12 proof services**
change from rejected to admitted and executed in syscall programs. All12
raw-tracepoint calls reject with the intended kernel-function permission
diagnostic. Registry bounds remain256; verifier budgets are unchanged.

Kernel change: `kernel/kernel/ebpfos/buffer_mov.c` only. The24 existing singleton
sets retain their original order, services and instruction descriptors. Their
filters use the existing `syscall_kfuncs.h` helper, which checks only IDs in
this family and leaves unrelated IDs alone. No native body, proof sequence,
payload, argument/nullability/lifetime check, instruction bytes or descriptor
is added or changed. New KOperations **0**, native-set entries **0**, manual
annotations **0** / total **1**.

WK `140427Z` routes three original losses here: `pci_biosrom_size` and
`romsignature` name existing fault-load64/address-seed registration;
`copy_uabi_from_kernel_to_xstate` names user-access open. The window repair
is already present in P's current image and returns0 in both boots. This
step repairs the buffer family's remaining registration failure.

## Paired execution evidence

Both images use the same declared201-entry native list and retained P image
archive. The candidate rebuild replaces the one buffer-registration object;
Linux's retained configured compile, LTO link, BTF resolver, initcall ordering,
compression and boot tools produce the image. No canonical IR, BTF or image
is copied. This is a kernel image rebuild and selected KVM checks, not a
whole-image eBPF batch.

Before image: `.build/p-native-gs-boundary-20261013/image`, SHA `9cd3b57d8af9`.
After image: `.build/u-buffer-registration-20261013/image`, SHA256
`de9f4517e75f4459fe6220dde4fa4b4d44cef86261527ccf86fd66ea36898374`.
Four-vCPU/1-GiB KVM guests use the same final service fixture/executor.
All four widths have ordinary fault loads, address-seeded fault loads and
stores. Zero-length NULL requests exercise the services' existing bounds
failure behavior: loads return0/status1, stores return~0. They perform no
buffer access. The final raw-tracepoint controls load each program separately,
require the actual “calling kernel function … is not allowed” diagnostic,
and never execute rejected programs.

An additional older-WK-image check also rejects all12 syscall services. It
does not isolate this repair from P's intervening changes and supplies no
extra causal claim. Initial socket controls stop before the intended filter;
they receive no filter credit. A first raw guest omitted the sysfs mount and
could not find kernel BTF; its old observer incorrectly accepted generic
load failures. The corrected observer requires the permission diagnostic,
and the final mounted guest passes all12 checks. These failed/early records
remain compressed. The initial host fixture also pulled libc headers through
the kernel tools header; explicit fixed-width fixture typedefs correct that
host build. No product or verifier relaxation follows from either correction.

This step changes registration metadata, so it has no new instruction
lowering or native-entry differential. It checks actual initialization,
prototype validation, admitted service execution and retained context
restrictions. Existing instruction semantics are not re-claimed as new work.

## Original functions with real callees

The scoped compiler reads WK184705's prepared source in place and extracts
only the three originals and their needed `find_oprom`, `match_id` and
`copy_uabi_to_xstate` bodies. The same frozen stages and an explicit matching
native-set import prepare the real programs. No placeholder callee is used.
The final paired group uses identical executable objects, with authority
tables generated against each image's BTF.

| Original | Both current images | Current stop |
| --- | --- | --- |
| `romsignature` | Admit;21 slots/26 processed | Native binding satisfies its copy dependency |
| `pci_biosrom_size`, real `find_oprom`/`match_id` linked | Reject;256 slots/165 processed | `infinite loop detected at insn 157` |
| `copy_uabi_from_kernel_to_xstate`, real `copy_uabi_to_xstate` linked | Open fails;0 loaded | Unresolved extern `__raw_xsave_addr` |

`romsignature`'s scoped recovery from WK's older loss uses the current native
binding and already occurs before this buffer repair. It is **not** credited
as a causal admission gain from the registration change. The other two have
no admission gain; the xstate body is unmeasured. Earlier incomplete link
attempts retain their concrete unresolved externs in the raw records.
Rejected originals are never executed. WK acceptance and closure are pending.

The U core blockers remain unchanged by this registration step:
`pcpu_next_md_free_region` has nullable `md_blocks` arithmetic; its real
`pcpu_chunk_refresh_hint` caller lacks a proved outer restart bound.
`_find_next_bit`/`find_next_clump8` retain their scoped admission in the
[preceding source-effect check](source-field-effects-20261013.md).

Raw builds, selected sources, frozen compiler, image commands, context logs,
every attempted linkage and final original-function checks are compressed
under `results/u-buffer-registration-20261013/`.
[50-row CSV](buffer-registration-20261013.csv),3,977 bytes.
`buffer-registration-20261013.py` reproduces the extract; archived command
receipts and small inputs reproduce the selected builds. The image is retained
at the path above for WK's next run boundary; no full-run gain is claimed.
