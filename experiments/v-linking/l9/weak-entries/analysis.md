# Bind resident weak function definitions

Question: can a resident weak function with the public callable ABI use the
existing default entry-view path after normal verification, while ambiguous,
undefined and non-resident targets remain excluded?

Setup: the existing module lookup accepted only `STB_GLOBAL` functions. A weak
definition retains the public callable ABI too, but its ELF binding caused
lookup to return no address. The same lookup now accepts `STB_WEAK`. It still
requires a unique defined function in ordinary module text. It adds no entry
space, ownership protocol or invocation work.

The existing Source-built module/control is reused with `V_OPS_WEAK_STEP`.
The retained Native ELF identifies the selected method as a defined weak
function; it has an ordinary stock ftrace entry. The existing discovery and
compiler pipeline creates the changed eBPF versions. The same controller and
inputs run on retained Linux 7.1.8 #58 before the fix and #60 after it, built
with Ubuntu Clang/LLD 18.1.3 and the modified upstream LLVM BPF backend.

In the before guest, both versions pass normal verification, then function-only
publication fails with `ENOENT`. In the after guest, the versions remain
verified and publication succeeds. Cgroup processes call through an existing
original callback object and reach different selected bodies. Direct calls
agree, policy updates exchange selections, original Native entry bytes remain
unchanged, and detach restores Native behavior and mappings. The automatically
discovered image then publishes and rolls back successfully. No owner handoff
or table publication is required by the function-only rule.

A focused host control compiles the actual lookup function with test symbol and
module plumbing. It exercises global and weak definitions, duplicate names,
undefined symbols, non-function symbols, private definitions and text residency.
The existing actual task-view preparation/release control also passes. The
host model does not establish real concurrency; the guest supplies execution
evidence for weak entry publication.

| Focused control | Result | Raw evidence |
|---|---|---|
| Defined weak Native method | Confirmed in retained ELF | `results/autobind-l9/weak-entries/native-symbol.log` |
| Actual symbol lookup and task-view preparation/release | Pass | `results/autobind-l9/weak-entries/unit.log` |
| Before: load and verify changed bodies | Verified eBPF | `results/autobind-l9/weak-entries/before-kvm/function_views/run/checks.csv.gz` |
| Before: function publication | Fails at Native lookup with `ENOENT` | Same guest's controller stderr |
| After: different selections, direct calls and policy update | Verified eBPF; pass | `results/autobind-l9/weak-entries/kvm/function_views/run/controller.stdout.gz` |
| Native instruction preservation and rollback | Pass | Same guest's `checks.csv.gz` |
| Automatically discovered image and module removal | Pass | Same guest's image receipt and removal result |

The kernel uses the retained prepared source and single LINK build directory;
all users of the changed shared header were rebuilt. The compatible loader
and ABI-planner convention remain as documented in the ordinary-entry PoC.
This is not a clean-current-HEAD kernel build. Exact inputs and commands are
in `config.json`.

Private ABI route review: simply accepting every private symbol would remove
an actual safety distinction. A focused compiler diagnostic starts with
`private_method(unused, value)`. Clang's optimized IR removes `unused` and uses
`fastcc`; the machine body consumes the surviving value in the first argument
register. Pahole's BTF still describes the source parameters `unused` and
`value`. The raw IR, machine output and BTF extraction are retained under
`results/autobind-l9/private-entries/native-abi*`. This is a host compilation
and metadata diagnostic, not a private-entry KVM execution claim. An exploratory
removal of the private-symbol guard was set aside before any kernel commit.
The landed change keeps that guard. General private entries need actual Native
ABI information, or replacement through their holders, rather than an inference
from visibility and source BTF alone.

Limits: this extends the existing module lookup for public-ABI weak definitions.
It does not solve private or ambiguous symbol binding, queue-origin inheritance,
arbitrary mutable holders, full retirement or real subsystem/container acceptance.
The processes in this control use one verified policy program with prepared
alternatives. Existing paging, context and lifetime requirements remain. No
coverage measurement, full suite, whole-kernel instruction-parity proof or
performance measurement is claimed. Complete L9 remains open; L5 follows it.

Conclusion: weak definitions no longer fail entry publication solely because
of their ELF binding. Focused KVM execution proves the change after successful
normal verification, with the existing mapping and rollback behavior.
