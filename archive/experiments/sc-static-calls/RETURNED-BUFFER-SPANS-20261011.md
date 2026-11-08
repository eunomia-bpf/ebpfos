# Exact returned-buffer source spans

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Follow an available private callee's identical argument-plus-constant return through every exit; retain the actual allocation, all native views and erased-code markers | Pending WK's next containing full run; six source store classifications recovered in two leading printk writers | Pending separate KVM/native run; host compiler controls only |

[WK/M2 priority](PRIORITY.md) puts `put_dec_trunc8` first among unknown
writers: 1,615 CORE members / 14,931 source image roots reach it. This reach
counts overlapping dependencies, not predicted admissions. WK `175901`
has 2,784 closure-complete originals and no SC-owned admission regression.

The C++ rule changes effect analysis, preserving calls, instructions and the
callee's other writes. A six-body query of canonical IR includes both saved
callers of `put_dec` (`number`, `num_to_str`), their local 24-byte arrays,
and `ip4_string`'s four-byte array. Compared with the same query using the old
header, four `put_dec_full8` stores and two `put_dec_trunc8` stores gain data-span
proofs. Two conditional truncation stores, public output writes and allocation
overruns remain unresolved; no existing data proof is lost. These scoped
classifications do not replace the complete image's writer ledger or close
APIC/clock bindings while other unknown writes remain.

The adjacent [key CSV](returned-buffer-spans-20261011.csv) retains every paired
query row and 21 return-flow boundary verdicts. Both compiler suites pass;
the old header fails the required positive return-flow control.
Raw: `results/sc-printk-source-20261011/`,
compressed as `results/sc-printk-source-20261011.tar.gz`: source/caller queries,
old/final headers, compiler dependencies and controls, including failed builds
and the corrected byte-offset/member-ordinal control. No guest was launched.
