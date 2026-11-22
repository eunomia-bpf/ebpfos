# Final isolation kselftest comparison

Question: do the retained125 kselftest binaries produce the same outcomes on frozen Native/AOT, and what execution counts does the existing interface capture?

Producer1976/trial1795351087364839390 reuses the retained fast-initramfs.gz test payloads,40s per-case timeout and the existing runner parameters, against restored c6426300d8 isolation Native/AOT. Reader2016/trial1795352332790580916 only reads saved results. Both return0 and CC/LD/AR0/0/0; no kernel, image, Native, tool or test binary compiled. images.json preserves the actual boot-image observations; config.json names inputs/raw paths.

|Tests|Compared|Identical|Different|Unpaired|
|---:|---:|---:|---:|---:|
|125|125|125|0|0|

Both images have70 exit0,36 exit1,6 exit4,1 exit134,9 exit143 and3 exit139. Identical outcomes include these failures, skips and signal exits; they are not125 successful tests. All per-test exit codes/verdict-line counts are in results.csv. Complete original test output remains in each raw guest archive. The producer compares the recorded exit code and verdict list for each test.

Both arms enable bpf_stats with rc0 and collect509 counter snapshots each, with0 collector errors. Registered positive function names are0 in both; the total executed static-AOT definitions remain unknown. executed-counts.csv leaves the total empty: registered program counters do not enumerate the full statically linked image. This is finite differential evidence for the retained tests, not a whole-kernel equivalence proof or a complete dynamic execution census.
