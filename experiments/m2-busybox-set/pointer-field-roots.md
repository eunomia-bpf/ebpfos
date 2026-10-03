# Shallow pointer-field caller bindings on the BusyBox set

The matching 993-function BusyBox set now emits **221 BPF objects** and
admits **63 functions with the stock verifier**. The isolated caller-binding
change is **+0 compiled / +4 admitted** against the same-IR control
(221 compiled, 59 admitted). No compiled or admitted function is lost.
These are synthetic-entry admissions, not compiled functions substituted
into the live BusyBox path. Runtime `D_L` is unchanged.

| Same-IR arm | BPF compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Ordinary checked map roots | 221 | 59 |
| Shallow pointer-field stack roots | 221 | 63 |
| This rule | 0 | +4 |

## Generic compiler rule

The preceding S set's largest verifier failure class was invalid memory
access (69 functions). A pointer loaded from a diagnostic map is a scalar;
it cannot supply a typed child object. The entry-root pass now optionally
constructs a shallow caller stack object using the target's LLVM accesses.
It copies unknown scalar data from the ordinary map root and fills aligned
pointer fields with separately checked map-value pointers. The callee's
instructions, pointer loads and scalar-dependent branches remain unchanged.
The stock verifier follows the pointer spills and checks all actual accesses.
No function names select the rule; no kernel or verifier changes are involved.

Enable it with whole-kernel `--entry-pointer-fields`, or
`P_ROOT_POINTER_FIELDS=1` when invoking the root pass directly. It applies
to arguments already selected by the existing root rule. Dynamic or negative
root offsets, unaligned pointer fields, root memory intrinsics or assembly,
insufficient keys, and excessive object extents keep the map-root control.
Child pointers are one level deep; calls and deeper pointer fields are not
summarized. The stock verifier retains responsibility for the complete frame,
initialization, nested accesses, pointer escapes and loops.

The four new admissions are:

| Executed function | Argument | Caller object bytes | Child fields |
| --- | ---: | ---: | ---: |
| `avg_vruntime` | 0 | 88 | 1 |
| `vruntime_eligible` | 0 | 88 | 1 |
| `timestamp_truncate` | 2 | 32 | 1 |
| `tracefs_d_revalidate` | 2 | 128 | 1 |

This diagnostic contract does not establish Linux object identity, aliasing,
lifetime, synchronization or native caller equivalence. Arena compat safety
is isolation, not verification. It is not a live takeover binding.

## Matching-image KVM evidence

The executed names are from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`.
Image SHA-256 is
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The existing `.build/s-busybox-counter-fields/bzImage` and matching IR at
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc` are reused.
No kernel build directory or large image copy was created.

Both arms use Clang/LLVM 18.1.3 and stock Linux 7.1.8 verification, including
its unchanged 1,000,000 complexity limit. Existing F/P/U plugins, maps, tables
and bound imports are frozen from compiler snapshot `3a0298ea`; both arms
include S's committed counter rule (`c434c50b`) and M3's committed wide-product
shift rule (`8f6cd71e`). Both use this same entry-root plugin, with its new
binding disabled in the control. Caller-context and IRQ-pair lowering are
off. The entries are synthetic syscall programs with 4096-byte ×16 checked
map values.

All 269 roots that cleared preflight are regenerated once and the identical
unit bitcode feeds both arms. The 724 unchanged unmapped-form preflight stops
are reused. Every emitted object is loaded afresh in six real four-vCPU KVM
guests (`-enable-kvm -cpu host -smp 4`). Each guest records four CPUs,
`F_GUEST_END`, QEMU exit 0 and the matching image hash. `down_read_trylock`
times out in both arms; `name_to_int` additionally times out in the candidate.
Neither timeout is an admission. Invalid-access first failures fall 68→52;
eleven functions advance to pointer-type rejection, one to timeout, and four
to admission. Missing external BTF remains 65.

The minimal guest's final `/f-exit` cannot use `ioperm` and init panics after
`F_GUEST_END`. QEMU exits 0; the shared runner expects the debug-exit status
1 and therefore returns 1. All census load cases have already finished.
The admission counts use their actual loader and stock-verifier results;
they do not claim a successful shutdown or execution of the compiled bodies.

Raw evidence is under `results/s-busybox-pointer-fields-20261003/`:

- `control-shared/coverage.tsv`, `candidate-shared/coverage.tsv` and
  `newly-admitted.tsv` contain the complete census and four-function delta.
- `*/guests/*/guest.log`, `kernel-image.sha256`, `qemu-exit-code.txt` and
  `initramfs.cpio.gz` retain the load evidence and guest input.
- `paired-shared.py`, `run-driver.py`, `root-candidate.cpp` and
  `koperation-ids.tsv` retain the compiler recipe; replay with
  `python3 results/s-busybox-pointer-fields-20261003/paired-shared.py`.
  The saved driver runs the existing MOV32 fallback and wide-shift pipeline,
  with the committed case-ID parser fix. Both final coverage tables were
  reprocessed from unchanged logs; `coverage-original-parser.tsv` is retained.
  Counts and admitted identities do not change.
- Generated assembly is compressed in place as `*/work/*/*.s.gz`.
  Per-unit IR is deleted after both arms finish compiling it; unpacked guest
  trees are removed after their archives are saved. Assembly compression
  reclaims about 4.4 GB across the diagnostic and final pairs.

An earlier independent-extraction pair (`control-full`, `candidate-full`)
also measured 59→63 admissions, but emitted 214→215 objects. A same-IR
four-function check (`focus-same-ir.py`) reproduced identical compilation
outcomes in both arms, including functions where the new binding did not
apply. The splitter enumerates pointer-keyed sets when constructing a unit,
so separate extractions can change function order and LLVM fallback outcomes.
That earlier object-count difference is not credited to this rule. The
reported metric uses the final same-IR pair and includes M3's newer ABI rule.

Host checks pass:
`python3 tools/componentizer/plan/entry_root/test_pointer_fields.py
.build/s-busybox-pointer-fields/root.so`, the existing guest-parser
regression, Python compilation and the census CLI help check. The compiler
regression compares source callee bodies and exercises unsupported extents,
alignment, exhausted child keys and disabled construction. Host checks are
not execution or verifier-admission evidence.
