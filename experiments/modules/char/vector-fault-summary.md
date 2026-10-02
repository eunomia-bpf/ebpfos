# `/dev/zero` vectored fault parity, 2026-10-02

The char oracle now checks both scalar `read` and vectored `readv` on a held
`/dev/zero` descriptor. With the second of two 4 KiB user pages inaccessible,
each call must return 4,096 bytes and zero the first page. With the first page
inaccessible, each must return `-1` with `EFAULT`.

Real KVM runs on Linux `7.1.8-00216-g4f7c21d9b5fb` passed in native-only and
unchanged-source generated-provider modes. All four native and component
fault cases reported `partial=4096 first=-1 errno=14 zeroed=1`. The generated
package passed the stock verifier and retained live null/zero/full takeover,
absent-provider fallback, return to native, and the 64 KiB zero read.

Raw guest logs: `results/m3-char-vectorfault-20261002/{native-only,generated}/`.
Incremental cost: zero new effects, zero arch headers, zero driver code; only
the char oracle and runner changed. This covers these page-boundary faults;
requests above the 64 KiB frame cap still need a generic continuation contract.
The provider does not use an arena.
