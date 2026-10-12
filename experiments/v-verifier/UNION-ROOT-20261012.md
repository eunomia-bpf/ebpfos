# Complete union output arguments

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Classify complete root unions using the existing bounded writer and union storage-view proofs | Pending WK; four scoped ABI changes: `LZ4_setStreamDecode`, `acpi_ps_set_name`, `acpi_rs_set_resource_length`, `power_supply_battery_info_get_prop` | 8,192 separate native/eBPF pairs match all six output words; generic union/bitfield writer independently admits |

WK `210138` supplies the 617 pointer failures; 13 have union arguments. All 13 scoped original bodies retain identical executable sections; the four changed callers retain 15/5/44/74 instruction slots. Exact frozen BTF compiler sources differ only in the root classifier. The existing qualifiers, ownership exclusions, bounds, caller requirements and pointer-use checks remain; no stored-field fact or kernel rule changes. Union controls pass 31 positives/33 negatives; pointer-storage controls pass 12 positives/24 negatives plus three atomic exclusions.

LLVM 18.1.3/BPF v3; four CPUs/1 GiB per representative KVM guest. Native image `b068d04e3e74`, L1 image `1d1d9af62b94`; 36 emitted/processed instructions, unchanged one-million budget, 52 distinct integer returns. The control observes the complete 16-byte union and its bitfields; no Linux original is executed or independently loaded. Original admission is WK's next containing full-run measurement.

Raw: `results/v-union-root-20261012/raw.tar.gz`; [key CSV](UNION-ROOT-20261012.csv), [generic control](union-root-control.c). Retained initial failures include a pending baseline library, an incomplete test union, and an optimized pointer reload that made the initial negative expectation invalid. Final negative coverage retains a volatile reload. WK's newer nofault scope reaches missing `init_top_pgt` extern BTF; its source/destination ABI and U's storage binding remain open.

Compressed raw: 20,767,153 bytes / 2,315 files; SHA-256 `b3f71222bbce8bcbdd93708740778a65a0a5924284b9b9e2c4127263ae224d4d`. The adjacent CSV has 217 rows (20,229 bytes).
