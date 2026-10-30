# Native BTF scopes and rule-view leases

Question: can one loaded version prepare function bindings in distinct Native
images, even when their BTF function IDs collide, while keeping each publication
target alive independently of the replacement code?

Setup: real KVM uses the matched Linux 7.1.8 image, config, modules and source
objects recorded in `config.json`. The modules build the same existing fixture
source with separate device names. Source methods compile through the shared
component pipeline and pass the ordinary verifier. The final kernel disables
`CONFIG_EBPFOS_AUTOBIND`. Unchanged Native syscall-root descriptors supply the
roots required by the existing task-table backend; these are not claims of
compiled or verified syscall execution. Neither test cgroup is entered.

The earlier guest loads verified module programs but rejects the function rule:
the rule code interprets every function ID in vmlinux. Inferring the target from
the program's load BTF is also insufficient. A version is independent of its
publication targets, and the same code must be reusable across Native images.
An intermediate attempt also exposed the component loader's unqualified name
lookup, which selected the first module with the same function name.

The existing rule-version ABI now accepts scoped function records: Native BTF
object FD, function ID and program FD. A format flag uses the existing reserved
word; the version structure retains its size and legacy vmlinux-array format.
The image publisher fills the records from its actual Native BTF object. The
kernel checks the complete existing callable contract for each explicit target.
It does not use the version's load context as publication identity.

Views retain resolved Native addresses for overlap checks rather than comparing
unqualified BTF ordinals. Each binding owns a target-module lease separately
from its replacement-program and Native-version leases. Preparation failure
unwinds these references; retirement includes original-module frames in the
existing reliable stack check. Mapping preparation can reuse the cached target
identity without repeating an unqualified symbol lookup.

Component loading now qualifies named contexts with the requested module. The
component and image publishers share the existing BTF-opening implementation,
moved into their common BTF module. Native address lookup is also shared by
entry linking, Native descriptors and rule preparation. Core lookup requires a
unique resident address; equal-address aliases are permitted and distinct
matches are refused. Native syscall wrappers in this image have STATIC BTF
linkage, so that metadata spelling no longer rejects an otherwise resolved
Native descriptor. Native code remains trusted; this adds no verifier proof.

All product changes run during loading, preparation or retirement. No ordinary
call-path instruction, reserved entry, padding, owner protocol, queue or capture
store is added.

| Control | Result |
|---|---|
| Earlier rule preparation after verified module loading | Failure reproduced |
| Reuse the same loaded programs against distinct Native modules | Pass |
| Equal function ordinals in separate module BTF objects | Remain distinct |
| Module and core scopes in one prepared set | Pass |
| Legacy vmlinux arrays | Pass; module scope is never guessed |
| Wrong export and ABI | Rejected before publication |
| Repeated Native target address | Rejected as overlap |
| Close version owners and BTF FDs while rules retain target modules | Pass |
| Detach, unwind failed preparations and remove modules | Pass |
| Core equal-address aliases and ambiguous-address controls | Pass |
| Global private work/timer holder execution after detach | Pass; trusted eBPF |

The final scope guest is `results/autobind-l9/module-rule-final-kvm/`. It checks
real kernel preparation, overlap and leases; it does not execute the module
methods through these cgroup rules. Actual private callback execution is the
separate global-holder regression in `module-rule-core-holder-kvm/`. Unit tests
exercise the real cold lookup code with BTF inputs, component loading and image
interfaces. The CSV records the evidence paths without coverage measurements.

Earlier setup failures remain available: obsolete Native placeholder objects
could not load, copying a newer prototype-helper signature into the prepared
kernel failed compilation, and unavailable or STATIC-marked syscall BTF entries
stopped the initial root controls. Fresh compiled source objects, the compatible
prepared header and actual resident roots resolve those setup issues. The
intermediate mapping experiment is not promoted to final evidence.

Limits: this closes target identity and lease handling in prepared graphs, not
general per-cgroup dispatch for module functions. The syscall-root requirement
and escaped-callback guard remain. The private Native entry-page experiment is
excluded by the design, remains uncommitted and is disabled in the final image.
Complete holder publication must use the permitted caller-chain and existing
pointer routes. Preinitialized deferred work still lacks the submitting
operation's decision; full ext4, socket, scheduler and workqueue acceptance is
unfinished. No full `make test`, census or performance measurement was run.

Conclusion: Native scope is explicit publication metadata rather than a property
of a loaded version. Shared cold resolution distinguishes module identities
and retains their code safely through tested preparation, rollback and release.
L9 still needs complete holder publication and deferred inheritance before L5.
