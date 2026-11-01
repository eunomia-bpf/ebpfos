# Checked allocation for the native-symbol index

## Question

Can the existing native-symbol index build with the production GCC warning
policy while retaining alias resolution and allocation-failure semantics?

## Setup

IMAGE's rung-2 production `tools.aot.build_export` fails while GCC compiles the
current libbpf index draft. `obj->nr_extern` is a signed internal count. GCC's
inlining/range analysis includes negative values converted to `size_t` at the
raw `calloc` call, and `-Werror=alloc-size-larger-than` rejects the exporter.
The full diagnostic remains under
`results/rung2-network/current-v6/exporter-build.log`. IMAGE separately completes
the existing Clang route without masking the GCC diagnostic or replaying Source.

The existing kallsyms draft indexes native VAR externs by their exact target
names, sorts those entries and searches the index from the same parser callback.
The requested producer is integrated in its existing libbpf module. Its entries
are assigned complete name/descriptor pairs before sorting; the unused tail is
never read. The allocation now uses the existing
`libbpf_reallocarray(NULL, count, size)` helper. That helper checks multiplication
overflow before calling the allocator. No new count limit, allocation helper,
lookup pipeline, runtime check or per-function rule is added. The existing
allocation-error path still returns -ENOMEM. Zero-sized allocation retains its
existing behavior; invalid negative-count products fail in the checked helper.

The existing alias/index host unit now compiles with optimized GCC and the
allocation-size warning treated as an error. It retains the exact-name,
multiple-alias, ambiguity, absent-symbol, typed-function/config and unrelated-name
controls, and adds zero/negative count cases within the same unit item.
The production exporter command is rebuilt with `CC=gcc` in COMPILER's own
build directory; warnings remain enabled. No shared IMAGE output is replaced.

The newly GCC-built static `image_export` then loads and exports an existing
prepared kernel body in the real, unchanged Native49 KVM guest. This exercises
its actual native extern resolution through the repaired library. The existing
production export helper is reused with host CPU and 2048 MiB; available memory
satisfied the repository rule before launch. The kernel body is not invoked.
The active rung-2 native capture is not replayed. Its completed capture receipt
precedes publication of the userspace-library kernel commit. The unrelated
linker-script draft is preserved. [config.json](config.json) records exact inputs,
commands and scope.

## Results

| Check | Result | Evidence |
|---|---|---|
| Original production GCC build | Fails allocation-size analysis at the signed-count calloc | `results/rung2-network/current-v6/exporter-build.log` |
| Extended existing GCC alias/index unit | Pass, including zero/negative allocation counts | `results/asm/kallsyms-allocation-unit.log` |
| Existing production exporter, GCC | Build succeeds with warning policy retained | `results/asm/kallsyms-allocation/build-status.json` |
| New GCC exporter, real Native49 KVM | Trusted load/export succeeds after ordinary verifier -13 | `results/asm/kallsyms-allocation-kvm/` |

The GCC build completes in 13.6801 seconds and the focused load/export command
in 6.6664 seconds overall. These are diagnostic completion times, not workload
performance claims. [results.csv](results.csv) retains the results. The original
GCC failure and IMAGE's separate Clang success remain distinguishable.

## Limits

The negative count is an internal robustness/control input, not a supported ELF
extern count or a new loader policy. This does not prove every count-construction
path overflow-free. The actual KVM body is loaded/JIT-exported rather than
invoked. No network-rung A/B result, native capture replay or all-path execution
is claimed. IMAGE owns the sole matching rung-2 Source/preparation/export/B run.

## Conclusion

The existing checked-array allocator makes the index producer build under GCC
while preserving its resolution and error behavior. Focused host, production
build and real KVM load/export controls pass. The exporter defaults remain usable
without a warning override or a second implementation.
