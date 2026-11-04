# BusyBox unsigned wide product shift, 2026-10-03

The linked x86 IR for PELT contains `trunc (lshr (mul (zext u64,
zext u32), 32))`. LLVM 18 BPF codegen expands the 128-bit multiply to the
unsupported `__multi3` builtin. The generic arena ABI pass now lowers this
shape to `((low32(a) * b) >> 32) + (high32(a) * b)`, using only 64-bit BPF
arithmetic. A 32-bit result is truncated afterward. Each limb product fits
in 64 bits and the sum equals the low 64 bits of the shifted 128-bit product.
No verifier or kernel change is involved.

`opt-18` lowered all three instances in extracted `__update_load_avg_se` IR
and left no 128-bit multiply or shift there. A deterministic host check
compared the formula against 400,024 unsigned 128-bit products, including
zero, limb boundaries and random inputs; all matched.

The paired census uses the exact 993 functions traced on image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Both arms use its matching LTO IR, Clang/LLVM 18.1.3, the same S per-CPU
counter lowering, frozen function set and frozen census driver. Only the
arena ABI plugin differs. All six KVM batches report four CPUs,
`F_GUEST_END`, and QEMU exit 0; the stock verifier budget is unchanged.

| Arm | BPF objects / 993 | Stock admissions / 993 |
| --- | ---: | ---: |
| Control | 213 | 59 |
| Wide shift rule | 219 | 59 |
| Change | +6 | 0 |

The six newly compiled roots are `update_rt_rq_load_avg`,
`__update_load_avg_blocked_se`, `__update_load_avg_se`,
`__update_load_avg_cfs_rq`, `update_dl_rq_load_avg`, and
`update_other_load_avgs`. Each stops at libbpf external BTF resolution for
`__SCT__tp_func_pelt_*`, before verifier admission. No root lost compilation
or admission. These are synthetic entry loads; no compiled source function
was substituted into the live BusyBox call path. Arena compat safety is
isolation, not verification.

Raw coverage, stage logs, guest consoles, frozen driver, and replay recipe:
`results/m3-wide-pelt-20261003/`. Large assembly, BPF objects, guest initramfs
archives, and the temporary image copy were removed after the run. The older
S pilot reported 215 objects; its separate compiler fallback run is not the
paired control for this change.
