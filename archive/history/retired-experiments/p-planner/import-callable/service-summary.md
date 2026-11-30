# Proposed service native-name callable probe (2026-10-02)

The existing generic callable harness now reads the `callee` header from
either planner import report. A real four-vCPU KVM guest used the 17 distinct
native Linux names in the proposed L1 service BTF report. It resolved every
name from the guest's live BTF and attempted one direct kfunc call per name
from a sleepable `BPF_PROG_TYPE_SYSCALL` program. The stock verifier denied
all 17 loads with `calling kernel function <name> is not allowed`; no probe
program was admitted or executed. The registered `bpf_arena_alloc_pages`
control reached its argument check (`pointer in R1 isn't map pointer`).

The guest kernel was `7.1.8-00193-g72237ebe70b9-dirty`, using the saved
boot image SHA-256
`0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
All 17 live guest BTF IDs differ from the planner image IDs. The planner's
separate exact-image audit found none of the 17 names in its resolved static
set8 symbols; this KVM run is an independent-image admission screen. It
does not reject a future typed L1 service or prove that a module could never
register a callable kfunc. Contract and cut counts are unchanged.

Raw guest serial log, input hashes, initramfs, and per-name ID and verifier
results are under `results/p-service-callable-20261002/`. Reproduce:

```sh
sh archive/history/retired-experiments/p-planner/import-callable/run-kvm.sh \
  results/p-service-callable-20261002 \
  results/p-kop-20261001/round16-pause/bzImage \
  results/p-service-btf-20261002/service-btf.tsv
```
