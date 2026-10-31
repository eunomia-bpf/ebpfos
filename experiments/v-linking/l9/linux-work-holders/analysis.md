# Linux work constructors retain their private callback choice

Question: can republishing an existing Linux constructor carry its selected
callback into a real workqueue worker, without adding a capture protocol?

Setup: Linux 7.1.8, the prepared LINK configuration and Clang/LLVM 18.
The original Kbuild command emits `kernel/workqueue.c` as LLVM IR. The shared
component compiler extracts the constructor, callback and needed inline copies;
it leaves the ordinary queueing and flushing helpers at Native boundaries.
The Source bodies are unchanged Linux code. Inputs are under
`/workspaces/link-inputs/linux-work-holders` and `linux-work-view`; one build
remains under `/workspaces/link-inputs/build`. The config records the recipes.
The prepared kernel archive contains the relevant LINK changes, rather than
every unrelated change on the shared kernel branch.

A module fixture invokes `work_on_cpu_key` through a read-only factory table.
This table supplies the experiment's outer binding point. Source discovery
finds that holder automatically. The constructor's original stores put its
private `work_for_cpu_fn` address into the work object before queueing it.
Linux's existing workqueue trace event records the callback actually invoked.
Tracing is enabled equally for the Native oracle and selected execution; no
project callback wrapper, counter or capture hook is inserted.

| Focused control | Result | Raw evidence |
|---|---|---|
| Unchanged Linux constructor through the global entry interface | Private eBPF callback executes; Native result and rollback match | `results/autobind-l9/linux-work-holders-first-kvm` |
| Module table pointing to Core code, previous kernel | Compiled Source loads as trusted eBPF, then publication fails with `ENOENT` | `results/autobind-l9/linux-work-view-before-kvm` |
| Source export records, real assembly/data references and holder closure | Pass | `results/autobind-l9/linux-work-holders-passed-unit.log` |
| Function load context across split BTF | Core FUNC selects Core; local FUNC and shared field prototypes retain their proper context | Same unit log |
| Per-view factory publication | Worker invokes `bpf_prog_…_work_for_cpu_fn`; result matches Native | `results/autobind-l9/linux-work-view-passed-kvm/linux_work_view` |
| Independent peer and rollback | Peer invokes Native `work_for_cpu_fn`; removal restores Native execution | Same guest |
| Component loader's Core context | Actual verifier contract failure retained, without the false function-address lookup failure | `results/autobind-l9/linux-work-context-final-kvm` |
| Module-owned and Core-owned table regressions | Pass | `results/autobind-l9/linux-work-view-passed-kvm` |

The experiment required generic corrections. The MC reader treated Linux's
export-registration records as executable callers. It now keeps actual code
and data references while excluding export-record values from caller roots.
Global discovery still retains each function's own entry; this corrects the
needed per-view holder set rather than refusing compilation.

The operations-map check also confused storage ownership with callback
ownership. A module's immutable table may call permanent Core code. Preparation
now accepts Core text as well as the owning module's resident text. Existing
function-boundary, field ABI, code-lifetime and read-only mapping checks remain.
Another module's text still needs a separate lease and is not newly accepted.

Finally, both publishers now select Core's load context for an actual Core
FUNC inherited through module BTF. A shared field prototype does not establish
function ownership. The component publisher reuses its existing load-context
handler; no second loader or retry path was added.

The constructor runs as trusted eBPF after the ordinary verifier rejects
missing memory contracts and function-pointer argument requirements. The raw
failure is preserved. This is real Linux-source execution, not a verified
admission claim. Native queueing/flushing helpers and the fixture payload
remain declared Native boundaries. The actual worker executes the private
Source callback through its original indirect call.

Initial diagnostics remain. The linked Native property needed stock objtool's
mcount inventory; without it discovery over-expanded unpatchable paths. No
entry padding was added. The component-context control initially looked for a
named log instead of the existing member-index log, then used the public
member lookup and passed. Earlier module-context address failures and normal
verifier rejections are retained separately.

Limits: the outer factory table is a fixture, not an existing Linux operations
table. The work constructor waits for completion; this does not settle reused
preinitialized work, callbacks surviving this constructor, every mutable
binding or complete operation-origin inheritance. Full ext4/socket/scheduler/
workqueue acceptance, eventual graph reclamation and existing paging limits
remain open. Backend instruction parity is not claimed or measured here.
New production work is confined to discovery, load-context choice and cold
publication checks. No NOP reservation, private kernel text, whole callee graph
copy, dispatch wrapper or call-path instrumentation is introduced. No full
suite, census, coverage or timing run was performed.

Conclusion: unchanged Linux constructor stores can carry a private Source
callback into a real worker under a per-view rule. Peer isolation, Native
agreement and rollback pass KVM. L9 remains in progress before L5.
