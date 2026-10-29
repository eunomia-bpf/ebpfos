# L4: generated operations-table objects

## Question

Can source-discovered constant operations tables become generated component
objects, resolve methods by the running kernel's BTF, retain selections per
object and appear in bpftool, including Native padding that changes member
indices?

## Setup

The recorded x86-64 KVM cases used `/workspaces/v-inputs/l3/bzImage` and
source-built fixtures under `/workspaces/v-inputs/l4`, with Clang/LLVM 18.1.3
and pahole 1.31. The image is the L3 image described in its
[configuration](../l3/config.json). L4's [configuration](config.json) records
its source paths, eligible-table scope and member resolution. RAM and vCPU
counts are not recorded and are not reconstructed here.

Three verified BPF program versions implement two distinct scalar functions.
Each accepted case contains three generated map objects and one entry link,
with no trusted or Native program fds in those objects. The underlying kernel
and fixture are Native. Raw output was recorded under `results/v-l4`; the
[CSV](results.csv) names each run. This report adds no guest or census.

## Results

| Existing CSV run | KVM checks | Verified versions | Trusted / Native program fds | Result |
|---|---:|---:|---:|---|
| `guest02` | 33 | 3 | 0 / 0 | Pass; unpadded layout |
| `guest03` | 36 | 3 | 0 / 0 | Pass; missing-field refusal |
| `guest04-padded` | 36 | 3 | 0 / 0 | Pass; Native padding |
| `guest05-components` | 44 | 3 | 0 / 0 | Pass; independent component generations |
| `focused-host` | 39 tests and 2 subtests | — | — | Pass; latest Python named-field binding also passed |
| `make-test-final` | 1,563 host; 346 compiler | — | — | Pass; 5 host skips, 201 unsupported compiler cases |

The table-use analysis supplies named method bindings to component packaging.
Generic BTF map markers are generated for BPF and Native versions; no Linux
structure interface is written by hand. Runtime preparation resolves the live
variable's structure, size, field and callback prototype from BTF. The numeric
API remains available for older catalogs, and marker names avoid original
import collisions. Linker-only `llvm.used` retention is distinguished from a
runtime address observation.

KVM covers binding, expected-version update, pin/reopen, detach and bpftool
listing of programs, maps and links. Existing objects retain their selected
table; unchanged methods retain Native implementations. Both independent
components are selected while earlier objects keep their previous versions.
A missing field refuses before publication. Padding and nonmethod fields make
LLVM and BTF method indices differ, while named resolution still selects the
intended methods. Modules unload after retirement. Ordinary dispatch and
internal calls gain no checks.

## Limits

The demonstrated scope is eligible top-level constant tables and the supported
object creation paths. Competing owners of one original table refuse `EBUSY`.
The three verified versions do not verify the Native kernel or fixture, and
are not a whole-image Linux function count. Complete source closure and
whole-image execution remain separate results.

The CSV retains the initial metadata-retention refusal, namespace/JSON build
errors, devtmpfs setup failure and transient shared trusted-declaration test
failure. The focused controls and final full suite passed after those repairs.

## Conclusion

The existing KVM evidence establishes generated named-field operations-table
objects, their tested per-object lifetime behavior and ordinary bpftool
inspection. L4 is merged and its recorded `make test` passed within that scope.
