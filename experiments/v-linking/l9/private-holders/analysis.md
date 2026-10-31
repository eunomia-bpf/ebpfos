# Republish private module functions with their holders

Question: can an automatic catalog replace a module-local function with a stock
physical entry without assuming that its optimized Native ABI matches source
BTF?

Setup: the existing Native module linker resolves public-ABI global and weak
functions. It does not resolve private definitions, whose optimized arguments
can differ from source BTF (the retained weak-entry PoC records that concrete
compiler case). The shared reader now records private module entries as private
to their holders while retaining their actual physical entry information. The
existing component partitioner then includes each such body in its caller or
operations-table holder. It does not create a standalone entry target for it.
Compiler, verifier and JIT decisions are unchanged. Core local-entry discovery
is unchanged.

The focused host input contains independent public callers of a private method
with an unused argument, plus a private table callback. Each caller retains
its own private member; the table gets its own holder. Existing module ftrace,
per-view caller-path and minimal component-object controls also pass. The older
binding-shape regression is included in that component-object test. Its first
run instead exposed an unresolved `rt_operations_map_create` in the Python C
library: its build omitted the existing `entry_bpf.c` implementation. The build
now includes that shared implementation, and the test passes.

The real KVM control uses retained Linux 7.1.8 #60, built with Ubuntu Clang/LLD
18.1.3, and the modified upstream LLVM BPF backend. The fixture is built with
`V_OPS_NO_OWNER` and `V_OPS_PRIVATE_STEP`; the method remains module-local and
has a real stock ftrace entry. Automatic discovery produces its table holder,
with no standalone entry binding. The unchanged shared compilation pipeline
compiles that holder and the normal verifier accepts its callable body. The
existing image loader publishes it through the default per-view table mapping.
The object retains the original Linux table address, the changed method returns
the selected result, and its peer method retains Native behavior. Detach restores
Native behavior. No owner adoption, reserved entry space or invocation check is
added. Exact commands and retained input paths are in `config.json`.

| Focused control | Result | Raw evidence |
|---|---|---|
| Private member in each public caller and table holder | Pass | `results/autobind-l9/private-holders/unit-final.log` |
| Existing component object and binding record shape | Pass after shared-library link repair | `results/autobind-l9/private-holders/component-object-unit.log` |
| Private callback load in KVM | Verified eBPF | `results/autobind-l9/private-holders/kvm/image/run/controller.stdout.gz` |
| Selected method, Native peer and original table address | Pass | Same guest's `selected-checks.csv.gz` |
| Detach and restoration | Pass | Same guest's `restored-checks.csv.gz` |
| Missing field or conflicting publication | Rejected before workload; Native behavior preserved | Same guest's negative-control logs and checks |

Limits: this is the conservative module-local holder route supported by the
current linker. It does not establish a general optimized private-entry ABI,
core-private replacement, arbitrary mutable holders or queue-origin inheritance.
The optimized caller controls establish discovery, while the guest establishes
table-holder execution. The retained kernel and loader convention are matched
prepared inputs, not a clean-current-HEAD kernel build. Complete L9 still needs
real subsystem/container acceptance, deferred-origin handling and retirement;
L5 follows it. No coverage or performance measurement is claimed.

Conclusion: the catalog no longer schedules module-private functions as
standalone targets that its live linker cannot bind. Their existing holders
carry the replacement, with focused discovery and verified KVM execution plus
rollback.
