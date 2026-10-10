# WK: lazy source-image reading (host preparation)

Raw: `results/wk-20261010T073245Z/lazy-link-input/`; [key data](wk-20261010T073245Z-lazy-link-input.csv). The sole active full batch remains frozen on its earlier linker; full KVM/closure results are pending. No new KVM load or program execution belongs to this diagnostic.

Each closed-function link previously deserialized all bodies in the 135 MB prepared image. The linker now uses LLVM 18.1.3's lazy bitcode reader, materializing every selected real body before storage/alias discovery and cloning. Metadata remains eager; imports keep their source prototypes. Text IR and per-unit linking retain their existing routes. `--lazy-input=false` retains the eager comparison path. New linker bytes invalidate source-link cache recipes; identical output bytes permit downstream reuse. No verifier or budget changes.

| Selected source | Bodies | Eager seconds | Lazy seconds | Bitcode/call graph |
|---|---:|---:|---:|---|
| `vdso_fault` | 1 | 25.693 | 16.938 | byte-identical |
| `initramfs_async_setup` | 2 | 24.351 | 15.049 | byte-identical |
| `vdso_setup` | 5 | 28.035 | 18.559 | byte-identical |

Summed link time is **78.079 → 50.546 seconds** on this busy shared host. This is a three-root host phase, excluding selection, build, compression and audit; it is not a whole-image speedup, typical single-rule timing or an admission gain. The final default-reader binary also reproduces the five-body eager result in 18.515s. The last completed one-plugin rerun remains [40.71 minutes](wk-20261010T065157Z-comparison.md); the minutes target and post-fix full latency remain unmeasured.

Six focused controls compare explicit eager, explicit lazy and default routes, covering a leaf, real calls/imports, function-pointer initialized storage, debug prototypes, missing members and alias success/refusal. All pass; seven existing data-alias controls also pass. The separate saved-output audit verifies every bitcode/graph hash from compressed bytes. `control.py.gz`, `default-control.py.gz`, their JSON/logs, source snapshots, build commands and `audit.py.gz` retain reproduction evidence. The initial detached build produced no usable binary and the first control failed before timing; the retry initially encountered its own preflight directory. Both failures remain compressed. The awaited build and corrected control supply the measurements above.

After `6dbf45b2c` and both evidence files were confirmed in `origin/main`, generated comparison bitcode and the private build were removed. `cleanup-audit.json.gz` records the actual deletion; logs, tables, scripts and the prior hash audit remain compressed. The active full run's units, objects and canonical inputs are untouched.
