# Fixed-width buffer windows

Raw: `results/v-buffer-mov-20261012/`; [key CSV](BUFFER-MOV-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Proved cursor/count conservation; checked single MOV windows retaining load width, fault status and seed | WK first scope +0; nofault compilation regressed | 16,384/16,384 separate-native pairs: both seed modes, four widths, overlap, misalignment and zero-length NULL |
| Retain bound instruction ID/payload through LLVM call merging | WK compilation restored; admission +0; full acceptance pending | Fresh 8,192/8,192 separate-native pairs; merged-store counterexample passes |

The real nofault body selects four loads and seven ordinary stores, retaining wide fault stores. Existing `__sz` checks validate original spans; scalar windows check bounds and fence before address formation. User addresses stay values; verifier analysis/budgets are unchanged. Seventy-two host expectations pass. Hardware faults remain unexecuted.

[WK first scope/CSV](../../archive/history/wk-runs/wk-hubs-20261012T121823070440Z.md): four of five real units emit; two existing dependency bodies admit. Three merged store calls lose metadata and stop nofault compilation. The repair retains call ID/payload as attributes. User copy stops at scalar-source instruction 24. The initial variable-offset diagnostic driver rejection is retained.

Candidate image `b50432c09d3a`, separate native Linux `b068d04e3e74`; full hashes, commands, archived-base overlay and post-build shared-source captures are in the raw identity records. Kernel step `e81a26d9a` is pushed. Completed WK `082200Z` has zero admission losses and does not contain this rule.

[WK repair scope/CSV](../../archive/history/wk-runs/wk-hubs-20261012T125228317280Z.md) restores all five compilations. Nofault emits 115 instructions and its load reaches `The sequence of 8193 jumps is too complex` at instruction 47; the 64 MiB diagnostic fills before any named nofault success/rejection. This is a load failure, with no own-body admission claim. User copy remains at scalar-source instruction 24. Original admission gain stays zero; the next nofault obligation is U’s loop rule, while V retains user-address transport.
