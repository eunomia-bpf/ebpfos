# Original inline CR4 boundaries

Raw: `results/sc-native-inline-cr4-20261012/` (compressed, retained).
[Key CSV](native-inline-cr4-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| List-driven original inline retention and exact zero-argument scalar frame restoration | 0 credited separately; two read frames restored, all five original callers compile | 42 host groups: exact graph/type/checksum, no-op, idempotence, twelve altered/incomplete-frame refusals |
| Register original CR4 read and pinning-preserving write; stock destructive permission | `__native_tlb_flush_global`, `__flush_tlb_all`, scoped KVM | Same helper object rejects on eleven-entry image and admits on thirteen-entry image; read/write controls admit, missing `CAP_SYS_BOOT` and ordinary imports reject |
| Freeze original inline LLVM inputs in the runner/cache | 0 credited separately | Twelve runner tests; ten NativeSet stage comparisons and four protocol ELFs unchanged after final ABI guard |

`native_write_cr4` reaches 1,582 frozen CORE members and 14,942 originals in
WK `115821`'s saved literal graph; final blockers are 13,203 compiled closures,
with 841 recorded BusyBox paths. These overlap and are not gains.
`cr4_init` stops before its body at map ownership; cache callers stop opening
on ordinary spinlock dependencies. Both candidate source guests exit 1; failures remain.
No hardware call is executed, no new KOperation/verifier rule; WK alone measures
whole-image admission/closure. [Per-entry choices](../../docs/native-set.md#existing-interface-choices).

Mixed plugin headers and missing feature inputs were repaired before source
loads. The WK kit was later retired: final guard checks prove identical stage
outputs, but a final full pipeline replay is unclaimed. Kernel
[4de928bd5](https://github.com/eunomia-bpf/ebpfos-linux/commit/4de928bd548e37a3f39e7240e53c028b940b8f86),
LLVM 18.1.3, four-vCPU/1-GB KVM, unchanged config. Thirteen entries register.
WK handoff: `--native-set --kernel-build .build/sc-native-inline-cr4/image`,
matching `image/tools/bpf/resolve_btfids/libbpf/libbpf.a`; original template
`image/kernel/ebpfos/native_inline.o` is frozen automatically. Artifact identities
are in CSV/raw; the previous clock image remains unchanged.
