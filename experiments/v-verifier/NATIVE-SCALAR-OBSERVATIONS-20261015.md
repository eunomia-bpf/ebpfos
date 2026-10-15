# Native scalar address observations

| Rule / group | Size | Advanced | Newly admitted | Lost | Differential |
|---|---:|---:|---:|---:|---|
| Existing full-width address ABI for checked native scalar consumers | 27 | 27 | 0 | 0 | Not run; no new admission |
| Prior regressions and controls | 12 | 0 | 0 | 0 | No execution |

All27 scheduler trace wrappers clear `fixed memory cannot erase typed write authority` and reach the later native `bpf_raw_tp_link` pointee rejection. The twelve controls retain exact ELFs, including the admitted `account_user_time` and six prior regression verdicts. Next is generic opaque-pointer forwarding into the native record contract; no arbitrary pointer cast or weaker verifier rule.

The compiler reuses its address-word ABI when every use consumes bits and the scalar callee is an actual imported native declaration with matching call metadata. Native pointer parameters keep their pointer obligations. Unknown externs, reconstructed addresses, pointer results, varargs and mismatched calls remain excluded; integer results still require a closed use graph. No kernel, KOperation, native registration or per-function runtime change.

Six original representatives precede the complete39-program host check. All39 baselines reproduce the previous pushed candidate byte-for-byte. One scoped KVM guest performs78 paired admission loads with the original15098517 image, authority,4 CPUs/4096 MiB and unchanged limits. No entry executes; WK module/full acceptance remains pending. [Every result](NATIVE-SCALAR-OBSERVATIONS-20261015.csv), [per-function costs](NATIVE-SCALAR-OBSERVATIONS-20261015-costs.csv).

| Added cost per affected wrapper | Count / static size |
|---|---|
| Source-use NULL checks | 0 added; existing1 retained |
| Nullable ABI-packet check | 1 |
| Complete packet transport | +3–5 body slots; +2–4 measurement-caller slots;8–16 caller stack bytes |
| Runtime cycles | Unmeasured |

Slot costs include packet loads and the ABI branch; they do not isolate branch cost. The independently checked packet interface remains nullable, so its check remains; a checked nonnullable packet contract is a separate static-proof opportunity. No per-function execution adapter is introduced.

Sixteen generic native-boundary host controls pass and preserve analysis input IR exactly. The broader address suite has the same pre-existing `indexed_forward` assertion failure in both arms: its checked16-byte requirement keeps the memory interface while the test expects a word packet. Both complete lowered modules compare instruction-equal with `llvm-diff`; this suite is not reported passing.

Raw: `results/v-native-address-observations-20261015/`, `kvm/1.serial.gz`, `kvm/1.tar.gz`, `verdicts.json.gz`, `summary.json.gz`, `checks.tar.gz`. Frozen sourceec7c39cbe plus the numeric-use rule; saved driver-before-lowering prefixes/tools come from `results/v-typed-writer-contracts-20261015/checks.tar.gz`. Canonical IR/BTF/images are read in place; no full/module batch or entry differential is launched.
