# Component runtime

The command is `python3 tools/rt.py`; the library is `runtime.link.api`.
`Components` reads a compiler-produced catalog. `ComponentVersion` loads BPF
objects through libbpf, and `ComponentLink` creates, updates and removes entry
links. `NativeComponent` builds and installs whole-source native exceptions.
See [the component interface](link/component_version.md) for the version and
link operations.

| Directory | Code |
|---|---|
| `link/` | Component versions, entry links, source compatibility and link units. |
| `native/` | Source builds, native ABI/import handling and entry preparation. |
| `measure/` | Native observations, workloads and CSV helpers. |
| `tests/` | Host controls and real KVM cases. |

Use `python3 tools/rt.py components --help` for catalog and link operations.
The other commands build native source versions, prepare native imports and
check source compatibility and link units. Minimal-boundary component
discovery remains scheduled in [the implementation plan](../docs/implementation.md).

Guest transport is shared in [tools/kvm_guest](../tools/kvm_guest/).
Run `make test` for host and compiler controls. `make kvm-test` requires
prepared guest inputs and records real kernel execution separately.
Historical runtime results remain in the experiment CSVs and analyses; their
retired runners and interfaces are removed.
