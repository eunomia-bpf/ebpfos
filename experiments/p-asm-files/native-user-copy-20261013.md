# Checked user-copy boundary

Raw: `results/p-native-user-copy-20261013/` (compressed).
[Key data](native-user-copy-20261013.csv), [family pairs](native-user-copy-20261013-pairs.csv),
[contract verdicts](native-user-copy-20261013-controls.csv), [remaining entries](native-user-copy-20261013-failures.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Register original checked `_copy_to_user`; opaque user destination, sized read-only kernel source | WK pending; one additional native registration, 125/187; 62 preparation failures | 42 separate-native block-copy observations match; three valid/three refused load contracts |

The unchecked `raw_copy_to_user` candidate is replaced by Linux's existing
`_copy_to_user`, which retains `access_ok`, CPU alternatives and exception
recovery. Its machine bytes equal the previous image. Zero-length NULL sources
are allowed; nonzero NULL, short sources and kernel pointers passed as user
destinations reject. Read-only sources admit. User addresses are never directly
dereferenced by eBPF. No new KOperation or verifier change.

One shared user-window family covers both copy directions, lengths, unaligned
and split-page faults, NULL, kernel and noncanonical addresses. Comparison includes
remaining counts, kernel buffers, guards and readable user destination bytes.
The two owned four-CPU/1-GiB KVM guests complete and exit, with independent
240-second timeouts. The first kernel-pointer control receipt correctly rejects
but fails its diagnostic-text expectation; the corrected label is checked against
that retained verdict. No retry guest or extra original admission is claimed.

WK next boundary: `.build/p-native-user-copy-20261013/image/arch/x86/boot/bzImage`
(`1cebc9028178`), matching BTF/ELF `image/vmlinux`, frozen list
`image/native-list/linux/ebpfos_native_set.def`. The scoped original sysinfo source
retains one checked import before LTO; its saved, already-inlined canonical body
still contains the legacy REP interface. SC/WK must consume the early boundary;
this registration alone does not repair that saved body or establish its admission.
Host launcher/source-command failures and raw guest receipts remain recorded.
