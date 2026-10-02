# File callback isolation (2026-10-02)

The generic file package builder now lowers and probes each routed callback
separately, as it already does for net and block methods. It writes the first
failure under `methods/<callback>/` and lists missing slots in
`missing-file-methods.tsv`. A grouped file package is emitted only when every
routed method in every requested table remains available. The file route
dispatches those slots to the published provider, so a missing slot would
otherwise return an error during a live takeover.

For unchanged `drivers/char/mem.c`, the arch-port package retained all 13
methods, mask `0xce`, and seven effect imports. In a 4-vCPU KVM guest running
Linux `7.1.8-00207-g08c45997813a-dirty`, Clang 18.1.3's package passed the
stock verifier and live `/dev/null`, `/dev/zero`, `/dev/full` native, fault,
source and native-return phases. Raw: `results/m3-file-isolation-final-20261002/char-kvm/guest.log`.

The x86-IR char build identifies three missing grouped slots: `read_zero`,
and `read_iter_zero` in the zero and full tables. `read_iter_zero` has the
unbound `__SCT__cond_resched` import; `read_zero` stops in BPF codegen. The
virtio-console file table identifies four missing slots: `poll`/`release`
lack frame adapters, `read` has seven unbound imports, and `write` stops at
the backend's `__send_to_port` call. These are compile diagnostics, not
verifier loads or new takeovers. Raw manifests and compiler logs are under
`results/m3-file-isolation-final-20261002/`.

Incremental cost: 0 effects, 0 arch headers, 0 per-driver lines; 27 net
generic Python lines. The completed batch count remains 6/19.
