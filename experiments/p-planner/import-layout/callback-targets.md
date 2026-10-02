# Callback typedef target layouts (2026-10-02)

The three matching callback typedef occurrences in the direct aggregate
pointees name seven immediate or one-alias targets. Same-build consumer and
provider object DWARF prints match for all seven: `struct bio` once,
`struct sk_buff` twice, `rx_handler_result_t` twice, and its referenced
`enum rx_handler_result` twice. The audit retains each printed definition
and its SHA-256 digest. A fixture with matching outer and callback typedef
declarations but different `struct item` member width reports
`definition_mismatch`.

This is a bounded printed-layout comparison. Pointer targets nested inside
`bio` or `sk_buff`, callback lifetime, calling context, and executable
binding are unresolved. The planner cut and contract are unchanged. This
was a static audit, with no guest execution.

Raw reports, dumps, and the negative fixture are under
`results/p-callback-target-20261002/`. Reproduce with:

```sh
python3 tools/componentizer/plan/import_callback_target_compare.py \
  --members results/p-typedef-member-20261002/typedef-member-checks.tsv \
  --build results/p-planner-20261001/build \
  --out results/p-callback-target-20261002
```
