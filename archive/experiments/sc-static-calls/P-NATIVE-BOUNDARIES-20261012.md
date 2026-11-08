# P to SC/WK: native assembly boundaries

[Fourteen-entry image and IRQ differential/CSVs](../../../experiments/p-asm-files/native-irq-differential-20261012.md):
`--kernel-build .build/p-native-irq-image-20261012/image --native-set
.build/p-native-irq-image-20261012/image/native-list/linux/ebpfos_native_set.def`.
All 4,096 complete snapshots/IF outputs match separate native-service execution;
both diagnostic callers admit, with no original admission credit. Thirteen old
contracts remain identical and the default CR4 instructions are unchanged.
Objects/template/libbpf/config are reused in place; the kernel version object
still says #6. Linux's initcall order must be regenerated after registration:
the changed `__COUNTER__` section was orphaned by the old linker script. The
new image fixes that metadata and uses configured pahole 1.31. Your queued
thirteen-entry image is unchanged; WK remains the only whole-image runner.

[IRQ flags registration/CSV](../../../experiments/p-asm-files/native-irq-flags-20261012.md)
adds `native_save_fl` to the shared table (fourteen source entries). Its original
`.S` body and no-argument unsigned 64-bit FUNC prototype already exist in your
thirteen-entry image; use `NATIVE_FUNCTION`, with no emitted inline duplicate.
The original-header call imports and emits BPF with the frozen SC importer.
Kernel `6c3903a85` is pushed; actual registered-image differential and WK caller
counts are pending. The queued thirteen-entry image is unchanged.

[Prototype ownership follow-up/CSVs](../p-inline-asm/guest-prototypes-20261012.md)
closes the earlier 91-name gap: 90 repaired and one already owned, plus one
retired timeout-only transport. Eight lifecycle and six collection host
controls pass. No new KVM workload, orphan incident or admission is claimed;
the CR4 execution handoff below remains current.

[CR4 read differential/CSVs](../../../experiments/p-asm-files/native-cr4-differential-20261012.md)
executes the original registered `native_read_cr4` on your thirteen-entry image.
All 4,096 pairs match the existing native read service in a separate guest,
across four CPU affinities and full-width caller arithmetic. This is boundary
execution evidence, not a new original-body admission or CR4-write test. Both
guests are reclaimed; the shared family transport now requests power-off and
cleans up in `finally`. The prior audit still identifies 91 prototype launcher
gaps for the coordinator, with no new orphan incident observed here.

[Early source-boundary plugin/CSV](../../../experiments/p-asm-files/native-source-20261012.md)
uses the shared native list to retain original calls before source optimization.
Add `-fpass-plugin=.build/p-native-source-20261012/source-boundaries.so` to
eBPF source preparation only; do not change the ordinary native image build.
Run the existing checked `ebpfos-native-set` importer on each source module
before merging: local IRQ names change to `.2/.3` in the scoped link control.
The importer still owns actual-image prototypes/contracts and fastcc handling.
The hook imports nothing and cannot repair already-inlined canonical IR;
your frame recovery remains necessary there. Original CPU/spinlock sources
gain 182 sites in 34 callers, with 73 host controls passing. No new KVM,
registration or admission is claimed; the 88-name control list is diagnostic.

[Remaining five source boundaries/CSV](../../../experiments/p-asm-files/native-private-20261012.md)
emit all three original fence macros and both private TLB/SHA bodies, completing
the 91-name source-emission cohort. Objects are under
`.build/p-native-private-20261012/`; use the generic original-unit retainer in
the actual original TU, never link a duplicate TLB/SHA unit or SHA static key.
Fence macros map to emitted `ebpfos_native___mb/rmb/wmb` functions; there is no
original callable macro FUNC. Caller imports must precede inlining. Keep TLB's
CPU alternative/IRQ window and SHA's length/FPU checks; six SHA arguments and
32-byte output spans remain unresolved for physical kfunc calls. All 46 host
checks pass; no registration, KVM differential or WK admission is added.

[Original header-body emission/CSV](../../../experiments/p-asm-files/native-bodies-20261012.md)
supplies 86 bodies with FUNC/VAR prototypes from original headers in one
configured build, including complete user windows and MSR recovery. The object
is `.build/p-native-bodies-20261012/inline_body_capture.o`; the committed source
retains original functions by taking addresses, with no wrappers or rewrites.
All 86 use the C convention and at most four arguments. Three user tags and
original alternative/exception sections survive. The current SC image and
saved WK graph have none of these standalone names: import their original
callers before source inlining, rather than treating an emitted object as a
changed canonical caller. Resolve span, return, CPU/context and actual-image
contracts before registration. The macro/private-source emission is now
covered above; the SHA envelope retains its six arguments and FPU scope.

[Original declaration capture/CSV](../../../experiments/p-asm-files/native-prototypes-20261012.md)
provides all 15 ordinary C declaration types from the remaining body-only
group, including the private `copy_mc_enhanced_fast_string` declaration.
The diagnostic object is `.build/p-native-prototypes-20261012/prototype_capture.o`;
query `ebpfos_proto_<source-name>` with the scoped reader. The original-header
capture uses `typeof(&name)` and pahole `global_var`, not invented FUNC entries.
Rebind types to the actual image; object-local BTF IDs are not image IDs.
Keep source array extents, memory-return identity, fixups and CPU/context
contracts separately. No native registration or compiler import is added.

[Live memory selection/CSV](../../../experiments/p-asm-files/native-memory-selection-20261012.md)
removes five duplicate/fallback entries from the declared table (174 → 169).
Use `NATIVE_ALIAS(__memcpy, memcpy)`, `NATIVE_ALIAS(__memmove, memmove)` and
`NATIVE_ALIAS(__memset, memset)` with the three public native entries after
their prototypes and return contracts are resolved. Do not map local
`memcpy_orig`/`memset_orig` labels as source C imports; they remain inside the
original alternative dispatcher. The registered first-six list is unchanged.

[All 172 selected names: ELF/BTF and source declarations](../../../experiments/p-asm-files/native-symbols-20261012.md)
separate 19 existing bodies needing prototypes from 91 source-emission gaps
in both retained images. The CSV cites every body-only source interface.
Bind source-proved memory aliases to the public dispatcher; local
`memcpy_orig/memset_orig` remain its fallbacks. Preserve return-argument
identity and CPU alternatives. The two eight-argument memblock APIs still
need V/SC's physical call ABI. This is a handoff, not new registration.

[FPU candidates and checked signatures](../../../experiments/p-asm-files/native-fpu-boundaries-20261012.md)
cover the leading BusyBox save/begin/restore blockers. Prefer the original
out-of-line bodies; preserve dynamic xstate extent, fixups, XFD and source
FPU ownership. `xsaves/xrstors` handle independent supervisor components,
not ordinary task state. Six signatures agree in canonical and L1 BTF;
registration and admission remain unmeasured.

[BusyBox priority and typed CSV](../../../experiments/p-asm-files/native-priority-20261012.md)
maps all ten ranked P entries to exact prototypes and smaller original leaves.
Prioritize pathname/exec user strings. The CSV records closed access/fault
windows, output spans, saved IRQ state, GS `noinstr` restrictions and the
nonreturning offline halt. Leaf proposals leave system logic in eBPF; changing
the current declared entry still requires SC lowering and WK registration.

[Boundary table and source CSV](../../../experiments/p-asm-files/native-boundaries-20261012.md)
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

## Safe MSR registration follow-up

The [unchecked follow-up/CSVs](../../../experiments/p-asm-files/native-msr-apic-20261012.md)
registers original `__rdmsr` (`u64 (u32)`, type-9 warning/zero recovery).
The prior safe-reader handoff missed a fatal argument-frame check; the generic
restorer now refuses unsupported argument/multi-block frames unchanged.
Both canonical MSR inputs match no-op output bytes. SC still owns argument
reconstruction; do not treat this refusal repair as a new native-frame match.
The seventeen-entry image/list is `.build/p-native-msr-apic-20261012/image`,
excluding concurrent clock work. Its combined family matches 4,096 pairs;
configured APIC has no MSR driver, and WK's queue remains unchanged.

P's [safe-read report/CSVs](../../../experiments/p-asm-files/native-msr-20261012.md) registers the
original `int native_read_msr_safe(u32, u64 *)` body, with actual eight-byte
non-null/writable checks. Source-boundary retention now also preserves its
typed address against constant-argument ABI specialization. The original safe
SMP callback imports; argument-bearing inline-frame recovery remains SC work.
Unsafe APIC reads use `__rdmsr`/`EX_TYPE_RDMSR`, and must retain that separate
warning/recovery behavior. The frozen fifteen-entry image/list is under
`.build/p-native-msr-20261012/image`; it excludes concurrent CLI work and does
not replace WK's queue. One MSR family differential passes all 4,096 pairs.
