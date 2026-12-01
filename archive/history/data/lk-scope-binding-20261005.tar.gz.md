# lk-scope-binding-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-scope-binding-20261005.tar.gz`. Run date 2026-10-05 (name); workstream LK; stored allocation 94,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/I/M3/S scope-placement handoff (2026-10-05):** LK's C++ planner and
> `scope-inventory --native-addresses` now recover explicit stock preempt/RCU
> effects from constant `direct-native` inventories with matching symbol
> identity. Old conversion loses both opener effects and reports zero pairs;
> current and already-cut replay report two pairs, two global/two static ordinary
> members. Runtime candidates and missing/mismatching identities establish no
> pair. Selected component declarations/compiled definitions do not inherit a
> native scope effect from their name. Reports remain optional; unmatched
> component boundaries remain global and stock-rejected. No body/call/counter
> rewrite or native permission change. New U BTF context-pair wrappers remain
> outside this explicit-effect inventory.
> I fault lowering already makes all four fixture members private, so final
> old/new counted ELF bytes are identical: **no admission or R running gain**.
> Canonical 09ec/#1 KVM admits counted **2 programs / 6 fixtures**, verifier
> 435+275 us, plus an ordinary 2/6 control; unmatched scope rejects. Existing
> #108 KVM compares both objects: **4 loaded / 6 unique fixture functions /
> 96 comparisons**, exactly **96 counted native transitions per object**, two
> joined pairs and duplication 1.0 per object. **Costs unmeasured / linked
> BusyBox composed 0 / gain 0**; full linked publication/L1 import emission
> remain open. Raw `results/lk-scope-binding-20261005.tar.gz` includes initial
> aggregate-return/BTF and counter-reader failures; valid diagnostic keeps LLVM
> arguments and uses existing C++ ABI description. R's s [context excerpt ends]

Recorded command/input/tool observations:

- `lk-scope-binding-20261005/canonical/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `lk-scope-binding-20261005/canonical/console.log`: Booting from ROM...
Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 20:19:09 UTC 2026
- `lk-scope-binding-20261005/canonical/guest-command.txt`: qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel /workspaces/canonical/20261005-09ec4fd40/image.bzImage -initrd /workspaces/repository/.build/lk-component-linker/component-admission/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot

Observed results (source statements, including failed attempts):

- `lk-scope-binding-20261005/canonical/console.log`: LK_COMPONENT_HARNESS_FAIL function info allocation
- `lk-scope-binding-20261005/canonical-final/console.log`: libbpf: prog 'lk_scope_unbalanced': BPF program load failed: -EINVAL
- `lk-scope-binding-20261005/canonical/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `lk-scope-binding-20261005/canonical/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `lk-scope-binding-20261005/canonical/console.log`: libbpf: BTF loading error: -EINVAL
- `lk-scope-binding-20261005.tar.gz:artifact-counts`: member_bytes=399320
- `lk-scope-binding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=13
- `lk-scope-binding-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 163 regular files and read 119 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- lk-scope-binding-20261005/dispatch/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-scope-binding-20261005/execution/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-scope-binding-20261005/execution-counted/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review
- lk-scope-binding-20261005/execution-final/test-returns.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [lk-scope-binding-20261005.tar.gz.001.csv](lk-scope-binding-20261005.tar.gz.001.csv).
