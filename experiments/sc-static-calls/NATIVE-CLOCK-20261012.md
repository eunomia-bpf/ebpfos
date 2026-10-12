# Original regular clock boundary

Raw: `results/sc-native-clock-20261012/` (compressed, retained).
[Key CSV](native-clock-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Register declared `ktime_get_with_offset` with its actual BTF prototype and enum bound | `ktime_get_real`, `ktime_get_boottime`, `ktime_get_clocktai_ns`, scoped KVM | Same objects/loader: three reject on ten-entry image, three admit on eleven-entry image; original bodies and offsets 0/1/2 preserved |
| Derive valid enum range from native BTF `TK_OFFS_MAX` | 0 credited separately | Eight KVM controls: four admit, four reject; negative/sentinel/unknown offsets and ordinary imports refuse |
| Audit APIC authority coverage | 0 | Host readback only; `restore_override_callbacks` remains the indexed field writer, `__static_call_update` the key setter; map/raw/native effects and four update sites remain open |

Clock ranking: WK `115821` blocks 13,206 compiled closures; historical CORE/image
1,583/14,884. These overlap, not gains. Stock fast/coarse reads differ from the
original normal snapshot; [choice](../../docs/native-set.md#existing-interface-choices).
No new KOperation or verifier change; functions were loaded, never executed.
WK alone measures whole-image admission and closure. Raw also retains an
already-admitted `read_tsc` host screen and an unrelated syscall extraction,
with no rewrite, compilation gain or guest result.

Kernel [120db2307](https://github.com/eunomia-bpf/ebpfos-linux/commit/120db23071ead5b3a8d938a9728cecaa5c4faaab),
LLVM 18.1.3; four-vCPU/1-GB KVM, Linux 7.1.8 #4 → #5, unchanged configuration.
Image/BTF/object identities and failed loads are in CSV/raw. Eleven entries
register. WK handoff: `--native-set --kernel-build .build/sc-native-set/image`,
matching `.build/sc-native-set/image/tools/bpf/resolve_btfids/libbpf/libbpf.a`.
