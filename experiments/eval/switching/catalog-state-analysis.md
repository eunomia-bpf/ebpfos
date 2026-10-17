# Resource-triggered restoration and application continuity

Three evaluation-controller requests restore native code after a real
application allocation failure:

| Guest | Request ms | Reported state |
|---|---:|---:|
| coverage / policy-counted | 36.038357 | 0 |
| ordinary/repeat-00 / policy-plain | 31.576420 | 0 |
| ordinary/repeat-01 / policy-plain | 32.338477 | 0 |

These durations include userspace transport, the verified manager and
publication/grace handling; they are not isolated text-patch latency.
For restore operation 4, the request's retained from/to fields are not the
destination; reported state 0 and native entry bytes establish restoration.
[All requests](catalog-state-requests.csv), [entry observations](../safety/catalog-state-entries.csv).

The parent is blocked waiting for its next command during these requests.
It resumes with the same PID/address space and preserved sampled data, while
its resource failure persists until ordinary protection operations repair it.
There are also 60 loaded selections (five first activations and 55
retargets) alongside a BusyBox loop. No overlap with this retained client's
memory operations is claimed for those requests.

All heartbeat samples remain, including the largest gap
187.119398 ms in ordinary/repeat-00/policy-plain.
A heartbeat gap includes scheduling/host variation and does not by itself
attribute disruption to any one request. No call-epoch, long-sleeper, code
reclamation or general state-undo proof follows. [Samples](catalog-state-heartbeats.csv).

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
