# A libbpf C initializer failed the strict C++ build

The libbpf C API remains usable from C++, but an options macro's partial aggregate initializer can trigger the C++ harness's warnings-as-errors before any guest runs. That setup failure must be separated from BPF emission and verifier rejection.

## What happened

On 2026-10-10 the first syscall user-memory control built and disassembled its BPF objects, then failed compiling `control.cpp`: `LIBBPF_OPTS(bpf_object_open_opts, opts, ...)` left `object_name` uninitialized under `-Werror,-Wmissing-field-initializers`. Raw: `results/px3-syscall-user-memory-20261010-01/build.log.gz`. The corrected [910a0618 control](https://github.com/eunomia-bpf/ebpfos/blob/910a0618/experiments/proto/syscall-user-memory/control.cpp) uses `bpf_object_open_opts opts = {};`, assigns `opts.sz`, then sets the log fields. The [committed report](../../experiments/proto/archive/native-abi/syscall-user-memory/analysis.md) records later KVM observations; the failed build supplies none.

## Root cause

The diagnostic used a C-oriented partial aggregate initialization pattern with strict C++ aggregate warnings. The compiler reported the missing member directly; this was not a failure of the generated BPF program.

## Options and trade-offs

Suppressing the warning is cheap but hides incomplete initialization elsewhere. Listing every API member is brittle across libbpf versions. Zero-initializing the structure, assigning its size and setting the needed fields preserves default API behavior with little effort and no intended runtime cost; no performance difference was measured. It keeps libbpf's C API in the C++ toolchain required by [Design Compilation](../../docs/design.md). None of these host setup choices changes Linux semantics or what the stock verifier accepts.

## Decision and rule location

The harness uses explicit C++ initialization. The language/API choice remains in [Design Compilation](../../docs/design.md); this is a toolchain fact, not another admission gate.

## Notice it early

Compile the C++ loader with its actual warning flags before launching KVM. Read the first fatal build diagnostic and report which stages completed; existing object files are not execution evidence.

## Related lessons

[Wrapper module flags](px2-wrapper-module-flags.md), [oracle stack alignment](native-oracle-module-stack-alignment.md), [guest output attribution](interleaved-serial-records.md).

## Shared CPU-storage declarations selected the C branch for C++, 2026-10-13

The [four-record runtime test](../archive/experiments/rt-component-runtime/entry-set-percpu-analysis.md)
emits its C source/manager objects, then its strict C++ controller includes
BPF map and helper declarations intended for C. Implicit `void *` function/
record conversions fail, and the native array observation sees a map descriptor
instead of an array. Raw host-only attempt:
`results/rt-entry-set-percpu-20261013-02/`; no guest runs.

The shared header now exposes the native array declarations to the C++
controller, retains C linkage for the native CPU query and uses typed NULLs.
The compiled BPF side keeps its actual map/helper declarations. This repairs
the selected language interface rather than relaxing warnings or changing
Linux bodies/verifier facts. Later separate KVM guests pass; the first source
syntax failure is retained independently in attempt 01.
