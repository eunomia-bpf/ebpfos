# m2-assembly-dependencies-20261007.tar.gz

Recorded 2026-10-10 from `results/m2-assembly-dependencies-20261007.tar.gz`. Run date 2026-10-07 (name); workstream M2; stored allocation 503,808 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tools/componentizer/idioms/README.md](../../../tools/componentizer/idioms/README.md):

> `assembly_calls.cpp` reads the original x86_64 module without changing it.
> LLVM MC instruction descriptors identify calls and branches, including those
> in alternative sections. Single-symbol targets are recorded with their opcode
> and expression; register/memory/immediate/arithmetic targets remain unresolved.
> Local/temporary labels do not add callee edges. Module assembly is inventoried
> separately, without inventing an IR caller for its instructions.
>
> ```sh
> python3 experiments/m2-busybox-set/assembly_calls.py \
>   --out results/m2-assembly-dependencies-20261007 --publish
> python3 tools/componentizer/idioms/test_assembly_calls.py \
>   --census .build/m2-idiom-census/assembly-calls
> ```
>
> The milestone runner includes this census by default; `--reuse-assembly`
> uses a completed structured input. The supplemental dependency envelope adds
> observed named transfers and all of their known dependencies but leaves every
> assembly site open. Raw LLVM operand templates are not expanded or bound to
> fake registers or CPU state. Parser failure, unexpanded-template and data
> emission flags are retained; literal targets from partial blocks are possible
> dependencies only. Embedded bytes are not disassembled. Successful MC parsing
> is neither semantic instruction lifting nor a KOperation/stock admission proof.
> The original headline/conditional-coverage graph is unchanged. This repairs
> the observed omission of assembly callees from plain LLVM call-graph reports;
> it generates no code, dispatch, native binding or authority.

Recorded command/input/tool observations:

- Inspection scope: `raw absent at inspection; no output reconstructed`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-assembly-dependencies-20261007.tar.gz.001.csv](m2-assembly-dependencies-20261007.tar.gz.001.csv).
