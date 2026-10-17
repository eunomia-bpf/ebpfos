# One retained address space, not subsystem coverage

Eight real KVM guests pass 64 fixed jobs and 407 controller
checks. Each guest retains one C client's eight three-page writable regions
inside a 40-page arena through six phases. One parent PID spans all phases;
six separate child processes check one byte per writable page, write a
changed byte on each page and exit. Parent values remain unchanged.
All 48 child checks/1,152 page writes and
all eight final unmaps pass. This tests sampled page values, not whole-page
contents. [Completion](../safety/catalog-state-completions.csv),
[COW samples](../safety/catalog-state-cow.csv).

Two separate counted guests filter entry observations to the exact `ev-state`
parent task name. Native and revised code each receive 16 calls, all on CPU0,
in the aggregate phase-zero window. The inactive original copy receives zero.
Reported observer recursion misses are zero. Children have a different task
name and are excluded. [Counts](catalog-state-hits.csv), [misses](catalog-state-misses.csv).
These are entry counts, without argument/return snapshots, per-phase call
attribution or post-restoration native counts in the compiled guest. Matching
VMA changes supply separate application-level evidence. No four-CPU,
whole-subsystem or per-process-kernel coverage is inferred. The larger
[282-entry cohort](catalog-cohort-analysis.md) retains its separate scope.

The first replay after saving the root aggregate summary mistakes that output
for another guest and stops with ValueError; a dependent comparison sees an
empty replay file. Excluding this known aggregate fixes only report discovery.
All 13 CSVs and the primary summary then replay identically, without rerunning
a guest. The initial reader and tool-returned stop receipt remain under the
raw run as `reader-initial.py.gz` and `reader-root-summary-stop.txt.gz`.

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
