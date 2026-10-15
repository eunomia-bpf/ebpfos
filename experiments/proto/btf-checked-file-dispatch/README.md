# Typed BTF dispatch for three ramfs directory operations

## Question

Can a compiled caller pass an original operation pointer and its arguments to
an L1 entry, which resolves the target's BTF prototype, checks the call-site
prototype and calls the target without removing the caller's normal pointer
checks? The earlier closed-dispatch prototypes measure switches over known
BPF targets, not a native BTF-checking entry.

## Setup

The three real operation fields are `simple_dir_operations.read`, `.llseek`
and `.fsync`, used by ramfs directories. Their original targets are
`generic_read_dir`, `dcache_dir_lseek` and `noop_fsync`. C++
[inspect.cpp](inspect.cpp) reads only canonical `vfs_read`, `vfs_llseek` and
`vfs_fsync_range`, confirming the actual indirect-call prototypes and C
calling conventions; [source-sites.csv](source-sites.csv) retains each exact
block/instruction and operand. `vfs_read`'s separate read-iterator call is
inspected but not selected or executed here.

A loadable prototype module provides the three L1 entries and a private,
actually opened ramfs directory containing three children. It borrows SC's
**frozen guard source**, retained compressed with the run, without changing
or committing SC's kernel/product work. The existing image is reused in
place. Native controls call the original `file->f_op` fields directly;
compiled call regions call the typed entries with those actual field values.
A fixture getter reads the operation pointer; full VFS caller bodies and
native field-read replacement are not compiled in this experiment.

The BPF caller obtains a referenced real `struct file` through an acquire
kfunc, checks NULL and releases that reference on every completed path. The
entry's typed arguments remain visible to the ordinary kfunc checker. There
is **no BPF-callable scalar-only dispatcher** that erases pointer arguments.
The directory stays private to a single serialized control thread.

Separate four-vCPU/1-GiB real KVM boots use existing Linux
**7.1.8-00269-gb809cfaaf37b-dirty #63**, GCC 13.3.0/binutils 2.42, image SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
BPF is Clang/LLVM **18.1.3/v3**. This historical diagnostic image differs from
current WK's image and pristine upstream. Its checks and limits stay unchanged.
The prototype itself adds a temporary native module, not an image rebuild.

## Result

| Source field / target | Native / BPF matches | Wrong-type / interior / NULL refusals | Native median | Typed dispatch median |
| --- | ---: | ---: | ---: | ---: |
| read / `generic_read_dir` | 32 / 32 | 32 / 32 / 32 | 40 ns | 4,545,880 ns |
| llseek / `dcache_dir_lseek` | 32 / 32 | 32 / 32 / 32 | 70 ns | 4,554,640 ns |
| fsync / `noop_fsync` | 32 / 32 | 32 / 32 / 32 | 50 ns | 4,538,405 ns |

All **96 original/native comparisons and 288 refusal controls pass**, zero
errors. Read returns `-EISDIR`; seek returns the actual position or `-EINVAL`
for negative offsets/invalid whence; fsync returns zero. All corresponding
file positions and live-cursor predicates match. Refused calls return
`-EPROTOTYPE` (-91), retain the position and cursor, and do not invoke a target.
These observations do not compare every internal dentry-list effect.

The compiled caller admits after **86 processed instructions**, unchanged
**1,000,000** limit, eight-byte source stack. Its raw log retains referenced
`file` registers and the release call. Native target bodies remain trusted
native code; their execution is **not BPF callee admission**.

Timings bracket the target call in native controls and the typed entry call
in BPF, excluding test transport, fixture acquisition and target lookup from
the timer. Dispatch includes the real BTF scans and comparison. Two linear
scans of the complete image's FUNC records dominate these tiny callbacks.
This single 32-case-per-site run is not a general latency bound or an
uninstrumented VFS performance claim. The preceding successful pair `-09`
has the same verdicts; `-10` includes source-call inspection in the replay.

## Exact shape for SC

Keep the source argument registers and evaluation order, adding the original
function pointer as the final scalar argument to an entry for that prototype:

| Call site | Experimental typed entry | Internal source-prototype witness |
| --- | --- | --- |
| `vfs_read`, block 6, instruction 0 | `s64 read(file*, char* nullable, size_t, loff_t*, u64 target)` | `generic_read_dir` |
| `vfs_llseek`, block 1, instruction 4 | `s64 seek(file*, s64 offset, int whence, u64 target)` | `dcache_dir_lseek` |
| `vfs_fsync_range`, block 3, instruction 1 | `s64 sync(file*, s64 start, s64 end, int datasync, u64 target)` | `noop_fsync` |

The fsync source result is i32; this fixture sign-extends it into its uniform
observation word. A product entry must retain the source's physical result
ABI. The read fixture passes NULL/count zero, which the directory callback
never accesses; this supplies no general user-buffer/extent contract.

For each entry the shared guard performs these actual checks:

1. Require a callable native C-ABI entry from the image-wide callable list.
   This fixture supplies exactly the three actual exported callbacks from
   the GCC-built image. BTF alone does not encode an optimized physical ABI.
2. Require core text at an exact function start, no module/interior address,
   consistent kallsyms name/address and an unambiguous same-image FUNC type.
3. Resolve target and the entry's **internal** witness to FUNC_PROTO. Compare
   return/argument types, qualifiers, nominal record/enum identities and
   argument names carrying verifier contracts. Refuse variadic, missing,
   ambiguous or excessively deep descriptions. Do not compare BTF IDs
   between different images or accept a caller-selected expected prototype.
4. Only after those checks, make one ordinary native call with the original
   arguments. Otherwise return -EPROTOTYPE without invoking the pointer.

The entries retain the kernel's default trusted-pointer checks and their
sleepable context requirements. The acquire/release pair supplies the file
lifetime. The native guard is not separately exposed as a kfunc: callers
cannot obtain a Boolean approval and then invoke unchecked arguments.

Wrong-type controls use another callable callback of a different prototype;
interior controls add one byte to the real target; NULL controls pass zero.
The latter two fail before prototype equality. Both successful runs include
all three refusal classes for every site.

## What it teaches

Typed entries can retain normal BPF argument checking while doing the target
prototype comparison in L1. A callable-entry list is also necessary: a BTF
prototype alone is not proof of physical calling convention or target
lifetime. SC's guard refused every target until the fixture supplied that
list; the safety check was kept intact.

The current linear lookup is far too expensive for these callbacks. An index
of immutable function starts and already resolved BTF prototypes is the next
compiler/runtime representation question; no code cache or such optimization
is implemented here. Arbitrary BPF JIT pointers and module targets remain
refused. Calling compiled targets requires their verified published ABI
entries and lifetimes; this prototype does not provide those or whole-caller
admission. It adds no verifier change, KOperation, product rule, whole-image
run, replacement or BusyBox boot credit.

[Short analysis](analysis.md), [measurements](measurements.csv),
[all comparisons](cases.csv), [source sites](source-sites.csv),
[entry shapes](shape.csv), [attempts](attempts.csv).
Raw: `results/proto-btf-file-dispatch-20261015-01/` through `-10/`, compressed.

```sh
python3 experiments/proto/btf-checked-file-dispatch/run.py \
  --guard-raw results/proto-btf-file-dispatch-20261015-10 --out results/<fresh>
python3 experiments/proto/btf-checked-file-dispatch/report.py --raw results/<fresh>
```
