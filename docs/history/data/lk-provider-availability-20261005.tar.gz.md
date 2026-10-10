# lk-provider-availability-20261005.tar.gz

Recorded 2026-10-10 from `results/lk-provider-availability-20261005.tar.gz`. Run date 2026-10-05 (name); lane LK; stored allocation 2,486,272 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md](../../../docs/history/toolchain-before-end-state/lk-native-routes/COORDINATION.md):

> **R/U/M3/S available-provider handoff (2026-10-05):** C++
> `link --provider-components FILE` separates available export owners from M3's
> prospective manifest exports. Empty file preserves outside calls as native
> candidates requiring U's counted transition and normal authority; it does not
> change membership or authorize a native import. Selected bad/ambiguous
> contracts refuse without native fallback. Build/cohort/collection adapters
> forward the same file; actual represented imports still require matching
> provider objects. Real cut/dispatch controls count 12 native calls over six
> host comparisons, and actual ELF/BTF collection closure/order controls pass.
> Current dc7d planning: 992 functions, 324 unique / 242 ambiguous / 426 unassigned;
> default 5,221 bindings / 5,705 refusals / 13 cyclic SCCs. No available providers:
> 0 bindings / 30,112 native candidates / 0 component cycles, same membership;
> these are prospective counts, not admission or authority gains. Actual cached
> 6dff `cputime_adjust` component compiles in frozen R typed-export form but
> four-vCPU stock KVM rejects `R3 type=scalar expected=fp`, **1,236 us**. Identical
> ELF with either provider setting; planned global/static 1/0, duplication 1.0,
> scope joins 0. **Programs loaded 0 / admitted functions 0 / costs unmeasured /
> linked composed 0 / gain 0.** R's separate completed 6dff count stays **16 clean
> running / 19 bound of 994**. General L1 import emission/full linked publication
> and shared-member placement measurements remain open. Raw
> `results/lk-provider-availability-20261005.tar.gz`; completed own outputs removed.

Recorded command/input/tool observations:

- `lk-provider-availability-20261005/collection-controls/commands.log`: COMMAND clang -g -O1 -c /tmp/lk-collection-08r_3yc4/image.c -o /tmp/lk-collection-08r_3yc4/image.o
- `lk-provider-availability-20261005/collection-controls/commands.log`: COMMAND pahole -J /tmp/lk-collection-08r_3yc4/image.o
- `lk-provider-availability-20261005/collection-controls/commands.log`: COMMAND /workspaces/repository/.build/m3-cpp-port/btf-versions --btf /tmp/lk-collection-08r_3yc4/image.o --out /tmp/lk-collection-08r_3yc4/types.json

Observed results (source statements, including failed attempts):

- `lk-provider-availability-20261005/cut-controls/return-abi.log`: component cut import ABI mismatch: foo
- `lk-provider-availability-20261005/controls/plan.json`: refused_bindings[0].reason=missing, ambiguous or mismatched BTF function type
- `lk-provider-availability-20261005/plan-controls/private-copy-plan.json`: components[0].per_function_admitted=1
- `lk-provider-availability-20261005/plan-controls/private-copy-plan.json`: summary.per_function_admitted=2
- `lk-provider-availability-20261005/current-plan/plan.json`: ambiguous_members.put_ucounts[0]=struct:hlist_nulls_node
- `lk-provider-availability-20261005/cohort-kvm/console.log`: processed 5 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `lk-provider-availability-20261005/cohort-kvm/console.log`: LK_COMPONENT_RESULT object=/object-0.o rc=-22 object_programs=1 programs_loaded=0 admitted_functions=0 global=0 static=0 member_copies=0 verification_load_wall_ns=59959969 per_call_cost=unmeasured composed_count=0 execution=not_run comparisons=0
- `lk-provider-availability-20261005/cohort-kvm/guest-command.txt`: qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G -kernel /workspaces/repository/.build/r-6dff-route/native/kernel-build/arch/x86/boot/bzImage -initrd /workspaces/repository/.build/lk-component-linker/component-admission/initramfs.gz -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot

The extract contains 29,266 observation/field/table rows from 58 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 192 regular files and read 116 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- lk-provider-availability-20261005/fixture-inputs/addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [lk-provider-availability-20261005.tar.gz.001.csv](lk-provider-availability-20261005.tar.gz.001.csv), [lk-provider-availability-20261005.tar.gz.002.csv](lk-provider-availability-20261005.tar.gz.002.csv), [lk-provider-availability-20261005.tar.gz.003.csv](lk-provider-availability-20261005.tar.gz.003.csv), [lk-provider-availability-20261005.tar.gz.004.csv](lk-provider-availability-20261005.tar.gz.004.csv).
