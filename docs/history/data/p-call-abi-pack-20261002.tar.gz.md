# p-call-abi-pack-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-call-abi-pack-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 4,374,528 bytes.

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
> `eventfd_ctx` (48 bytes) sizes match the guest kernel BTF, but whole-tree
> field-layout parity and native pointer provenance remain unproved. Arena
> compat isolation is not verification.
> The table maps 223 of 302 callsite asm forms and classifies 284 of 384
> module directive lines as removable export metadata; neither register
> intrinsic is mapped. Round 1 emitted BPF ELF for 24/139 entry closures. A
> round-2 trial added 13 generic per-CPU and CPU-query import declarations,
> but codegen stayed 24/139 and the KVM guest still reached no verifier
> program. Its trial table is retained as evidence; those mappings are absent
> from the active table because whole-tree pass coverage did not rise.

From [docs/history/retired-experiments/p-planner/call-abi-frontier/frame-trial.md](../../../docs/history/retired-experiments/p-planner/call-abi-frontier/frame-trial.md):

> Applied to all 26 saved round-16 call-ABI failures, the pass verified every
> IR unit and rewrote all 16 direct over-limit calls in 11 components. Four
> `task_mmu` components no longer have a `too many arguments` error, but they
> still fail codegen on other x86 asm or `memset` errors. The other 22 retain
> the indirect call ABI stop. **Zero new BPF ELFs** resulted, so the pass stays
> optional. Raw per-component IR, pass logs, codegen logs and counts are under
> `results/p-call-abi-pack-20261002/trial/`. The fixed 139-candidate baseline
> remains 35 BPF ELF, 0 verifier passes and 0 takeovers; no KVM run was made.

Recorded command/input/tool observations:

- `p-call-abi-pack-20261002/trial/fs/fat/dir.c_fat_dir_operations/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/p-call-abi-pack-20261002/trial/fs/fat/dir.c_fat_dir_operations/packed.ll -o results/p-call-abi-pack-20261002/trial/fs/fat/dir.c_fat_dir_operations/packed.o

Observed results (source statements, including failed attempts):

- `p-call-abi-pack-20261002/trial/fs/libfs.c_empty_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3592:9: in function empty_dir_readdir i32 (ptr, ptr): 0x5c5c532f1d60: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5c5c530c3030, 0x5c5c532f22a0, undef:i64, kernel/include/linux/fs.h:3592:14 @[ kernel/include/linux/fs.h:3603:8 @[ kernel/fs/libfs.c:1753:2 ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/libfs.c_empty_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3597:9: in function empty_dir_readdir i32 (ptr, ptr): 0x5c5c532f2000: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5c5c530c3030, 0x5c5c53327070, undef:i64, kernel/include/linux/fs.h:3597:14 @[ kernel/include/linux/fs.h:3608:8 @[ kernel/fs/libfs.c:1753:2 ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/libfs.c_simple_offset_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3592:9: in function offset_readdir i32 (ptr, ptr): 0x5efcf688b8a0: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5efcf665b890, 0x5efcf688bb40, undef:i64, kernel/include/linux/fs.h:3592:14 @[ kernel/include/linux/fs.h:3603:8 @[ kernel/fs/libfs.c:561:7 ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/libfs.c_simple_offset_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3597:9: in function offset_readdir i32 (ptr, ptr): 0x5efcf688bec0: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5efcf665b890, 0x5efcf68d6220, undef:i64, kernel/include/linux/fs.h:3597:14 @[ kernel/include/linux/fs.h:3608:8 @[ kernel/fs/libfs.c:561:7 ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/libfs.c_simple_offset_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3588:9: in function offset_readdir i32 (ptr, ptr): 0x5efcf68d63e0: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5efcf688b830:1, 0x5efcf688bc20, undef:i64, kernel/include/linux/fs.h:3588:14 @[ kernel/fs/libfs.c:499:9 @[ kernel/fs/libfs.c:515:8 @[ kernel/fs/libfs.c:564:3 ] ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/9p/vfs_dir.c_v9fs_dir_operations_dotl/codegen.log`: <inline asm>:1:5: error: invalid register/token name
- `p-call-abi-pack-20261002/trial/fs/ext4/dir.c_ext4_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3588:9: in function ext4_readdir i32 (ptr, ptr): 0x5c59620b8040: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5c5961dc69a0, 0x5c59620b7b70, undef:i64, kernel/include/linux/fs.h:3588:14 @[ kernel/fs/ext4/dir.c:545:8 @[ kernel/fs/ext4/dir.c:583:7 @[ kernel/fs/ext4/dir.c:147:9 ] ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/ext4/dir.c_ext4_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3588:9: in function ext4_readdir i32 (ptr, ptr): 0x5c59620b8660: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5c5961dc69a0, 0x5c59620b8890, undef:i64, kernel/include/linux/fs.h:3588:14 @[ kernel/fs/ext4/dir.c:545:8 @[ kernel/fs/ext4/dir.c:616:7 @[ kernel/fs/ext4/dir.c:147:9 ] ] ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/ext4/dir.c_ext4_dir_operations/codegen.log`: error: kernel/include/linux/fs.h:3588:9: in function ext4_readdir i32 (ptr, ptr): 0x5c59620b7c50: i64,ch = load<(load (s64) from %ir.<badref>)> 0x5c5961dc69a0, 0x5c59620bb770, undef:i64, kernel/include/linux/fs.h:3588:14 @[ kernel/fs/ext4/dir.c:277:11 ] too many arguments
- `p-call-abi-pack-20261002/trial/fs/ext4/dir.c_ext4_dir_operations/codegen.log`: error: invalid operand in inline asm: '.pushsection .smp_locks,"a"
- `p-call-abi-pack-20261002/trial/fs/ext4/dir.c_ext4_dir_operations/codegen.log`: <inline asm>:6:7: error: invalid operand for instruction
- `p-call-abi-pack-20261002/trial/trial.tsv`: numeric.packed_calls.count=26

The extract contains 511 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 82 regular files and read 53 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-call-abi-pack-20261002.tar.gz.key-001.csv](p-call-abi-pack-20261002.tar.gz.key-001.csv).
