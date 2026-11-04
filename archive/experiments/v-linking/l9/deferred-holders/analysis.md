# Private work and timer callbacks in a republished holder

Question: can Linux's original initializer stores install private compiled
callbacks that remain callable after work is queued and the holder publication
is detached, without recording a view on the queue path?

Setup: real KVM runs the matched Linux 7.1.8 image and module recorded in
`config.json`. This is LINK's prepared source image, including the existing
synchronous mapping experiment, rather than the current whole-image build.
Clang/LLVM 18.1.3 compiles the Native module and a changed version of that same
fixture source. The replacement changes the fixture's arithmetic. It is not an
admission claim for unmodified Linux functions.

The existing source reader derives an initializer component with private work,
timer and method callbacks. Those callbacks disable entry instrumentation; the
initializer has Linux's ordinary ftrace entry. A stock linker produces a
nonexecuted executable from the module object for symbol, DWARF and mcount
discovery. The actual Native execution input is the matching kernel module.
No padding or reserved entry is added.

Source extraction previously kept a Native function address as a callable
import even when Clang emitted no declaration debug prototype. The first guest
therefore stopped at `delayed_work_timer_fn`, before publication. Extraction now
uses the shared Native address relocation rule also used by the census compiler.
Address operands use scalar symbol relocations; direct calls retain their typed
imports. There is one implementation of this rule. The shared compiler, libbpf
and kernel alias changes landed in SECTION's commits while this test was being
developed; LINK adds the source-extraction integration and deferred-holder
control. No compiler or verifier refusal is predicted or hidden.

The intermediate guests exposed an old loader's unresolved alias, an invalid
generated BTF variable name, and an old guest resolver's lookup of the compiler
alias rather than its Native target. Their raw failures remain available. With
matching relocation support, the normal verifier rejects the initializer's
typed write authority and the Native imports' memory contracts. The same
compiled body then loads as trusted eBPF through the existing loader. This is
not verified execution.

The initializer's existing `INIT_DELAYED_WORK` and `timer_setup` operations
install the private callback addresses in the actual Linux objects. Completion
state is initialized by the fixture's Native allocation path. The test queues
both selected and retained Native objects on Linux's standard delayed-work and
timer paths, then closes the publication owner. After detach and owner exit,
ordinary flush and timer operations cause the queued callbacks to run. These
are workload controls, not product dispatch wrappers. No new workqueue, origin
record, worker entry/exit protocol or ordinary call-path instrumentation is
installed.

| Control | Result |
|---|---|
| Native address-only declaration before source integration | Loader failure reproduced |
| Shared relocation with stale loader or guest | Failures retained |
| Ordinary verifier decision | Rejected; trusted retry executes |
| Work and timer callbacks remain private to their initializer holder | Pass |
| Real callback fields contain different selected addresses | Pass |
| Selected work and timer queued before detach execute after owner exit | Pass |
| Previously initialized Native object keeps Native callbacks | Pass |
| Newly initialized object after rollback uses original addresses and behavior | Pass |
| Callback drain and module removal | Pass |
| Actual libbpf resolves every alias and preserves literal Native names | Pass |
| Conflicting Native symbol addresses remain rejected | Pass |
| Module holder through a cgroup function rule | Rejected; target scope is vmlinux-only |

Passing execution is `results/autobind-l9/deferred-holder-final-kvm/`;
`results.csv` and `config.json` identify the focused units, build logs and earlier
failed guests. The alias unit compiles the actual libbpf implementation and
links its other translation units, avoiding duplicate archive definitions.

Limits: this is global publication of a module holder. The attempted cgroup
publication loaded the replacement but could not identify the module target:
the function-rule interface currently carries vmlinux IDs. The already
initialized Native object deliberately remains Native. This does not establish
the submitting operation's choice for preinitialized work, or epoch changes
for every live callback field. Escaped BPF graphs remain conservatively retained;
their eventual reclamation is not proved. The full ext4, socket, scheduler and
workqueue acceptance case remains unfinished. No whole-image coverage,
performance measurement or full `make test` was run.

Conclusion: source holder republication can use original Linux work and timer
stores to retain private trusted eBPF callbacks through detach and subsequent
deferred execution. Missing declaration debug information no longer blocks its
Native callback address import. Module-scoped rules, preinitialized deferred
origin inheritance and complete holder retirement remain open before L9 can
finish; L5 follows L9.
