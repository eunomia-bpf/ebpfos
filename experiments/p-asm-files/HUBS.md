# Core assembly hubs

The generic exception-load rule now compiles `sized_strscpy` in the normal WK
pipeline. Admission and closure gains await the full configured-image run.
Blocking counts overlap (WK's completed ranking); they are not gains.

| Rule or remaining requirement | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC MOV64rm, Linux exception type 20: typed eight-byte source, original zero-padding handler (`sized_strscpy`, 8,878 blocked) | Pending; compiler replay changes uncompiled to compiled | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; stock seven-byte-map and null-source rejection |
| MC MOV8/16/32/64rm, type 3: register result and recovery successor (`copy_from_kernel_nofault`, 8,860 blocked) | Pending; byte site lifts. Wider fault outputs are observed without a tied incoming register, so remain unsupported; GS needs U | Same representative family test; fault recovery untested |
| GS MOV32rm with typed CPU storage (`_prb_read_valid`, 8,857 blocked) | Pending; U owns GS semantics | U's differential tests |

Stock typed memory checks require a readable/writable source footprint.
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
