# Resolve function starts and BTF prototypes before dispatch

## Question

Can an immutable metadata index move the existing symbol/BTF scans out of
each typed dispatch call while preserving the original checks and refusals?
The [preceding prototype](../btf-checked-file-dispatch/README.md) measures
those scans. This experiment measures when that lookup happens; it does not
repeat target-prototype matching as a new question.

## Setup

Use the same three actual ramfs directory operation fields: read through
`generic_read_dir`, seek through `dcache_dir_lseek`, and fsync through
`noop_fsync`. Reuse the published narrow canonical call-site inspection of
`vfs_read`, `vfs_llseek` and `vfs_fsync_range`. No whole-image reader or new
source extraction runs. These are compiled call regions with real operation
pointers supplied by the fixture getter, not full compiled VFS callers.

One module contains both the original linear guard and the indexed guard.
One BPF caller and one C++ controller serve both arms. The module parameter
`indexed=0/1` selects the path before execution. Both paths construct the same
index at initialization, so the module/caller code and preparation agree;
the linear arm simply keeps its original per-call lookup. Native controls
call the original operation fields directly, bypassing either guard.

Separate four-vCPU/1-GiB KVM boots run native, linear and indexed controls.
They use the same existing Linux **7.1.8-00269-gb809cfaaf37b-dirty #63** image,
GCC 13.3.0/binutils 2.42, SHA-256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The BPF caller uses LLVM **18.1.3/v3**. SC's previously frozen guard is reused
unchanged. This historical diagnostic image differs from current WK's image;
no verifier rule, limit, product code or image is changed.

## Result

| Actual operation | Native median | Linear median | Indexed median | Native matches per compiled form |
| --- | ---: | ---: | ---: | ---: |
| read | 40 ns | 5,715,945 ns | 1,220 ns | 32 |
| seek | 70 ns | 5,714,160 ns | 850 ns | 32 |
| fsync | 40 ns | 5,714,370 ns | 955 ns | 32 |

All **192 compiled/native comparisons pass**. Each compiled form also passes
**288 refusal controls**, 576 total: another callable target of the wrong
prototype, a one-byte interior address and NULL. Refusals remain -EPROTOTYPE
with unchanged file position and live-cursor predicate. Returned values,
file positions and cursor presence match the 96 native controls; other
internal dentry-list effects are not compared.

Both BPF loads use **86 processed instructions**, unchanged **1,000,000**
limit and eight-byte source stack. Logs retain referenced file arguments and
their release. Target bodies remain original native Linux, outside that BPF
proof; this is not BPF target admission.

The index holds **three records / 48 bytes**. Initialization takes **21,973,750
ns** in the indexed guest, versus 26,749,160/27,420,320 ns in the other boots.
These preparation times are reported separately from call timing. Call
measurements exclude fixture acquisition, field lookup, test transport and
index construction; they include guard work and the native callback. Samples
are 32 calls per site in three sequential boots, with host scheduling noise.
The result establishes this three-entry case, not full-image lookup latency,
a worst-case bound or VFS syscall performance.

## Exact shape for SC

Keep the preceding typed entries, source arguments and internal prototype
witnesses unchanged. Their bodies call `proto_checked_function`, which chooses
between the old scan and these steps:

1. **Construct before registering the entries.** For every address in the
   existing callable C-ABI catalog, run `checked_function_type` and the
   original `proto_linear_checked_function(address,address)`. This retains
   callable-entry membership, exact core-text start, consistent symbol,
   unambiguous same-image FUNC/FUNC_PROTO and complete prototype checks.
   Fail initialization on any refusal; do not publish a partial index.
2. **Store metadata only.** A record is `u64 function_start; u32 prototype;`
   plus four padding bytes. Sort records by unsigned function address and
   reject duplicates. The array is annotated `__ro_after_init` and appears
   in `.data..ro_after_init`; no code bytes, arguments or verifier outcomes
   are stored. There are no post-initialization writes to it.
3. **Resolve each call by exact address.** Binary-search the target and the
   entry's internal witness in that array. A missing exact start returns
   false, rejecting NULL, interior and unregistered addresses. Do not round
   a pointer down to a neighboring function.
4. **Keep the actual type comparison.** Pass the two recovered prototype IDs
   and the same vmlinux BTF object to the unchanged
   `ebpfos_checked_type_equal`. Its return/argument, qualifier, nominal-type,
   contract-name and refusal-depth checks remain. There is no same-ID
   shortcut that skips those checks. Only then call through the existing
   typed native entry; otherwise return -EPROTOTYPE.

Core function starts and vmlinux BTF remain live for the fixed image in this
experiment. The callable catalog still carries the native C-ABI obligation.
Program/module ownership keeps this module and its metadata resident while
its BPF calls exist. The ordinary acquire/release kfunc pair retains the file
reference, and the entries keep their sleepable context requirements.

The earlier exact source signatures are preserved: read takes file, nullable
buffer, count, position and target; seek takes file, offset, whence and target;
fsync takes file, start, end, datasync and target. The diagnostic sign-extends
fsync's original i32 result into the uniform observation word. The read
fixture still supplies NULL/count zero; it proves no general buffer contract.

## What it teaches

Repeated discovery dominates the old guard. Resolving stable addresses and
BTF prototypes at publication removes that repeated work while leaving
runtime prototype comparison in place. The indexed path remains slower than
these tiny native callbacks. A larger catalog needs its own measurement;
three records establish neither image-wide lookup cost nor source target
closure.

Only permanently live core native targets are indexed here. Module unloading,
new compiled ABI entries, BTF/type-version changes, index replacement and
concurrent publication need their own lifetime/update protocol. Arbitrary
BPF JIT pointers remain unaccepted. This is metadata lookup, not a code cache,
verifier extension, whole-image admission gain or kernel replacement result.
U's [may_goto handoff](../../loops/may-goto-live-loops/README.md) is unchanged and was
not rerun: its executed workload has zero exhaustion, while valid long inputs
exercise the explicit timeout error policy.

[Short analysis](analysis.md), [measurements](measurements.csv),
[initialization](setup.csv), [all cases](cases.csv), [shape](shape.csv),
[attempt](attempts.csv). Compressed raw:
`results/proto-btf-indexed-dispatch-20261015-01/`.

```sh
python3 experiments/proto/archive/dispatch/btf-indexed-file-dispatch/run.py --out results/<fresh>
python3 experiments/proto/archive/dispatch/btf-indexed-file-dispatch/report.py --raw results/<fresh>
```
