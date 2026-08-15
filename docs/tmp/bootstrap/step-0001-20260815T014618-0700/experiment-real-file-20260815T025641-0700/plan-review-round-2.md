# Plan Review Round 2

Verdicts:

- Scientific design: **BLOCKED**
- Execution: **implementation-gated**

Round 1's independent OFDs, non-quiescent copy, E3 fence/drain/rebuild/retry,
tmpfs/SRCU boundary, verifier mode, and narrowed Linux-dependence language are
substantially repaired. Four remaining issues can still produce a misleading
positive result:

1. The order in which ptrace reports stopped tracees is not a cross-process
   real-time order. Define invocation and response by the tracer's global order
   immediately before it resumes the syscall-entry and syscall-exit stops.
2. Requiring an intermediate read to be a prefix of the final file admits stale
   reads. Capture each read interval and returned bytes and require a legal
   abstract write frontier inside that interval.
3. “Scalar read/write semantics” includes metadata effects such as timestamp
   updates and `file_remove_privs()` that the restricted provider does not
   implement. Limit the contract to the byte string, O_APPEND placement,
   read-data/offset behavior, and named identity/authority observations.
4. A nucleus-reported checksum is not independent evidence that E3 mutated
   private state. Retain an isolated controller map FD and directly dump/hash a
   forensic element after E3 is fenced.

The experiment commands still name code that does not exist. That is an honest
implementation gate: no preflight or full run is authorized until the route,
BusyBox workload, tracer, extractor, and checkers exist and pass CLI smoke
tests.
