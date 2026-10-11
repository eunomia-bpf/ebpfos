# Observing the stock free operation with old code still active

The [preceding closure prototype](../active-helper-close/README.md) stopped at
last user-space handle closure, program-ID removal and successful completion
of the old helper. This question adds direct observation of the stock JIT
allocator's free routine. It does not repeat the earlier lifetime claim or
infer freeing from ID absence.

Raw `results/proto-jit-helper-retirement-20261011-01/` contains separate native
and compiled KVM boots, four CPUs and 1 GiB each. The image reports Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42. Clang 18.1.3
compiles the C++ BPF fixtures with `-O2 -g -target bpf -mcpu=v3`; the controller
uses libbpf's C API. QEMU 8.2.2 uses `-enable-kvm -cpu host`. The existing image
includes project services; these programs use ordinary stock verifier/JIT
behavior. No image, verifier, JIT, free routine or budget was modified.

CPU 0 executes a caller with 16 volatile local words and a replacement helper
with another 16. The caller holds RCU protection and cannot migrate; IRQs stay
enabled for stock instruction patching. The helper pauses in a test kfunc.
CPU 1 destroys its `freplace` link and closes the sole extension object.
CPU 2 observes completion and ID absence, holds the paused execution for a
requested 1/5/20/50 ms, then releases it. Four trials per interval give 16
active cases. Sixteen controls release and join the caller before closure.
All studied calls are followed by a call to the restored original helper.

The loaded extension has one JIT function. Its address comes from
`bpf_prog_info.jited_ksyms`; the native module watches only a
`bpf_prog_pack_free(pointer, size)` invocation whose range contains that address.
A stock `kretprobe` records free entry and return, without changing arguments,
results or allocator policy. The carrier timestamps caller return immediately
after the BPF trace entry returns and **before** dropping its RCU scope.
That marks the end of the measured compiled frames rather than user-space
thread completion, which can lag it. The probe has 64 instance slots and
reports zero missed instances. Each case waits at most five seconds to observe
free completion; no case expires. ID enumeration creates no observation FD.
The base program, shared map and observer module stay resident.

| Compiled observation | Active helper, 16 cases | After-return control, 16 cases |
|---|---:|---:|
| Closure finishes before helper release | 16 | 0 by construction |
| Program ID absent before helper release | 16 | Unmeasured |
| Free routine started by the end of the active hold | 0 | Caller already returned |
| Free completed by the end of the observation hold | 0 | 8 |
| Free enters after caller return | 16 | 16 |
| Free enters/returns exactly once | 16 | 16 |

Every matched block is 1,024 bytes. Free completion follows the carrier's
caller-return marker by 1.097–5.875 ms in active cases and 5.502–9.647 ms in
controls. These are observed whole-interval timings, including RCU, scheduling,
closure where applicable and instrumentation. They are not isolated RCU or
allocator costs, and establish no latency bound. Requested holds are not exact
wall-time durations. Raw per-case timestamps are retained; the committed
release CSV gives their differences and counters without kernel addresses.

Both guests execute 64 enclosing calls and 128 helper calls. Active cases
finish the first helper in the replacement and call the original helper next;
controls use the replacement twice. Every following call uses the original
twice. Full 64-bit seed/result checks, caller/helper local checks and invocation
counts match, with zero failures or pause timeouts. The native guest patches
Linux static calls but keeps its module loaded. Its watched address is zero,
so its zero free counters mean **no code-free measurement**, not native
reclamation evidence. The caller reports zero BPF recursion misses; closed
extensions have no post-execution counter readback.

There are 33 successful stock loads: the caller processes 353 instructions
with 14 total/peak states, the 32 extensions each process 290 with 12 states.
All logs retain the unchanged 1,000,000 work limit. Loaded code is 228 BPF
instructions / 1,108 JIT bytes / three functions for the caller, and 194 /
997 / one for each extension. No canonical Linux core-function admission or
compiled-runtime claim follows from these small fixtures.

The raw image disassembly of `bpf_prog_pack_free` preserves the actual free
path used by this image. The stock allocation routine invalidates its code
range and releases the allocation; it may retain a larger pack containing other programs. The
observed return is an allocation-release boundary, not a witness that backing
pages were physically freed or unmapped. The observer itself adds execution
overhead. This finite single-caller schedule does not establish arbitrary
SMP, NMI, sleeping-call or callback retirement, data migration, rollback or
replacement of the runtime itself.

`extract.py` checks all 64 functional rows, 64 observation rows and 33 loads,
compares native/compiled functional columns, and retains admission, ordering,
timeouts and probe misses as separate data. Compressed source snapshots,
commands, objects, IR/disassembly, loaded translated/JIT bytes and function
lengths, verifier logs, boot/kernel output and controller status remain in the
named raw directory. Neither guest reports a warning, BUG, Oops or lockup.
Temporary build/guest trees may be removed after the analysis and CSVs are
pushed; the compressed primary evidence and reused header archive remain.
