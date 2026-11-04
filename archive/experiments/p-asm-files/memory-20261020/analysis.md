# Lifted memory functions: stock admission and separate KVM execution

**1,024/1,024 separate-native/eBPF comparisons match**, with zero differences
against the byte-array model. All 2,097,152 compared destination/source bytes
agree, including overlap, zero length and untouched guards. The original
`memmove`, `memset` and `memset_orig` bodies come from the canonical assembled
Linux objects, decoded by the rebuilt LLVM 18.1.3 MC lifter. No replacement
function or native-function import is supplied. `llvm-nm --undefined-only`
finds no undefined symbols in the BPF object.

Canonical stock Linux `2d3e88d9f` admits the complete four-function object:
the driver and all three lifted source bodies. Its verifier processes 369,038
instructions with the unchanged 1,000,000 limit; JIT code totals 8,422 bytes.
Syscall test-run then returns `-524`, so that guest contributes admission only.
The identical object executes on existing L1 Linux 7.1.8 #6, image SHA256
`e889334f16de13ede6fb42963758b99fa94b9fd016e1ee7588d0450b1286d9ae`.
Native assembly executes separately on the canonical stock image, with the
same 1,024 input requests. Both guests use four vCPUs. The L1 verifier records
the same processed count; its transport support is separate from the stock
admission result. No kernel is changed or rebuilt by this run.

The test covers 380 distinct lengths from 0 to 765, several source/destination alignments,
equal addresses, overlapping moves in both directions, and disjoint copies.
Both 1,024-byte buffers are compared in full. The fixture supplies private
map buffers; real Linux caller contexts, arbitrary-address faults, timing and
whole-kernel execution are unmeasured. These are fresh checks of existing
instruction lowerings, not new whole-image admissions or a new closure headline.
The [canonical structural rerun](../closure-20261020/analysis.md) records two
existing callers leaving the missing-body barrier and their next barrier.

Two runner repairs were required: shared compiler plugins now include/link
their transitive libbpf dependencies, and the overlap family lifts both actual
fill entries from the assembled object. The first attempt fails at missing
`bpf/btf.h`; the next reaches another missing include in the subprogram plugin.
After those repairs, a KVM attempt stops in libbpf because the selected input
omits the `memset` definition. The complete selection then admits on stock,
but test-run is unsupported there. Its unchanged object/runner/initramfs are
replayed on the existing L1 image; the decoded output matches the retained
native output and the independent byte model. Failed attempts are retained.

Raw runs:

- `results/p-asm-memory-20261020/`: first compiler preparation failure.
- `results/p-asm-memory-20261020-retry/`: later subprogram-plugin failure.
- `results/p-asm-memory-20261020-fixed/`: native output and missing-body KVM failure.
- `results/p-asm-memory-20261020-complete/`: full lift/build commands, original
  native output, canonical stock admission and unsupported test-run.
- `results/p-asm-memory-20261020-execution/`: actual L1 command/image/object
  identity, raw KVM output, verifier log, execution log and numeric summary.
- `results/p-asm-refresh-20261020/`: build commands and orchestrator logs.

[Counts and exact identities](counts.csv), [all bounded cases](cases.csv).
The replay consumes `.build/p-asm-memory-20261020-complete/closure.o` and its
`bpf-initramfs.gz`; the complete run's `commands.json` reconstructs them with
`run-weights.py --pilot memory --memory-copy-symbol memmove --memory-overlap
--pointer-state`, the canonical source objects and the execution image above.
