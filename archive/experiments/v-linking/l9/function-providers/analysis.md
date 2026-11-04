# Function and data bindings share their defining-provider rule

Question: can a per-view function target inherited through module BTF resolve
in Core, without changing the independently loaded version's context or
weakening actual module ownership?

Setup: `config.json` records the matched Linux image, Native fixture, existing
Source objects, compiler and guest commands. The generated-operations controller
loads scalar syscall versions with complete Native register-frame prototypes
and confirms their verified tier. It publishes their Core function IDs through
a module BTF descriptor, whose base owns those functions. The same process
publishes a module initializer-table version. An independent group remains
Native. Existing operations, module-scope, work/timer and rollback controls are
reused; no new loader or publication pipeline is added.

Previously, function preparation leased the descriptor's module and attempted
Native address lookup there, even when the target function ID belonged to its
Core base. Programs loaded successfully, then publication failed. The same
provider-selection problem had already been fixed for operations variables.

The existing binding module now owns one shared BTF reference-transfer rule.
It consumes the caller's BTF reference, follows the binding ID to its defining
provider, and returns a retained reference to that provider. Operations maps
use it for their variable ID. Per-view function preparation uses it for the
function ID before resolving ABI, Native address and target-module lifetime.
Shared prototypes and record types never choose the owner. Version load
contexts remain independent. Native lookup retains its existing owning-image
check, and the global entry interface is unchanged. All added work is cold
preparation; ordinary calls and their dispatch instructions are unchanged.

| Control | Result |
|---|---|
| Previous kernel | Verified programs load; inherited function publication fails |
| Explicit Core BTF descriptor | Selects the Source syscall version, then restores Native behavior |
| Core function IDs inherited through module BTF | Publish and execute the selected version |
| A second Core rule naming the same inherited target | Rejected as an ownership conflict |
| Module data version with inherited Core function version | Compose in the selected group |
| Independent group | Keeps Native methods and syscalls |
| Data and syscall rollback | Restore Native publication |
| Stored work and timer callbacks after rule/loader closure | Execute private trusted Source callbacks |
| Existing module-scope controls | Preserve separate module identities, ABI checks, target leases and Native aliases |
| Existing inherited-table controls | Preserve Core storage and module-owned shared-record storage |
| Actual shared provider and function-preparation code with reference mocks | Provider references, target-module leases and failure cleanup pass |
| Existing Native lookup, field and task-code lifetime units | Pass |

The baseline is `results/autobind-l9/inherited-function-before-kvm/`.
Final function and alias execution is recorded in
`results/autobind-l9/inherited-function-final-alias-kvm/`. Module and operations
regressions are in `results/autobind-l9/inherited-function-final-kvm/`.
The ordinary verifier proves the scalar syscall diagnostics. The unchanged
initializer records its ordinary rejection and trusted-tier loading through
the upstream JIT. Its callbacks run through real Linux workqueue and timer
paths. Host reference mocks check cold ownership and cleanup only; they are
not execution evidence.

Limits: this fixes per-view function-provider selection and shares that rule
with operations storage. It does not change global-entry target scoping,
resolve indirect target sets, rebind arbitrary mutable fields or carry a new
operation's choice into preinitialized work. The diagnostic syscall versions
are not the Linux syscall implementations. Existing conservative callback-graph
retention and paging restrictions remain. Full Source ext4/socket/scheduler/
workqueue acceptance and L5 remain open. No full `make test`, census, coverage
measurement or performance experiment was run.

Conclusion: function targets and operations variables now retain the BTF
provider that defines their binding ID through one shared implementation.
Inherited Core function targets can publish without a false module lookup,
while load context, ABI checks and actual module ownership stay separate.
L9 remains in progress.
