# BTF migration compiler

`version_pass.cpp` reads old/new BTF through libbpf and emits
`gm_migrate_generated` as LLVM bitcode. It copies unchanged byte-aligned
fields and zeros added fields. Unsupported layout changes are refused.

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
not live-object migration, reverse migration or component switching.
Reproduce with:

```sh
python3 experiments/m2-busybox-set/run-migration-closure.py \
  --canonical /workspaces/canonical/20261006-2d3e88d9f \
  --test-image .build/kernel-x86_64/arch/x86/boot/bzImage \
  --out results/m2-migration-closure-20261007
```

That test image supports syscall test-run; the canonical configuration only
loads the same object. The command records both actual image identities.

Native arena migration/accessor routes have been removed. Their recorded
measurements remain in `docs/history/`; see [design](../../../docs/design.md).
