# BTF migration compiler

`version_pass.cpp` reads old/new BTF through libbpf and emits
`gm_migrate_generated` as LLVM bitcode. It copies unchanged byte-aligned
fields at their declared destination offsets and zeros added fields. Pure
reorders need no added field; unchanged layouts and unsupported field changes
are refused.

For a supported addition or retained-field reorder, optional `--reverse-llvm-out OUTPUT.bc`
also emits `gm_migrate_reverse_generated`: it projects the **current**
retained field values from the new layout back to their old offsets, zeros
target padding, and omits the additions. The report names every omitted field.
This is not a bytewise inverse or a semantic deletion policy. Switching back
still requires an abstraction argument for dropping those fields; all old
forward deletion/type/bitfield restrictions remain in force.

Build with `build-version-pass.sh OUTPUT`. Test with
`python3 test_version_pass.py OUTPUT`. Native execution in this test is a
host diagnostic of the generated algorithm; end-state migration must be
compiled to eBPF and admitted with its complete runtime closure.

The caller must establish allocation extents, object identity and lifetime.
The component runtime must quiesce every function touching the changed type,
migrate all live objects, publish one layout version, and roll back on failure.
This compiler alone establishes none of those runtime obligations.

The M2 [migration prerequisite](../../../docs/idioms/component-switching.md#admitted-migration-prerequisite-2026-10-07)
stock-admits its generated canonical `chacha_state` copy/default body in a
private-allocation caller. Separate four-vCPU native/eBPF guests match 768
returns and complete post-states. This is an addition-only migration pilot,
not live-object migration or component switching. A subsequent projection
pilot changes the migrated retained state before projecting it back, matching
768 more returns/full post-states with zero differences; it is not a switch.
Reproduce with:

```sh
python3 experiments/m2-busybox-set/run-migration-closure.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --out results/m2-migration-closure-20261007
```

That test image supports syscall test-run; the canonical configuration only
loads the same object. The command records both actual image identities.
Add `--round-trip` and use a new `--out` directory to reproduce the reverse
projection pilot. Its raw results are
`results/m2-reverse-migration-20261007.tar.gz`.

Native arena migration/accessor routes have been removed. Their recorded
measurements remain in `docs/history/`; see [design](../../../docs/design.md).

The pure-reorder prerequisite swaps the two retained canonical `minmax_sample`
fields without an addition/removal. The canonical stock verifier admits the
same final program (2,796 analyzed instructions); separate four-vCPU native
and eBPF guests match 768 returns/complete post-states with zero differences.
There are 384 forward snapshots and 384 reverse requests after changing current
retained values (160 valid, 224 invalid). The report independently checks all
240 allocation bytes. Add `--reorder` with a fresh output directory; raw:
`results/m2-reorder-migration-20261007.tar.gz`. The earlier additive forward
and reverse bitcode remains byte-identical. This is a private migration
prerequisite, not a source-function admission or a concurrent component switch.
