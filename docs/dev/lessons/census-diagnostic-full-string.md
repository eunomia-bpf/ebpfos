# A census family is counted from the full diagnostic

**Trap.** Census rows carry two readings of the same verifier complaint:
`entries.csv`/`verifications.json` have a shortened `first_diagnostic`, and
the retained log has the full line. Grouping by a prefix of the short field
splits one family into several keys, or merges distinct ones.

Seen on 2026-11-17 (VERIFIED workstream, census 934 vs 917). `first_diagnostic`
for `same insn cannot be used with different pointers (untrusted_ptr_ vs
untrusted_ptr_...)` was truncated at 60 characters to
`same insn cannot be used with different pointers (un`. Those 102 rows then
sorted as a separate "untyped" family, and the comparison against census
917 (whose rows are genuinely unnamed, kernel before `3c530163a`) read as
"a new untyped population of 133". Counting from the full string: 934 has
102 + 44 typed rows against 917's 142 unnamed ones — one family, four rows
larger, one message better. The published record had to be corrected.

**Rule.** Count families from the full diagnostic (the row's `diagnostic`,
or the `R<n> …` verdict line of the load's log). Never from a truncation of
`first_diagnostic`, and never with a `[:60]`-style key. When a message
gained type names between two bases, split by presence of the parenthesised
list and compare totals, not just the "new" key.

**Where.** Any classification over census rows:
`experiments/verifier/2026-11-08-raise-verified/*.py`, `tools/aot/replay_batch.py
--diagnostic` (which matches with `startswith`, so a prefix is fine *there*
because the reader passes the full prefix it means).

**Evidence.** `experiments/verifier/2026-11-08-raise-verified/census-934-mid-20261117.md`
(corrected table), `census-934-partial-20261117.md`.
