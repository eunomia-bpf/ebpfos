# u-typed-pointer-stores-20261010

Recorded 2026-10-10 from `results/u-typed-pointer-stores-20261010`. Run date 2026-10-10 (name); workstream U; stored allocation 2,473,984 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tests/typed-pointer-stores/README.md](../../../tests/typed-pointer-stores/README.md):

> ```sh
> python3 -P tests/typed-pointer-stores/run.py \
>   --canonical /workspaces/canonical/20261006-2d3e88d9f \
>   --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
>   --btf .build/u-endstate-kernel/vmlinux \
>   --types-plugin .build/u-typed-pointer-store-control/types.so \
>   --build .build/u-typed-pointer-store-control \
>   --out results/u-typed-pointer-stores-20261010
> ```

Recorded command/input/tool observations:

- Inspection scope: `raw absent at inspection; no output reconstructed`.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 0 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. No raw log was read for this scope record; its CSV row describes the inspection limit. They preserve key observations rather than large raw logs.

Key-data format revision: 2.

Reader inspection version: 1.

Extraction limitations (current raw availability is recorded in the inventory):

- No regular raw files were inspected; excluded targets and absent raw supply no execution evidence.

CSV extracts: [u-typed-pointer-stores-20261010.001.csv](u-typed-pointer-stores-20261010.001.csv).
