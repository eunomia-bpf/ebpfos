# Required pointer inputs on the matching BusyBox set

The matching 993-function set has **222 BPF compiled and 68 stock-verifier
admitted functions**. The same-IR comparison is **222/65 → 222/68:
+0 compiled / +3 admitted**, with identical compiled IDs and no lost
admissions. The new passes are `vma_interval_tree_augment_rotate`,
`__anon_vma_interval_tree_augment_rotate`, and
`free_vmap_area_rb_augment_cb_rotate`. These are synthetic-entry load
admissions, not compiled BusyBox substitution; `D_L` is unchanged.

| Paired arm | Compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Existing root selection | 222 | 65 |
| Required graph arguments | 222 | 68 |
| This mode | 0 | +3 |

## Generic caller rule

Invalid memory access was the largest independently movable verifier class
in the preceding S set (48 first failures; 64 missing external BTF imports
are separate import work). In `all-bounded` mode, a scalar output can already
qualify for a checked map while a required pointer input fails the scalar
walk. The old fallback only runs when nothing else qualifies. Consequently,
the input remains null despite having a finite source-derived pointer graph.

Whole-kernel `--entry-graph-arguments` now enables the existing LLVM rule
through `P_ROOT_GRAPH_ARGUMENTS=1`, and implies pointer-field and graph
construction. It preserves all existing direct and fallback selections,
then binds additional required arguments with constructible graphs. A
required dereference lies on every returning path through the entry, or
through one direct callee on such a path. Nullable inputs remain outside
this additional rule. There are no function-name cases.

The LLVM argument selector and constant-length copy extent walk landed with
`d71f81e0`; this step exposes that selector in the census driver, records its
mode for replay/resume, and measures it on top of the committed signed-offset
layout. Both arms use exactly that root plugin; only argument selection is
switched. The bounded-copy walk preserves the source operation and lets the
stock verifier check any copied pointer spills. Dynamic or volatile copies
remain unsupported. No source body, branch or memory access is rewritten by
the root pass, and scalar map contents remain unknown.

For the three new passes, the output was already bound but the input was
not. The new caller supplies aligned stack objects of 168, 64 and 64 bytes,
respectively, with typed child pointers and an interior pointer for negative
source offsets. The source rotations retain their original loads and stores.
Graphs share the existing 16 map keys and 504-byte caller-object allowance;
that allowance is not a proof of the complete emitted frame. The stock
verifier checks actual initialization, bounds, pointer spills and stack use.

These diagnostic inputs do not establish native object identity, aliasing,
lifetime, synchronization or equivalence to a live caller. They cannot
supply a takeover binding. Arena compat safety is isolation, not verification.

## Counts and raw evidence

The 993 names come from the BusyBox trace at
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv` on image
SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The existing `.build/s-busybox-counter-fields/bzImage` and
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc` are reused.
No kernel variant or image copy was built. Clang/LLVM is Ubuntu 18.1.3;
the guest uses Linux 7.1.8's stock verifier with the unchanged 1,000,000
complexity limit and the existing L1 substrate.

F/P/U, bound imports, tables and root maps are frozen from `3a0298ea`, with
S's counter-field machine rule (`c434c50b`) and M3's wide-product ABI rule
(`8f6cd71e`) in both arms. Caller-context and IRQ-pair lowering are off.
Both use the synthetic syscall ABI and 4096-byte ×16 checked map values.
One extraction supplies identical unit IR for all 269 preflight-cleared
roots to both arms; the 724 unchanged unmapped-form stops are reused.

The preceding R result was 221/65. This control is 222/65 and retains all
of its admitted IDs. Shared codegen differences are two additional objects
(`_raw_read_lock`, `get_fs_type`) and one missing object
(`___task_rq_lock`); all three stop before admission. The shared difference
is not credited to argument selection. The paired mode itself is +0/+3.

Raw final run: `results/s-busybox-complete-roots-20261003/`:

- `control-shared/coverage.tsv`, `candidate-shared/coverage.tsv`,
  `paired-counts.json`, and `newly-admitted.tsv` record the full set.
- Each arm loads all 222 objects afresh in three real four-vCPU KVM guests
  (`-enable-kvm -cpu host -smp 4`). All six logs record four CPUs,
  `F_GUEST_END`, QEMU exit 0 and the matching image hash. Guest logs and
  `initramfs.cpio.gz` retain raw outcomes and actual load inputs.
- `control-pilot` / `candidate-pilot` record the focused **6/3 → 6/6** pair.
  `paired-shared.py`, `run-driver.py`, `root-candidate.cpp` and
  `koperation-ids.tsv` retain the replay recipe; the plugin is
  `.build/s-busybox-pointer-fields/root-complete.so`.
- Intermediate IR and finished unpacked guest inputs are removed; assembly
  diagnostics are compressed. Large kernel images and linked IR remain
  outside results. The minimal guest's unsupported final `ioperm` causes
  init to panic after the completed census. The shared runner expects
  debug-exit status 1 and returns 1. These are loader results, not shutdown
  or compiled-body execution claims; timeouts are not admissions.

## Observed serial counting failure

The earlier positive-offset trial in
`results/s-busybox-graph-copy-20261003/` appeared to be 219/63 → 219/64.
The apparent new pass, `irq_fpu_usable`, had byte-identical ELF in both arms
(SHA-256 `10f92f72643c9b1e32b0aaf6741ef8db5b0a75c06a79fd1ef071b8a7f5cbddf0`).
Both raw cases have `LOAD_RESULT 0` and the matching zero case status.
Two boot clocksource messages split the control's `PROGRAM ... PASS fd=6`
record, causing a false rejection. Rejoining those messages only within the
program-status span restores the FD record. Corrected counts are
**219/64 → 219/64 (+0/+0)**, not a compiler gain. Original logs, the original
parser/coverage and corrected coverage are retained. The selector-only
8-function pilot and the preserved-binding 22-function pilot also had no
admission gain without the signed-offset layout; their evidence is retained
under `results/s-busybox-graph-arguments-20261003/` and
`results/s-busybox-graph-args-preserved-20261003/`.

The census parser now handles that observed status split while retaining the
positive program FD, successful load and matching zero case-status checks.
It does not clean or rewrite verifier diagnostics. Host regressions cover
wrong IDs, failed loads, negative FDs, failed case status and missing program
records. The caller regression covers required interior inputs despite an
already selected output, copied pointer inputs, unchanged source bodies,
nullable inputs and unsupported copy extents. Existing graph/field tests,
Python compilation and CLI checks pass. Host checks are not verifier or
execution evidence.
