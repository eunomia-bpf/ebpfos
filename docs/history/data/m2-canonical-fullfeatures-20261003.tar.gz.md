# m2-canonical-fullfeatures-20261003.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m2-canonical-fullfeatures-20261003.tar.gz`. Run date 2026-10-03 (name); lane M2; stored allocation 127,660,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-06-implementation-before-end-state.md](../../../docs/history/2026-10-06-implementation-before-end-state.md):

> # Implementation TODO
>
> The one current TODO. Architecture: `design.md`. Abandoned paths:
> `history/2026-10-01-abandoned-paths.md`.
> Raw evidence goes under `results/<run>/` (untracked).
>
> ## Goal
>
> Fully automatic compilation of existing kernel code into eBPF components that
> run on the stock verifier and take over live objects. Main metric: of the
> kernel functions a BusyBox run executes (one canonical matching-image set,
> `experiments/m2-busybox-set/STATUS.md`), how many run composed in KVM in
> place of their native version with output identical to native. Compiled and
> verifier-admitted counts are supporting numbers. Each function is its own
> unit: callees that exist natively are imports (compiled export when
> available, otherwise a counted native call), so progress accumulates per
> function instead of per call tree. Canonical inputs live on the PVC, never
> under `/tmp`. Admission comes from static proof by the stock verifier: type
> information our lowering loses is carried or recovered from BTF. Runtime
> checks are not a main path; any runtime-checked fallback is explicit, counted
> apart from verified functions, and falls back to native on failure instead of
> returning substitute values.
>
> ## Current numbers (2026-10-04)
>
> - V's fresh pinned-image reload (2026-10-05, compiler form integration
>   `81e40e4b`): **891 compiled / 221 admitted programs**, zero verdict changes
>   against the normalized source-audited selection; 222 previously included
>   an empty object. First rejection classes **(a)/(b)/(c) 101/56/513**.
>   All 30 targeted invalid-form retries now emit valid forms, but admit zero;
>   BTF-typed entries for all 101 (a) rows compile 100 and admit zero. No
>   composed gain. Raw `results/v-type-lowering-20261004/`; details and current
>   terminal table in `experiments/v-verifier/STATUS.md`.
> - Per-function cut (U, `0679b774`) on the re-pinned 1,031-function cohort
>   (`/workspaces/canonical/20261004-f696333e3/`): 855 compile to BPF and 140
>   pass the stock verifier, versus 265 / 95 when each unit carries its whole
>   call closure. The wall is now admission: 324 native imports are not
>   registered kfuncs, 369 pointer-type, 178 libbpf-open, 63 invalid-access
>   first failures (`experiments/u-imports/CLOSURE-CUT.md`).
> - The new canonical matching-image set has 1,031 BusyBox-executed functions
>   and 109,968 calls, all exact-joined to the linked IR from Linux `f696333e3`.
>   Its image, IR, map and BTF are pinned under
>   `/workspaces/canonical/20261004-f696333e3/`. The ordinary standard closure
>   phase compiled **265/1,031** and admitted **95/1,031** on the stock verifier;
>   the selected external-BTF retry added six admissions. The completed standard
>   closure baseline is **265 compiled / 101 admitted** across four four-vCPU
>   KVM batches (`experiments/m2-busybox-set/STATUS.md`).
> - The previous 999-function cohort compiled 260 to BPF and admitted 101 on
>   the stock verifier in the standard pipeline (`c7172f31`). Lane I's separate
>   typed-dispatch pipeline compiled 276 and admitted 109 (`677feac1`). These
>   counts are not comparable with the new image and function set; no composed
>   function gain was claimed from either admission census.
> - On the previous cohort, U's guest-feature-aware section pass gained one verifier admission over the
>   comparable section-off round (260/101 versus 260/100). Later P/U/Q rounds
>   through `c7172f31` remain 260/101; P changed five first-failure classes
>   without changing codegen or admission.
> - Composed run (R, `73047ba6`): 22 verified providers substituted in a 4-vCPU
>   KVM BusyBox run; 20 received calls, 399 compiled calls, zero fallbacks,
>   output identical to native (`runtime/composed-canonical.md`). Per-call cost
>   (S): native 2.45 ns, redirected 211 ns, linked 13.75 ns; BusyBox 6.553 ms
>   native vs 6.777 ms with 19 providers composed.
> - Pipe-write call path (`experiments/m2-busybox-set/slice.md`): 4/16
>  [context excerpt ends]

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The full-featured canonical preflight in
> `results/m2-canonical-fullfeatures-20261003/` attributes the first
> `unmapped_x86_operation` stop to `switch_mm_irqs_off` for **112** executed
> roots (one is the hub itself), `flush_tlb_kernel_range` for **33** (none is
> the hub), and `flush_tlb_mm_range` for **29** (one is the hub). The two flush
> sets are disjoint, giving **62** roots, and the three hub groups total **174**
> distinct roots. `handle_mm_fault` accounts for **9** more roots (one self);
> `arch_set_user_pkey_access` accounts for **5** (none self). These are first
> reason counts, not guaranteed admission gains if one opcode is fixed.

Recorded command/input/tool observations:

- `m2-canonical-fullfeatures-20261003/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/3551/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/3551.o
- `m2-canonical-fullfeatures-20261003/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/6345/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/6345.o
- `m2-canonical-fullfeatures-20261003/work/3162/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/3162/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/3162.o
- `m2-canonical-fullfeatures-20261003/work/4792/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/4792/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/4792.o
- `m2-canonical-fullfeatures-20261003/work/4792/codegen-unoptimized.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/4792/inline.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/4792.o
- `m2-canonical-fullfeatures-20261003/work/4795/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/4795/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/4795.o
- `m2-canonical-fullfeatures-20261003/work/4795/codegen-unoptimized.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/4795/inline.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/4795.o
- `m2-canonical-fullfeatures-20261003/work/2512/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-canonical-fullfeatures-20261003/work/2512/optimized.bc -o /workspaces/repository/results/m2-canonical-fullfeatures-20261003/objects/2512.o

Observed results (source statements, including failed attempts):

- `m2-canonical-fullfeatures-20261003/work/3551/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-canonical-fullfeatures-20261003/work/6345/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-canonical-fullfeatures-20261003/work/3162/codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `m2-canonical-fullfeatures-20261003/work/4792/codegen-unoptimized-asm.log`: <inline asm>:2:2: error: invalid register/token name
- `m2-canonical-fullfeatures-20261003/ready-koperations/lowering-table.tsv`: counts.kind.asm=572
- `m2-canonical-fullfeatures-20261003/ready-koperations/lowering-table.tsv`: counts.kind.intrinsic=2
- `m2-canonical-fullfeatures-20261003/ready-koperations/lowering-table.tsv`: counts.kind.module_asm=384
- `m2-canonical-fullfeatures-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.call=563
- `m2-canonical-fullfeatures-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.callbr=11
- `m2-canonical-fullfeatures-20261003/ready-koperations/lowering-table.tsv`: counts.call_kind.module=384
- `m2-canonical-fullfeatures-20261003/source-p-table.tsv`: counts.kind.asm=572
- `m2-canonical-fullfeatures-20261003/source-p-table.tsv`: counts.kind.intrinsic=2
- `m2-canonical-fullfeatures-20261003/source-p-table.tsv`: counts.kind.module_asm=384
- `m2-canonical-fullfeatures-20261003/source-p-table.tsv`: counts.call_kind.call=563
- `m2-canonical-fullfeatures-20261003/source-p-table.tsv`: counts.call_kind.callbr=11
- `m2-canonical-fullfeatures-20261003/source-p-table.tsv`: counts.call_kind.module=384

The extract contains 69,908 observation/field/table rows from 58 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,123 regular files and read 2,726 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- m2-canonical-fullfeatures-20261003/ready-koperations/classes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/ready-koperations/mc-lifted-opcodes.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/ready-koperations/candidates.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-canonical-fullfeatures-20261003/work/4792/forms.tsv: no unambiguous named header; cells retained by position, column meanings need review

51 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [m2-canonical-fullfeatures-20261003.tar.gz.key-001.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-001.csv), [m2-canonical-fullfeatures-20261003.tar.gz.key-002.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-002.csv), [m2-canonical-fullfeatures-20261003.tar.gz.key-003.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-003.csv), [m2-canonical-fullfeatures-20261003.tar.gz.key-004.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-004.csv), [m2-canonical-fullfeatures-20261003.tar.gz.key-005.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-005.csv), [m2-canonical-fullfeatures-20261003.tar.gz.key-006.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-006.csv), [m2-canonical-fullfeatures-20261003.tar.gz.key-007.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-007.csv), [m2-canonical-fullfeatures-20261003.tar.gz.key-008.csv](m2-canonical-fullfeatures-20261003.tar.gz.key-008.csv).
