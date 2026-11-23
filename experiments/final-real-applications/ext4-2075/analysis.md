# Complete ext4 upstream preparation outcomes

Question: can the retained image accept a whole upstream ext4/page-cache implementation through the existing component producer?

Setup: the same frozen c6426300d8 image headers and tools. Direct-root discovery supplies 858 source functions and 692 components. The per-file widened pool selects definitions from v6.16, v7.0.9, v7.2-rc1 and v7.1.4; release-selection.json and each source.diff remain under raw/final-real-components/ext4. Job 2075 reused that directory after the separately qualified typedef extractor repair; it completed every independent component and recorded each producer failure.

| Version | Prepared entry objects | Code bytes | Producer-failed components | Backend native exceptions |
|---|---:|---:|---:|---:|
| Image-source baseline | 840 | 35,818,264 | 2 | 0 |
| Upstream candidate | 447 | 9,714,088 | 257 | 0 |

Component counts and entry-object counts have different units. Successful siblings remain packaged; failures are not silently converted to native. The baseline failures name inode_init_owner ABI and __func__.ext4_map_blocks data type. The largest candidate classes are _raw_spin_lock (56 components), _raw_spin_lock_irqsave (55), down_write (31), _raw_spin_unlock_irqrestore (24), _raw_spin_trylock (16) and __SCT__WARN_trap (15). classes.csv lists every exact diagnostic; failures.csv names every component and raw compose.log. All 29 upstream units passed extraction after the 618-old-product equality qualification, so these are later composition outcomes, not the old extractor abort.

Limits: the frozen linker rejects these source/ABI/data combinations. A changed prototype needs its callers in the same compatible component; the current emitted closures still reach mismatching members. No kernel/linker/type-contract change, suppressed refusal or new native fallback was used. 840/447-entry partial packages do not establish complete ext4 replacement, successful loading or application execution. Candidate code differs, but no gain is inferred from byte counts. The worker has zero CC/LD/AR-labelled build lines; the requested component C frontend invocations remain in per-unit logs and are distinct from image builds.

Conclusion: the producer now finishes and exposes all refusals; whole-ext4 replacement remains open with these concrete frozen-linker limits.
