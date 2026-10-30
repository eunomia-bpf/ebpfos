# Optional native catalogues in a tiny configuration

## Question

Can a native function catalogue follow the configured kernel without requiring
code from disabled optional features?

## Setup

The kernel uses tinyconfig plus the BusyBox and AOT fragments, resolved with
Kbuild's allnoconfig. Its tested configuration is retained in kernel.config.
The source base and pushed kernel repair are in config.json. The guest boots
under real KVM with a static BusyBox initramfs, virtio console and a read-only
virtio block input. The native source also contains the separately tested
trusted descriptor lookup; this experiment tests catalogue construction.

The unit fixture compiles actual BTF set macros, encodes function BTF and runs
the upstream resolve_btfids tool. It reads that tool's replacement section,
which is written beside the ELF. The KVM control uses the resulting native
kernel and the rung's ordinary workload script.

## Results

| Case | Result |
| --- | --- |
| Present entry in an optional catalogue | Resolved ID and original flags retained |
| Absent entry in an optional catalogue | Omitted at link time |
| Absent entry in a required set | Previous unresolved-ID behavior retained |
| Native catalogue registration | Succeeds in the minimal guest |
| BusyBox and virtio control | Passes with the expected output and block data |

The old normalizer stopped on a catalogue entry whose code was not built by
the configuration. The repair annotates only real code, while retaining the
existing prototype and contract checks for present entries. An explicitly
optional set drops unresolved entries at link time, moving each retained ID
and its flags together before the normal sort. Required sets are unchanged.
The existing boot registration consumes the resolved table; no new check or
wrapper is inserted on an ordinary call path.

## Limits

This is a metadata and native-boot result. It establishes no verifier safety
proof, whole-image coverage or AOT boot. The tested native configuration predates the later module-allocator
dependency repair. Subsequent startup JIT export is recorded in the parent
experiment CSV; startup AOT boot remains open. The fixture does not claim to validate every native ABI.

## Conclusion

A configuration-dependent native catalogue can preserve its available entries
without requiring absent code. The focused resolver and real KVM controls pass.
Rung 1 remains open until every emitted body is linked and its AOT boot matches
native.
