# Unused dynptr argument: regression readback

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Existing unused-object guard keeps debug-only inputs on the zero-word argument ABI | WK recovery pending; scoped `bpf_dynptr_from_skb_rdonly` changes from unchecked to independently admitted | Separate native/eBPF KVM guests: 8,192 pairs, zero differences |

WK `020934` added `arg:untrusted` to two unused record inputs; stock BTF
rejects that tag on its builtin dynptr argument before checking the body.
The already-pushed compiler guard avoids those tags and retains the logical
source interface. The frozen WK recipe reproduces errno 22; the current
type pass admits the same original body on WK's same L1 image, processing
10 instructions with unchanged limits. No additional compiler rule or
pointer/write contract is introduced. Observed dynptr bodies are not credited.

The existing generic unused-input control retains argument-producer side
effects and matches all six output words; four ordinary exports independently
verify in stock Linux #108. Canonical IR/BTF/images remain references.
[Key data](DYNPTR-UNUSED-REGRESSION-20261011.csv) and
[paired observations](DYNPTR-UNUSED-REGRESSION-20261011.cases.csv) cite
`results/v-dynptr-unused-20261011/`, compressed as the adjacent `.tar.gz`:
compiler snapshot, build attempts, derived unit/objects, named verdicts and
both differential guest logs. Only this affected Linux function was loaded.
