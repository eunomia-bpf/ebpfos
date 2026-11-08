# Global-data feature probe on the network-free canonical image (2026-10-04)

The matching kernel has `CONFIG_NET=n`. libbpf's global-data feature probe
used only a socket-filter program, so it reported the feature missing even
though the kernel supports global-data map references in tracepoint programs.
The cut loader then skipped auto-creating internal `.data.*` maps. The stock
verifier rejected their relocations as invalid map FDs. The kernel libbpf now
retries that same feature probe with `BPF_PROG_TYPE_TRACEPOINT` if the socket
probe fails. This changes feature detection, not verifier behavior.

On the pinned 1,031-function cohort, 891 objects compiled. A previous run and
the new run used the same registration image, SHA-256
`c9ebf6a655897cbc7dccbb2ca2e0372fad3685fe5af7c752f6d1f18c31bcaf91`,
and the same object snapshot. The previous frozen libbpf archive was
`a4b7a53989d2d236ba5f45fc6f44c77de1ae4f617d320b75712e380b5f37c092`;
the archive with the probe fix was
`1a0aca1d3e6674c73f1799faa0936d73c70460574077460600bfbf09af2a660f`.
All nine new four-vCPU KVM batches completed with case-end markers. Admission
means a successful load through the stock verifier at a synthetic entry;
it does not imply BusyBox executed the source body.

| First result | Before | After |
| --- | ---: | ---: |
| Compiled | 891 | 891 |
| Admitted | 208 | 224 |
| Invalid map FD | 133 | 0 |
| Native kfunc permission | 121 | 165 |
| Exclusive map ownership | 0 | 0 |
| Unregistered KOperation | 0 | 0 |

Of the 133 earlier invalid-FD first failures, 16 are admitted, 44 now stop at
native kfunc permission, and 73 expose other later barriers. No previously
admitted case regressed. The newly admitted provider exports expose 11
first-denied compiled-provider retry roots, versus eight before; three are
new (`kmem_cache_alloc_noprof`, `vfree`, `put_pid`). Earlier retrying the eight
roots yielded zero admitted because of later pointer, BTF, ABI or native
permission barriers. Compiled-export binding remains conditional on a fresh
stock-verifier admission. Runtime `D_L` was not measured in this round; the
separate composed route was 26 substituted / 23 exercised at reporting time.

Raw coverage, both first-failure tables, KVM consoles, object staging,
archive identity, and provider targets:
`results/u-global-data-probe-20261004/`. The earlier 891-object baseline is
`results/u-register-feedback-20261004/candidate891/`. Arena compatibility
provides isolation, not verification.
