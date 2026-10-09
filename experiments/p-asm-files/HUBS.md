# Core assembly hubs

The generic exception-load rule now compiles `sized_strscpy` in the normal WK
pipeline. Its independent stock check rejects nullable-pointer arithmetic (V).
Admission and closure gains await WK’s next full run.
Blocking counts overlap (WK's completed ranking); they are not gains.

| Rule or remaining requirement | Functions newly admitted | Differential test |
| --- | --- | --- |
| MC PREFETCHT0, Linux type 1 fallthrough recovery (`csum_partial_copy_generic`) | 0 measured; newly lifts and compiles (695 BPF instructions). Scoped stock load rejects incomplete pointer BTF before body verification (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; following null read and plain null hint reject. Exception occurrence/cache timing unmeasured. Raw: `results/p-prefetch-20261009.tar.gz`, `results/p-prefetch-kvm-20261009.tar.gz` |
| MC MOVNTI32/64 + SFENCE (`copy_to_nontemporal`) | 0 measured; newly lifted and compiled. Stock load stops before body checking at incomplete pointer BTF (V); WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; undersized/null destination rejection. Actual faults/concurrent ordering untested. Raw: `results/p-stream-20261009.tar.gz` |
| MC MOV8/16/32/64mr, Linux exception types 1/3: exact destination footprints and recovery CFG (`copy_to_kernel_nofault`) | 0 in the scoped check; all four stores lift, remaining GS load needs U; WK pending | 1,024 separate native/eBPF KVM pairs, zero differences; three undersized destinations and null rejected. Fault recovery untested. Raw: `results/p-stores-20261009.tar.gz` |
| MC MOV64rm, Linux exception type 20: typed eight-byte source, original zero-padding handler (`sized_strscpy`, 8,938 blocked) | 0 in the quick check; compiles, then rejects `R2 pointer arithmetic on mem_or_null prohibited` (V) | 65 host controls; 1,024 separate native/eBPF KVM pairs, zero differences; stock seven-byte-map and null-source rejection |
| MC MOV8/16/32/64rm, type 3: register result and recovery successor (`copy_from_kernel_nofault`, 8,920 blocked) | All four output-only MOV results are stored on recovery; type 3 preserves an incoming register value absent from the constraints (P7 context). GS needs U. WK source/diagnostics: `results/p-fault-observation-20261009.tar.gz`. Multi-instruction/file bodies now retain incoming registers on recovery and update aliases only on success; WK pending | Combined MOV family: 1,024 separate native/eBPF KVM pairs, zero differences; eight undersized/null source/destination controls reject. Actual faults untested. Raw: `results/p-mov-cfg-20261009.tar.gz` |
| GS MOV32rm with typed CPU storage (`_prb_read_valid`, 8,917 blocked) | Pending; U owns GS semantics | U's differential tests |
| REP MOVSB, Linux exception types 3/14: remaining count, pointer progress and recovery CFG (`copy_mc_enhanced_fast_string`) | WK pending. Full-register caller lifts; canonical i32 C input still has unbound RDX high bits; native C callers forward that register without defining its upper half (`results/p-frame-ranges-20261009.tar.gz`, `native-count-callers.txt`) | 1,024 separate native/eBPF KVM pairs, zero differences; source and destination bounds rejection. Partial-fault/MCE recovery untested. Raw: `results/p-rep-20261009.tar.gz` |

Stock typed memory checks require a readable/writable source footprint.
Eight load-only KVM controls admit the exact 1/2/4/8-byte MOV footprints and
reject undersized/null sources: `results/p-fault-bounds-20261009.tar.gz`.
Unknown kernel addresses, actual recovery, readonly sources and P7 context
remain open. The native null-address SMAP failure is retained; the typed
proof rejects that address. No probe-read substitution is used.

All 120 file rows now have 31 lifted, 47 C-body alias obligations and 42
unavailable; `csum_partial_copy_generic` is newly lifted, with no losses.
Full-image admission is pending; no closure gain is claimed.
Raw compiler replay, KVM logs and prior failures:
`results/p-fault-loads-20261009.tar.gz`.

The stock privileged loader also permits uninitialized stack reads
(`CAP_PERFMON`); an extra initialization guard was discarded. The restored
proof repeated 1,024 KVM pairs with zero differences and both rejection
controls. Diagnostic raw: `results/p-fault-init-20261009.tar.gz`.

The three-hub quick check uses WK’s normal compiler and load-only driver:
`results/p-core-20261009.tar.gz`. WK is the only full-image runner.
The MOV load/store, MOVNTI/SFENCE and REP rules require kernel commit
`8ec9354cb`; matching BTF/image are `.build/p-stream-image-20261009/vmlinux` and
`.build/p-stream-image-20261009/arch/x86/boot/bzImage`
(image SHA256 `d0c7ef3e857d`). WK can select it with
`--kernel-build .build/p-stream-image-20261009`; P does not start a full run.
This image includes the separate native family oracle, enabled only by the
`fault_store_native` test-boot parameter; normal admission boots leave it idle.
The canonical image lacks these descriptors. GS semantics remain U’s; observed fault outputs with
no incoming binding remain open rather than choosing a register value.

The protected PREFETCHT0 proof additionally requires `c944c124a`; WK’s
matching image selection is in [BATCH.md](BATCH.md).
