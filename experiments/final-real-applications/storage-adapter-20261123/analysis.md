# Source storage imports and map_create register projection

The whole-component packages were produced, but publication still failed.
This report records two producer/experiment adapter faults, separately from
application execution.

| Retained-input control | Before | After | Jobs |
| --- | --- | --- | --- |
| virtio-net init Source, three immutable unnamed-address literals | two literals wrongly imported as kernel symbols | both retain their original bytes; zero literal ksyms | 2281–2282 |
| approved map_create Source root physical parameters | three, including an unused middle pointer | two, matching the image Source `(ptr,i8)` | 2287–2288 |

The storage importer used the default false preserveConstantPools argument,
whereas the existing component import path already uses true. It now uses
that existing permitsConstantPoolCopy policy. Mutable kernel allocations
still use native bindings; the policy and verifier rules are unchanged.
The actual retained virtio-net constant-data.bc was passed through the same
storage recipe and unchanged opt-18. before/after literal declarations are
in literals.csv. Job 2281 updated one CXX object and the host Source
storage-adapter shared library. No backend, image, Native, JIT or verifier
was rebuilt. This is a producer correctness repair, not a performance run.

The first register control 2283 consumed 817 extern-declaration witnesses
but changed no arity. Disassembly then exposed a different, selected
definition witness in llvm.compiler.used, keeping map_create's address
observable. The host source/register adapter now consumes that metadata-only
witness too, preserving the real function's source debug type, before the
ordinary LLVM dead-argument pass. Job 2288 consumes one definition witness
and changes only map_create from three parameters to two. It reuses the
retained approved one-line capability-switch change without C compilation.
Earlier preparation evidence is retained in before-*.zip in the same raw
directory. Job 2287 updated one host CXX object and executable only.

Virtio-net preparation 2286 retries the same release-selected implementation,
data and headers, reusing its baseline. Estimated additional space is 6 GiB;
the preparation records actual before/after volume observations. The
unchanged Source frontend outputs feed the repaired storage stage. Jobs
2284–2285 compressed only unused completed outputs, retaining their bytes.
Native guest 2289 attempts the 1026-entry loop package with the corrected
map_create ABI. It still faults before application startup in
__rmqueue_pcplist+0x7eb, with a NULL RDX and list poison in RSI/R14. The
register projection did not resolve this bulk-load fault; no clean real-time
comparison is claimed. Virtio-net subsequently completes 96 live entries on
both images (virtio-literals-20261123); its five unbound entries remain explicit.

Kernel c6426300d8, Native/AOT images and applications remain as built. Worker
CC/LD/AR labels for these host adapters are zero; the explicit CXX and host
tool links above are not concealed as a zero-build claim. No paper edits.
