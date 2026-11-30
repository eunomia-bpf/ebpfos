# Native import callable admission probe (2026-10-02)

The planner's 28 local-plus-combined native handle imports use seven distinct
Linux provider functions. A real four-vCPU KVM guest resolved each name from
its live `vmlinux` BTF and tried a sleepable `BPF_PROG_TYPE_SYSCALL` program
containing a direct kfunc call. All seven `BPF_PROG_LOAD` attempts were denied
by the stock verifier with `calling kernel function ... is not allowed`.
The registered `bpf_arena_alloc_pages` control reached its argument check
(`pointer in R1 isn't map pointer`), confirming the probe distinguishes a
callable kfunc with invalid arguments from an unregistered provider.
No provider program was admitted or executed.

The guest kernel was `7.1.8-00193-g72237ebe70b9-dirty`; the boot image
SHA-256 was `0870cd80d1549ef532b569cd56f766138b176ae59986bcb6f8966e839eb1e539`.
All seven live guest BTF IDs differ from the planner's saved image IDs, so
the harness resolved names in the guest instead of reusing those IDs. This
is an independent callable-admission screen, not admission on the planner's
exact image. It does not authorize or reject a future generic L1 handle
service design; those bindings still need explicit semantics and KVM tests.
The component contract and cuts are unchanged.

Raw serial log with each verifier diagnostic, image hashes, ID comparison,
and initramfs are under `results/p-import-callable-20261002/`. Reproduce:

```sh
sh archive/history/retired-experiments/p-planner/import-callable/run-kvm.sh \
  results/p-import-callable-20261002 \
  results/p-kop-20261001/round16-pause/bzImage
```

The harness now derives unique provider names from
`archive/experiments/p-planner/import-btf-checks.tsv` (or an explicitly supplied
third-argument report). A rerun under
`results/p-import-callable-generic-20261002/` produced the same seven live
BTF IDs, load errors, verifier denials, and positive-control argument error.
This removes the copied provider-name list from the guest loader; it does not
change the independent-image limitation above.
