# Per-CPU counter fields on the matching BusyBox set

On the same 993 BusyBox-executed functions, BPF compilation rises from
**159 to 215 (+56)**; stock-verifier admissions stay **59 (+0)**. No previously
compiled or admitted function is lost. This is a compiler-coverage gain,
with no increase in the main admitted-function count.

| Paired arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Frozen compiler control | 159/993 | 59/993 |
| Generic counter fields | 215/993 | 59/993 |
| Change | +56 | 0 |

The generic machine pass now lowers `incq`, `decq`, and `decl` counter
operands through the existing typed current-CPU pointer path. It accepts
fields of named per-CPU objects and pointers loaded from native fields,
preserving every GEP and the increment/decrement operation. The old counter
rule accepted only an unoffset named global. No per-function cases, kernel
changes, or verifier changes are involved.

Both memory operands must identify the same counter. The compiler emits
stock `bpf_this_cpu_ptr` (helper 154) followed by the width-specific BPF
atomic, as in the existing named-global counter rule. The stock verifier
must establish per-CPU provenance, access bounds, write permission, and
atomic alignment. This lowering does not manufacture a typed native pointer
from a scalar address. Unsupported bases and mismatched operands are left
unchanged.

Per-CPU assembly dominates the remaining x86 compiler blockers. This rule
reduces the codegen inline-asm first-failure class from 107 to 36. Fifty-six
functions newly emit BPF, while 15 advance to other codegen failures. Of the
56 new objects, 55 fail in libbpf before verifier analysis because static
tracepoint trampolines have no external BTF; `mnt_put_write_access` reaches
a stock pointer-type rejection. Missing-BTF failures rise 4→59. Unmapped
preflight closures remain 724. The compiler improvement therefore does not
improve admission: the tracepoint import and pointer contracts remain open.

## Paired matching-image run

The selection is the 993 BusyBox-executed names in
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`.
Trace, linked LLVM IR, and load guests all match image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The image is saved outside results in
`.build/s-busybox-counter-fields/bzImage`; the reused IR is
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`.
No new kernel build directory was created.

The paired driver freezes all existing plugins, maps, form tables and bound
imports from `results/u-busybox-cmpxchg8-20261003/candidate/`; only the
candidate machine plugin differs. The existing compiler snapshot is
`3a0298ea2bbbb90a7a5a548f06c44e9004a065b0`, with its separately saved byte
compare-exchange machine plugin (committed as `dd6f576f`). Both arms use
Clang/LLVM 18.1.3, synthetic syscall entries, 4096-byte ×16 checked roots,
and the stock Linux 7.1.8 verifier with its 1,000,000 complexity limit.
Caller-context lowering is off in both arms to isolate this rule.

Both arms reuse the 724 unchanged preflight stops, regenerate all 269 roots
that cleared preflight, and load every emitted BPF object afresh in real
four-vCPU KVM (`-enable-kvm -cpu host -smp 4`). Raw sources, recipe,
compilation logs, coverage, objects and guest logs are under
`results/s-busybox-counter-fields-20261003/`:

- `control-full/coverage.tsv` and `candidate-full/coverage.tsv` cover the
  entire selected set, including the cited unchanged preflight stops.
- `control-full/guests/*/guest.log` and `candidate-full/guests/*/guest.log`
  record loader and stock-verifier results; their `initramfs.cpio.gz` files
  retain the exact guest input. Generated BPF assembly in `*/work/*/*.s.gz`
  is compressed in place, recovering about 1.8 GB.
- `paired.py`, `machine-{control,candidate}.cpp`, and
  `koperation-ids.tsv` retain the experiment recipe and sources. Replays use
  `python3 results/s-busybox-counter-fields-20261003/paired.py control-repeat`
  and the same command with `candidate-repeat`, reusing the saved plugins
  and matching image.

All five full-run guests (two control, three candidate) report four CPUs,
`F_GUEST_END`, QEMU exit 0, and the matching image hash. The same case times
out during verification in both arms and counts as neither admission nor
rejection. `newly-compiled.tsv` lists every newly emitted function.

The control log contains an RCU-stall report that splits the BEGIN, OBJECT,
and loading-object lines for `pcpu_block_update`. The old parser attached
its pass to the preceding `pcpu_free_area` rejection. The parser now recovers
the boundary from libbpf's intact object-license line and requires the
passing loader status to name the same case. Both coverage tables were
reprocessed from unchanged guest logs; original tables remain as
`coverage-original-parser.tsv`. The aggregate counts do not change, and the
corrected identities show no lost admissions. The regression
`python3 tools/componentizer/whole_kernel/test_guest_results.py` passes.

The host compiler regression passes:
`python3 tools/componentizer/imports/test_machine_counters.py
.build/s-busybox-counter-fields/machine.so`. It checks address preservation
for named fields, loaded fields and loaded bases, and leaves unknown bases
and mismatched memory operands unchanged. This host check is not verifier
or execution evidence.

These are synthetic-entry load results, not compiled BusyBox takeover or
live execution of per-CPU counter updates. Arena compat isolation is not
verification. Runtime `D_L` is unchanged.
