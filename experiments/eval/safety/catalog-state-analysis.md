# Native code restoration leaves the revised policy's VMAs

All eight KVM guests pass 407 controller checks, 13
entry-byte observations, 64 fixed jobs and 48 child COW checks.
The six ordinary boots run native, unchanged compiled copies and the existing
revised policy, then reverse guest order. Two more boots observe native and
revised entries. All five compiled guests admit both healthy slots and reject
the same real faulty replacement before first publication. Every refusal
reports `R1 invalid mem access 'scalar'` at instruction 10, after nine processed
instructions. These are five repetitions of one cold fault, not active
candidate-loading tests or faulty-body execution. The separate bare-address
probe, invalid descriptor, ESTALE and SIGTERM recovery checks remain in the
[full checks](catalog-state-checks.csv); [body verdicts](catalog-state-admissions.csv).

In all three revised-policy boots, warm-up changes arena/total VMA counts
17/29→33/45. Lowering guest `vm.max_map_count` from 65,530 to 37 makes a
one-page mapping return ENOMEM(12). The evaluation controller observes the
error and requests native-code restoration. Restored entry bytes match, but
the same parent still has 33/45 VMAs and the same mapping still returns ENOMEM.
Eight ordinary read-only/read-write protection pairs across the known regions
then merge them to 17/29; allocation succeeds while the limit remains 37.
The original limit is restored and the arena is freed. Both unchanged-copy
and all native controls retain 17/29 and successful allocation throughout.
[Every phase](catalog-state-states.csv), [entry observations](catalog-state-entries.csv).

All six COW phases succeed in every guest, including pressure, after code
restoration and after source-level repair: sampled parent data survives
1,152 child page writes. The parent waits on a pipe during code restoration;
this is no in-flight memory-call or concurrent state-migration proof.
Application-specific protection calls repair this known VMA arrangement.
The runtime does not infer or execute a general inverse, and verifier
admission does not establish functional correctness or adequate resources.
Earlier throughput benefits remain conditional; this current-image full-C
case retains the earlier state-recovery counterexample.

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
