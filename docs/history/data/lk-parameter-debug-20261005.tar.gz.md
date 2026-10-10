# lk-parameter-debug-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-parameter-debug-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 114,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/I/M3/S optimized-BTF handoff (2026-10-05):** C++ return packing
> records its generated result pointer against its SSA value. The shared C++
> private-parameter correction runs before packing if DAE already ran and in
> the late component finalizer afterward. Exact producer types survive;
> missing/fragment/conflicting descriptions and public contracts remain
> unresolved/unchanged. Executable sections and non-debug LLVM are identical
> across old/current; either partial fix leaves the wrong two-argument BTF.
> The real full-O2 scope fixture now retains its actual one-pointer helpers.
> Regression, intrinsic/record, repeated-object, import-BTF and ABI controls
> pass, including 200,000 wide-frame host comparisons. The new test is in the
> host aggregate; no full aggregate rerun is claimed. Canonical 09ec/#1 KVM:
> **2 loaded / 6 admitted fixtures / global entries 2, static members 4 /
> verification 370+311 us**. Old optional BTF is discarded, two programs still
> load, inventory then aborts: no measured admission gain. Unchanged #108 KVM:
> **2/6 / 48 comparisons / exactly 96 counted native transitions / 840+331 us**.
> Duplication **1.0**, scope pairs **2** in both positive runs. **Costs unmeasured /
> linked BusyBox composed 0 / gain 0**. General non-sleepable L1 import emission
> and full linked publication remain open. Raw
> `results/lk-parameter-debug-20261005.tar.gz` retains initial failures; own
> completed scratch is removed after archiving. No removed generator called.

Recorded command/input/tool observations:

- `lk-parameter-debug-20261005/before-load/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-parameter-debug-20261005/before-load/console.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 20:19:09 UTC 2026
- `lk-parameter-debug-20261005/before-load/guest-command.txt`: qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel /workspaces/canonical/20261005-09ec4fd40/image.bzImage -initrd /workspaces/repository/.build/lk-component-linker/component-admission/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot

Observed results (source statements, including failed attempts):

- `lk-parameter-debug-20261005/before-load/console.log`: LK_COMPONENT_HARNESS_FAIL function info allocation
- `lk-parameter-debug-20261005/frame-initial-failure.log`: LLVM ERROR: Broken module found, compilation aborted!
- `lk-parameter-debug-20261005/abi-debug.log`: producer result argument named; private/global BTF matches callable visibility; idempotent; executable bytes unchanged
- `lk-parameter-debug-20261005/abi-existing.log`: assert ("pair_result", 2) in missing_parameters(out / "control.o")
- `lk-parameter-debug-20261005/before-load/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-parameter-debug-20261005.tar.gz:artifact-counts`: regular_files=105
- `lk-parameter-debug-20261005.tar.gz:artifact-counts`: member_bytes=643973
- `lk-parameter-debug-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=21

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 105 regular files and read 58 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-parameter-debug-20261005/current-only/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-parameter-debug-20261005/execution/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-parameter-debug-20261005/host/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-parameter-debug-20261005/inputs/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-parameter-debug-20261005.tar.gz.001.csv](lk-parameter-debug-20261005.tar.gz.001.csv).
