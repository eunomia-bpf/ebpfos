# Loading an eBPF image transaction

`image_link.c` keeps the prepared component entry programs resident, creates
one entry-replacement `bpf_link`, runs a command and detaches to restore the
native entries. A load or preparation failure publishes nothing. Workload
failure still detaches, and its exit status is returned. This uses the shared
entry-link client and journal, with no new call-path code.

The input is a JSON array of `object`, `program`, `target` and `tier` records.
Each record names a compiler-produced entry program and its native function.
`target_btf_id` can name the exact target in the running kernel's BTF when
several local functions share a name. It is used for both program loading and
the entry link; the name must match that BTF function.
Tiers are `verified` and `trusted`. Native exceptions stay in place. The
compiler's complete component membership, source/ABI checks and dependency
bindings must already be prepared; this loader does not discover components
or turn a partial list into a whole-image claim.

For final compiler-produced component IR, records can instead give `ir` and
`function`, alongside `target`, `tier` and an optional `target_btf_id`.
Entries sharing an IR file belong to one component. Pass `--driver PATH`
(the shared whole-kernel load driver) and optionally
`--codegen PATH`. Preparation uses the compiler's `--trusted-entry` mode and
emits one object per IR file, with one program per entry. These records must
use the trusted tier. The generated callers only make source members
reachable for JIT preparation; the entry link calls the source subprograms
directly. The callers never run and supply no verifier proof or valid source
invocation contract. Architecture lowering, native storage/import binding and
component membership must already be complete in the supplied IR.

```sh
python3 -m runtime.link.image entries.json --out /workspaces/image
image-link /workspaces/image/image.tsv -- /bin/busybox sh /workload
```

Preparation references the object files through symlinks and writes a tabular
plan beside their frame records. Objects used for trusted entries must have
LLVM's `-fstack-size-section` (Clang) or `-stack-size-section` (llc) records.
The upstream LLVM reader decodes those records. Immediately before each
program load, the loader orders frame sizes by libbpf's actual BTF function
records, including linked subprograms. A missing size refuses the load.
These are trusted compiler inputs, not a proof. The kernel performs its
ordinary rewriting and JIT preparation and records the actual program tier.

Build against the same kernel UAPI and libbpf used for W1:

```sh
clang-18 -O2 -g -static -std=gnu11 -Wall -Wextra -Werror \
  -I KERNEL_UAPI -I kernel/tools/lib \
  runtime/link/image_link.c runtime/link/entry_bpf.c \
  LIBBPF_ARCHIVE -lelf -lz -lzstd -lpthread -o image-link
```

Targets default to vmlinux. `--module NAME` selects a module's split BTF for
module entries. `--cgroup PATH` instead creates one cgroup entry link and
moves only the workload child into that existing cgroup before exec. The
supervisor and peer processes keep their own selection. This uses the
kernel's existing cgroup syscall binding and supports its syscall targets;
it is not global whole-image replacement. Detach restores the previous
selection even after a failed canary command.

Relative paths in the plan resolve beside it; the workload
also starts in that directory. The owner retains every program until after
detach. Kernel stack-checked retirement can finish later, so unloading a
target module may temporarily return `EAGAIN`.

`runtime/tests/test_image_link_kvm.py` exercises multiple objects, real
nonzero compiler frame records, both eBPF tiers, restoration after workload
failure and refusal before publication. It is a module fixture, not a
whole-kernel execution result.
