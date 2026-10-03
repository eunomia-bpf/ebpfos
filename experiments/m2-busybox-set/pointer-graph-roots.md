# Pointer graphs across compiled calls on the BusyBox set

On the matching 993-function BusyBox set, the generic graph binding keeps
BPF compilation at **220** and raises stock-verifier admissions from
**63 to 64 (+0 compiled / +1 admitted)**. `can_vma_merge_left` is the new
admission. The paired arms have identical compiled IDs; no control or prior
reference admission is lost. These are synthetic-entry admissions, not
compiled BusyBox substitution; `D_L` is
unchanged.

| Same-IR arm | BPF compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Existing shallow binding | 220 | 63 |
| Source-derived pointer graph | 220 | 64 |
| This rule | 0 | +1 |

## Generic rule

The preceding set's largest verifier first-failure class was invalid access
(52 functions); missing external BTF (65) is separate import work. Some
invalid stack reads are classified as pointer-type failures. The shallow
caller cannot initialize fields accessed by a compiled callee, or fields
inside a child object. The new rule derives those layouts from the LLVM
call graph and pointer loads, without function-name cases.

Whole-kernel `--entry-pointer-graph` implies `--entry-pointer-fields`.
The pass follows constant-offset loads and pointer arguments to defined
direct callees, including interior pointers. Repeated loads of one field
share a child. Objects containing pointer fields use aligned caller stack
storage; scalar-only leaves keep the checked map storage. Every stack
object receives unknown scalar map contents before its child pointers are
stored. The callee bodies, loads and scalar-dependent branches are unchanged.
No typed pointer is stored into a map value, and the stock verifier checks
the emitted program normally.

The layout walk carries actual constant integer caller arguments through
direct calls and constant integer expressions. A known branch or switch
condition limits layout discovery to reachable successors; an unknown
condition retains all successors. Map loads, globals and pointer values
are never assumed constant. Source blocks and instructions stay intact.

The graph must fit the existing 16 map values and remaining 504-byte caller
object allowance. This reserves space for the lookup key, not a proof of
the entire generated frame. Recursive direct calls, dynamic or negative
offsets, unknown root memory intrinsics or assembly, and excessive layouts
retain the existing shallow binding. Indirect calls, merged paths, returned
aliases and native object ownership are not inferred.

For `can_vma_merge_left`, the root object grows from 88 to 128 bytes because
the compiled callee reads additional fields. The constructed graph has 13
objects, with 368 bytes of stack objects and map-backed scalar leaves. The
original source target and its compiled callee are both checked by the stock
verifier; no callee is replaced with a handwritten implementation. The
final three-function pilot measured 3→3 compiled and 1→2 admitted, then the
full set confirmed the main delta.

The initial graph rule ignored constant caller arguments. Its full paired
run (`results/s-busybox-pointer-graph-20261003/`) was **221/63→221/63**:
it added `can_vma_merge_left` but lost `check_vma_flags`. A focused rerun of
the unchanged objects reproduced both outcomes. The latter load returned
`-EBUSY`, "map is exclusively owned by another BPF program", with zero
instructions processed; this is the existing L1 map-ownership admission
gate, not a reported stock instruction-analysis rejection. That gate was
not changed. The final layout rule uses the entry's actual `gup_flags=0`
argument and constructs an 80-byte, three-object graph instead of the
initial ten-object graph using 456 bytes of stack. It preserves that admission.
This observation does not establish the underlying cause of the initial
map-ownership failure.

This diagnostic input contract does not establish native Linux identity,
aliasing, lifetime, locking or caller equivalence. It cannot supply a live
takeover binding. Arena compat safety is isolation, not verification.

## Matching-image evidence

The selection is the 993 names in
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, matching
image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The saved `.build/s-busybox-counter-fields/bzImage` and IR at
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc` are reused.
No kernel variant or image copy was built.

Both arms use Clang/LLVM 18.1.3 and the stock Linux 7.1.8 verifier with its
unchanged 1,000,000 complexity limit. Existing F/P/U plugins, maps, tables
and bound imports are frozen from `3a0298ea`, with S's committed counter
rule (`c434c50b`) and M3's wide-product rule (`8f6cd71e`) in both arms.
Both use the same new root plugin: shallow fields are enabled in both,
and only graph construction differs. Caller-context and IRQ-pair lowering
remain off, as in the preceding S reference. All entries use the synthetic
syscall ABI and 4096-byte ×16 checked maps.

The 269 preflight-cleared roots are regenerated once; identical unit IR
feeds both arms. The 724 unchanged unmapped-form stops are reused.
The previous S reference emitted 221 objects. This extraction emits 220
in both arms: `_raw_read_lock` now stops at unlowered inline assembly in
`queued_spin_lock_slowpath`; previously it emitted an object but failed
external BTF resolution. This shared extraction/optimization difference is
not attributed to the graph rule. Its raw compiler failure is retained.
All 220 emitted objects in each arm are loaded afresh in six real four-vCPU
KVM guests (`-enable-kvm -cpu host -smp 4`). Each guest records four CPUs,
`F_GUEST_END`, QEMU exit 0 and the matching image hash. The minimal guest's
unsupported final `ioperm` causes an init panic after the census ends; the
shared runner expects debug-exit status 1 and returns 1. Admission claims
come from the completed loader cases, not from shutdown or compiled-body
execution. Timeouts are not admissions.

Raw final evidence: `results/s-busybox-pointer-graph-context-20261003/`:

- `control-shared/coverage.tsv`, `candidate-shared/coverage.tsv`,
  `paired-counts.json` and `newly-admitted.tsv` record the final census.
- `*/guests/*/guest.log`, `kernel-image.sha256`, `qemu-exit-code.txt` and
  `initramfs.cpio.gz` retain actual load results and guest inputs. The saved
  driver uses the committed case-ID attribution fix.
- `paired-shared.py`, `run-driver.py`, `root-candidate.cpp` and
  `koperation-ids.tsv` retain the replay recipe. Replay with
  `python3 results/s-busybox-pointer-graph-context-20261003/paired-shared.py`.
- `control-pilot` and `candidate-pilot` retain the focused pair. Generated
  assembly is compressed as `*/work/*/*.s.gz`, reclaiming about 2.3 GB
  (2,264,075,377 bytes).
  Disposable per-unit IR and unpacked guest inputs are removed; the image
  remains outside results. The plugin reuses
  `.build/s-busybox-pointer-fields/root-graph-v2.so`.

Host checks pass: `test_pointer_graph.py` checks direct-call access extents,
nested spills and unchanged source bodies; dynamic, recursive, oversized
and exhausted-key graphs fall back to the shallow contract. Constant,
unknown and mixed direct-call arguments exercise context propagation
without replacing map-dependent branches with known values.
`test_pointer_fields.py` still passes against the new plugin. The existing
guest-parser regression, Python compilation and census CLI help check pass.
These host checks are not verifier or execution evidence.
