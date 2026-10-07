# `/dev/zero` late user fault at the 64 KiB boundary, 2026-10-02

The unchanged-source char package has a 64 KiB per-call frame quantum. The
oracle now places an inaccessible page after either one or fifteen accessible
pages and checks scalar `read` and vectored `readv`. It verifies the returned
partial count, zeroed prefix, and `EFAULT` when the first page is inaccessible.

In real KVM on Linux `7.1.8-00216-g4f7c21d9b5fb`, native-only and generated
runs passed. With 15 accessible pages, all native and component calls returned
61,440 zeroed bytes; first-page faults returned `-1`, `errno=14`. The generated
package passed the stock verifier and retained 64 KiB full reads, live
null/zero/full takeover, fault fallback, and return to native.

Raw evidence: `results/m3-char-latefault-20261002/{native-only,generated}/`.
Incremental cost: zero effects, zero arch headers, zero driver code; the char
oracle and runner changed. This establishes partial progress through the last
page-effect call within the frame quantum. It does not establish continuation
for requests above 64 KiB. The provider does not use an arena.
