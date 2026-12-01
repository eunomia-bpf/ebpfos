# m2-defined-abi-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 14 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m2-defined-abi-20261002.tar.gz.header-audit.csv](m2-defined-abi-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m2-defined-abi-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M2; stored allocation 167,190,528 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-set-precanonical.md](../../../docs/history/m2-busybox-set-precanonical.md):

> - Pinned kernel `72237ebe7` builds without `CONFIG_NET` or `CONFIG_BLOCK`; `scripts/build-busybox-kernel.sh` and `make kvm-test` passed. Raw checks: `results/busybox-netguard-20261001/`.
> - ACPI brings all four guest vCPUs online. The trace starts after `/init` mounts tracefs, covers the BusyBox command through shell return, and has zero overrun/drop on every CPU.
> - 1,239 distinct ftrace-visible functions executed; 1,077 exact-name joins to the earlier vmlinux LTO baseline, of which 145 compiled to BPF and 30 passed its stock verifier. Report: `experiments/m2-busybox-set/joined.md`; raw trace: `results/m2-busybox-set-20261001/`.
> - Exact-form frontier under the current strict KOperation table: 924/1,077 matched executed functions have an unmapped form in their same-IR direct-call closure; 51 have just one distinct unmapped form. The shared preflight pass agreed on every executed function. Report: `frontier.md`; raw: `results/m2-busybox-frontier-20261001/`.
> - Selected rerun with newer committed P/U passes and the strict KOperation table on the saved matching LTO image: 111/1,077 compiled, 29/1,077 passed the stock verifier in two real 4-vCPU KVM guest batches. Earlier baseline: 145/30. The 18 initially incomplete classifier rows were retried under the same pinned pass revision. Report: `current.md`; raw: `results/m2-busybox-current-20261001/`.
> - Matching-image BusyBox LTO build (kernel `860ca4a0`, Clang/LLVM 18.1.3) booted in 4-vCPU KVM. All 1,038 traced functions join to that image's IR; 76 compiled to BPF and 6 passed its stock verifier. Raw: `results/m2-busybox-same-image-20261002/`; report: `same-image.md`. LLVM's direct object path failed for the ready KOperations; the 76 ELFs used `llc` assembly plus `llvm-mc`, with raw failures retained.
> - Generic BTF line-record normalization in the whole-kernel driver preserves executable sections, BTF types and first source locations. Matching-image 4-vCPU KVM rerun: 1,038 joined, 76 BPF, 10 stock-verifier admissions (previously 6); no verifier regressions. Raw: `results/m2-busybox-btf-normalized-20261002/`; joined table: `btf-normalized.md`.
> - L1 proof expansion BTF bookkeeping fix `f1b88ef8f` validates original FUNC offsets then aligns temporary proof-image offsets. Real 4-vCPU KVM: all 7 former `func_info` stops reached later checks, 10/10 previously admitted objects still pass, malformed original offset rejected. Raw: `results/m2-kop-funcinfo-20261002/`; report: `kop-btf-sync.md`.
> - Clean pinned `f1b88ef8f` Clang LTO image and four-vCPU KVM trace/loader: 1,039 traced functions, all exact IR joins, 76 BPF, 10 stock-verifier admissions; no function-info layout stops. Raw: `results/m2-busybox-clean-census-20261002/`; table: `clean-pinned.md`.
> - L1 line-info timing fix `08c459978` validates submitted offsets before KOperation proof expansion. Four former line-info stops reach normal verifier checks; 10/10 admitted controls remain; malformed first line offset rejected in real 4-vCPU KVM. Raw: `results/m2-kop-line-trial-20261002/`; report: `kop-line-sync.md`.
> - Clean pinned `08c459978` Clang LTO image, traced and loaded in four-vCPU KVM: 976 executed names, all exact IR joins, 72 BPF, 10 admitted; 977 selected names including an untraced control yielded 73 BPF and 11 admissions. All ten earlier admitted controls pass; `__file_ref_put` is a new admission. Ten previous BTF line-metadata stops (four explicit `Invalid line_info`, six `Invalid insn code at line_info`) are cleared. Raw: `results/m2-busybox-clean-line-census-20261002/`; table: `clean-line-pinned.md`.
> - A recursive initializer-function closure trial grew three selected units past 11,000 definitions, reduced BPF emission among five traced roots from five to one, and produced no new admission; the trial change was removed. Raw: `results/m2-global-fptr-trial-20261002/`; report: `extern-closure.md`.
> - Fixed the global driver to read actual selected-unit `closure_defs` from its streamed split manifest. `__file_ref_put` now reports two [context excerpt ends]

From [docs/history/toolchain-before-end-state/whole-kernel/STATUS.md](../../../docs/history/toolchain-before-end-state/whole-kernel/STATUS.md):

> - Pinned kernel `596e8f0f5` built with upstream `CONFIG_LTO_CLANG_FULL=y`; matching 4-vCPU KVM image and optimized linked LLVM IR saved. Build and input hashes: `results/m2-whole-kernel-20261001/lto-inputs.txt`.
> - Optimized IR contains 50,286 vmlinux functions plus 299 functions in seven configured module link units: 50,585 total. Module source bitcode was recovered from exact Kbuild Clang commands and optimized with LLD.
> - P x86 preflight found 18,562 directly unmapped functions and 38,997 affected vmlinux direct-call closures. Cross-check against the full 299-function module compile found no BPF-compiled function excluded by preflight.
> - Seven modules compiled 222/299 functions to BPF and 14 passed the matching-image stock verifier. Generic native lifetime section translations for function and data definitions raised a fixed 12-object vmlinux KVM probe from 3/12 to 12/12 passes; raw logs are in `results/m2-whole-kernel-20261001/vmlinux-probe*`.
> - Corrected global baseline: 50,585 defined functions, 10,334 compiled to BPF, 3,181 accepted by the matching-image stock verifier. The original 10,327/3,179 run had excluded 49 vmlinux functions with empty inline-asm templates; same-revision delta compiled seven, admitted two, and timed out one verifier attempt. Table: `tools/componentizer/whole_kernel/global-baseline.md`. Raw: `results/m2-whole-kernel-20261001/` plus `results/m2-global-empty-asm-20261002/`. Next: compare future P/U or L1 changes against this corrected baseline.
> - Optional post-P reachability pruning removed dead native data from six selected BusyBox units while preserving live ops-table address uses. Paired 16-object matching-image KVM loads had two admissions in each arm; six missing-BTF stops advanced to ordinary verifier failures. Raw: `results/m2-prune-unit-20261002/`; report: `experiments/m2-busybox-set/dead-data-prune.md`.
> - Full paired 977-name BusyBox census at committed pass revision `1729acef`: both arms emitted 76 BPF objects and had 11 matching-image stock-verifier admissions. Only the six `init_stack` first failures changed; the other 971 per-function outcomes matched. Optional pruning does not change the published global baseline. Raw: `results/m2-busybox-prune-full-20261002/`; report: `experiments/m2-busybox-set/prune-full.md`.
> - Native-global BTF inventory on that exact image: the four live ops tables are local ELF symbols without BTF VAR records, whereas `current_task` has a BTF VAR. Generic diagnostic: `native_global_btf.py`; raw: `results/m2-native-global-btf-20261002/`; report: `experiments/m2-busybox-set/native-global-btf.md`. A typed native-reference effect needs a route-supplied reference or same-image generated registry.
> - Streaming audit of all 2,372 corrected first missing-BTF cases recovered every symbol from retained KVM logs; 354 first failures name two x86-pass effects not implemented in the matching image. Raw: `results/m2-global-externs-20261002/`; report: `experiments/m2-busybox-set/global-externs.md`. Compilation and verifier counts remain 10,334/3,181.
> - Transitive direct-call IR audit separates 441 same-IR callback failures into 321 native-table-only, 111 direct-function-only, 6 mixed, 3 unrecognized; only 3/228 referenced vmlinux global symbols have BTF VARs. Raw: `results/m2-global-ref-20261002/`; report: `experiments/m2-busybox-set/global-ref-frontier.md`. No new load or admission result.
> - The three apparent no-use cases are arena alloc/free imports injected after source IR. Typed BTF metadata advances all three past that missing BTF in paired matching-image KVM; generic arena-map setup advances one to the stock verifier's indirect `callx` rejection. None admitted. Raw: `results/m2-arena-kfunc-btf-20261002/`; report: `experiments/m2-busybox-set/arena-kfunc-btf.md`.
> - The 924 global `verifier_unknown_opcode` first failures all have saved KVM verifier diagnostic `unknown opcode 8d` (BPF `callx`); 203 roots themselves have no indirect sites. Raw mapping: `results/m2-global-opcode [context excerpt ends]

Recorded command/input/tool observations:

- `m2-defined-abi-20261002/broader-packed/guests/0/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Thu Oct  1 19:55:05 UTC 2026
- `m2-defined-abi-20261002/broader-packed/work/29218/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-defined-abi-20261002/broader-packed/work/29218/abi.bc -o /workspaces/repository/results/m2-defined-abi-20261002/broader-packed/objects/29218.o
- `m2-defined-abi-20261002/broader-packed/work/29302/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-defined-abi-20261002/broader-packed/work/29302/abi.bc -o /workspaces/repository/results/m2-defined-abi-20261002/broader-packed/objects/29302.o
- `m2-defined-abi-20261002/all-packed/guests/0/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Thu Oct  1 19:55:05 UTC 2026
- `m2-defined-abi-20261002/all-packed/guests/1/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Thu Oct  1 19:55:05 UTC 2026
- `m2-defined-abi-20261002/all-packed/guests/2/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Thu Oct  1 19:55:05 UTC 2026
- `m2-defined-abi-20261002/all-packed/work/29218/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-defined-abi-20261002/all-packed/work/29218/abi.bc -o /workspaces/repository/results/m2-defined-abi-20261002/all-packed/objects/29218.o
- `m2-defined-abi-20261002/all-packed/work/29165/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-defined-abi-20261002/all-packed/work/29165/abi.bc -o /workspaces/repository/results/m2-defined-abi-20261002/all-packed/objects/29165.o

Observed results (source statements, including failed attempts):

- `m2-defined-abi-20261002/all-abi-paired.tsv`: counts.control_failure.bpf_call_abi=399
- `m2-defined-abi-20261002/all-abi-paired.tsv`: counts.packed_failure.bpf_call_abi=154
- `m2-defined-abi-20261002/all-abi-paired.tsv`: counts.packed_failure.=136
- `m2-defined-abi-20261002/all-abi-paired.tsv`: counts.packed_failure.builtin_memcpy=26
- `m2-defined-abi-20261002/all-abi-paired.tsv`: counts.packed_failure.verifier_unknown_opcode=13
- `m2-defined-abi-20261002/all-abi-paired.tsv`: counts.packed_failure.unresolved_external_btf=20
- `m2-defined-abi-20261002/module-packed/coverage.tsv`: numeric.internal_calls.count=3
- `m2-defined-abi-20261002/module-packed/coverage.tsv`: numeric.donor_calls.count=3
- `m2-defined-abi-20261002/module-packed/coverage.tsv`: numeric.indirect_calls.count=3
- `m2-defined-abi-20261002/module-packed/coverage.tsv`: small_rows[0].first_failure=builtin_memcpy
- `m2-defined-abi-20261002/module-packed/coverage.tsv`: small_rows[1].first_failure=builtin_memcpy
- `m2-defined-abi-20261002/module-packed/coverage.tsv`: small_rows[2].first_failure=builtin_memcpy

The extract contains 38,076 observation/field/table rows from 684 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7,631 regular files and read 7,007 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m2-defined-abi-20261002.tar.gz.key-001.csv](m2-defined-abi-20261002.tar.gz.key-001.csv), [m2-defined-abi-20261002.tar.gz.key-002.csv](m2-defined-abi-20261002.tar.gz.key-002.csv), [m2-defined-abi-20261002.tar.gz.key-003.csv](m2-defined-abi-20261002.tar.gz.key-003.csv), [m2-defined-abi-20261002.tar.gz.key-004.csv](m2-defined-abi-20261002.tar.gz.key-004.csv), [m2-defined-abi-20261002.tar.gz.key-005.csv](m2-defined-abi-20261002.tar.gz.key-005.csv).
