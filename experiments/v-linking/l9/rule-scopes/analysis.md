# Independent rules over shared binding points

Question: can independent cgroup rules select different versions at the same
function and table bindings through default per-view mappings, while conflicting
rules remain excluded and ordinary calls gain no selection work?

Setup: the existing rule publisher compared every prepared target against every
other rule without a context boundary. It therefore rejected shared binding
points even when the intended cgroup subtrees were disjoint. The existing
`BPF_LINK_CREATE` target FD now optionally names an enforced cgroup-v2 subtree;
zero retains the global rule behavior. The shared C rule-link function accepts
that FD, and the existing cgroup helper supplies it automatically. Versions
remain unbound.

The kernel retains the cgroup with each immutable rule generation. Its existing
cold resolver uses the shared cgroup-ancestry query before running the rule,
so even a constant-return policy cannot select outside that scope. Program
updates retain the scope and its reference. Link-time overlap checks allow
shared targets only for disjoint subtrees. Equal scopes, ancestor/descendant
scopes and global scopes retain the original conflict checks. No arbitrary
policy disjointness is inferred. There is no new dispatch wrapper, invocation
check, queue, owner protocol or entry reservation.

Focused host controls compile the actual overlap and resolution functions,
covering function/data bindings, descendants, global scopes and constant policies.
The first harness build omitted its `kfree` stub; the corrected harness passes.
The C API callers and context/state admission controls also pass.

The real KVM guest runs retained Linux 7.1.8 #61 with Ubuntu Clang/LLD 18.1.3,
using the existing stock-entry module and compiler-produced eBPF alternatives.
The modified upstream LLVM BPF backend produced those alternatives; normal
verification accepts their callable bodies and the policies. The prepared
kernel and compatible loader are matched retained inputs, not a clean-current-HEAD
build. The guest has 2 GiB RAM and the paging settings recorded in `config.json`.

The control attaches independent constant-return policies to disjoint groups,
with alternatives sharing the same Native function and operations-table field.
Their default views compose both text and callback-data changes. Calls through
the unchanged original table and direct calls reach each group's selected body.
An outside task remains Native; a descendant inherits its scope's choice.
Closing the original cgroup FDs does not release the scope. Policy updates
exchange the choices without escaping their scopes. Detaching the first rule
restores that group while its peer remains selected; final detach restores
Native behavior and mappings. Original Native entry bytes remain unchanged.
The existing global function-view and automatic-image controls pass as well.

| Focused control | Result | Raw evidence |
|---|---|---|
| Actual conflict and cold-resolution functions | Pass | `results/autobind-l9/rule-scopes/unit-scopes-final.log` |
| Admission forwarding and C API callers | Pass | Same run's `unit-admission.log`, `caller-syntax.log` |
| Independent function-only rules | Pass | `function-only-kvm.log` |
| Independent composed function/table rules | Verified eBPF; selected bodies and direct calls agree | `kvm/independent_functions/run/checks.csv.gz` |
| Outside task, descendant and policy update | Scope enforced independently of policy returns | Same guest's stdout and checks |
| Same/ancestor/global overlap and invalid scope FD | Rejected; active selections preserved | Same guest's checks |
| Independent detach, Native bytes and rollback | Pass | Same guest's checks |
| Existing global rule and automatic image | Pass | `kvm/function_views/run/checks.csv.gz` |

Limits: this adds enforced cgroup scopes to the existing rule link. Unscoped
arbitrary programs retain global conflict ownership; equal or overlapping
subtrees still need one rule's alternative sets for a shared binding. This is
a module/cgroup mechanism control, not full container or real subsystem
acceptance. It does not carry a queueing operation's choice into deferred work,
solve mutable-holder publication or establish complete graph retirement.
Existing paging and context limits remain. No coverage or performance
measurement, general concurrency proof or whole-kernel instruction-parity
claim is made. Complete L9 remains open; L5 follows it.

Conclusion: independent rules can now share function and operations-table
binding points when their enforced cgroup subtrees are disjoint. Focused KVM
execution proves distinct verified selections, bounded updates and independent
rollback through the existing mapping mechanism.
