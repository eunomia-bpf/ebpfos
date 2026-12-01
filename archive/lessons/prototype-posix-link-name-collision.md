# A prototype's C++ global collided with POSIX link

A global variable name can collide with a function declared by an ordinary
system header. This is a host build error, not a libbpf or verifier result.

## What happened

On 2026-10-10 the
[user-store context prototype](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md)
declared `static bpf_link *link` after including `unistd.h`. Clang's strict
C++ build rejected it as a redefinition of a different kind of symbol:
the header had already declared POSIX `link(const char *, const char *)`.
Later assignments and libbpf calls also failed because that identifier
denoted the function. The module and small BPF source had compiled, but no
controller or KVM guest ran in this attempt.

Publication: [b13cfa9f](https://github.com/eunomia-bpf/ebpfos/commit/b13cfa9fb5d77c500418af70f7e2238b1026f668),
which retains both host failures separately from the final executed context
control and its adjacent 585-record CSV.

Evidence: `results/px3-user-store-interrupt-context-20261010-02/build.log.gz`
and its command list. The analyzed
[README and combined CSV](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md)
include this failed run's error row beside the later execution results.
The controller was invoked through `clang++-18` with O2, warnings as errors
and static linkage. The final passing run records Clang 18.1.3; the failed
attempt did not reach the version-report command. No verifier verdict is
attributed to this host diagnostic.

## Root cause

The global declaration shared the C++ identifier namespace with the included
function declaration. Giving a variable internal linkage does not avoid a
same-scope declaration conflict. The final fixture names the handle
`entry_link`; that preserves its libbpf role without changing program semantics.

## Options and trade-offs

A descriptive local name resolves the actual collision at negligible effort.
Removing a needed system header or casting the function symbol would obscure
the error and change the setup. Inspecting host diagnostics before treating
an incomplete run as a verifier rejection keeps admission/execution evidence
accurate. This fix has no measured OS performance effect.

The descriptive handle name preserves the fixture's Linux/libbpf calls and
changes neither generated component bytes nor stock acceptance. It fits
[Design Measurement/P2](../../docs/design.md): host orchestration must build before
actual guest evidence can exist, and a setup repair is not a compiler or
runtime improvement. [Recorded failed/passing scopes](../../experiments/proto/archive/native-abi/user-store-interrupt-context/analysis.md).

## Decision and rule location

Only the prototype controller changes. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns
honest failure and execution attribution; no new product or admission rule.

## Notice it early

Read the first declaration diagnostic and its cited header location. Keep
host build errors separate from actual stock load verdicts and KVM cases.

## Related lessons

[C++ libbpf initialization](libbpf-options-cxx-initialization.md),
[tracepoint suffixes](bare-tracepoint-name-suffix.md),
[actual interrupt copy semantics](interrupt-context-versus-disabled-irqs-user-copy.md).

## A C declaration hid its C++ struct tag, October 13

The [RT removal-race analysis/CSV](../archive/experiments/rt-component-runtime/parking-removal-analysis.md)
records another same-scope C++ name failure. A C-compatible header declares
both `struct rt_storage_hold` and a variable named `rt_storage_hold`. The
controller's bare type name resolves to the variable and Clang demands an
explicit `struct` tag. Correcting the two declarations lets the host controller
build. Raw `results/rt-parking-removal-20261013-01/build-control.log.gz` retains
both diagnostics; no guest ran in that attempt. The later pair's actual KVM
results are separate from this declaration repair.
