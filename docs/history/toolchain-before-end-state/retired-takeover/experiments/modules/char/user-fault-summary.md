# `/dev/zero` user-memory fault semantics, 2026-10-02

The char oracle now probes two user-memory faults on the held `/dev/zero`
file descriptor in both native and generated-provider phases. A two-page
read with the second page inaccessible must return the first 4,096 bytes and
clear them. A read whose first page is inaccessible must return `EFAULT`.
The shared large-read helper was also moved outside the provider-only build
conditional, restoring the native-only oracle build.

In real KVM on Linux `7.1.8-00216-g4f7c21d9b5fb`, the native-only run
passed. The unchanged-source generated package passed the stock verifier;
native and component phases each reported `partial=4096 first=-1 errno=14`.
The generated run also passed the 64 KiB read, absent-provider fallback,
live takeover and return to native for null/zero/full. This validates these
two fault cases, not arbitrary user mappings or requests above the 64 KiB
frame limit.

Raw guest and build logs: `results/m3-char-userfault-20261002/{native-only,generated}/`.
Incremental cost: zero new effects, zero arch headers, zero driver code; only
the char oracle and its runner changed. The provider does not use an arena.
