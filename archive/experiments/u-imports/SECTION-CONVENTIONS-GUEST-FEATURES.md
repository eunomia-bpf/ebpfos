# Guest CPU feature capture for x86 alternatives (2026-10-03)

The section pass selects `alt_instr` replacements using the feature bits
that the matching guest kernel uses when patching alternatives. The earlier
vector recorded 318 named bits. The new capture tool loads a small read-only
BPF tracepoint probe in a real four-vCPU KVM guest, reads all 24 words of
`boot_cpu_data.x86_capability` through the stock `bpf_probe_read_kernel`
helper, and writes a 768-bit vector with the image SHA-256. The canonical
runner records the vector SHA-256 in `inputs.json`. The 318 old bits agree
with the guest capture; the new vector resolves previously unrecorded bits,
including FSRS=0. It supplies decisions for the 120 previously unknown
auxiliary sites, 11 FSRS exception-spanning sites, and 14 other unknown-bit
alternative sites in the pinned whole-image inventory. Their instruction
and fault behavior still depend on the corresponding U/P lowerings.

The capture's guest log, bit vector, image hash, and exit code are under
`results/u-features-20261003/guest4/`. Its vector is byte-identical to the
one used by the canonical replay (SHA-256
`23b56099f09353e1eef1ea64929b5a227a34186724d585cc379d0f57eca61d91`). Extracted
`copy_fpstate_to_sigframe` IR passed LLVM verification with the now-selected
`call rep_stos_alternative`, both outer fault labels, and the type-3
exception entry; its active assembly is in
`results/u-sections-20261003/fsrs-real-shape.txt`.

The full 999-function matching-image replay changed only the feature vector
from the preceding exception-spanning alternative run. It used Clang/LLVM
18.1.3, the same pinned P plugin, and three completed real four-vCPU KVM
guest batches with begin/end markers.

| Run | BPF objects | Stock verifier admissions |
| --- | ---: | ---: |
| Prior named feature vector | 260 / 999 | 94 / 999 |
| Full guest feature vector | 261 / 999 | 94 / 999 |

The sole compile gain was `get_fs_type`, whose row has zero inline-assembly
sites. Thus the aggregate moved **+1 compiled / 0 admitted**, while the
demonstrated causal movement from the feature vector was **0 compiled / 0
admitted**. Raw coverage, compiler logs, guest verifier logs, and build key:
`results/u-sections-20261003/canonical-fullfeatures/`. This paired U run
uses its pinned P plugin; its 94 admissions are not the later combined
P/U/Q count in the canonical status report.

Synthetic-entry admission is not live compiled execution. Arena isolation
is not verification. Exception-table stores, MSR/FPU fault types, and
multi-entry FPU alternatives still need their own semantics.
