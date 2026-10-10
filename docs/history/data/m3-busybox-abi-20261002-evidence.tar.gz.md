# m3-busybox-abi-20261002-evidence.tar.gz

Header audit, 2026-10-10: 1 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m3-busybox-abi-20261002-evidence.tar.gz.header-audit.csv](m3-busybox-abi-20261002-evidence.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m3-busybox-abi-20261002-evidence.tar.gz`. Run date 2026-10-02 (name); lane M3; stored allocation 1,163,264 bytes.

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

From [experiments/m2-busybox-set/return-abi-round.md](../../../experiments/m2-busybox-set/return-abi-round.md):

> Raw full runs: `results/m3-busybox-abi-20261002/` (temporary-volume link).
> Durable trace, per-function coverage, guest logs, compiler failures, source
> fixture, config and hashes: `results/m3-busybox-abi-20261002-evidence/`.
> The final first-failure ranking is 898 unmapped x86 closures, 44 verifier
> invalid accesses, 38 inline-asm stops, 15 missing external BTF, 7 function
> info, 5 line info, 2 pointer types, 2 call ABI and 1 return ABI.
> Synthetic-entry verifier admission is not live execution or takeover; arena
> compat supplies isolation, not verification. These codegen fixes did not move
> the admitted count, so the next metric-focused step needs a generic compiler
> or entry-argument change with a plausible path through the stock verifier.

Recorded command/input/tool observations:

- `m3-busybox-abi-20261002-evidence/packed-return/4450-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m3-busybox-abi-20261002/packed-return/work/4450/abi.bc -o /tmp/m3-busybox-abi-20261002/packed-return/objects/4450.o
- `m3-busybox-abi-20261002-evidence/packed-return/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-busybox-abi-20261002-evidence/packed-return/13642-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m3-busybox-abi-20261002/packed-return/work/13642/abi.bc -o /tmp/m3-busybox-abi-20261002/packed-return/objects/13642.o
- `m3-busybox-abi-20261002-evidence/packed-return/13261-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m3-busybox-abi-20261002/packed-return/work/13261/abi.bc -o /tmp/m3-busybox-abi-20261002/packed-return/objects/13261.o
- `m3-busybox-abi-20261002-evidence/packed-return/14891-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m3-busybox-abi-20261002/packed-return/work/14891/abi.bc -o /tmp/m3-busybox-abi-20261002/packed-return/objects/14891.o
- `m3-busybox-abi-20261002-evidence/packed-return/12255-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m3-busybox-abi-20261002/packed-return/work/12255/abi.bc -o /tmp/m3-busybox-abi-20261002/packed-return/objects/12255.o
- `m3-busybox-abi-20261002-evidence/analyzed.md`: Same saved LTO IR and guest image as the global baseline. Compiler-pass revision: `6c0b073dd906cebe9a9d621c906be8100bd9c46a`; Clang/LLVM: `Ubuntu clang version 18.1.3 (1ubuntu1)` / `Ubuntu LLVM version 18.1.3`. Generated KOperation table SHA-256: `802f9b319336bc02a755df889ab589ace9395958d225df646ff30838defeacee`. Image SHA-256: `9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`. **1 real four-vCPU KVM guest batches** completed.
- `m3-busybox-abi-20261002-evidence/packed/4450-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/m3-busybox-abi-20261002/packed/work/4450/abi.bc -o /tmp/m3-busybox-abi-20261002/packed/objects/4450.o

Observed results (source statements, including failed attempts):

- `m3-busybox-abi-20261002-evidence/trace/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m3-busybox-abi-20261002-evidence/trace/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m3-busybox-abi-20261002-evidence/trace/executed-functions.tsv`: counts.first_failure.=1021
- `m3-busybox-abi-20261002-evidence/packed-return/4450-codegen.log`: error: kernel-src/kernel/sched/fair.c:921:30: in function vruntime_eligible i32 (ptr, i64): A call to built-in function '__multi3' is not supported.
- `m3-busybox-abi-20261002-evidence/packed-return/4450-codegen.log`: error: kernel-src/kernel/sched/fair.c:921:30: in function vruntime_eligible i32 (ptr, i64): only small returns supported
- `m3-busybox-abi-20261002-evidence/packed-return/4450-codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m3-busybox-abi-20261002-evidence/control/12255-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/tmp/m3-busybox-abi-20261002/control/work/12255/abi.bc'.
- `m3-busybox-abi-20261002-evidence/control/12255-codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@__zone_watermark_ok'
- `m3-busybox-abi-20261002-evidence/return-sample/direct.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m3-busybox-abi-20261002-evidence/return-sample/direct.log`: 1.	Running pass 'Function Pass Manager' on module 'results/m3-busybox-abi-20261002/return-sample/abi.bc'.
- `m3-busybox-abi-20261002-evidence/return-sample/direct.log`: 2.	Running pass 'BPF Assembly Printer' on function '@timestamp_truncate'
- `m3-busybox-abi-20261002-evidence/join.md`: | Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |

The extract contains 48,806 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 44 regular files and read 34 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-busybox-abi-20261002-evidence.tar.gz.001.csv](m3-busybox-abi-20261002-evidence.tar.gz.001.csv), [m3-busybox-abi-20261002-evidence.tar.gz.002.csv](m3-busybox-abi-20261002-evidence.tar.gz.002.csv), [m3-busybox-abi-20261002-evidence.tar.gz.003.csv](m3-busybox-abi-20261002-evidence.tar.gz.003.csv), [m3-busybox-abi-20261002-evidence.tar.gz.004.csv](m3-busybox-abi-20261002-evidence.tar.gz.004.csv), [m3-busybox-abi-20261002-evidence.tar.gz.005.csv](m3-busybox-abi-20261002-evidence.tar.gz.005.csv), [m3-busybox-abi-20261002-evidence.tar.gz.006.csv](m3-busybox-abi-20261002-evidence.tar.gz.006.csv).
