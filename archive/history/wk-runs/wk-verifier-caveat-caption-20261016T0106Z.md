# Preserve the measured verifier-limit caveat during refresh

A host replay reproduces the failure: the normal full-report refresh loses the existing measured2,048-versus256-subprogram caveat. Its old preservation list retains scoped totals and cache bounds but omits the verifier limit. The corrected report retains that caveat as a standalone line exactly once, including a repeated refresh. **Eight headline controls pass; zero compiler/KVM calls or verdict changes.** [Before/after counts](wk-verifier-caveat-caption-20261016T0106Z.csv).

The caption now identifies the three actually inspected WK images rather than implying that every future image has the same cap. It remains attached to those historical measurements until superseded by a real matching-image readback. No verifier, kernel, compiler body, image input or budget changes; complete-module stock-limit verification remains open.

`hub_board.preserve` carries the measured caption forward, and compaction preserves its line prefix so the next refresh can still find it. The live reporting import already reloads this helper; running compilers retain their frozen identities and continue.

Raw `results/wk-20261015T143402Z/verifier-caveat-caption-0106Z/` retains actual saved STATUS, refresh input, lost-caption output, corrected/repeated output, before/after helper source, calculation and reader. This is a reporting replay, not a verifier replay or new admission.
