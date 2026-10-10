# docs-cleanup-barrier-scratch-contention-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-barrier-scratch-contention-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/barrier-scratch-contention/README.md](../../../experiments/proto/barrier-scratch-contention/README.md):

> Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 (2026-10-03), GCC 13.3/GNU ld 2.42. Module uses matching current headers/configuration. Component/controller Clang 18.1.3, BPF v3, existing libbpf. No canonical copies. Full report/reproduction. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: stopped after admission, before timing: a guessed internal map name failed.
- `original-report.md`: Lookup by ELF section `.data` repaired setup; failed evidence remains.
- `original-report.md`: Result: 21 million operations, zero return errors or changes to nine
- `original-report.md`: result accounting, interrupts and VM scheduling; host placement was
- `original-report.md`: summary; these costs do not isolate instruction latency.
- `current-report.md`: **Result:** 21 million operations, zero return errors/value changes across nine initialized words; CPUs preserved; four-worker intervals overlap. Stock admits 19 BPF instructions/98 JIT bytes; both disassemblies retain locked OR.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `current-report.md`: First run admitted but stopped before timing: guessed `component.data` differed from libbpf's `componen.data`. ELF-section `.data` lookup repaired setup; [existing lesson](../../../docs/lessons/internal-data-map-section-lookup.md). [Failed raw](../../../results/px3-barrier-scratch-20261010-01/) retained; [successful compressed raw](../../../results/px3-barrier-scratch-20261010-02/) includes sources/build, native/BPF/JIT disassembly/bytes, consoles, verifier/kernel archives, samples/summary.

The extract contains 19 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-barrier-scratch-contention-20261010.tar.gz.001.csv](docs-cleanup-barrier-scratch-contention-20261010.tar.gz.001.csv).
