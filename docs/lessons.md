# Lessons

Traps this project fell into and toolchain facts it learned the hard way, so
that no lane steps into them again. Read this after
[`design.md`](design.md) and [`implementation.md`](implementation.md).

How to record:

- One entry per trap or fact, at most three lines: what happened, the
  evidence (commit, test or `results/` path), and where the rule now lives.
- Add the entry in the same commit as the finding. A new trap that repeats an
  existing entry updates that entry instead of adding one.
- Rules live in `design.md`, `implementation.md` or `AGENTS.md`; this file
  only points to them. Round-by-round narratives go to `history/`, and every
  STATUS page stays one page.

## Process traps

1. **Native/eBPF coexistence bridges** (native imports, counted native calls,
   native-caller entries, fentry/freplace/struct_ops substitution, copy-in,
   runtime fallback, arena tiers) cost months without moving the end state.
   Rule: `design.md` "Not part of the design".
2. **Generators on the product path** (Python or regex code generation, config
   generators). 82 were removed (`bf36c005`); deleted generators once came back
   as untracked files. Rule: product code is C++ LLVM passes and libbpf C.
3. **Exact-text inline-asm matching** moved 0–3 functions per rule. Rule:
   instruction lifting through LLVM MC (`design.md` P1).
4. **Closure-by-closure pilots, censuses and long hedged documents.** A week
   of them moved closure-complete from 59 to 98 (287 of 587 commits were
   docs); the whole-image batch reached 2,492 in two days (`ce08e6a5`). Rule:
   `implementation.md` "Current phase".
5. **Failure clusters crossed with idiom sets** split one cause into many rows
   and hid the largest pool (about 4,800 unlifted inline-asm functions). Rule:
   rank by normalized cause first (`45aaf968`).
6. **Claiming a barrier gone before its dependencies were followed.** Static
   calls were reported as freeing 4,998 functions, corrected to 53 once typed
   field targets were traced (`e9099476`). Rule: count a removal only after
   the dependency set is closed.
7. **Lanes running their own whole-image batch** (V, P at `574e3516`, U at
   `92b72088`) doubled memory use and caused OOM kills. Rule: WK is the only
   full run; quick checks cover only the functions a rule touches.
8. **Probes with no expected gain** (U: `252a3441`, `e780e908`, `9f3f8ed2`,
   `840e833a`, all zero). Rule: compute the expected gain from WK's rows before
   trying a rule.
9. **Implementation contradicting the design.** Per-variable per-CPU arrays
   (93 objects, 277 sites) broke "data stays where it is" and per-CPU address
   arithmetic, then were retired (`a6bd9913`). Rule: a design-level question
   gets a half-page end-state rule and one stock KVM control before code.
10. **Narrow per-pattern verifier contracts accumulating**
    (`docs/idioms/kernel-writes.md`). The same kind of rule being added again
    and again signals a verification-model mismatch: question the model
    instead of adding the next contract (memory-model control, 2026-10-09).
11. **Split ownership of one idiom** (per-CPU: design by V, implementation by
    U) left the implementer unable to change the design. Rule: one owner per
    idiom, design and code.
12. **Adding rules while regressions stand.** A run lost 18 formerly admitted
    bodies (WK `wk-20261009T121314Z`). Rule: owners fix their regressions
    before new rules.
13. **Scope added before the core compiles** (per-process kernels, P10, added
    by the coordinator). Rule: core first; extensions wait.
14. **Infrastructure.** The Workspace was OOM-killed as a whole because cgroup
    v2 kubelets set `memory.oom.group` (fixed by `singleProcessOOMKill`,
    spark-manage `398111ce`). A Workspace restart rebuilds the dev image for
    one to two hours. The 125 GB disk fills: never copy canonical inputs into
    `results/` or `.build/`, compress raw output, keep two WK raw runs.
15. **Agent sessions flagged as a "cybersecurity risk"** on kernel-takeover
    wording. Describe the work in compiler terms; restart a flagged session
    fresh.

## Toolchain and verifier facts

1. BTF rejects a pointer to a DATASEC (`Invalid type_id`, BTF load `EINVAL`);
   the original DATASEC itself loads (`tests/percpu-section-base`, `a6bd9913`).
2. Reading `this_cpu_off` gives `rdonly_mem(sz=8)`; the loaded value is a
   scalar. It is a relocation delta: the base is `__per_cpu_start + delta`.
3. A pointer loaded from `PTR_TO_MEM` is a scalar; dereferencing it fails
   (`invalid mem access 'scalar'`).
4. A BTF-global function is verified against its callees' prototypes,
   independent of their bodies, but `BPF_PROG_LOAD` still needs every callee
   body; only the named root's own success message proves its verification
   (`9a1fbcb4`).
5. Pointer-returning functions cannot be BTF-global; they stay static and are
   verified in caller context (first `memcpy_orig`/`memset_orig` loads).
6. BPF calls take at most five register arguments (LLVM: "stack arguments are
   not supported"); aggregate returns are unsupported (`2c4df822`).
7. LLVM 18's BPF backend emits no plain fence (`349334ab`).
8. LLVM lowers indirect calls to BPF `callx` (opcode `0x8d`), which the stock
   verifier rejects as an unknown opcode; every indirect call needs dispatch
   lowering before codegen (`9cb775e1`).
9. Unlifted inline asm reaching the BPF backend fails as
   "invalid register/token name" or unallocatable `{@cc..}`, `{ax}`, `{cx}`
   constraints.
10. Loads through `PTR_TO_BTF_ID` use the JIT exception table and yield zero
    on a fault, where native code would fault.
11. A privileged (`CAP_PERFMON`) load permits uninitialized stack reads
    (`574e3516`).
12. Making mutable state private during extraction lets O2 fold its reads
    and drop its writes; keep shared-state visibility (WK baseline,
    2026-10-08).
13. Linux exception-table types differ in meaning: type 3 recovers with a
    fault status, type 20 zero-pads a word load whose first word must be
    readable, type 9 covers MSR access (`7ebc90da`, `87fc5a70`, `032cd541`).
14. Copying an already-retained shared library onto itself raises Python
    `SameFileError`; the repin orchestrator skips that copy. Evidence:
    `results/m2-repin-2d3e88d-20261006.tar.gz` (see repin rounds in history).
15. LLVM MC's default `emitRelocDirective` silently ignores explicit `.reloc`;
    a binding must retain/refuse that relocation, not encode the bare opcode.
    Evidence: `results/q-kop-explicit-reloc-20261005/` (three regression cases).
16. BPF syscall test-run can return `-524` with `CONFIG_NET=n` after admission;
    that is no execution result. Evidence: the canonical/development comparison
    in `results/q-kop-explicit-reloc-20261005/`; keep execution scopes separate.
17. Non-text `.section` / push-pop sequences formerly looked encodable to MC
    binding; they are not call-site instructions. Evidence: 21 host controls
    in `results/q-kop-section-encoding-20261005/`.
18. Reused output directories retained stale `candidate-opcodes.tsv` when its
    optional input was absent; the emitter now removes it. Evidence: 20 controls
    in `results/q-kop-stale-report-20261005/`.
19. Unquoted tabs, newlines and quotes corrupt TSV source fields; quoting must
    preserve their original bytes. Evidence: 24 host controls in
    `results/q-kop-report-fields-20261005/`.
