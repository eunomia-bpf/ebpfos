# Core assembly hubs

The generic exception-load rule now compiles `sized_strscpy` in the normal WK
pipeline. Its independent stock check rejects nullable-pointer arithmetic (V).
Admission and closure gains await WK’s next full run.
Blocking counts overlap (WK's completed ranking); they are not gains.

| Rule or remaining requirement | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC MOV64rm, Linux exception type 20: typed eight-byte source, original zero-padding handler (`sized_strscpy`, 8,878 blocked) | 0 in the quick check; compiles, then rejects `R2 pointer arithmetic on mem_or_null prohibited` (V) | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; stock seven-byte-map and null-source rejection |
| MC MOV8/16/32/64rm, type 3: register result and recovery successor (`copy_from_kernel_nofault`, 8,860 blocked) | Pending; byte site lifts. Wider fault outputs are observed without a tied incoming register, so remain unsupported; GS needs U | Same representative family test; fault recovery untested |
| GS MOV32rm with typed CPU storage (`_prb_read_valid`, 8,857 blocked) | Pending; U owns GS semantics | U's differential tests |
| REP MOVSB, Linux exception types 3/14: remaining count, pointer progress and recovery CFG (`copy_mc_enhanced_fast_string`) | WK pending. Full-register caller lifts; canonical i32 C input still has unbound RDX high bits | 1,024 separate native/eBPF KVM pairs, zero differences; source and destination bounds rejection. Partial-fault/MCE recovery untested. Raw: `results/p-rep-20261009.tar.gz` |

Stock typed memory checks require a readable/writable source footprint.
Eight load-only KVM controls admit the exact 1/2/4/8-byte MOV footprints and
reject undersized/null sources: `results/p-fault-bounds-20261009.tar.gz`.
Unknown kernel addresses, actual recovery, readonly sources and P7 context
remain open. The native null-address SMAP failure is retained; the typed
proof rejects that address. No probe-read substitution is used.

All 120 file rows still have 29 lifted, 47 C-body alias obligations and 44
unavailable. Full-image admission is pending; no closure gain is claimed.
Raw compiler replay, KVM logs and prior failures:
`results/p-fault-loads-20261009.tar.gz`.

The stock privileged loader also permits uninitialized stack reads
(`CAP_PERFMON`); an extra initialization guard was discarded. The restored
proof repeated 1,024 KVM pairs with zero differences and both rejection
controls. Diagnostic raw: `results/p-fault-init-20261009.tar.gz`.

The three-hub quick check uses WK’s normal compiler and load-only driver:
`results/p-core-20261009.tar.gz`. WK is the only full-image runner.
The MOV and REP rules require kernel commit `4fa4beed8`; matching generated
BTF/image are `.build/p-rep-image-20261009/vmlinux` and
`.build/p-rep-image-20261009/arch/x86/boot/bzImage`
(image SHA256 `70d666a64ee7`). WK can select it with
`--kernel-build .build/p-rep-image-20261009`; P does not start a full run.
The canonical image lacks these descriptors. GS semantics remain U’s; observed fault outputs with
no incoming binding remain open rather than choosing a register value.
