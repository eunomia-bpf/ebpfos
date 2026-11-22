# Final isolation LTP comparison

Question: do the retained214 syscall test cases produce the same outcomes on frozen Native and AOT, and what execution counts are observable?

Producer1975/trial1795351086604790730 uses restored04-isolation c6426300d8,2GiB/four-vCPU guests and the same retained LTP binaries,60s per-case timeout. User/group/config inputs are the existing runner's. Host reader1987/trial1795351751088788061 reads the completed comparison. Both return0, worker CC/LD/AR0/0/0; no test, kernel, Native, image or tool compiled. images.json preserves each boot input's recorded size/mtime; raw paths and parameters are in config.json.

|Cases|Compared|Identical|Different|Unpaired|
|---:|---:|---:|---:|---:|
|214|214|214|0|0|

This comparison uses the exact exit code and the multiset of reported verdict lines, keeping concurrent line order irrelevant. Matching failure and skip outcomes are included: both images have200 exit0,1 exit1,1 exit139,5 exit2 and7 exit32. Thus214 identical outcomes is not214 passing tests. results.csv contains every case, and differences.csv is empty apart from its header. Raw archives retain full verdict lines.

Both arms enable bpf_stats with rc0. Native/AOT collect57/63 counter snapshots,0 observation errors,0 positive registered function names. The complete executed static-AOT definition count remains unknown: this interface enumerates registered BPF programs, not all statically linked AOT bodies. executed-counts.csv preserves that distinction as an empty total, not zero. These finite differential cases establish their matching outcomes, not arbitrary kernel equivalence or every installed definition's execution.
