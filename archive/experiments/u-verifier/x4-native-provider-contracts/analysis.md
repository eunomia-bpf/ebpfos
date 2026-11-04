# Native provider argument contracts

## Question

Can the Native compiler describe complete argument-memory interfaces automatically, and can the upstream verifier retain those provider facts while checking an ordinary Native call?

## Setup

The focused KVM pair uses Linux source `765d0570f91dbc992406fa83b8534f383e6f3583` plus the recorded VERIFY2 Native-call and resource-summary changes. The candidate adds the provider-declaration repair, committed as `0a49947de593986c2b2c5f97b2558cadd6be2c2b`. The kernel uses the retained W2 small census configuration, Os and full LTO. `CONFIG_FRAME_WARN=4096` changes a host compiler warning; verifier budgets are unchanged. One kernel build directory is retained under `/workspaces/verify2-inputs/kernel-build`. The preceding prepared image is under `contracts/kernel-before`; superseded build objects are replaced in the same directory.

Native provider modules are compiled from the same fixture source, using ordinary Kbuild with Clang/LLVM 18 and the recorded Native BTF encoder. The baseline omits inference. The candidate runs the production Native-retention optimizer plugin with an empty entry-retention inventory: inference still scans every definition. There is no selected-function list for the new rule. BPF callers use Clang 18's BPF target, the ordinary libbpf loader, the real kernel verifier and JIT, and the existing syscall test-run interface. QEMU command records retain the actual KVM guest settings and image identity.

## Results

| Focused check | Outcome |
|---|---|
| Fixed scalar reads within source pointee bounds | Inferred automatically; safe callers execute with expected values |
| Unused pointer inputs in supported bodies, including pure-global readers | Only address facts inferred; valid calls execute |
| Nested exact direct source calls, including nonzero field offsets | Complete callee extent fits the caller input; safe calls execute |
| Short or NULL nested-call inputs; oversized callee regions | Reject |
| Weak providers and calls through recursive, interposable or indirect targets and attributed declarations | No inferred provider or call summary |
| Mixed used and unused pointer inputs | Used memory retains its full checked extent; unused NULL address passes |
| Explicit bounds and valid bounded callers | Provider declaration retained; bound respected |
| Out-of-bound scalar caller | Old kernel admitted it load-only; repaired kernel rejects it |
| Small buffers, NULL dereferences and untrusted pointer bits | Reject |
| Held reference passed to an inferred unused input | Reject |
| Observed pointer inputs with writes, atomics, pointer-valued loads or variable offsets; calls without source summaries | No new inferred memory contract |
| Opaque assembly or unsupported machine/frame introspection | No inferred interface; hidden-register NULL caller rejects |
| Explicit protocols, type tags and stock special parameter-name roles | Preserved; no inferred override |
| Ordinary program without source-component permission | Reject |
| Production emission, repeated inference and Native instruction equality | Pass |
| Full make test | pass |

[Results and raw receipts](results.csv) retain timings and verdicts. Every unsafe control is load-only. The old kernel really admitted a caller violating the provider's `arg:max` requirement; the raw verifier/output records show that it never executed. Valid masked inputs to the same Native body execute in the repaired guest. This is not an output-based substitute for rejection.

The checker had replaced a Native function with a bare prototype, discarding the declaration used to find argument bounds, alignment, size and address tags. It now keeps that declaration solely for argument-contract lookup. Registered kfunc effect handling and typed indirect-call checking retain their existing paths; no indirect target-set enumeration is added.

The compiler uses the complete optimized definition and original debug pointee bounds. Observed memory inputs qualify only for fixed scalar reads within those bounds. Only exact provider definitions receive a summary; a replaceable weak body cannot describe the selected implementation. Complete exact direct definitions compose through a reverse-call-edge worklist. Every observed callee pointer argument must fit, at a nonnegative constant offset, within the caller’s original pointee extent. Metadata emission waits until summaries settle and never seeds another summary. Recursion, interposable bindings, indirect targets, special ABI operands and declarations with only optimization attributes provide no summary. Ordinary calls without a proved source summary withhold inference, including when the formals have no SSA uses; opaque callees can also observe caller ABI state. When every input is unobserved and no opaque machine/frame operation or unproved call hides a use, its input-memory interface is the existing zero-input case; unused pointer formals receive only `arg:address`. The body and implicit context effects retain the existing C/D trust assumptions and resource checks. Source signatures and Native machine instructions remain unchanged. Special ABI inputs and explicit protocols withhold inference rather than refusing compilation.

Unused callback parameters motivated this rule, including the saved timer-callback failure shape. The complete timer body contains opaque assembly and is not claimed verified by these focused fixtures. Every matching definition is analyzed automatically. It adds no per-function exception, wrapper or runtime instruction. Unsupported providers remain available to compilation; a missing verified interface is a verifier rejection and belongs to the trusted tier.

A follow-up load-only counterexample exposed an unsound first inference: inline assembly read through the incoming argument register even though the formal had no SSA use. The compiler marked that NULL argument address-only and the verifier admitted the caller. It never executed. Opaque assembly, unsupported introspection and calls without a proved source summary now withhold this inferred contract, and final KVM rejects it. No Native machine instruction changes.

Earlier diagnostics remain visible. The first compiler annotation walk asserted because annotation tuples were treated as DINodes; explicit annotations are now preserved without that traversal. A test watcher saw an incomplete unit log and stopped before KVM; its retry uses the completed unit result. A preceding full suite encountered concurrent worker collection changes and a stale multiply test that expected a pre-backend refusal. The repaired test checks retained unsupported assembly and successful supported lowering, leaving final emission to the backend. A subsequent full run passed; the later opaque-inference rerun failed in concurrently edited source-analysis compilation and layout-call records, outside this inference change; its raw make-test-opaque receipt remains retained. The latest source-call composition rerun is reported in the table above. Full-suite retries cover collection-only races and never mask assertion failures. The initial isolated composition unit used default NULL undefined-behavior optimization, which removed its intended direct-call control and returned undef; it is retained as a failed test oracle. Matching the kernel’s -fno-delete-null-pointer-checks retains the call and the final negative control. A binding review then extended the exact-definition requirement from callees to providers themselves; its weak-provider and weak-call-chain controls reject in the final guest. The earlier full-suite run was stopped before completion to validate this final source instead. Its retry then lost its process at turn resumption without a completion receipt; both runs are retained as incomplete, never as passes. The final delivery run uses a persistent supervisor. The isolated unit uses --noconftest to avoid unrelated repository tool prebuilds; the full make test still uses the repository setup.

## Limits

This finishes the generic Native-call permission and supported source-interface mechanism. It does not establish complete provider facts for every Native body or whole-image admission. Opaque assembly, unsupported machine/frame introspection, ordinary calls without source summaries, recursive or interposable bindings, variable extents, mutation and ownership protocols still need justified provider facts; no contract is guessed for them. Native body safety, progress and original context discipline remain mixed-tier assumptions under C/D. The paired image uses the stated source and patches; concurrent unrelated kernel work is not claimed as tested by this pair. KVM executions are bounded evidence. Coverage is measured only by MEASURE under [measurement.md](../../../../docs/measurement.md).

## Conclusion

The verifier now checks ordinary Native argument tags against the actual provider declaration, closing the observed bound-checking gap. The production Native compiler supplies complete interfaces automatically for the proven input shapes. Focused unit and KVM checks pass, without new runtime checks, a separate verifier, or per-function adoption. Exact direct source-call composition completes this rule’s compiler emission. Unsupported providers retain their missing facts and stay trusted; no universal Native-body safety or coverage result is claimed.
