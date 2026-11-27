# Redis TCP GET component: first production/admission result

Current follow-up: r2 (producer 1940/report 1941) reached ordinary BPF map
declaration handling but libbpf rejected static map linkage before program
loading. A standard weak C definition corrected that linkage: r3
(1942/1943) reached real BPF_PROG_LOAD, then all three candidates rejected
(-13) on untrusted/scalar pointer access. `sites-1943/` retains actual map IDs
2,2,7 and zero initial values; that is not a common published allocation.
These follow-ups mean the first attempt's absent Native globals are no longer
the sole obstacle. Their complete diagnostics stay distinct from that result.

R4 (1945/1947) compiled all three entries but its SK_STORAGE helper was
refused in the frozen extension context; receive also failed a nullable access.
R5 (1950/1951) replaces that storage with ordinary maps and imports the
unchanged Native receive callee. `tcp_close` now verifies normally (2,768
processed instructions), but its site comparison rejects two new C/D sites.
Receive rejects at the original-style `msg_get_inq` footer (70 instructions).
Send returns -13 after 150 instructions: the full retained diagnostic says
`misaligned stack access off 0+-133 size 4`; the parser labels the direct log
incomplete, while the unchanged normal-load control rejects. This is the
stack copy of `msg_iter`, not a missing helper or map allocation.

All three r5 site reports reject: receive includes new shared writes in a
private helper; send includes a new relaxation site; close includes changed
refcount-warning call sites. No grants or verifier changes were added. The
full logs, submitted inputs, map observations and receipts are in
`sites-1951/`; `r5-result.json` and `versions.csv` retain the distinct verdicts.
No candidate is published or executed, no Redis throughput/p99 cohort has
been submitted, and no gain is claimed. The numbered storage plans describe
the actual source versions. The results below describe r1 only.

Question: can a Redis-cgroup specialization serve small cached GETs after TCP
and improve the unchanged application workload? The first proposed component
compiled, but none of its three changed entry bodies could be loaded. There
is no execution or performance result.

Setup: will, frozen kernel c6426300d83284b1a41d6fc039ca20944912e017,
the existing `edit-loop-native` configuration and producer, unchanged Native
image. Source commit 60185e40e7 supplies `protocol.h`, `state.h` and the
`tcp_recvmsg`, `tcp_sendmsg`, `tcp_close` replacements. Only one flat changed
`net/ipv4/tcp.c` is compiled with its existing Kbuild recipe. No kernel, image,
compiler, verifier or JIT was rebuilt. Item 6 Redis cycle samples directly
contain the two I/O roots; `selection.csv` keeps all cycle observations and
the absence-of-sample boundary. The cleanup root still lacks an entry witness.

Producer 1937/trial1795744497392177355 completed rc 0 with three entries.
Normal/site replay 1938/trial1795744678658377473 completed rc 0 as a diagnostic
job, with six load attempts and no program attachment or execution. Its guest
used the existing 6144 MiB, four CPUs, four loader workers and 60-second CPU
limit. Job success means the report completed, not that the candidate loaded.

| Entry | Image original normal/site | Candidate normal | Candidate site |
|---|---|---|---|
| tcp_recvmsg | verified / accepted | -ENOENT: `uc1_redis_mutex`; 0 instructions processed | rejected: normal-load control |
| tcp_sendmsg | verified / accepted | -ENOENT: `uc1_redis_disabled`; 0 instructions processed | rejected: normal-load control |
| tcp_close | verified / accepted | -ENOENT: `uc1_redis_mutex`; 0 instructions processed | rejected: normal-load control |

The original loads processed 187, 14 and 39 instructions respectively. The
candidate first diagnostics are actual `ldimm64 failed to find the address
for kernel symbol` messages. They are relocation failures before body
analysis, not a verdict about pointer safety, loop termination or correctness
of the cache. `versions.csv` keeps these categories distinct. The site report
rejects because its unchanged normal-load control rejects; it does not prove
all of the changed effects were checked.

The existing storage path explains the failure: `importNativeSymbolRelocations`
in `tools/componentizer/native_set/native_symbol_relocations.h` converts live
mutable C source allocations into `.ksyms` imports. These new globals have no
allocation in the frozen image. `program_storage.h` reserves program storage
for generated callers and excludes C source allocations; readonly constant
pools cannot hold the mutable cache. `image_link.c`'s existing map FD reuse
serves image operation tables. `object_side.h` requires an owner/lifetime
adapter and CONFIG_LIVEPATCH; it is not an installed allocation for this
component. None of these inspected paths directly provides its new shared
state. Borrowing unrelated storage, giving each root a separate cache or
claiming a fabricated Native symbol would not implement this component.

The source's ordering/invalidation argument and application premises remain
in `plan.md`. They are unproven source obligations, including publication
before the first connection, per-connection FIFO completion, cross-connection
mutation exclusion, consistent shared allocation identity, short-send retry
under the actual Redis reader, and cleanup before withdrawal. The host
RESP2 framing check passed with GCC ASan/UBSan; that is no proof of those
obligations, ordinary admission, or kernel execution. No expected benefit is
inferred from sample shares or BMC's different workload.

Conclusion: one component proposed and compiled; three changed roots failed
normal loading because new state has no kernel-symbol address, and all three
site reports rejected on that normal-load control. No candidate was published
or run, and no entry/cache-hit witness or timed cohort was submitted. GET
throughput, p99, values-vs-Redis integrity and time to a kept gain remain
unmeasured. The existing producer must be able to supply coherent shared
component-owned storage before this proposal can proceed under the frozen
image/toolchain constraints. There was no trusted fallback or extra guest
retry after the failure.

Raw paths:
`/workspaces/store/trees/edit-loop-native/raw/redis-tcp-20261127` and
`/workspaces/store/trees/edit-loop-native/raw/redis-tcp-sites-20261127`.
Tracked `producer-1937/` and `sites-1938/` retain requests, receipts, resources,
full diagnostics and source/entry metadata; original raw archives and serial
output remain in place. `result.json` records all three per-entry results.
The application benchmark settings and paper remain unchanged.
