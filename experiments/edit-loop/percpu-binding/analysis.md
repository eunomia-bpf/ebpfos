# Per-CPU coordinates bound at image link

Completed 2026-11-09 on phobos-vt. The question is whether the Native per-CPU
layout can change without invalidating lowering, while unchanged-layout
instruction bytes retain their previous values.

## Implementation

Lowering retains source symbol identity and in-object addends. Width, kind
and dynamic index remain in the existing access/effect representation.
Compiler-only weak coordinate constants carry template addresses, ordinary GS
operands and constant expressions, including pool initializers. Direct CPU
KOperations retain the same source coordinate. Area root Native ids and extent
are symbolic too. One shared binder in
`tools/componentizer/component_link/cpu_coordinates.h` reads the current
Native BTF and writes the existing numeric representation before BPF emission.
Census invokes it for roots and both provider import paths; source-unit
codegen binds its transient module. Image-link uses the same mechanism before
its existing old-to-new image relocations. Native sequences retain bytes and
named relocations. The existing missing-symbol and descriptor-format error
paths remain the binding failures; this adds no verifier or runtime check.

The source scan of x86/include C, headers and assembly found no literal numeric
GS source displacements. The numeric GS operand in `koperation_data.h` is an
encoder stub: its displacement bytes are truncated before the existing named
current-task relocation is installed.

`percpu-layout.tsv` is now a census prerequisite and a preparation reuse input;
it is removed from assembly prerequisites. Every lowering stage retains its
`kernel.config` prerequisite because other Native facts still depend on it.
The build dependency control confirms that changing only the layout does not
rerun lowering, and changing the configuration reruns all lowering stages.

## Before the full relower

Old lowering was run with the installed old tools on seven units selected by
access class from the existing minimal tree. Its physical pre-assembly bitcode
was retained so the candidate replay cannot read a refreshed shared source.
The candidate uses new lowering followed by transient binding. The results
are in `results.csv`; raw objects remain in `raw/percpu-comparison` in the tree.
All seven have identical instruction bytes and relocation section bytes.
Five whole objects match exactly. Every difference in the other two is:

- `amd_pmu_check_overflow`: the current Native image renames generated string
  symbols `.str.26.11268` to `.str.26.11267`, and `.str.16588` to `.str.16587`.
  Only BTF names, the ELF string table and its symbol-name offsets differ.
  The comparison validates the full object outside these tables, the complete
  symbol records except name offsets, and the full tables after exactly those
  reported names. Code, constant data and relocations are byte-identical.
- `__bpf_prog_exit_sleepable`: only BTF differs. FWD/TYPE_TAG ids 524..527
  are permuted: 524->526 (rcu), 525->527 (sock_fprog_kern), 526->524
  (srcu_ctr), 527->525 (percpu). The complete BTF graph and all references
  match under that permutation, including raw info words; the complete
  object outside BTF is byte-identical.

The two-layout control builds BTF inputs with CPU bases 0 and 384 and different
area extents. It lowers the same GS read and pointer-publication cmpxchg unit
against both. Lowered bitcode is byte-identical. Both transient codegen and
census objects contain each image's offsets: {0,16} versus {384,400}.
Rebinding an already bound module preserves object bytes. The existing
source-address compiler fixture also exercises zero coordinates and distinct
weak coordinates bound to the same value across actual O2 optimization.

One independent assistant review completed before the full relower. Its findings
were fixed: weak coordinate semantics, codegen's current-image environment,
payload field carry, and the missing-area error path. The review record is
`raw/percpu-review-20261109.md`. Qualification job 142 passed the byte
comparison, packaging/layout/build-dependency controls and compiler fixture.

## Single full relower and boot

Job 144 ran `boot percpu-bodies` on revision `9414de8648`, kernel
`5ee00a44562907f39c3c8594e86da13a26bca78f`, with the persistent minimal system
configuration. The coordinator was notified before submission that it would
hold the shared tree for over an hour. The boot target completed in 5654
seconds; final body comparison took 29 seconds. This was the single full
relower; earlier jobs were focused qualifications.

Native and AOT both reached userspace. Launch, BusyBox and virtio return codes
were zero. BusyBox output was `EBPFOS` followed by sorted lines 1, 2, 3.
The block check returned OK and size 2048; console bytes were
`EBPFOS-VIRTIO-CONSOLE`. All three output comparisons and both stderr
comparisons match. Raw evidence is recorded in `config.json`.

The lowered `initialize_tlbstate_and_flush` retains
`__ebpfos_percpu_coordinate.cpu_tlbstate` plus in-object addends. The current
Native layout table gives 151104 (0x24e40); final AOT disassembly uses that
base and the same member addends. It boots with those bound accesses.

`tools/aot/compare_bodies.py` was run on these final images and the captured
feature table. It reports differences in 113 functions / 411 entries,
including fence/trap/MSR and other special instructions. Its raw summary and
entry/patch-record CSVs are retained. This comparison is an inventory of
special-instruction differences, not an old/new byte comparison or proof of
whole-kernel equivalence; these differences remain outside this per-CPU
binding acceptance. The unchanged-layout byte evidence is the focused old/new
comparison above. Boot acceptance covers the finite configured workloads.

## Result

Per-CPU layout is a link input rather than an assembly input. The two-layout
control demonstrates reusable lowering and image-specific binding. The
minimal system boots with symbolic lowering bound from the current Native
image, with matching configured Native/AOT outputs.
