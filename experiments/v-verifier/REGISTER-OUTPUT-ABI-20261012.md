# Inlined scalar output register ABI

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Recover an inlined source scalar output behind an integer-register adapter, using the existing bounded output ABI | Pending next containing WK full run. `get_func_arg`, `get_func_ret`, `bpf_strtol`, `bpf_strtoul` gain eight-byte pointer outputs in scoped compilation; all executable bytes unchanged | 8,192 separate native/eBPF KVM pairs, zero differences. Generic helper independently safe; NULL and scalar-address callers reject |

WK `235356` still rejects those four bodies at `R6 invalid mem access 'scalar'`.
Screening its predecessor's 128 scalar failures found twelve inlined pointer
views; four satisfy the unchanged complete scalar writer proof. Exact source
parameter/cast bindings supply a required caller object. The compiler retains
the integer LLVM signature, original logical prototype, casts, stores and
qualifiers; it adds no LLVM nonnull fact, field permission or kernel change.
Eight positive and fourteen exclusion controls pass; existing scalar/read
controls pass. Frozen plugins differ only in the new classifier and shared-walk
refactor. Four actual bodies emit through the full scoped production recipe;
none is loaded or executed independently.

The generic control has identical baseline/candidate executable bytes.
Baseline rejects the valid pointer caller as a scalar-ABI mismatch. The rule
admits its complete eight-byte output: **23 processed instructions**, unchanged
1M limit. NULL and scalar 7 callers reject after six/five instructions and are
never executed. Four CPUs/1 GiB per guest; LLVM 18.1.3, BPFv3. L1 image
`1d1d9af62b94`, separate native image `b068d04e3e74`; full identities and
7,744 distinct scalar returns are in the [CSV](REGISTER-OUTPUT-ABI-20261012.csv).

Raw: `results/v-register-output-20261012/raw.tar.gz`, SHA256
`7b077c3f4b715dff8567c1f459bfa242f7cfd9d24025b638f237820ca9ab6d7f`.
Failed host preparations and the first missing-gzip transport attempt remain
retained; that attempt supplies no verdict. Canonical assets were read in place.
No whole-image run or original-body load loop was launched.
