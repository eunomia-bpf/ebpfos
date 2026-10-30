# Contained callback storage

Question: can the existing operations-map path bind callback leaves in nested
records, arrays, unions and standalone pointer variables using provider BTF,
without owner-specific field code or added entry space?

The kernel traversal derives each contained callback's offset and prototype.
Map preparation, program ownership, inspection and retirement use those same
leaves. The runtime resolves named paths and array indices against the actual
provider BTF. It follows contained storage, leaving data pointers to separately
owned allocations alone. Union alternatives use the original callback's actual
prototype. Native non-callback data stays unchanged.

Setup: the committed Linux 7.1.8 kernel at `da9bb376db9105f0273092d635bf36dcc6f11a6f`,
Clang/LLVM 18.1.3, and a real KVM guest with PCID and LA57 disabled. The cold
image has `CONFIG_EBPFOS_AUTOBIND` disabled and uses no source instrumentation.
The kernel BTF and module BTF use the distinct prepared pahole v1.31 binaries
listed in `config.json`. The module provides source-built Native diagnostic
bodies; these are privileged staged Native programs, not verified eBPF.

The storage control prepares operations maps over real ext4, socket and
scheduler tables, along with callback arrays, a union and a bare callback
variable. It releases the maps before running the original paths in separate
container contexts. It publishes no selection rule and executes no replacement
body. The Native arm also exercises the workqueue and timer controls.

| Control | Result |
|---|---|
| Provider-BTF path resolution and malformed-path controls | Pass |
| Kernel operations-map preparation over the supplied storage shapes | Pass |
| Native ext4, socket, scheduler, workqueue and timer control | Pass |
| Map/program release and final module removal | Pass |
| Repository suite after the workspace restart | Interrupted; no verdict |

Raw execution output is in `results/autobind-l9/committed-cold-retry-kvm/`.
Earlier successful cold controls are recorded separately in `results.csv`.
The interrupted full runs are retained as interruptions, not test passes.

Limits: this proves cold storage preparation and release. It does not establish
selection, deferred origin inheritance, dynamic object lifetime, arbitrary
layout migration, or publication of every private holder. The inherited
instrumented deferred prototype is excluded. Neither the focused tests nor
this report measure coverage or establish whole-kernel absence of added
instructions.

Conclusion: contained callback storage uses one BTF-derived operations-map
mechanism. Complete automatic late binding remains unfinished.
