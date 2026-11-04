# Field-fact regression expectations

Raw host results: `results/u-pointer-word-evidence-20261017/`; exact pre-change
compiler snapshot/tool: `.build/u-pointer-word-evidence-20261017/before/`
and `before-fields`. No KVM, admission, read promotion or coverage claim.

The original 55-case suite stops first at `bulk`: its complete constant-zero
memset is already counted as a second writer and a NULL value, with no unknown
effect. After correcting that expectation it stops at `asm`: an empty assembly
barrier already has a proved empty machine effect and creates no unknown writer.
The fixture still requires `effective_nullable=1`; its source-value candidate
is not a checked initialization/publication contract. Real module assembly
writers and unknown aliases keep their unresolved obligations.

Only those two stale expectations are repaired. The unchanged baseline tool
and the candidate tool both pass all **55** existing cases deterministically,
with source IR unchanged. The candidate's exact-pointer-word work is separate
and is not credited to this test repair. Original failure and corrected logs,
commands and fixture outputs are retained under the raw root; the adjacent
[CSV](regressions.csv) records the final paired checks. Replaceable-in-place
gain **0**; inserted runtime checks **0**.

The build path above is now retired after the product push; its exact before
and after source/tools/fixtures remain in the current raw `build.tar.gz`, with
member identities recorded in [archives.csv](archives.csv). The original
failure and corrected host logs remain under the current raw root.

The pointer-word raw archive and host logs are now retired too. The successor
retains the matching after metadata as its before tables, not this earlier
experiment's complete before/tools/log history. Committed CSV preserve the
recorded checks. [Current retained evidence](../cpu-writer-roots-20261017/analysis.md).
