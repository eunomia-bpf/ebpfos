# Private callback inlining scope

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Inline a missing-prototype private helper only with complete actual callback flows; retain open helper dependencies and assembly boundaries | Pending WK; 11 of 29 selected compilation-loss caller graphs change, seven avoid added indirect calls | Not run |
| Refuse inlining a lazy definition without an available IR body | No admission claim; fixes the observed scoped-query crash | Host compiler control only |

Raw: `results/sc-inline-scope-20261011.tar.gz`; [key data](private-inline-scope-20261011.csv).
C++ queries read canonical IR/BTF in place and materialize only the 29 WK
compile-loss callers and their 17 named former dependencies. Both final
queries verify their resulting modules. Their shared availability refusal
leaves other unmaterialized callees separate; this is a bounded compiler
comparison, not a whole-image compilation or proof of target-set closure.
Thirty existing-suite compiler controls pass (8 record, 12 helper, 2 selector,
8 switch); the static-call and indirect-call suites pass. The unavailable-body
control and final plugin build pass. First crashes, metadata-only retries and
the actual InlineFunction backtrace remain in the archive.

Completed WK `222602`: 14,198 compiled, 2,958 admitted, 2,737 closure-complete
of 20,965; versus `201109`, compilation loses 29, admission gains 11 and
closure gains 9 with no admission losses. SC source is identical between
those frozen revisions: the combined change is not attributed to SC alone.
The remaining 18 selected callers still take the record-inlining route in
this comparison. WK alone determines recovery and the next barriers. Both
APIC and clock target sets retain their unresolved source effects.
