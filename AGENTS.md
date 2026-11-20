# Repository Rules

## Highest priority: one kernel, one worktree, one image, one base

Operator, 2026-11-11: "一个 workspace 里面只能一个 ... 内核版本只有一个吧? 也只有一个 worktree? 删掉所有别的内核版本. 任何时候只允许一个镜像和一个底座. 所有原始数据不允许删掉, 不允许建立任何新的 worktree. 明确记录." and "这个规则要记录在好几个地方, 最高优先级".

- Each Workspace holds exactly one kernel version, the repository's `kernel` submodule, and exactly one worktree, the shared checkout at `/workspaces/repository`.
- At any time there is one image and one base: the persistent tree's compiled image and the Native kernel it is built from. Comparisons run against that one base. No second stock build, stock image, job snapshot holding kernel source, kernel worktree or other kernel version exists beside them.
- Each configuration's built set is kept outside the Workspace, at um760:/srv/archive/ebpfos-images/phobos-vt/<rung>/, copied there by the coordinator's keep-rung.sh (operator, 2026-11-19 16:05: "不应该每一个都留一个吗????"). Inside the Workspace there is still one image, the tree's; an archived set comes back by copying it into the tree, which replaces the image there, never by compiling.
- No new worktree (operator, 2026-11-14: "不新建 worktree"; 2026-11-11: "不允许建立任何新的 worktree"). A clone or a copied kernel source tree counts as one, since it is a second worktree or a second kernel version.
- Operator, 2026-11-14 (verbatim, all Workspaces): "不新建 worktree, 不能 clone, 不能有多个编译产物".
- Operator, 2026-11-15 (verbatim, relayed by the kprog coordinator, all Workspaces): "禁止问我", "所有都不能问我", "你原话里要你同意的东西（benchmark 设置、论文、故事、设计）保持原样是吧? 确认一下.", "强调一下, 通知其他人". Applied: the benchmark setup, the paper, the story (with its case-study list) and the design stay as they are and change only when the operator changes them or says to (2026-11-12: "论文不能改. 除非我同意."); no agent asks him about them ("所有都不能问我"). Every other choice is made by the lanes and the coordinator and recorded as made.
- Raw data is never deleted. When disk runs short, move raw data or ask for space.
- This rule overrides any older rule, brief or document that says otherwise.

## Everything runs in parallel

Operator, 2026-11-11: "所有都必须是多线程并行, 不要单线程的算法, 记住". Every tool, pass and pipeline stage uses all cores (thread pools over independent units, parallel make, parallel guests). A step that runs on one core for more than a minute is a defect to fix.

## Precedence

Within this repository's already-authorized goals, continue, repair and
deliver work automatically — do not stop to ask or wait. Ask or wait only for
a genuine external constraint: the git workflow below, publishing outside
this repository (e.g. the paper in `docs/paper/`), spending money, or
credentials. Report a genuine blocker with its evidence and keep working on
unaffected tasks (operator, 2026-10: "去做, 自己调整, 以后不要问我").

## Rule hygiene

The operator, 2026-11-14 (relayed by the kprog coordinator): "我没说的不能收紧, 可以放宽"; "还有没有过于严格的自我限制? 去看看, 所有实验也得看看"; then, on the relaxations of b907d6efa3: "这些是我的原话. 这些不能还款" (the coordinator reads 还款 as 放宽), "kops 确实没有退役.", "确保没有做错, 并且每一个原话都记录下来". Then: "不新建 worktree 结果一出来就提交, 有更改就提交 git, 但不能改论文 不许 revert 提交 都是我的原话. 我没说的不能收紧, 可以放宽 这个你自己斟酌一下, 可以按照我的意思来, 但是有可能你检查不完全导致出错, 自己判断, 要不还是不要放宽, 除非 blovk 了. 这些是要记录在 workspace 里面, 全部适用的". A rule that cites the operator's words stays as written. No rule is tightened; a rule is relaxed only when it blocks work. Every rule names the operator words it comes from, or says that it is a coordinator rule (operator, 2026-09-25: "明确反对过多的规则相互干扰").

Keep rules few and non-contradictory. Before adding one, delete or merge an
existing rule covering the same ground; each rule lives in exactly one place,
and skills/prompts reference this file instead of restating it. Raw user
quotes go in `docs/user-instruction.md`; the current TODO is
`docs/implementation.md`; history goes in `archive/history/`. Traps and
toolchain facts learned the hard way go in `docs/lessons.md`: read its "Must
read" section before starting. Update the existing lesson when a trap
recurs; add a file and index entry in the same commit only for a genuinely new
problem. Merge records of the same problem while preserving their content.

## Git workflow and roles

- `main` only, no branches or worktrees. Many agents share this checkout:
  stage explicit paths (never blanket `git add`), never stash, reset or
  overwrite another agent's uncommitted work, and commit+push each verified
  step. Before pushing, run `git pull --rebase`. If shared edits prevent rebase,
  fetch and use `tools.eval.whole_image.publication.integrate_remote` to
  refresh clean files while preserving staged and unstaged edits. Never
  integrate upstream by moving only HEAD and the index. If `.git/index.lock` is older
  than 10 minutes and no Git process is running, remove it and continue;
  never wait on a stale lock. (Coordinator rule; the operator's words on branches: "不要切换 branch 和工作区".)
- The `kernel` submodule (`eunomia-bpf/ebpfos-linux`) is pinned; push a kernel
  change before the parent gitlink. Don't touch credentials.
- `docs/implementation.md` lists who is working on what. Anyone may change any
  file the work needs; coordinate through committed files, not by waiting.

## Safety invariant

- The verifier may be changed, and its budgets may and must be raised where the
  whole image needs it: stack size, instruction and state limits, call depth
  (operator, 2026-10-27). Verifier rules are generic and recorded in
  `docs/design/changes.md`. The approved rules are:
  - the typed-pointer-store rule (2026-10-10);
  - kfunc-style argument contracts for compiled global functions (2026-10-12);
  - the verifier-scope options A–F (2026-10-25, `docs/design/verifier-scope.md`);
  - the budget and rule changes of 2026-10-27;
  - the hybrid owned-object rule (2026-10-27, `docs/design/shared-data.md`).

  Each function records the options it relies on. Change the upstream
  verifier, JIT and LLVM; never connect a separate project-specific verifier,
  interpreter, JIT or code cache to the pipeline. The one standalone verifier
  lives in top-level `verifier/`, unconnected (operator, 2026-11-04).
- Add no run-time checks to any version, except the two that a layout change needs, only in code touching the changed type: the side-table lookup for added fields, and the version-tag check during a migration epoch (`docs/design/shared-data.md`, operator 2026-10-31; both pending for now, like every check). Nothing runs on the call path that
  the original Linux function did not run; every check happens at link time
  (operator, 2026-10-15, 2026-10-17, 2026-10-25).
- Report real compiler/verifier identities and raw failures honestly — never
  hide limitations, claim an unexecuted experiment, or promote a bounded check
  to a proof (operator, 2026-11-12: "如实写进性能小节").

## Product architecture

The architecture is `docs/design.md`. Its end state is fixed: all kernel code is compiled, statically verified eBPF, except single-instruction KOperations (operator, 2026-10-25). The documents in `docs/design/` record the current staged plan (index: `docs/design/README.md`). The AOT image at each configuration rung comes first; the runtime path of the running kernel follows it (operator, 2026-10-31). Until a function's verified eBPF version exists, it runs as trusted eBPF, or natively only where the LLVM BPF backend or the JIT cannot emit it. Native Linux also runs separately as the differential oracle.

The design is the frozen baseline. Change it only through a dated entry in `docs/design/changes.md`, recording the operator's words. Edit `docs/design.md` only in the sentences an approved change affects. Implement only what it states. Each file under `docs/design/` and `formal/design.md` states its current position. When a change is approved, edit only the affected sentences in place and add the dated entry. Never rewrite a design file, and never append a new section for a change (operator, 2026-10-28). Superseded text stays in git history. Agents never edit `docs/design.md`, `docs/design/` or `formal/design.md`; only the coordinator edits them, to record decisions the operator approved. Implementation details go into the experiment's analysis.md (operator, 2026-10-30).

## Work rules

- An unlowerable construct must not block other functions. A function the LLVM BPF backend or the JIT cannot emit stays native as a whole, in place, called across the native boundary and counted in the declared native set. Never add a call per site (`docs/design/compilation.md`; P6).
- Fixing function by function is forbidden (operator, 2026-10-15: "这些应该统一修, 用 poc 修, 而不是一个个函数停下来"; 2026-10-25). Work in three steps:
  1. Take the failure classes from the MEASURE report, largest first.
  2. Fix each class by relaxing a check or with one generic compiler lowering. Add no verifier, runtime or compiler check at all for now, including checks the design describes; those are pending and wait for the operator. Approved since then: the KOperation semantics for inline assembly (operator, 2026-11-13: "内联汇编,审核第四次提出: 去做"; restored 2026-11-14 with the protections). Relaxing is allowed, adding is not (operator, 2026-11-04: "你应该先把我们的新增的都删掉, 先不允许增加. 设计文档里面说的留下了变成等待增加但是先不增加. 继续都删掉, 不要留着"). Any check lives only in the top-level `verifier/` folder, which may hold proofs of concept, tests and the checks the design needs. Nothing outside `verifier/` may import, call, build or run it (operator, 2026-11-04: "验证器可以单独做一个, 但是先不接入. 额外的 check 是不是有一个单独的顶层 verifier 文件夹? 有多少顶层文件夹? verifier 文件夹里面可以用 POC, 测试, 可以加上我们 design 需要的 check, 但是不能接入我们现在的链路. 以及任何 check 都必须放在这个新的文件夹里面"). Operator, 2026-11-20: "改成我没说的都禁止加, 去把所有我没批准的都删掉": nothing the operator did not say is added, and every check, gate or refusal the operator did not approve is deleted; a design document, an approved case study or an audit is no approval.
  3. Commit the fix, then prove it with focused unit and KVM tests; do not wait for a measurement. A mechanism that many failures share (for example the call boundary) is fixed once, directly (operator, 2026-10-31).
- The six numbers in `docs/measurement.md` are fixed. Do not redefine them (operator: "口径的话可以报5-6个数字, 但必须统一框架做? 禁止做机制的 agent 来做统计和测量").
- Host unit tests (pytest plus lit, not counting KVM function tests) stay at most 300, one focused test per behavior the design needs; a new unit test replaces an old one. Each needed function has one KVM function check, listed in docs/testing.md (operator, 2026-10-31: "unit test 最多 300 个").
- Commit, then prove the change with the focused unit and KVM tests for what you changed, run as a queued job on that commit (jobs build only what is committed); a failing proof is fixed by the next commit. Do not run the full `make test` yourself. The TEST agent tests continuously: it runs function checks, focused tests and, when needed, the full `make test`, one at a time under the Makefile lock, and it sends each failure to the lane whose commit caused it, which fixes it first (operator, 2026-10-30 and 2026-10-31). Lanes do not replay frozen lists, and they do not run readbacks or audits of their own.
- An experiment directory holds a config, the results CSV and `analysis.md`. Every PoC and every finished schedule item has this PoC report: the question, the setup (kernel, guest, inputs), a results table, the limits and the conclusion (operator, 2026-10-29).
- Coverage is reported only as the six numbers of [docs/measurement.md](docs/measurement.md), from one command run by the MEASURE agent. Agents that build mechanisms do not measure or report counts, and no task asks them for counts. They report the change and its focused tests. The six numbers' definitions stay as they are (operator, 2026-11-15: "你原话里要你同意的东西（benchmark 设置、论文、故事、设计）保持原样是吧? 确认一下."). A defect in a measurement tool (a wrong value written, a load that stops at its first failure) is fixed directly, and the commit says the definitions are unchanged; the 2026-10-29 words were questions ("口径也需要有一个框架统一? 禁止随便改?") and made no approval rule (six-hour audit 2026-11-15 23:00, class 2).
- One codebase, one implementation per function (operator, 2026-10-30: "不能各自做各自的代码, 代码模块功能不能重复"). Before writing code, find the module in `tools/` or `runtime/` that already does the job and extend it; never add a parallel tool, a second pipeline or a copy of an existing function. docs/code-map.md states the code structure: each module, its path and its job. Code is not tied to lanes. Whoever adds, moves or merges a module updates the map in the same commit. Duplicated functionality found anywhere is a cleanup candidate.
- Nothing is done one instance at a time. Every mechanism covers all functions, binding points, types and objects automatically, and every failure class gets one generic rule (design constraint in docs/design/staged-plan.md; operator, 2026-10-29). Code goes into the shared tools (`tools/`, `runtime/`).
- Scripts are code, and code is committed. `/workspaces/*-inputs` and `/var/tmp` hold data only: do not write scripts there, and do not run a job from an inline script. A reusable step goes in the existing module under `tools/` or `runtime/`; something only one experiment needs goes in `experiments/<name>/`, committed before it runs. Short read-only inspection commands are fine (operator, 2026-11-04: "要加规则").
- Nothing stays uncommitted (operator, 2026-11-05: "以后要提交的必须要提交或者删除, 不允许留在"). Commit or delete your own edits before you start a job and before you end a turn. The shared tree holds no drafts, and jobs build only what is committed.
- Never print a process environment or a credential: no `env`, `printenv` or `/proc/*/environ` in a diagnostic. Name the one variable you need and test it without showing its value. On 2026-11-05 one such command sent seven credentials to the model provider. (Coordinator rule after that incident; no operator words.)
- No lane compiles a private whole-image Source (operator, 2026-11-05: "第 1 级、LIVE、UC1 各自跑全量 Source ... 禁止这样"). Heavy jobs go through `python3 -m tools.jobs submit --heavy`, and every lane uses the one shared Source in the store, one build per key (docs/design/engineering.md).
- Jobs and checks take inputs only from what the pipeline generates (the store) and from the repository. `/workspaces/*-inputs` and `/workspaces/ebpfos-archive` are archived on um760 (`/srv/archive/backups/ebpfos-inputs/`) and removed; nothing reads or writes them (operator, 2026-11-06: "应该清理掉, 然后统一用生成的?").
- Deleting outputs is forbidden in the toolchain and the build pipeline: no rm, unlink, rmtree or remove of a build output or build folder to force or clear a rebuild; make decides what reruns (operator, 2026-11-07: "工具链里面也没任何 rm, 确保"). The full list of build requirements is in docs/design/engineering.md, "Operator requirements for the build".
- Hashes of our own are forbidden: no sha256 or other digest in our code for identity, caching, naming, receipts or provenance. Paths, names, make's timestamps and git identify things. Hashes that tools compute themselves (git, LLVM, make, Kbuild) and kernel hash code compiled as a subject stay (operator, 2026-11-07: "是不是要严格禁止出现任何 sha256 / hash, 除非是工具本身自带的? 不要做任何无意义的").
- No lane creates a private Workspace or a private build or compile directory. Every build runs in the one persistent build tree of its configuration, which make updates in place; nothing is built from scratch and no script deletes outputs to rebuild them (operator, 2026-11-07: "严禁任何场景从头构建", "任何脚本也都不应该删掉东西重新构建", "要写进去禁止 lane 创建每个 lane 私有的 workspace 或者编译目录").
- One version only (operator, 2026-11-05: "最后只留下一个版本, 并且明确记录禁止很多版本"): one repository main, one kernel commit that main pins, one toolchain key. No private kernel trees, compiler copies, toolchains or long-lived branches. An experiment varies a tracked input through the pipeline instead of keeping its own copy. A change starts from the version that last ran through, and anything other versions hold that the design needs is merged into it, not kept beside it.
- Regenerable caches and scratch go in `/var/tmp` on the node disk, at most 15 GB per lane. The node disk has room for only about 125 GB of container-local storage across all lanes. The Workspace was evicted on 2026-11-03 at about 109 GB, and on 2026-11-01 at about 140 GB. Eviction kills every job and empties `/var/tmp`. The disk guard may remove them after 12 hours idle. Inputs you will reuse (loaders, frozen inputs, prepared images) stay under `/workspaces`. (Coordinator rule from the 2026-10-24 scratch rule and the evictions; no operator words.)
- Commit results as soon as they exist, and commit every change to git; the paper is changed only with the operator's yes (operator, 2026-11-14: "结果一出来就提交, 有更改就提交 git, 但不能改论文"). No revert commits (operator, 2026-11-14: "不许 revert 提交").
- Before a job likely to use more than 8 GB (kernel link, full compile, census, KVM guest), read `free -g`. If under 12 GB is available, wait or do other work and retry; the Workspace was out-of-memory killed on 2026-11-03. Run at most one kernel link per lane at a time. (Coordinator rule after the 2026-11-03 out-of-memory kill; no operator words.)
- Start every commit subject with the lane name and a colon. (Coordinator rule; no operator words.)
- No lane waits (operator, 2026-11-20: "CORE 等待中? 禁止有 lane 在等待.", "如果在等的就关掉 lane是不是"): a lane with real work keeps working; a lane whose only next step is to wait for a job, a build or another lane is turned off and started again when that is ready.
- After 3–6 hours without clear progress, stop and review the route (operator: "如果一段时间(3-6h)没有明确进展, 就得看看是不是路线不对, 是不是卡住了").

## Execution evidence

Execution claims require a real KVM run (host builds and mocks are
diagnostics) with raw output under `results/<run>/` (untracked). Each run appends its key
data (verdicts, timings, focused-test results) to the lane's CSV, at most 1 MB per file.
One analysis.md is written when a PoC or schedule item finishes; there are no
per-step reports, and numbers are reported only when a task is finished (operator, 2026-10-28). The daily and weekly reports in `docs/reports/` are kept (operator, 2026-10-29). Raw output stays: raw data is moved, never deleted (line 12; the operator's 2026-11-11 words on line 5, "所有原始数据不允许删掉", replaced his 2026-11-02 permission for rebuildable large raw files, which docs/user-instruction.md keeps verbatim). Add no check, gate, signature, identity binding or provenance list the operator did not approve, and delete such checks when found (operator, 2026-11-20: "改成我没说的都禁止加, 去把所有我没批准的都删掉"; a real safety property or an observed bug is no approval). No tool refuses a compiled function or component before the compiler,
verifier or JIT decides; a verifier rejection means the trusted tier, not
native (design constraint in docs/design/staged-plan.md; operator, 2026-10-29).
