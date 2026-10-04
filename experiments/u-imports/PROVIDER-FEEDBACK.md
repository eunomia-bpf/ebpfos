# Compiled-provider feedback after denied-import fallback (2026-10-04)

The 18 newly admitted source-fallback functions in `DENIED-TARGETS.md`
make new compiled providers available. On the same pinned 1,031-function cut,
`provider_frontier.py` found 26 import edges in 17 rejected roots: each edge
can bind to a unique admitted callee's source body. The splitter compiled 12
of these 17 targeted retry units. All 12 were submitted in a real four-vCPU
KVM guest; none passed admission. The failures split across three scalar
pointer accesses, two missing extern BTF names, and one each of read-only
pointer access, native-data relocation, libbpf open, variadic call ABI,
another denied native call, invalid BPF form and invalid map FD.

The newly exposed `cap_capable` denial in `path_mount` was retried with that
callee's source body and its four earlier provider bindings. It compiled,
then stopped at a native `__tracepoints` relocation in a focused four-vCPU
KVM guest. Its object was not selected. All 1,031 selected function rows and
all 872 compiled object paths are identical to the preceding selection.
`select_provider.py` now preserves each prior variant label and object path
when a candidate does not win; the prior source-fallback label and its object
survive this round. This is bookkeeping for the measured binding table,
without a verifier or kernel change.

| Selected cut | BPF compiled | Stock admitted | Native permission | Exclusive map | KOperation |
| --- | ---: | ---: | ---: | ---: | ---: |
| Before provider feedback | 872 | 223 | 87 | 0 | 0 |
| After provider feedback, full KVM | **872** | **223** | **87** | **0** | **0** |

Raw targeted compile, focused guest failures, binding tables and full KVM
reload: `results/u-provider-feedback-20261004/`. All nine four-vCPU batches
exited 0 and completed their case markers; 649 loads were rejected. The
first barriers remain 120 static-map linkage, 112 missing extern BTF and
108 invalid map FD, followed by 87 denied native kfunc imports. The guest
uses matching image SHA-256
`c6bd1e7993ab1808310c0ecbf0e6808dc64b66d1489ab461e1a00e4508f39eb8`
and frozen libbpf SHA-256
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`.
The 223 admitted objects contain 1,077 static native dispatch sites. No
composed BusyBox execution or runtime `D_L` was rerun; the latest separate
composed route remains 23 substituted / 20 exercised. Synthetic-entry
admission is not live execution; arena compatibility provides isolation,
not verification.
