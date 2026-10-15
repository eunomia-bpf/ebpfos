# Pointer fields at the native ABI

| Mechanism | Newly admitted | Validation |
|---|---:|---|
| Preserve typed record leaves at the native register boundary (work in progress) | 0 | Exporter builds; family tests, image integration and WK measurement pending |

The selected13-root/12-binding frontier remains a host diagnostic, not a WK
comparison: three raw extractions stop earlier at `_printk`. The complete
12-binding exporter replay emits one existing erased-formal interface; none
of the new pointer-record mappings is claimed verified or registered.
[Diagnostics](pointer-record-abi-20261015-diagnostics.csv).
Raw: `results/p-native-coherent-20261015/abi-frontier/`; no KVM execution here.
