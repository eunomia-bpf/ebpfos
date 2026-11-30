# Retained M10 selection results

RQ4. A host-only reread of the committed operation records reproduces the
two original high-frequency switching denominators. No guest, component
compilation or image build is added; CC/LD/AR steps are zero.

| Original job | Image | Successful updates | Complete two-function operations | Mixed operations | Peer entries | Unfinished selected work |
|---|---|---:|---:|---:|---:|---:|
| 1372 | Native | 4,000 | 816,749 | 0 | 0 | 96 |
| 1374 | AOT | 4,000 | 656,769 | 0 | 0 | 118 |

Every exported operation row was streamed once. Recomputing whether its
version list contains more than one value agrees with its recorded `mixed`
field and both original summaries. Native has 407,822 version-1 and 408,927
version-2 operations; AOT has 330,943 and 325,826. Both labels occur in each
denominator. [results.csv](results.csv) and [recomputation.json](recomputation.json)
retain these counts and the source paths.

The original sources retain 288/281 operations spanning a complete update,
5,807/5,980 scope-origin deferred completions crossing an update and
179/204 operation-owned completions. Their four-CPU captured loss-counter
sums are zero. This recount reads the exported operation JSONL and summary;
it does not independently decode the original raw trace streams. It adds no
per-program hardware execution witness.

These are 2,000 selection/rollback cycles per image using two preloaded
policies. They are distinct from repeated cold loads and physical retirement.
Unfinished work, callback composition inheritance, physical reclamation and
the Native boundary-censored operation retain their original limits. The
policy syscall durations describe control latency; they do not measure an
all-CPU quiescent pause.

The complete original records remain at
[Native 1372](../../usecases/component-composition/high-frequency-20261123/will-native-switch-1372/analysis.md)
and [AOT 1374](../../usecases/component-composition/high-frequency-20261123/will-aot-switch-1374/analysis.md).
The local unstarted jobs 2401/2402 name the older fixed-control runner path;
this existing result supersedes the notebook's plan to resume that collection.
Both old queue entries remain stashed. No unchanged control or switching
cohort is replayed, and no full four-guarantee proof is claimed.
