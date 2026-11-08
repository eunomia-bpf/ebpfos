# REVIEW-023

## Question
Can both extraction paths use one classification of existing typed native declarations?

## Setup
The existing extracted-declarations module now exposes its `.ksyms` declaration predicate. Per-function materialization uses that predicate and records pending declarations; section and remapped metadata are copied only by the existing preservation helper, shared with the split extractor.

The existing extracted-declarations control ran against both rebuilt extractors. Its input includes a native declaration with contract metadata referencing globals and another native declaration, plus a definition whose `.ksyms` spelling must not turn a cut body into a native import. Both actual extractors also ran in a 2 GiB KVM guest on the retained IMAGE kernel.

## Results
| Check | Result |
| --- | --- |
| Existing control against both host extractors | Pass |
| Actual per-function extractor and retained contracts in KVM | Pass |
| Actual split extractor and ordinary-callee distinction in KVM | Pass |

## Limits
This changes declaration classification and preservation only. It does not change compilation splitting, cache behavior, native-call permission or emitted instructions. No coverage measurement or kernel function execution is claimed.

## Conclusion
The duplicated predicate and early section copy are removed; both callers use the existing shared declaration module.
