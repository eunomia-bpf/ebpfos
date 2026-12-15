# Design changes

This file is baseline v1: the original text plus this supplement, as of 2026-10-25. Changes are added here as dated entries that record the operator's words. Implementation follows only what is written in this file.

- **2026-12-13:** recorded the post-baseline engineering roadmap in [next-plan.md](next-plan.md): treat the compiler as an untrusted hint/contract generator verified independently by the kernel verifier for `safe` runtime components and progressively for verified base-kernel subsystems, enforce zero-`trusted`-escape verified scopes on core hot paths, and standardize single-responsibility PRs with mandatory performance-impact reporting and CI checks. Existing `paper/` artifacts remain frozen.
  - **Polling progress, 2026-12-15.** The [counted poll proof](../../formal/Instances/EBPFOS/SafePoll.lean) distinguishes a clear final sample from counter exhaustion using R2 at block exit. It gives the exact initial count and instruction budget needed to guarantee a clear sample under the stated producer contract.
  - **Implementation status, 2026-12-14.** The [46 changes after the policy split](https://github.com/eunomia-bpf/ebpfos/compare/28c661be32...45bade7767) cover local call membership, paired policy tests, compiler fixes for per-CPU access and bounded loops, and [verified call and return scope](https://github.com/eunomia-bpf/ebpfos/pull/51). The [incremental workflow](../getting-started.md#run-hello-with-safe-publication) uses a prebuilt image and supports rollback across CLI and MCP clients. [Latency comparisons](../testing.md#component-latency-comparison) retain the recorded run settings.
  - At that revision the parent pins `b3793db081bb`, through kernel PR #10. The [first 12 kernel changes](https://github.com/eunomia-bpf/ebpfos-linux/compare/a8b5e8dcc95f1...5a4c326cda99) also include two later changes to pointer and mutex handling. The [policy test guide](../testing.md#safe-call-boundary) distinguishes the revisions. Complete verified coverage of core hot paths remains a roadmap goal.
  - **Address comparisons, 2026-12-15.** The [return proof](../../formal/Instances/EBPFOS/SafeResults.lean) characterizes when comparisons of an integral address word preserve the null test. It relates the observed branch to the selected return source and the caller's read bounds. Across pointer choices it checks every reachable producer and rejects cycles without a source. The inferred declaration must come from a reachable producer, so a choice among null-only returns cannot introduce an object type. A zero test on the bitwise OR of two addresses also splits into independent comparisons. A nonzero OR leaves either address free to be null.
  - **Method contracts, 2026-12-15.** The [dispatch proof](../../formal/Instances/EBPFOS/SafeFields.lean) derives a common buffer contract for all methods in a resolved slot. Given the previous slot summary, rechecking new and changed methods gives the same decision as checking the full replacement list.
  - **Operations maps, 2026-12-15.** The [map proof](../../formal/Instances/EBPFOS/Operations.lean) relates lookup and key enumeration to the last successful edit. A row with no overrides still has key zero. A failed read, unresolved descriptor or failed code preparation leaves the previous row intact. The dispatch contract covers the native method and every override visible between edits. For a caller starting later, the proof checks exactly the targets visible from its initial snapshot and locates a rejected buffer span at an edit count.
  - **Call and return contracts, 2026-12-15.** The [publication proof](../../formal/Instances/EBPFOS/SafeCalls.lean) checks that required entries still resolve to verified local functions. The [return proof](../../formal/Instances/EBPFOS/SafeResults.lean) separately bounds what a caller may read from a returned pointer. Both rely on complete resolution of call targets.
  - **Stack arguments, 2026-12-15.** The [return proof](../../formal/Instances/EBPFOS/SafeResults.lean) traces a borrowed argument to the last store touching its slot on each incoming path. Across nested branches, a failed recovery implies a missing or invalid spill on one path or disagreement between paths. A complete pointer store after a join can restore agreement. For accurately classified stores with matching payloads, the eight bytes read from the slot yield the same pointer used to bound the caller’s read. When the argument writes miss the selected field, the certified load returns its original value.
  - **B1 progress, 2026-12-14.** The [matched-return proof](https://github.com/eunomia-bpf/ebpfos/pull/62) and [RCU sibling cases](https://github.com/eunomia-bpf/ebpfos/pull/83) landed on `main`. The [sleepability proof](../../formal/Instances/EBPFOS/SafeSleep.lean) now covers every finite call path to a resident blocker on the resolved graph. Correspondence between the extracted graph and kernel instructions remains open.
  - **Blocking calls after replacement, 2026-12-15.** The [sleepability proof](../../formal/Instances/EBPFOS/SafeSleep.lean) shows when a replacement can reuse blocking marks outside the callers of changed functions. With a fixed resident boundary, checking each cached mark against a path to a blocker and checking for omissions permits incremental reuse. Falling back to a full scan on invalid evidence gives the same admission decision for any supplied list.
  - **Resident fields, 2026-12-15.** The [B3 proof](../../formal/Instances/EBPFOS/SafeFields.lean) ties each overlapping word store to the operator's grant and the storing function's request. Under the [alias and body assumptions](../../formal/Instances/EBPFOS/README.md#static-premises-and-their-checks), a reader of an aligned word sees the last stored value or the initial value if no store occurred.
  - **Entry stores, 2026-12-15.** The [word store proof](../../formal/Instances/EBPFOS/EntryStores.lean) connects resident entry bounds to field authority. A store beyond the prototype requires a larger type authorized for the entry argument. The store instruction can change only the requested field in that object. For a shared writer, each registration must authorize the field at its own offset before publication. The argument identifies a unique writable object in a checked table, and the store preserves all other listed objects. With a borrowed reference backed by the allocation, the binding survives changes to other objects throughout the recorded history.
  - **Shared object bounds, 2026-12-15.** The [field proof](../../formal/Instances/EBPFOS/SafeFields.lean) now derives isolation for every listed object from one checked table and the resolved call arguments. Each store belongs to exactly one writable object. No store touches a read-only instance of the same type or a gap between objects. The table and bindings must stay valid throughout execution.
  - **B2 and B3 progress, 2026-12-14.** The [frame proof](../../formal/Instances/EBPFOS/SafeFrames.lean) preserves inherited tokens in calls without ownership transfer. The [field proof](../../formal/Instances/EBPFOS/SafeFields.lean) requires a resident write grant and carries buffer bounds through forwarding calls. The proof obligations still include accurate resource identities, resolved calls and resident policy facts.
  - **Scoped rule ownership, 2026-12-15.** The [rule proof](../../formal/Instances/EBPFOS/RuleSelection.lean) covers exclusive ownership, conditional selector replacement, explicit rollback and group removal under serialized publication. It checks the verified entry slots of each selectable version and follows retained providers through queued work. For a single open descriptor it accounts for every epoch increment across a finite sequence of updates and removals. It also proves that disjoint subtrees retain the same contributing links for fixed selector inputs and that both queries must identify a rule to report rule fields after reopening.
  - **Returning warnings, 2026-12-15.** The [site proof](../../formal/Instances/EBPFOS/SafeWarnings.lean) checks the constant ordinal against the current image and a unique resident binding for the entry, calling instruction, context and successor. The proof derives the ordinal before filtering and rejects ambiguous records or a stale index after a shift of the table entries. Serialized marking and clearing preserve all flag bits except the shared once bit. For fixed boot grants, a worker take traces back to a checked entry and ordinal even when requests from several versions coalesce. For a reached call with an entry grant, the proof derives the operand and ordinary program permission separately. Under sound native effects and a complete private write footprint, either authorization rule preserves the verified continuation and protected memory on normal return. With no further arrivals or outstanding submissions, an advancing worker takes each pending site once within the current scan and at most one more pass. This bound assumes serialized bitmap operations and does not establish scheduling latency.
  - **Suspended calls, 2026-12-15.** The [publication proof](../../formal/Instances/EBPFOS/SafeCalls.lean) checks proposed continuations against the resolved root and each saved call in the replacement program. [Trace replay](../../formal/Instances/EBPFOS/SafeFrames.lean) checks how the same slot resolves in each snapshot. It derives a path from the new entry and preserves each token's history when the binding, resource table and executed steps match under renumbering. Checking a region closed under control flow covers all reachable pauses from the bound entry without a per-execution log. For rollback, a checked inverse on the region also covers pauses reached in the replacement after publication. Immediate rollback restores the exact control stack. Later rollback preserves the intervening token changes and yields a continuation from the original pause. Moving live stack bytes remains open.
  - **Nested calls, 2026-12-15.** The [blocking proof](../../formal/Instances/EBPFOS/SafeSleep.lean) tracks explicit sleep and mutex acquisition through suspended calls. The [ownership proof](../../formal/Instances/EBPFOS/SafeFrames.lean) tracks each token separately. A callee that releases an inherited reader and reacquires it would restore the depth but violate the token history.
- **2026-11-05 (operator: "你去设计一下完整的目录结构和开发框架, 包括编译框架和编译工具链? 确保只有一条, 工程化也做好. 这个最高优先级"):** the target layout, single pipeline, single toolchain, store and queue are in [engineering.md](engineering.md).
- **2026-11-04 (operator: "验证器可以单独做一个, 但是先不接入. 额外的 check 是不是有一个单独的顶层 verifier 文件夹? 有多少顶层文件夹? verifier 文件夹里面可以用 POC, 测试, 可以加上我们 design 需要的 check, 但是不能接入我们现在的链路. 以及任何 check 都必须放在这个新的文件夹里面"):** any check lives only in top-level `verifier/`, which the current pipeline does not use.
- **2026-11-04 (operator: "你应该先把我们的新增的都删掉, 先不允许增加. 设计文档里面说的留下了变成等待增加但是先不增加. 继续都删掉, 不要留着"):** all added checks are deleted with none kept, and no check is added for now. The checks the design documents describe stay in the documents as pending. Until they return, the verified tier means acceptance by the stock verifier.
- **2026-11-04 (operator: "禁止增加非设计要求的任何 verifier / 运行时检查/编译器检查规则. 需要增加的话需要我明确批准. 可以放宽, 不能增加. 改"):** no verifier, runtime or compiler check is added unless the design requires it or the operator explicitly approves it. Relaxing a check is allowed.
- **2026-11-04 (operator: "派去一个全部删除所有新增的规则代码"):** every rejection added to the verifier, JIT and loader since stock v7.1.8 is being deleted (task NORULE, experiments/norule/2026-11-04/deleted.csv), including the conditions on typed pointer stores, kfunc-style argument contracts and option rules described in this directory. Until the operator says otherwise, this order takes precedence over those descriptions, and a function passing the verifier no longer carries those checks. A new rejection needs the operator's own words.
- **2026-10-25:** the current staged plan (this section). The end state is unchanged, and no run-time checks are added.
- **2026-10-25:** fixing function by function is forbidden. The verified tier scales only through a whole-image failure table ranked by class, one generic compiler rule or one generic, upstreamable verifier rule per class, and acceptance by whole-image gain (rule in AGENTS.md).
- **2026-10-25:** the layout-change epoch with migration ("Components, data and versions") must be implemented as part of dyn link, after the organization pass.
- **2026-10-25** (operator: "放宽都可以放宽, 其他设计不要动"): the verifier guarantee scope narrows by options A–F (Verifier guarantee scope), with no inserted checks. Each function records its tier. Nothing else in the design changes.
- **2026-10-27** (operator: "组件这个现在就要设计好, 并且确保实施"; "这几个禁止 block? 干嘛 block?"): components are designed and aligned with eBPF links, cgroups and bpftool (Components). No construct blocks compilation; unlowerable sites cross the native boundary (No construct blocks compilation).
- **2026-10-27, correction** (operator: "应该说整个函数留在那里被调用? 我们的设计约束有没有性能接近原生? 不应该每一个 asm 一个 kfunc?"): a function with unlowerable assembly stays native as a whole and is called across the native boundary. There are no per-site kfunc stubs (P6, performance close to native).

- **2026-10-25 (organization):** operator: "One guest module." The shared guest implementation is now `tools/kvm_guest.py`; the earlier code-map paths record the pre-organization layout. [Organization record](../../archive/history/2026-10-28-repository-layout-record.md#current-organization-2026-10-25).

- **2026-10-25 (organization):** operator: "runtime/ grouped into link, process, native, measure and tests." Those groups are now the runtime source layout; [runtime navigation](../../runtime/README.md) gives current paths. The earlier code map records the pre-organization layout.

- **2026-10-25 (organization paths):** operator: "Update the paths in the code map and tools layout of the design supplement to the organized state (paths only)." The supplement now names the organized evaluation, guest, runtime and views paths; the design and delivery order are unchanged.

- **2026-10-25 (organization paths):** operator: "tools/componentizer tests into tests/, only after P has stopped (P/STOP exists)." The compiler-root controls now live in `tools/componentizer/tests`; stage-specific controls retain their paths.
- **2026-10-27** (operator: "这个必须变成同一个形态, 确保同一个形态. 设计文档需要补充. 设计文档可以拆分成好几个, 确保清晰"): dyn link uses eBPF's form for both eBPF and native versions (program fds, an entry-replacement bpf_link, cgroup selection, generated operations-table objects, bpftool), replacing the ioctl journal interface ([linking.md](linking.md)). The supplement is split into the files of this directory, and the original design text is unchanged.
- **2026-10-27** (operator: "KOperation 先不做"; "也不需要等验证, 现在就可以做? 现在确保先做 poc?"): no KOperation work for now. The low-level paths get a dyn-link PoC now, without waiting for verification: the syscall entry C path, the page-fault handler, the context-switch C part (`__switch_to`) and one DMA driver (virtio-blk request path). Each is relinked live through the same link form with a native version built from source; its assembly stays native.
- **2026-10-27** (operator: "栈超 512 字节（37 个）和不支持的调用约定（33 个），要改 LLVM. AGENTS.md 禁止提高验证器的预算??? 不是说可以改编译器吗, 删掉这个莫名其妙的规则, 我们可以增加预算, 必须增加预算, 验证器也需要修改"):
  - the rule against raising verifier budgets is removed;
  - verifier budgets are raised where the whole image needs it, and the verifier is modified with generic rules;
  - the LLVM BPF backend, the JIT and the verifier gain frames larger than 512 bytes and the x86 calling convention (a sixth argument, aggregates by value); the stack part now uses the configurable x86-64 budget in [compilation.md](compilation.md), with [C3 execution evidence](../../experiments/p-compiler/c3/analysis.md); calling convention support remains separate work;
  - loop bounds that come from struct fields reach the verifier as field-range facts proven at every write ([compilation.md](compilation.md), [verifier-scope.md](verifier-scope.md)). The [X2 producer and upstream rule](../../experiments/u-verifier/x2-fields/analysis.md) implement the first conservative constructor/writer class.
- **2026-10-27** (operator: "我们现在的方案是什么? 为啥这些做不到?"): there is now a plan for each coverage limit ([linking.md](linking.md), Coverage limits):
  - every function gets an entry NOP in the link's own section;
  - `noinstr` functions switch at their call sites;
  - init code is counted as boot only;
  - inline units are completed transitively;
  - per-process internal calls use the caller chain up to the nearest binding point.
- **2026-10-27** (operator: "我们的切换点应该不需要任意函数, 而是 component 吧? 不需要强迫所有都能切换?"): switch points are component entry points (operations-table methods, syscall entries, functions called directly from outside the component). Internal functions are part of a component version and are not switched individually. Coverage is reported per component, with the function-level count kept as a secondary number ([components.md](components.md)).
- **2026-10-27** (operator: "如何定义组件? 组件之间共享的数据结构, 如果没法直接迁移的咋办? 是不是有一些运行时的 reload / CO-RE 机制?"): components are defined by declared seeds and call-graph dominance ([components.md](components.md)). Shared layout changes are handled, in order, by CO-RE relocation, side tables for added fields, the migration epoch, and otherwise refusal ([shared-data.md](shared-data.md)).
- **2026-10-27** (operator: "那就混合方案, 尽量保证最小修改"): hybrid object access ([shared-data.md](shared-data.md)). Scalar fields of owned types are verified as a bounded region with direct access and no copy. Pointer fields and lifetime keep the typed rules. This is one generic verifier rule keyed by a compiler-emitted BTF tag.
- **2026-10-27** (operator: "按这个字段的函数原型检查参数类型???? 那是不是变成 runtime check??? 不应该不改写吗 … 那我们就让它支持这样, 运行时不需要任何额外的检查"): indirect calls stay indirect calls. The BPF backend emits `callx`, the JIT emits the native indirect call unchanged, and the verifier checks the field prototype at load time. Nothing is added at run time ([compilation.md](compilation.md)).

- **2026-10-28 (implementation of the October 27 x86 calling-convention decision):** compiled globals, native kfuncs and field-typed indirect calls can return INTEGER C records up to 16 bytes on x86-64. The compiler retains logical BTF records and the frontend's existing integer results; the verifier checks both occupied return words and gives R0/R3 unknown scalar bits, with no pointer capability or boolean/field range inferred. Padding alone does not create a second result. The sixth argument maps directly to native R9. Pointer-bearing records and SSE values stay outside the scalar-record rule. Native stack arguments and integer by-value records now use ordinary global contracts; integer MEMORY results use a caller-owned buffer whose complete scalar output is checked at return. Local, incoming, outgoing and result areas stay distinct in verifier state. The entry link now binds these integer-value globals directly at native symbols, retaining their full logical BTF layouts; scalar tracing trampolines remain excluded from native stack and MEMORY-result layouts. Native kfunc/callx boundaries with stack-passed values and pointer-bearing value contracts remain C4 work. No check, dispatcher or adapter runs on the call path. [C4 compiler/KVM results](../../experiments/p-compiler/results.csv) are focused ABI evidence, not a Linux-source admission count.

- **2026-10-28 (implementation of option E approved October 25):** the generic `loop:kernel_protocol` contract uses stock SCC state coverage and retains the memory and resource checks. Native progress remains assumed; default compiler integration and joint post-A–D tiers remain pending.
- **2026-10-28** (operator: "一个组件打成一个 BPF 对象? 一个函数一个 bpf prog?"): a component version is one BPF object with one program per entry point. Internal members are subprograms (global ones verified once, static ones in context), as in the original design ([linking.md](linking.md)).
- **2026-10-28** (operator: "不应该还是一个函数一个程序吗?"): the verification unit stays the function. Every member is a global subprogram verified once by itself with argument contracts. The component object only packages them. Caller-context (static) verification is a counted fallback to reduce ([linking.md](linking.md)).
- **2026-10-28** (operator: "去做, 先读 Cordis 再写一致性文档? 我们应该已经做了形式化吧?"): added [consistency.md](../../formal/design.md), which maps Cordis (arXiv 2608.25512) onto eBPFOS and states spatiotemporal version consistency. No formal model existed yet; a Lean model is planned there.
- **2026-10-28** (operator: "这个还差多少? 是不是现在立刻做"): a trusted eBPF tier is added before the end state. Functions compiled from unmodified source that do not yet verify are loaded through the privileged staged path, which runs the verifier's rewriting and fixup passes but not the safety proof. Tiers are reported separately ([staged-plan.md](staged-plan.md)).
- **2026-10-28** (operator: "我们能先做出一个比较大的通用的形式化语义的贡献吗?"): a general formal semantics of live multi-version replacement, mechanized in Lean, with eBPFOS as its main instance ([consistency.md](../../formal/design.md)). Task FORMAL builds it.
- **2026-10-28** (operator: "这个是不是还能有更强的保证? … 这个 lane 要让它直接去写论文"): the formal target is raised to per-scope refinement, cross-scope non-interference, switch linearizability, progress and rollback availability, state-transfer correctness, compositionality, and end-to-end guarantees for the verified tier. Task FORMAL writes the paper under docs/paper/formal/ together with the Lean proofs ([consistency.md](../../formal/design.md)).

- **2026-10-28** (operator: "Add the privileged trusted load path for programs compiled from unmodified kernel source. It runs the verifier rewriting and fixup passes that the JIT needs (call resolution, relocations, inlining) but not the safety proof, and it records each program tier."): the staged plan adds the trusted eBPF tier. Verified, trusted and native counts remain separate; the final verified-kernel goal is unchanged. ALLBPF uses V's existing entry link without changing its interface or journal.
- **2026-10-28** (operator: "形式化的部分能不能是一个通用的更大的更难的但是实际上很重要的问题?" ... "可以, 先补进设计文档, 让 FORMAL 按这个写"): the formal work is about mixed-version safety in general. Its parts are:
  - local two-version obligations;
  - a composition theorem over any number of versions, scopes, switches and rollbacks;
  - rollback availability;
  - mixed trust;
  - automatic checkability.

  Instances are eBPFOS and a distributed rolling upgrade. Spatiotemporal consistency and the stronger guarantees become consequences of the composition theorem for eBPFOS. Task FORMAL writes the paper on this line ([consistency.md](../../formal/design.md)).
- **2026-10-28** (operator: "把理论的对象从"系统"换成"一次改动" 我觉不对? ... 也丢掉了有趣的保证吴运行时检查等等"): the formal work keeps the whole running system as its object. Its headline is that static checks alone give guarantees that normally need separate systems or a mediating runtime: per-scope refinement, cross-scope non-interference, switch linearizability and rollback availability, with no run-time checks. The two-version obligations are the proof method. The second instance is an in-process shared-memory system instead of a distributed rolling upgrade ([consistency.md](../../formal/design.md)).
- **2026-10-28** (operator: "过时的清理一下? 形式化验证单独一个顶层文件夹, 文档也丢进去? ... 分布式实例 干嘛删掉? 留着是不是更好?" and "我觉得应该全部整理一下?"): the formal design was consolidated into one current text in [../../formal/design.md](../../formal/design.md). The distributed rolling upgrade is kept as a third instance, next to eBPFOS and an in-process shared-memory system. Each file under docs/design/ now states its current position as one text, and the history stays in this file and in git.
- **2026-10-28** (operator: "14,646 这里你应该报编译成 ebpf 的, 不是连接的? 我们是不是要求编译成 bpf 的就等于可以 dyn link 的? dyn link 的单元是 component? component 先尽可能小, 可以接近单个函数, 不能单个替换的, 比如说 inline 或者noinstr 算是 componet 一部分, 不单独替换?"):
  - Everything compiled to eBPF must be dyn-linkable: every compiled function belongs to a component that links.
  - The headline reports functions compiled to eBPF first, then verified, trusted and native. Native relinkability is no longer a headline number.
  - The dyn-link unit is the component.
  - Components are as small as possible, close to a single function. A function that cannot be replaced alone is part of the component it is attached to, and is never switched alone:
    - callers holding inline copies join the component of the inlined function;
    - noinstr functions join their caller;
    - functions without a patchable entry join their caller.
  - Minimal components replace the seeds, dominance and min-cut grouping as the default ([components.md](components.md)). Shared types whose layout a version changes follow [shared-data.md](shared-data.md).

- **2026-10-28** (operator: "The paper. It lives in formal/paper/; move docs/paper/formal/ there if that has not happened yet."): the formal paper and its bibliography move into the self-contained Lean project. This changes its location, not the theory or kernel design.

- **2026-10-28 (implementation of X4, operator: "Each verifier rule is generic and upstreamable."):** global functions may carry a checked read-only byte-buffer result contract. Every exit proves readable, stable unmanaged array-map storage and bounds; callers gain only a bounded read-only view. The compiler describes constant byte-array results in BTF, with no instruction or run-time check added ([verifier-scope.md](verifier-scope.md)).

- **2026-10-29** (operator: "这个干嘛不是也编译成 ebpf? 类似 aot? 不可以吗? 我们的启动路径能不能一开始就支持 ebpf os 启动?", then approving the proposal: "我觉得现在就派 assistant 去做?"): the kernel image is built ahead of time from eBPF. The upstream verifier and JIT run at build time; the JIT's relocatable machine code replaces the native body of every compiled function, boot and `__init` code included, with each tier recorded. The machine boots that image. This replaces the bootstrap loader and handoff (P8). Runtime links are used only for new versions. Schedule items A1 and A2.

- **2026-10-29** (operator: "我觉得不应该和任何东西直接 bind? 是不是有一个 late bind 之类的模型?", then approving the proposal: "就这样, 也去做"): version selection is late binding.
  - Versions are bound to nothing.
  - A verified rule program maps an operation's context to versions.
  - Binding points are Linux's existing indirect dispatch: the syscall entry, operations-table pointers and deferred-work function pointers. Each resolves the rule once per rule epoch, at first use, and caches the result in place.
  - A rule change advances the epoch, and cached pointers fall back to the resolver at quiescent points.
  - A logical operation resolves at its outermost binding point. Inner binding points and the work it queues inherit that decision.
  - The cgroup attachment becomes one rule.
  - Schedule item L6.
- **2026-10-29** (operator: "It never merges its callers into one component"; "A new version of a shared member republishes every component that holds it, in one L1 transaction"): L2 is reopened. Every patchable function keeps its own component; inline, noinstr and unpatchable functions are private copies in each caller or holder. A native-only holder or an unpatchable entry makes only its own component non-replaceable ([components.md](components.md)).

- **2026-10-29** (operator: "这个是不是还是可以一定程度上需要绑定表? 还有比现在的更好的方案吗?除了在锁边界切换?", then "去做"):
  - Where Linux has a per-open handle, the late-bound choice is cached in the handle (L7).
  - Per-view kernel mappings, with the page table as the binding table, are prototyped (L8) and compared with L6's owner-boundary handoff before either becomes the default.
  - A state-compatibility contract stays required for any two versions that share object state.

- **2026-10-29** (operator: "以后也要记住不要加这种不必要的拒绝", then "作为一个设计约束写进去"): a design constraint.
  - A compiled function stays native only for one of three reasons: the LLVM BPF backend cannot emit it, it needs an instruction with no eBPF form and no existing KOperation, or the JIT cannot emit it.
  - A verifier rejection places it in the trusted tier.
  - No tool refuses a function or component before the compiler, verifier or JIT decides. Prediction screens, stale limits and policy checks without a design reason are deleted. R1 (NOREFUSE) removes the existing ones.

- **2026-10-29** (operator: "放开不放开应该只和 verifier 有关? trust 不就可以了? 编译器要确保内联汇编正常编译啊"): inline assembly in C no longer keeps a function native.
  - The compiler carries each inline `asm` statement as native x86 instruction bytes, with operands bound to the JIT's register mapping and patch-site records kept. The JIT emits them unchanged.
  - Such programs are in the trusted tier.
  - KOperations matter only for the verified tier.
  - Schedule item C6.

- **2026-10-29** (operator: "是不是要严格加一条规则禁止不必要的重新测量? 口径也需要有一个框架统一? 禁止随便改?"): one whole-image measurement, defined in docs/measurement.md.
  - The denominator is the C function definitions of the configured image.
  - Each definition has one tier from the booted AOT image.
  - There is one command and one owner, WK, which runs it when an item finishes or at most daily.
  - Other numbers are diagnostics.
  - Changes need operator approval.

- **2026-10-29** (operator: "口径的话可以报5-6个数字, 但必须统一框架做? 禁止做机制的 agent 来做统计和测量/ 不能要求 agent 报数?"): coverage is reported as six numbers from one framework: definitions, compiled, running as eBPF from boot, verified, live-replaceable and native by cause. A dedicated MEASURE agent, which builds no mechanism, runs the one command. Mechanism agents neither measure nor report counts, and tasks do not ask them for counts.

- **2026-10-29** (operator: "延迟绑定 不是应该自动全面生效的, 不需要一个个做? 还有啥你可能在一个个做? 任何都不应该一个个做吧?"): a design constraint that nothing is done one instance at a time.
  - Binding points are derived automatically from BTF.
  - Per-view mappings are the default binding mechanism.
  - Inline assembly is carried generically.
  - Refusals are removed structurally rather than reviewed site by site.
  - Layout users, locking and lifetime facts are derived from whole-image analysis.
  - Failure classes get one generic rule each.
  - Item L9.

- **2026-10-30** (operator: "是不是把 kernel config 改的更小, 从 minimal 开始一点点往上加模块?"): the AOT image is grown by kernel configuration rungs, from a minimal BusyBox-booting configuration to the full one, rather than by splitting the function set. Measurement reports each rung with its own denominator.

- **2026-10-30** (operator: "agent 禁止改设计文档, 设计文档只允许你来改"): only the coordinator edits the design documents, and only to record operator-approved decisions. Agents put implementation details into their experiment analyses.
- **2026-10-30 (measurement stages, runtime path, ladder):** operator: "运行时路径 也可以做" and "去开临时 agent, 去做" approve four changes: measurement numbers are reported per stage, before boot for compiled, verified and native causes; the runtime path is reported beside the AOT path; all ladder rungs compile and verify now while boot comparisons stay rung by rung; and a temporary agent makes live replacement work in the AOT image. Live-replaceable now counts the entry-replacement link or the per-view kernel mapping. docs/measurement.md and the A3d row are updated.
- **2026-10-30 (consistency edits, operator: "文档是不是要整理? 不要留着这样的自相矛盾的东西"):** wording only, no decision changed. shared-data.md now says objects are not copied into maps but owned objects are verified like a bounded map value (the 10-27 hybrid rule). linking.md names the binding-rule link instead of the removed cgroup attachment. scale.md puts time targets on the measurement command instead of the census. measurement.md reports the W2 transaction as the runtime path.
- **2026-10-30 (consistency edits, continued):** wording only. design.md's "Not part of the design" list now says that native-boundary calls and in-place linking through the entry-replacement link (the runtime path) are current, while the ftrace, fentry, freplace and struct_ops routes stay removed. design.md and scale.md point to the measurement command instead of WK STATUS.
- **2026-10-30 (implementation of the components.md rule):** the reserved entry padding is removed (CONFORM, 3c80d5f058 and fd1cd718d1). Inline, `noinstr` and unpatchable functions need no separate patchable entry; this supersedes the 2026-10-27 sentence "every function gets an entry NOP in the link's own section".
- **2026-10-30 (operator: "提交前只跑改动相关的单元测试和 KVM 测试; 全量测试统一跑, 每小时在 main 上跑一轮, 谁的提交弄坏了就交给谁修"):** agents run focused unit and KVM tests before committing; the full `make test` runs centrally once an hour on main under the Makefile lock, and each failure goes to the task whose commit caused it (AGENTS.md).
- **2026-10-30 (consistency audit, operator: "文档是不是要整理? 不要留着这样的自相矛盾的东西", "你来看看定点修改"):** the sentences that contradicted later entries were edited in place. design.md: the baseline note, native causes in Bootstrap, view selection by rule, component and verification units, callx instead of closed dispatch, loop termination by option E, the headline (now the six numbers). linking.md, components.md, compilation.md, staged-plan.md, verifier-scope.md, formal/design.md, measurement.md and AGENTS.md were brought to the same decisions. Open-coded iterators are not used, following the constraint that nothing is inserted on an ordinary call path.
- **2026-10-31 (layout changes, operator: "好, 是不是性能几乎没啥影响?"):** the first-use side table and per-object migration need a check at access time. It is allowed only for a changed type, only in code touching it, and the migration check only during its epoch; versions that change no layout add nothing (shared-data.md, AGENTS.md).
- **2026-11-04 (operator: "kops 也去做, 让本地 assistant 参与"):** KOperation work resumes, superseding "KOperation 先不做" of 2026-10-27. A KOperation is still needed only for the verified tier, and the trusted tier keeps carrying inline assembly as native bytes. New KOperations are ordered by what the verified tier needs, starting with the instructions in the paper's target functions (docs/paper/experiments.md). Each is one per opcode and applies to all instances.

## 2026-11-05: standard tools for the queue and toolchain

Operator: "有没有不必要的自己造轮子", then "按你说的去做. 大幅度减少重复的框架代码, 保持功能不变, 减少 70% 重复的, 让 assistant 去做". [engineering.md](engineering.md): the queue is Pueue with a thin wrapper, the toolchain is the container image plus one CMake project, and a new section says what framework code is and that it has one implementation. No check is added.

## 2026-11-05: stale statements after the check deletion

LAYOUT listed design text that still described deleted checks as current. [verifier-scope.md](verifier-scope.md) and [linking.md](linking.md) now mark them pending, [formal/design.md](../../formal/design.md) says the link-time checks are pending in the code, and AGENTS.md no longer forbids the standalone `verifier/` folder. No rule changes. The broken memory-model link now points at the archive.

## 2026-11-13: KOperation proofs approved

Operator: "内联汇编,审核第四次提出: 去做, 另一个 assistant 去干活". KOperation proofs for inline-assembly native sequences leave the pending list of design.md (Current state) and return to work in the assistant task KOPS on phobos-vt. Inline assembly was 8,036 of 18,489 final refusals (43%) on the isolation configuration, and 11,275 trusted definitions carry the native-sequence marker.

## 2026-11-14: native sequences are checked through eBPF bodies (the kprog method)

Operator: "kops 只是 verify, 不会修改任何指令本身的表达方式吧. 或者换成 kprog?" (11-13), then "我们要不要用 kprog 不是用 kops 这是不是简单了" (11-14). On the 15:13 isolation image of 11-13, a wrong fact from the hand-written x86 model inside the verifier (an 8-byte coerce read as zero) let the dead-branch passes delete the `sti` of IRQ-restore paths, and 98% of boots panicked.
- The verifier carries no x86 model. Each native sequence of a verified definition gets an eBPF body built per instruction from kprog's tested x86 semantics (eunomia-bpf/bpf-benchmark, kprog/x86, differential-tested against the processor). An instruction kprog lacks gets the smallest body that states its effect on what the verifier sees: an unknown result, no visible effect, or a trap. The ordinary verifier checks that body in place of the native bytes, and the JIT emits the original bytes. Safety rests on two facts, as in kprog: the verifier accepts the body, and the body is faithful to the bytes.
- Verifier facts never rewrite a compiled kernel definition: the dead-branch, dead-code and nop passes stay off for them.
- The x86 semantics added to verifier.c since 11-12 leave it as bodies cover their families. The assistant task KOPS keeps the work with this method.

## 2026-11-14: the hand-written x86 model leaves the verifier at once

Operator: "旧的不需要继续做了吧". The KOperation model of 11-12 and 11-13 stops now instead of family by family. One change takes it out of verifier.c; a definition carrying a native sequence returns to the trusted tier until its eBPF body (entry above) lands. Verified counts that relied on the old model are withdrawn; the published 10,308 of 29,422 stands until the final full confirmation.

## 2026-11-14: inline-assembly definitions are verified by kprog, with no kernel or compiler change

Operator: "含内联汇编的定义 只要能被 kprog 验证, 是不是我们就可以直接把那个受信标记成已验证? 不需要改动任何内核, 不需要改动任何编译部分. kops 相关的清理掉. 也不要做了. 改成一个个试试能不能被 kprogs 验证, 记住". This supersedes the two earlier 2026-11-14 entries.
- KOperation work stops. Its additions leave the kernel and the compiler in one change, which keeps the carriage of native bytes and their records for the trusted tier.
- Every trusted definition that carries inline assembly is tried on its own with kprog as it is (eunomia-bpf/bpf-benchmark, one pinned commit, its generator, simulator and the stock verifier rules) on the definition's native code. A definition kprog verifies counts as verified, labelled "verified by kprog" in the measurement; the kernel and the compiler stay unchanged.
- Verifier facts still never rewrite a compiled kernel definition.

## 2026-11-14: KOperation returns, with protections

Operator, after the kprog outlook (kprog as it is supports no calls to other kernel functions, no gs: accesses, no ud2 or cmpxchg; the 05:58 audit found a blocker in each of 40 sampled definitions): "这么说还是 kops 好? kops 会导致函数改变吗?". KOperation leaves the inline-assembly bytes unchanged; on 11-13 a wrong fact from one of its rules reached the verifier's dead-branch passes, which deleted real instructions. Those passes are off for compiled kernel definitions since 0f1b259f2c, so a wrong fact can no longer change a function. This supersedes the earlier 2026-11-14 entries:
- KOperation semantics come back after the rebuilt isolation image boots, restored from history as new commits, with coerce_reg_to_size's identity for size >= 8 and no fact-driven rewriting of compiled kernel definitions.
- Each restored family's rules are checked for soundness on the processor: every concrete result must lie inside the range the verifier claims for it.
- kprog as it is gets one 40-definition sample for the record.

## 2026-11-14: the verifier never changes the image; verifier work moves to its own Workspace

Operator: "修改构建规则, 以及, 改 verifier 的部分不应该和别的, 包括启动镜像/替换等等的相交或者在一个 workspace 里面吧? verifier 怎么改都要确保 image 不变?".
- The image is built from the compiler's output through one path for every definition, the trusted load; the verifier's result for a definition is a label (verified or trusted) in the measurement, never a byte of the image. A verifier change recomputes labels and rebuilds nothing.
- Verifier work (VERIFIED, KOPS) moves to a Workspace of its own, with its own kernel version, tree and verify-only loads; it publishes verdict tables. The image Workspace (phobos-vt: CORE, PERF) builds, boots and measures, and moves its kernel pin when it chooses.
- Compiler changes still change the image and are checked by a boot there.

## 2026-11-14: verifier work stays in the two Workspaces, separated by path

Operator: "不应该新建 workspace? 不是 vt 一个 will 一个吗". This replaces the second point of the previous entry: no new Workspace. phobos-vt keeps the isolation configuration and will the other configurations, each with its one kernel, tree, image and base. The separation is by path inside each Workspace:
- The image takes every definition through the trusted load, so no verifier change alters a component's code.
- Verifier work runs verify-only jobs: it never builds or boots an image and takes no lock.
- A verifier change rebuilds only the verifier objects of the base kernel (incremental, minutes) for the verify-only guests; the image is relinked only when an image task needs a new one.

## 2026-11-14: one Workspace verifies, the other does the configurations

Operator: "不是, 一个 workspace 负责 verify 一个负责配置?". This replaces the Workspace part of the two earlier 2026-11-14 entries on separation.
- yunwei356/ebpfos-dev (will) verifies. VERIFIED and KOPS run verify-only loads of the compiled units in will's tree, starting with the isolation configuration, and publish verdict tables through the measurement command.
- yunwei356/ebpfos-phobos (phobos-vt) does the configurations. CORE, PERF, CONFIGS and USECASE build, boot and measure images. phobos-vt has the NVMe disks, and its timings run on bare-metal KVM; will is a QEMU VM with a slow disk, and verification is CPU-bound.
- The image takes every definition through the trusted load, so verdicts are labels only. Results move between the Workspaces only through the repository.
