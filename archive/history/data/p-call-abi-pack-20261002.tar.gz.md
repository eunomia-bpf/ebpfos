# p-call-abi-pack-20261002.tar.gz

Recorded 2026-10-10 from `results/p-call-abi-pack-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 4,374,528 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tools/componentizer/plan/README.md](../../../tools/componentizer/plan/README.md):

> ```sh
> mkdir -p results/p-call-abi-pack-20261002
> clang++ -fPIC -shared -O2 -Wall -Wextra -Werror -Wno-unused-parameter \
>   tools/componentizer/plan/call_abi_pack.cpp \
>   -o results/p-call-abi-pack-20261002/call-abi-pack.so \
>   $(llvm-config --cxxflags --ldflags --libs core passes) -Wl,-z,defs
> python3 tools/componentizer/plan/test_call_abi_pack.py \
>   --plugin results/p-call-abi-pack-20261002/call-abi-pack.so
> python3 tools/componentizer/plan/call_abi_pack_trial.py \
>   --round results/p-kop-20261001/whole-tree-round-16 \
>   --plugin results/p-call-abi-pack-20261002/call-abi-pack.so \
>   --out results/p-call-abi-pack-20261002/trial
> ```
> `register_frontier.py` joins a whole-tree round's saved llc register errors
> to the retargeted LLVM IR via `!srcloc`, then ranks the first failing asm
> forms by semantic class. It counts candidate classes and source units
> separately; this is a diagnostic report, not a lowering or verifier result.
> `global_preflight.py` also writes `released-functions.tsv`: exact link unit,
> function ID/name, and the formerly blocking source function for closures
> released by the proposed table. This list can drive targeted codegen; release
> from preflight is not codegen or verifier admission.
> The real KVM guest loader reached no verifier program in round 1: 20 objects
> could not resolve external BTF, two used unsupported extern sections, one
> lacked a BPF program type, and one contained no recognized program. A
> successful libbpf `bpf_object__load()` with no programs is not a verifier pass.
> The x86 front end preserves the x86 ABI; sampled `file` (184 bytes) and
> `eventfd_ctx [context excerpt ends]

Recorded command/input/tool observations:

- `p-call-abi-pack-20261002/trial/fs/fat/dir.c_fat_dir_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/p-call-abi-pack-20261002/trial/fs/fat/dir.c_fat_dir_operations/packed.ll -o results/p-call-abi-pack-20261002/trial/fs/fat/dir.c_fat_dir_operations/packed.o

Observed results (source statements, including failed attempts):

- `p-call-abi-pack-20261002/trial/fs/libfs.c_empty_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3592:9: in function empty_dir_readdir i32 (ptr, ptr): 0x5c5c532f1d60: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5c5c530c3030, 0x5c5c532f22a0, undef:i64, kernel/include/linux/fs.h:3592:14 @[ kernel/include/linux/fs.h:3603:8 @[ kernel/fs/libfs.c:1753:2 ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/libfs.c_empty_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3597:9: in function empty_dir_readdir i32 (ptr, ptr): 0x5c5c532f2000: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5c5c530c3030, 0x5c5c53327070, undef:i64, kernel/include/linux/fs.h:3597:14 @[ kernel/include/linux/fs.h:3608:8 @[ kernel/fs/libfs.c:1753:2 ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/libfs.c_simple_offset_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3592:9: in function offset_readdir i32 (ptr, ptr): 0x5efcf688b8a0: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5efcf665b890, 0x5efcf688bb40, undef:i64, kernel/include/linux/fs.h:3592:14 @[ kernel/include/linux/fs.h:3603:8 @[ kernel/fs/libfs.c:561:7 ] ] too many arguments
- `p-call-abi-pack-20261002.tar.gz:artifact-counts`: regular_files=82
- `p-call-abi-pack-20261002.tar.gz:artifact-counts`: member_bytes=6356553
- `p-call-abi-pack-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 452 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 82 regular files and read 54 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-call-abi-pack-20261002.tar.gz.001.csv](p-call-abi-pack-20261002.tar.gz.001.csv).
