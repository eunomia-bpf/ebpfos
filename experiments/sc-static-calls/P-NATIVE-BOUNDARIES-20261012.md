# P to SC/WK: native assembly boundaries

[Live memory selection/CSV](../p-asm-files/native-memory-selection-20261012.md)
removes five duplicate/fallback entries from the declared table (174 → 169).
Use `NATIVE_ALIAS(__memcpy, memcpy)`, `NATIVE_ALIAS(__memmove, memmove)` and
`NATIVE_ALIAS(__memset, memset)` with the three public native entries after
their prototypes and return contracts are resolved. Do not map local
`memcpy_orig`/`memset_orig` labels as source C imports; they remain inside the
original alternative dispatcher. The registered first-six list is unchanged.

[All 172 selected names: ELF/BTF and source declarations](../p-asm-files/native-symbols-20261012.md)
separate 19 existing bodies needing prototypes from 91 source-emission gaps
in both retained images. The CSV cites every body-only source interface.
Bind source-proved memory aliases to the public dispatcher; local
`memcpy_orig/memset_orig` remain its fallbacks. Preserve return-argument
identity and CPU alternatives. The two eight-argument memblock APIs still
need V/SC's physical call ABI. This is a handoff, not new registration.

[FPU candidates and checked signatures](../p-asm-files/native-fpu-boundaries-20261012.md)
cover the leading BusyBox save/begin/restore blockers. Prefer the original
out-of-line bodies; preserve dynamic xstate extent, fixups, XFD and source
FPU ownership. `xsaves/xrstors` handle independent supervisor components,
not ordinary task state. Six signatures agree in canonical and L1 BTF;
registration and admission remain unmeasured.

[BusyBox priority and typed CSV](../p-asm-files/native-priority-20261012.md)
maps all ten ranked P entries to exact prototypes and smaller original leaves.
Prioritize pathname/exec user strings. The CSV records closed access/fault
windows, output spans, saved IRQ state, GS `noinstr` restrictions and the
nonreturning offline halt. Leaf proposals leave system logic in eBPF; changing
the current declared entry still requires SC lowering and WK registration.

[Boundary table and source CSV](../p-asm-files/native-boundaries-20261012.md)
cover hardware and computational assembly under the current
[native-set stage](../../docs/native-set.md). Use original C prototypes and
original inline bodies; select the source C call-site sequence for REP,
get/put-user, page and other custom register ABIs. Keep the source FPU envelope
for SIMD calls. Stack-switch, tracing, architectural and boot entries are
marked for ABI/context selection, not guessed ordinary C registration.

SC resolves these interfaces and dispatch targets; WK registers the selected
entries and records measured counts in the declared set. APIC continues through
the already selected `__SCT__apic_call_read/write` interfaces. No new
KOperations, lifting, registration or verifier result accompanies this handoff.
