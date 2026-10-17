# Admission cost and workload controls for the state experiment

The eight guests pass 64 fixed end-to-end jobs: BusyBox, round-robin workers,
pipe/syscalls and CPU accounting, twice per guest. Each workload's output is
identical across all arms; internal checks and exit codes pass. Six boots
have no removable counter, and the two counted boots remain separate.
[Whole-command samples](catalog-state-jobs.csv).
This step tests state outcomes rather than adding a new throughput or
per-call cost claim. The [prior same-image call comparison](catalog-call-analysis.md)
retains traced40/30 ns and30/30 ns medians and its measurement limitations.

Ten healthy body loads take 7.361–45.392 ms.
These include loader/metadata/JIT work and are not verifier-only times.
Original/revised logs retain220/279 processed instructions; unchanged-copy
controls load the original twice. [Loads](catalog-state-loads.csv),
[admission extracts](../safety/catalog-state-admissions.csv).

The retained-state CSV's warm operation timer covers protection pairs only;
later phase timers include COW, probes, snapshots or cleanup as applicable.
They must not be compared as a uniform per-call or whole-lifetime price.
Forked-child writes remain in the emitted C client; the raw disassembly is
retained as `client-main.asm.gz`. Additional metadata and application recovery
are costs omitted by a narrow protection-loop timing result.

Raw: `results/ev-eval-20261017-37/`. [Runner](../catalog_state_run.py), [reader](../catalog_state_report.py).
Linux 7.1.8 #6, image SHA256
`1f87687bce82d890bce59c55df9bc8243787feeb0c98cd20ff8224f76d4ecbd1`,
four vCPUs/2 GiB; actual before/after TSC readbacks, no separate cross-CPU
clock proof. EV36's controller/manager/original/revised/faulty objects are
reused unchanged; the existing revised body came from complete Linux C.
GCC 13.3.0 builds the new C client, Clang 18.1.3 the BPFv3 counter;
the reused C++ controller was built with Clang 18.1.3. Bodies target BPFv4.
The inherited 2,048-subprogram cap (upstream 256) and million-instruction limit
remain explicit. Only one ordinary memory entry is replaced, with other
kernel code native. No kernel/product-runtime/verifier/JIT/authority/budget
or policy change; no scheduler policy or whole-image batch.
