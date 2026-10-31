# REVIEW-030

## Question
Can scoped builds and historical rebuilds use one committed compiler-input selection without dropping target assets?

## Setup
The existing `hub_sources` module now owns the input selector. Both snapshot creation and historical source reconstruction consume it. Every tracked tool asset is retained, including future formats; the existing experiment source extensions and runtime source inputs remain supported. Captures use a new package directory so an older capture in use is untouched. Execution-only cache exclusions remain unchanged.

Host validation extended the existing snapshot test, without adding a host test. A KVM guest booted the retained IMAGE native kernel with 2 GiB and ran the actual snapshot implementation and Git against committed `.lds`, `.S`, `.tsv` and unknown-format assets, with an unfinished worktree edit.

## Results
| Check | Result |
| --- | --- |
| Focused host snapshot/cache suite | Pass |
| Actual committed asset capture and worktree-edit isolation in KVM | Pass |
| Initial guest command | Stopped before control: Python binary name corrected to python3.12 |

## Limits
This establishes source capture and selection behavior. It does not rebuild LLVM, execute compiled kernel functions or measure coverage. Historical kernel-header extraction still uses its existing kernel selector.

## Conclusion
REVIEW-030 is fixed: the two compiler source capture paths share one selector, and target assets are preserved without borrowing live edits.
