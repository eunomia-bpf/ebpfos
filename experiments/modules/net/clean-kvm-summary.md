# Clean pinned-kernel rerun (2026-10-01)

The parent gitlink pins kernel `dffaffb6e134c2fa776fffb1d706531ac73e317c`.
Its `git archive` was built in the separate
`.build/m2-net-clean-kernel-x86_64` output directory with `dummy=m` and
`veth=m`. The four-vCPU KVM guest reported `7.1.8 #1` without a dirty
suffix. Kernel GCC was 13.3.0; component Clang/LLVM was 18.1.3. Every
provider passed the stock verifier.

| Oracle | Raw guest log | Result |
| --- | --- | --- |
| Dummy, all six post-init ops | `results/m2-net-clean-20261001/dummy-all-kvm/guest.log` | 20 TX packets; all six method counters nonzero; one fault rollback; 22 component entries |
| Veth plain | `results/m2-net-clean-20261001/veth-plain-kvm/guest.log` | Four successful five-ping phases; five component xmit entries; zero native delegations; one fault rollback |
| Veth GRO | `results/m2-net-clean-20261001/veth-gro-kvm/guest.log` | Four successful five-ping phases; five component xmit entries; five counted native delegations; one fault rollback |
| Veth XDP_PASS | `results/m2-net-clean-20261001/veth-xdp-kvm/guest.log` | Four successful five-ping phases; five component xmit entries; five counted native delegations; one fault rollback |

Raw build logs and the pinned gitlink are in `results/m2-net-clean-20261001/`.
Dummy's ping exits nonzero by design; its TX counters are the traffic oracle.
Arena compat provides isolation, not verification.
