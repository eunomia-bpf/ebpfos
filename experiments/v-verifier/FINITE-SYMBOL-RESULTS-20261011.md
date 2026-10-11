# Finite immutable symbol results, 2026-10-11

Raw: `results/v-finite-symbol-results-20261011/`, compressed as `results/v-finite-symbol-results-20261011.tar.gz`. [Key data](FINITE-SYMBOL-RESULTS-20261011.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Finite immutable symbols/constant byte offsets/NULL → scalar result selector, decoded at direct callers; LLVM `fastcc` only | **Pending WK.** Three checked core candidates emit both baseline and candidate BPF: `e820_type_to_string`, `cattr_name`, `btf_field_type_name` | Final separate native/eBPF KVM: **8,192 pairs, zero differences** across six words; 6,001 distinct tuples; transformed `chosen` independently admitted |

WK `115921` has 60 `map_value` result rejections, including these three named candidates. Its four historical V repairs remain reported own-body admissions in C6's documented verifier-limitation context; C6 was not executed here. `is_x86_event` remains rejected and open. WK `145603` has no completed admission table. The rule runs during generic preparation before extraction; this lane ran only scoped source compilation and the representative control. No whole-image gain, Linux string-helper execution or closure completion is claimed.

The control observes NULL, bytes, pointer identity, volatile effects and one-past identity with LLVM 18.1.3. The source helpers are static; the runner exports only `chosen` for its independent check. Exact decoder order joins the existing separate-unit ABI comparison. Host checks reject missing/different decoders, preserve five unsupported `fastcc` graphs and the public C result, and leave default-Clang relative-table loads unchanged. Source/BTF/image assets were referenced in place; identities and recipes are retained.

Earlier failures remain raw: incomplete retargeting hit native `FENTRY_CALL`; missing BTF/native entry inputs stopped diagnostics; a wrong wrapper ABI caused native exit 139. The earlier unrestricted C-result differential is superseded by the final `fastcc` control. None supplies final-rule admission credit. Canonical source-unit IDs and WK IDs are separate CSV fields and joined by function name.
