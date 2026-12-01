# v-memory-inline-attribute-20261011.tar.gz

Recorded 2026-10-10 from `results/v-memory-inline-attribute-20261011.tar.gz`. Run date 2026-10-11 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/MEMORY-INLINE-SCREEN-20261011.md](../../../experiments/v-verifier/MEMORY-INLINE-SCREEN-20261011.md):

> Key data and
> paired observations cite
> `results/v-memory-inline-attribute-20261011/`, compressed as its adjacent
> `.tar.gz`: frozen compiler/candidate, selected source and lowering, executed
> artifacts and guest logs. Canonical IR/BTF/images remain references.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-memory-inline-attribute-20261011/compiler-source/tools/componentizer/BTF-TYPES.md`: and tags, a skipped ABI mismatch, and repeated-pass idempotence:
- `v-memory-inline-attribute-20261011/compiler-source/tools/componentizer/idioms/README.md`: now passes with 32 bytes of backing rather than 64; 16 bytes remain rejected.
- `v-memory-inline-attribute-20261011/artifacts.json`: artifacts/frozen-lowering/loop-counts.so.bytes=129480
- `v-memory-inline-attribute-20261011/artifacts.json`: artifacts/frozen-lowering/loop-counts.so.sha256=fcdfd7aa2c4b9b276eff11a330984bfa65d2b701e06ada0ade92c848f1b9fc7a
- `v-memory-inline-attribute-20261011/baseline-bound-prepare.log`: CURSOR_RESULT_CONTRACTS functions=0
- `v-memory-inline-attribute-20261011/scoped-lower.log`: {"arm": "baseline", "function": "__vfs_setxattr_noperm", "stage": "codegen", "message": "error: kernel-src/fs/xattr.c:257:11: in function __vfs_setxattr_noperm i32 (ptr, ptr, ptr, ptr, ptr): 0x5fb20436eb10: i64 = GlobalAddress<ptr @__vfs_setxattr> 0, kernel-src/fs/xattr.c:257:11 too many arguments\n\n", "compiled": false, "input_sha256": "197723a7db618e3d68753d060f687a5998a840b30c2f9f9162f7339842ab9992"}
- `v-memory-inline-attribute-20261011/scoped-lower.log`: {"arm": "candidate", "function": "update_iter", "stage": "codegen", "message": "error: kernel-src/kernel/kallsyms.c:629:12: in function update_iter i32 (ptr, i64): 0x5e22f0c95270: i64 = GlobalAddress<ptr @ftrace_mod_get_kallsym> 0, kernel-src/kernel/kallsyms.c:629:12 @[ kernel-src/kernel/kallsyms.c:713:6 @[ kernel-src/kernel/kallsyms.c:728:10 ] ] too many arguments\n\n", "compiled": false, "input_sha256": "91a2076dcb0f83794711848213f879052af2d75336e0fa73b5a498c457fe86f1"}
- `v-memory-inline-attribute-20261011/scoped-lower.log`: {"arm": "candidate", "function": "__vfs_setxattr_noperm", "stage": "types", "message": "bpf_full_fences lowered=0 functions=0 scratch_bytes=0\npointer_result_abi xattr_resolve_name\npointer_result_abi bad_inode_lookup\npointer_result_abi bad_inode_get_link\npointer_result_abi bad_inode_get_acl\npointer_result_abi bad_inode_mkdir\nADDRESS_VALUE_ARGUMENTS strncmp arguments=2 unused=0 read=2\nADDRESS_VALUE_ARGUMENTS strcmp arguments=2 unused=0 read=2\nADDRESS_VALUE_ARGUMENTS xattr_resolve_name arguments=1 unused=0 read=1\nSCALAR_ARG_PACKETS functions=4 calls=4 parameter_projections=0 address_values=5\nunresolved indirect call in __vfs_

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 932 regular files and read 104 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- v-memory-inline-attribute-20261011/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-memory-inline-attribute-20261011/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [v-memory-inline-attribute-20261011.tar.gz.001.csv](v-memory-inline-attribute-20261011.tar.gz.001.csv), [v-memory-inline-attribute-20261011.tar.gz.002.csv](v-memory-inline-attribute-20261011.tar.gz.002.csv), [v-memory-inline-attribute-20261011.tar.gz.003.csv](v-memory-inline-attribute-20261011.tar.gz.003.csv).
