# Five changed-version verdicts on final isolation

Question: what does the census's normal verifier decide for each retained injected filemap_get_entry version, beside its already published trusted execution outcomes?

Jobs1905–1909 use the restored c6426300d8 Native/AOT images, same prepared objects named in the committed manifest,6144MiB guest,4 load workers,60CPU-second limit. Existing exporter --verify-only issues normal BPF_PROG_LOAD; it does not attach, execute, or retry through the trusted tier. Reader1979 only reads saved verifications.json. All5 producer workers and this reader have CC/LD/AR0/0/0. No component, image, kernel, Native, tool or application compiled in this verdict cohort.

|Variant|Job|Native|AOT|First refusal|
|---|---:|---|---|---|
|memory-error|1905|verified|verified|—|
|scalar-as-pointer|1906|verified|verified|—|
|frame-overrun|1907|rejected(-13)|rejected(-13)|combined stack size of1 calls is8808, too large|
|uninitialized-slot|1908|verified|verified|—|
|logic-error|1909|verified|verified|—|

All10 logs are untruncated. [results.csv](results.csv) records the syscall errno, raw diagnostic and source path. The overrun's reported local stack depth is8784 bytes; the combined size8808 is its actual first limit refusal. The other4 variants verify on both images. The logic error's acceptance is within a memory-safety verifier's scope. The memory/scalar/uninitialized cases show the actual acceptance of their submitted representations under this image's contracts and options, not a defect-rejection claim.

The separate trusted executions already published1814/1833/1861–1863 showed admitted variants running and restoring, with the scalar-as-pointer variant killing its guest in filemap_get_entry. Those are trusted-path execution outcomes; these normal-load verdicts are separate evidence and do not establish that an accepted changed version is safe to execute or preserves application semantics. In particular the scalar verdict is an observed limitation alongside its retained crashing execution. No execution is rerun here. Frozen verifier/loader behavior and budgets are unchanged; no admission gate or refusal is added.

Real coding-agent Linux/LLVM/npm input payloads remain unavailable; task completion time and service tails under that concurrent workload remain unmeasured. Existing nginx/PostgreSQL/Redis paired cohorts are separate application observations and are not substituted for an agent workload. The restored five-version verdict question is complete; case-study performance evidence remains open.
