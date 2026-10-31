# REVIEW-020 and REVIEW-029

## Question
Can source resource analysis consume one context-bit definition and one shared eligibility predicate for tracked local values?

## Setup
The existing binding-domains module now exposes its source-kind names, bit positions and lookup through a small shared header. Both resource-sharing tests use `contextKind("hardirq") | contextKind("nmi")` rather than private numeric positions. The existing context reader still owns the source-context interpretation.

The source CFG module shares volatile/assembly-label/unsafe-value eligibility through `PointerValues::trackableValue`. Scalar and pointer consumers pass their existing unsafe sets and retain their separate storage, type, address-use, cleanup and dominance facts. No new value or permission is inferred.

Focused existing source/closure controls ran on the host. The existing interrupt-resource and flag-read KVM checks ran on the retained IMAGE kernel with 2 GiB, checking certificates derived from the source readers through the existing runtime checker.

## Results
| Check | Result |
| --- | --- |
| Focused source/closure host controls | Pass |
| Interrupt-shared resource certificates in KVM | Pass |
| Source flag-read certificates in KVM | Pass |

## Limits
These are source-analysis and cold metadata checks. No kernel call path, verifier rule, context-bit assignment or coverage definition changes. The scalar and pointer unsafe sets retain different purposes; sharing their base predicate does not merge their proof facts.

## Conclusion
Both approved copies are removed: context positions have one definition, and both local-value consumers share their common eligibility test.
