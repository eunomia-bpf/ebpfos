# Fixed scalar-instruction input contracts

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Closed scalar buffers retain the full decoded instruction footprint and a checked non-null input requirement | Four scoped regression recoveries; containing WK pending | 2,048 separate-native KVM pairs, zero differences |

`root_dev_setup`, `set_trace_boot_clock`, `set_cmdline_ftrace`, and
`acpi_backlight` now require 72/100/100/24 bytes and admit at
248/386/392/72 processed instructions. All four baselines reject the original
NULL-to-trusted word-load call. Linux instructions stay unchanged; final ELFs
match the scoped KVM objects. Original bodies were loaded, never executed.

The generic rule reuses existing scalar offset/footprint analysis and the
shared U required-memory proof. Every caller checks the complete extent and
non-NULLness. The existing KOperation proof ABI requires read/write memory;
that requirement remains. No LLVM nonnull assumption, pointer-field promotion,
new KOperation, kernel/per-CPU change or verifier-budget change is added.

The existing scalar-word family matches 2,048 separate-native cases at 31
verifier instructions. NULL and seven-byte map callers reject at 11/12,
without execution. 24 new safety controls, 144 shared controls, and the existing
15 byte-writer extents/29 exclusions pass. Initial missing-image, wrong-root-name
and unused-scalar diagnostics remain compressed; none supplies a differential
or a buffer-bound verdict.

**VMA still stops:** callbacks151/152 reject scalar parent/child reloads at
instruction12 before rotate. Its separate scoped leaf admission does not close
the real caller path. Full-run recovery and closure counts remain WK's.

[CSV](INSTRUCTION-READER-REGRESSIONS-20261013.csv) cites compressed raw
`results/v-instruction-reader-regressions-20261013/`, including exact sources,
commands and identities. LLVM18.1.3; L1 image `533673dfcfd0`, separate native
Linux `b068d04e3e74`. Canonical inputs are reused in place; no full-image run.
