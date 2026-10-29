# X4: native scalar global stores

## Question and setup

Can one generic verifier rule admit the native-global stores in the highest
independent unclaimed verifier class, without changing executable code?
The completed component census ranks `memory_write_authority` at 13. U owns
context and return contracts; VERIFY2 owns ordinary native calls. The older
native-stack fault already has TIER's merged heap-walk repair.

All 11 components in this class were freshly compiled from the retained W2
source image through its extraction, lowering and packaging tools, using the
production LLVM 18.1.3 code generator with the new metadata pass. The catalog,
recipe, objects and fixture inputs remain in `/workspaces/verify3-inputs`.
The class comparison uses the existing component loader and two 4 GiB KVM
guests. Native target names are resolved in each guest; numeric BTF IDs from
the older image are not reused. No component is published or executed by this
load-only comparison.

The candidate image is kernel source `765d0570f91dbc992406fa83b8534f383e6f3583`
plus this verifier rule, built with Clang 18 and its retained full-LTO
configuration in `/workspaces/verify3-inputs/kernel-build`. The class baseline
is `/workspaces/extract-inputs/native-entry/bzImage`. The separate fixture
baseline is U's retained `x4-readonly-arguments/after/bzImage`: exported source
`e715dbfe557eb1f45ecded7dc6cabfb9ec826edf` with the fixed read-only argument
rule recorded by `c55b45ecf`. This baseline supports the existing read-only
forwarding control. Fixture guests use 2 GiB. All guests use real KVM.

## Rule and safety argument

A native scalar variable or scalar array can retain its kernel BTF **variable
identity**, rather than becoming an untyped read-only byte buffer. This is
part of the upstream verifier, not a separate verifier. Creation of that
pointer requires the complete resolved object to lie in permanent core data
or BSS, outside read-only and read-only-after-init regions. Const-qualified,
record, pointer, managed, per-CPU, module and init storage keep their existing
rules. Records therefore retain their field-range and typed-store checks.

The pointer retains that variable's BTF identity through ordinary verifier
state. Every access checks the actual object bounds. A store additionally
requires a scalar value and the current function's exact symbol, byte offset
and width in `write:kernel_global:NAME:OFFSET:SIZE`. The compiler emits these
facts from fixed IR stores and atomic stores to native declarations before
loading. Unknown destinations grant nothing; callers do not lend their
permissions to callees. Repeated emission removes stale permissions.

The compiler and kernel BTF/native-symbol mapping remain trusted interfaces,
as with the existing typed-field rule. The source-write facts have the same
trust boundary as existing field authority. They cannot override physical
read-only storage, object bounds, pointer-value restrictions or another
function's authority. No instruction or runtime check is added. The compiler
control compares executable IR before and after emission exactly, and checks
idempotence and removal of stale facts.

## Results

| Complete ranked class | Verified entries | Trusted entries |
|---|---:|---:|
| Before | 0 | 11 |
| After | 8 | 3 |

**Eight distinct entry functions move from trusted to verified**, with no loss
in this class: `acpi_ut_set_integer_width`, `arch_update_cpu_topology`,
`rcu_exp_jiffies_till_stall_check`, `rcu_jiffies_till_stall_check`,
`rcu_sysrq_end`, `rcu_sysrq_start`, `static_call_force_reinit` and
`x86_configure_nx`. [functions.csv](functions.csv) records every class member.
The two ACPI stack-pointer publishers and `disable_ioapic_support` retain
normal rejections and successful trusted loads. Pointer publication and
protected storage do not acquire scalar write permission.

| Final fixture | Before | After |
|---|---|---|
| Scalar and array stores | Both reject | Both verify and execute, returning 17 |
| Read-only forwarding | Verifies and returns 11 | Verifies and returns 11 |
| Eight unsafe load-only controls | All reject | All reject |

Controls cover missing and caller-only authority, bounds, read-only storage,
read-only-after-init storage, pointer globals, pointer leakage and ordinary
programs without the component contract. Accepted programs report the verified
tier and nonzero verified-instruction counts. Unsafe controls never execute.
The final complete `make test` passes: 1,737 host tests, 20 skips; 359 compiler
passes and 198 unsupported cases. [runs.csv](runs.csv) retains timings and the
separate diagnostic attempts.

## Limits and conclusion

These are new independent **entry-function admissions for the complete ranked
class**, not a new whole-image weakest-copy census. Private copies in other
components keep their measured tiers, and WK owns the next full census.
The eight Linux source functions were loaded, not called or switched. Fixture
execution is not a whole-kernel functional or performance result, and these
finite controls are not a formal proof of the rule.

The tested kernel predates subsequent unrelated U changes now on main; those
combined kernel changes are not claimed as executed here. The first comparison
used stale target IDs and is excluded. Earlier fixture attempts used an invalid
byte-count tag, an image lacking the read-only argument rule, or the incorrect
assumption that `nr_cpu_ids` was protected. The final protected-data control uses
the actually rejected IOAPIC global. All earlier raw failures remain. A stopped
superseded link and an initial compile error have no execution claim. An
incomplete full suite and a later suite failing two obsolete shared readback
assertions are retained separately; the complete retry above passes after
their owner's repair.

The generic scalar-global rule is accepted by its measured class gain. Three
class entries remain trusted; no new verifier, code cache or call-path check
was introduced. Raw output is under `results/verify3-global-writes/` and remains
untracked.
