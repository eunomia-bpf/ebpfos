# u-tagged-fixed-20261006.tar.gz

Recorded 2026-10-10 from `results/u-tagged-fixed-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 14,319,616 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md](../../archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md):

> The split encodes each cut native call as an exact-address `inttoptr` call
> with a `direct-native` target record. The initial context pass recognized
> only a named declaration call, so it missed this cut form. It now checks the
> recorded name and debug prototype against the declaration, and the call
> address against the matching-image linker map before replacing a paired
> lock/unlock. On the extracted `list_lru_del` unit, the old pass emitted zero
> wrapper calls and the corrected pass emitted both acquire and release calls;
> changing the lock address by one byte left both native calls untouched. This
> is a host LLVM check, not stock admission. Raw symbol tables and image hash:
> `results/u-cut-direct-pairs-20261006.tar.gz`. A same-image corrected cohort
> run is in `results/u-tagged-fixed-20261006/`.

Recorded command/input/tool observations:

- `u-tagged-fixed-20261006/12282-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/u-effect-active/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/candidate-work/functions/12282/entry.bc -o /workspaces/repository/.build/u-effect-active/candidate-work/functions/12282/entry-0.bc
- `u-tagged-fixed-20261006/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Tue Oct  6 09:07:41 UTC 2026
- `u-tagged-fixed-20261006/12660-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/u-effect-active/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/candidate-work/functions/12660/entry.bc -o /workspaces/repository/.build/u-effect-active/candidate-work/functions/12660/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-tagged-fixed-20261006/12282-entry-0.log`: LLVM ERROR: publish_entry_nonstruct_pointer_result
- `u-tagged-fixed-20261006/14445-codegen.log`: error: kernel-src/fs/binfmt_elf.c:1162:18: in function load_elf_binary void (ptr, ptr): 0x5c99182aa260: i64 = GlobalAddress<ptr @elf_load> 0, kernel-src/fs/binfmt_elf.c:1162:18 too many arguments
- `u-tagged-fixed-20261006/12282-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/u-effect-active/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-effect-active/candidate-work/functions/12282/entry.bc -o /workspaces/repository/.build/u-effect-active/candidate-work/functions/12282/entry-0.bc
- `u-tagged-fixed-20261006/14105-6.log`: indirect_target	__SCT__x86_pmu_stop_scheduling	hw_failure_emergency_action_func	native_import
- `u-tagged-fixed-20261006.tar.gz:artifact-counts`: regular_files=34487
- `u-tagged-fixed-20261006.tar.gz:artifact-counts`: member_bytes=40623008

The extract contains 126,234 observation/field/table rows from 1753 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 34,487 regular files and read 18,120 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-tagged-fixed-20261006.tar.gz.001.csv](u-tagged-fixed-20261006.tar.gz.001.csv), [u-tagged-fixed-20261006.tar.gz.002.csv](u-tagged-fixed-20261006.tar.gz.002.csv), [u-tagged-fixed-20261006.tar.gz.003.csv](u-tagged-fixed-20261006.tar.gz.003.csv), [u-tagged-fixed-20261006.tar.gz.004.csv](u-tagged-fixed-20261006.tar.gz.004.csv), [u-tagged-fixed-20261006.tar.gz.005.csv](u-tagged-fixed-20261006.tar.gz.005.csv), [u-tagged-fixed-20261006.tar.gz.006.csv](u-tagged-fixed-20261006.tar.gz.006.csv), [u-tagged-fixed-20261006.tar.gz.007.csv](u-tagged-fixed-20261006.tar.gz.007.csv), [u-tagged-fixed-20261006.tar.gz.008.csv](u-tagged-fixed-20261006.tar.gz.008.csv), [u-tagged-fixed-20261006.tar.gz.009.csv](u-tagged-fixed-20261006.tar.gz.009.csv), [u-tagged-fixed-20261006.tar.gz.010.csv](u-tagged-fixed-20261006.tar.gz.010.csv), [u-tagged-fixed-20261006.tar.gz.011.csv](u-tagged-fixed-20261006.tar.gz.011.csv), [u-tagged-fixed-20261006.tar.gz.012.csv](u-tagged-fixed-20261006.tar.gz.012.csv), [u-tagged-fixed-20261006.tar.gz.013.csv](u-tagged-fixed-20261006.tar.gz.013.csv), [u-tagged-fixed-20261006.tar.gz.014.csv](u-tagged-fixed-20261006.tar.gz.014.csv), [u-tagged-fixed-20261006.tar.gz.015.csv](u-tagged-fixed-20261006.tar.gz.015.csv), [u-tagged-fixed-20261006.tar.gz.016.csv](u-tagged-fixed-20261006.tar.gz.016.csv).
