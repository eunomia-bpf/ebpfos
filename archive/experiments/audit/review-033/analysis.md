# REVIEW-033

## Question
Can preparation keep its known entry-to-plan correspondence instead of reconstructing it from object paths and a second plan scan?

## Setup
Preparation labels each sidecar in its existing entry/row zip loop and writes that mapping directly. `pool_labels` now passes through prepared labels or rebases a caller-supplied selection of row positions. Census batching already knows those positions; export collection directly reads the labelled mapping. The object identity map and both plan scans are deleted. Current ladder recipes now pass `prepared/export/pools.json`, the labelled manifest, instead of the older object-keyed preparation manifest. Historical receipts and retained inputs are unchanged.

The existing backend sidecar test now also checks explicit subset/reorder rebasing. It used the retained modified LLVM BPF backend. Actual preparation and rebasing ran in KVM with synthetic metadata; both source and destination plans were removed before rebasing, showing it does not read either plan. The guest used the retained IMAGE kernel and 2 GiB.

## Results
| Check | Result |
| --- | --- |
| Real backend sidecar/export preparation control | Pass |
| Actual preparation and plan-independent subset rebasing in KVM | Pass |

## Limits
The retained backend was reused, not rebuilt or claimed to match current HEAD. The KVM metadata control does not execute the compiled kernel body. Raw object-keyed historical manifests must be re-prepared before export; current recipe callers now name the existing labelled export manifest. No coverage command was run.

## Conclusion
The entry/plan binding is computed once during preparation; consumers preserve or explicitly rebase its labels.
