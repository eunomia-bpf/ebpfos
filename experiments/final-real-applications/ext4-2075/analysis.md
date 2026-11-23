# Complete ext4 upstream preparation outcomes

Question: can the retained image accept a whole upstream ext4/page-cache implementation through the existing component producer?

Setup: the same frozen c6426300d8 image headers and tools. Direct-root discovery supplies 858 source functions and 692 components. The per-file widened pool selects definitions from v6.16, v7.0.9, v7.2-rc1 and v7.1.4; release-selection.json and each source.diff remain under raw/final-real-components/ext4. Job 2075 reused that directory after the separately qualified typedef extractor repair; it completed every independent component and recorded each producer failure.

| Version | Prepared entry objects | Code bytes | Producer-failed components | Backend native exceptions |
|---|---:|---:|---:|---:|
| Image-source baseline | 840 | 35,818,264 | 2 | 0 |
| Upstream candidate | 447 | 9,714,088 | 257 | 0 |

Component counts and entry-object counts have different units. Successful siblings remain packaged; failures are not silently converted to native. The baseline failures name inode_init_owner ABI and __func__.ext4_map_blocks data type. The largest candidate classes are _raw_spin_lock (56 components), _raw_spin_lock_irqsave (55), down_write (31), _raw_spin_unlock_irqrestore (24), _raw_spin_trylock (16) and __SCT__WARN_trap (15). classes.csv lists every exact diagnostic; failures.csv names every component and raw compose.log. All 29 upstream units passed extraction after the 618-old-product equality qualification, so these are later composition outcomes, not the old extractor abort.

Correction after the coordinator's identity control: job 2163 feeds the image's own sources through the same candidate path and reproduces 259 failures. The candidate extractor had lost external source prototypes; retaining them and restoring two promoted source names reduces the identity failures to 74 in job 2166. These failures therefore cannot be attributed to real release differences. The unchanged linker comparisons exposed producer defects. The actual upstream rerun 2173 yields 660 entry objects and 74 producer-failed components; further same-image diagnostics remain necessary. See ../ext4-identity-20261123/analysis.md.

Limits: 840/447-entry historical partial packages do not establish whole-ext4 replacement, loading or application execution. Code byte differences establish no gain. Worker CC/LD/AR-labelled lines are zero; explicitly requested component frontend invocations remain separately recorded. The raw historical counts remain valid, while their earlier frozen-release-limit attribution is withdrawn.

Conclusion: every independent component has a recorded outcome. The identity experiment identifies candidate-path correctness work, and whole-ext4 replacement remains open.
