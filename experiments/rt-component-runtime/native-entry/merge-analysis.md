# Eight original entries switch under BusyBox, including VMA merge decisions

The component runtime now publishes and switches original Linux
`can_vma_merge_left` and `can_vma_merge_right` alongside the previous six
entries. Real BusyBox callers execute both compiled versions. Separate native
and compiled KVM runs pass all 88 [checks](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/checks.csv); a fresh
six-entry initialization regression passes 83. This adds two published
original entries, with their shared original helper inside the component.
It changes neither a Linux body nor the runtime's publication algorithm.

The [selection](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/selection.csv) comes from WK's completed
`wk-busybox-open-scope-20261014T163005Z` measurement. Both predicates and
`is_mergeable_anon_vma` admit their own bodies and closures there. They are
small decisions on real address-space objects, called while mmap/mprotect
changes VMAs, and share one source unit. Their native BTF entries exist in the
retained execution image: left 39627, right 39628, helper 48941. The existing
six-entry group has room for the two additional publications. The helper is
retained locally, not counted as another independently published entry.

Original bodies are extracted from
`/var/tmp/sc-native-inline-cr4-20261012/image/mm/vma.o`, together with the
previous selected source units. Roots sharing a source unit are extracted
once, so their common helper is defined once. The component's two recorded
[source edges](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/source-edges.csv) call `is_mergeable_anon_vma`
directly. Source ABI preparation, compiler passes, admission and each program's
actual entry context remain required. Each version is one BPF object; member
calls stay local to that version. These additional read-only predicates grant
no new write permissions: both [field tables](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/source-regression.csv)
are byte-identical to the preceding six-entry run.

Three preparation failures remain in the [run table](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/runs.csv):

- `results/rt-busybox-vma-20261014-01/`: recursively extracting the two roots
  separately duplicates their helper definition; the ordinary linker refuses.
- `results/rt-busybox-vma-20261014-02/`: extraction is combined, but the selected
  member list excludes the shared helper. Complete-closure preparation refuses
  its external declaration. The helper is then included in the same component.
- `results/rt-busybox-vma-20261014-03/`: a combined generated C header gives the
  VMA graph's pointees names such as `mm_struct___2`, whereas the retained
  original source prototype refers to its `mm_struct`. The complete source-type
  comparison refuses, despite matching pointer registers and outer record size.
  The raw diagnostic identifies the mismatched pointee graphs.

These are host preparation stops, with no KVM execution or admission credit.
The final adapter compiles in its own source unit against a separately
BTF-generated `merge_types.h`. Its original logical prototype passes the same
existing comparison before linking. Both adapters and the original Linux
bodies still end up in the same component object. No graph is merged by tag or
size, no native prototype is guessed, and no checker or verifier rule changes.

Final execution: `results/rt-busybox-vma-20261014-04/`, two separate boots.
Both versions load and publish all eight original entries through the compiled
C runtime. Eight group switches start with an old exec call held in flight;
that call records the old version before and after the switch. Eight deliberately
wrong second targets refuse and reverse the successful prefix, preserving the
set epoch and binding graph. Final synchronous removal completes eight inverses;
post-removal observations conserve every entered/completed/result count, and
ordinary workloads after each switch do not enter its retired version.

The new predicates execute as follows, from [final counts](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/final-counts.csv):

| Original / version | Calls | BusyBox calls | False / true |
| --- | ---: | ---: | ---: |
| Left / 1 | 7,790 | 6,448 | 6,690 / 1,100 |
| Left / 2 | 7,790 | 6,448 | 6,690 / 1,100 |
| Right / 1 | 4,993 | 3,712 | 4,353 / 640 |
| Right / 2 | 4,994 | 3,712 | 4,354 / 640 |

The [mapping differential](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/merge-cases.csv) adds 256 real anonymous
mapping cases in each guest. Each writes six page markers, protects an interior
one/two-page range read-only or inaccessible, restores read/write permission,
checks the source EINVAL result for an unaligned address, verifies every marker
and unmaps the range. Every result matches native Linux. Existing checks also
match 256 file cases, 256 directory/symlink cases, 256 exec results and eight
BusyBox outputs. Both compiled load calculations match all 512 recorded native
scalar results each. Counters and finite tests do not prove every possible
VMA invariant or execution interleaving.

[Timings](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/timings.csv), including diagnostics and L1 grace periods:

| Measurement | Result |
| --- | ---: |
| Eight-entry switch, eight samples | 2,072.294–3,683.942 ms; median 3,638.630 ms |
| Refused update and reversal, median | 825.736 ms |
| Native / compiled small fork/exec/wait, medians | 1.527 / 1.513 ms |
| Native / compiled mmap/touch/munmap, medians | 70.719 / 71.189 us |

These noisy instrumented timings do not isolate ordinary switching overhead
or establish a speedup. No call-path journal lookup is added. Left/right
programs contain 308/349 BPF slots, 8/10 functions and 1,459/1,707 JIT bytes
in each version. Verification processes 408/804 instructions; the compiled
manager processes 3,935. Every recorded verifier limit stays 1,000,000.

`results/rt-vma-bootstrap-regression-20261014-01/` freshly runs the preceding
six-entry component through the same final controller/runner: actual EMFILE
prefix reversal, restored descriptor slot, complete retry and stale inverse
rejection all pass, as do its workloads and eight held switches. All
[83 checks](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/fresh-bootstrap-checks.csv) pass; its source and both
[field tables](../../../archive/experiments/rt-component-runtime/native-entry/merge-data/fresh-bootstrap-source.csv) match the preceding run.
The 119 filesystem lifecycle checks and 130 rseq checks are re-extracted from
saved runs, not freshly executed here. They retain their distinct scope.

Both fresh pairs use four-vCPU, 1-GiB KVM with the retained image at
`.build/rt-native-entry-20261014-01/image-final`, source commit
`afcb9745d94aecc2c106f8908342d2ff27172d3b`, bzImage SHA256
`a97dc24dffb5fd5e71d5ea08705c36aeb427b4544efc8cda1046dc99734d15f7`.
LLVM 18.1.3 and the separately retained component/runtime compiler bundles are
unchanged. This is the existing generic L1 substrate and approved verifier
extensions, not an unmodified stock kernel. Final source snapshots match the
executed files; fresh consoles show no warning, oops or stall. No new
KOperation, kernel change or whole-image batch is involved. Raw outputs stay
compressed; failed build trees are compressed after analysis/extract push.
Canonical IR, BTF and images remain in place.

This is compatible per-entry replacement. It adds no new layout version,
source registration kind or proof of atomic publication across all entries.
Complete compiled ELF/BTF preparation, general callback/timer/work effects,
all-user layout migration and physical reclamation remain open.
