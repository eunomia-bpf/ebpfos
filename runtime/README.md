# Component runtime

The command is `python3 tools/rt.py`; the library is `runtime.link.api`.
`Components` reads a compiler-produced catalog. `ComponentVersion` loads BPF
objects through libbpf, and `ComponentLink` creates, updates and removes entry
links. `NativeComponent` builds and installs whole-source native exceptions.
See [the component interface](link/component_version.md) for the version and
link operations.

Image builds and live replacements share `link/pipeline.py` for compiler
commands and their outcomes, `link/image.py` for entry plans and compiler
frames, and `link/image_link.c` for verifier-first loading, trusted retry and
the upstream JIT. AOT export includes that loader; measurement invokes the
same compiler and image tools. A preparation failure is a raised pipeline
error. Only backend or JIT emission failure supplies a native exception.

| Directory | Code |
|---|---|
| `link/` | Component versions, entry links, source compatibility and link units. |
| `native/` | Source builds, native ABI/import handling and entry preparation. |
| `measure/` | Native observations, workloads and CSV helpers. |
| `tests/` | Host controls and real KVM cases. |

Use `python3 tools/rt.py components --help` for catalog and link operations.
The other commands build native source versions, prepare native imports and
check source compatibility and link units. Minimal components are prepared with `components discover --ir SOURCE.bc
--image VMLINUX --work WORK --out CATALOG.json.gz`. The shared LLVM reader
joins inline holders and callers of unpatchable or `noinstr` bodies. Init
copies are boot only; missing source holders remain explicit blockers.
`components load --ir` packages only the selected members, with one program
per entry point. This preparation does not establish whole-image admission
or complete owned-type discovery.

Guest transport is shared in [tools/kvm_guest](../tools/kvm_guest/).
Run `make test` for host and compiler controls. Guest mode uses the same
entry with `PYTEST_ARGS='--guest ...'`, prepared inputs and an existing
kernel image, inside a queued job. It records real kernel execution separately.
Historical runtime results remain in the experiment CSVs and analyses; their
retired runners and interfaces are removed.
