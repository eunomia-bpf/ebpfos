# Typedef pointer members in native import pointees (2026-10-02)

The same-build `pahole` audit inspected plain typedef pointer members in the
five consumer/provider pairs whose direct aggregate pointee layouts match.
There are three occurrences: `bio.bi_end_io` for `bio_endio`, and
`net_device.rx_handler` for `dev_lstats_read` and `ether_setup`. The printed
callback typedef declarations match in both objects for all three. A fixture
with the same outer `struct root` layout but `cb_t(int)` versus `cb_t(long)`
produced `typedef_mismatch`.

This compares one printed typedef declaration per member. It does not
resolve nested aliases in that declaration, compare callback target layouts,
or establish callback lifetime, calling context, or callable admission.
The direct and one-hop named pointer layout results and the four planner cuts
are unchanged. This was a static audit, with no guest execution.

Raw per-occurrence declarations and the mismatch fixture are in
`results/p-typedef-member-20261002/`. Reproduce with:

```sh
python3 tools/componentizer/plan/import_typedef_member_compare.py \
  --layouts results/p-nested-layout-20261002/raw/import-types/layouts/import-layout-checks.tsv \
  --build results/p-planner-20261001/build \
  --out results/p-typedef-member-20261002
```
