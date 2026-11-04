# Handle closure with live caller and replacement frames

The measured question differs from [active helper rebinding](../../../../../archive/experiments/proto/archive/runtime/active-helper-rebind/README.md):
that run paused between helper calls and kept both code objects loaded. This
run pauses **inside** the replacement, destroys its link, and closes its
program object. A fresh admitted replacement is loaded for each of 32 trials.
There is no pin, duplicate program FD, retained extension object or ID-lookup
FD. The caller's program, shared map and test module remain resident.

`results/proto-active-helper-close-20261011-01/` contains separate native and
compiled four-CPU, 1-GiB KVM boots. Linux reports
`7.1.8-00269-gb809cfaaf37b-dirty`, #63, GCC 13.3.0 / GNU ld 2.42. BPF is
Clang 18.1.3 C++, `-O2 -g -target bpf -mcpu=v3`, using libbpf's C API;
QEMU 8.2.2 uses `-enable-kvm -cpu host`. The existing image has project
services, but these programs use ordinary stock verifier/JIT behavior.
No verifier, JIT, budget or kernel-image change was made for this prototype.
This fixture is not a canonical Linux core function or full component runtime.

CPU 0 runs the caller under RCU protection with preemption disabled and IRQs
enabled. The test kfunc marks the pause reached and spins until released,
with a ten-second timeout. CPU 1 performs link destruction followed by
`bpf_object__close`, or native `static_call_update` to the original helper.
CPU 2 waits up to two seconds for that operation to finish before releasing
the paused call. Every active case finishes closure first; none needs the
observation timeout. The after-return control releases and joins the caller
before requesting closure. These ordering markers answer the question;
the raw `close_ns` column includes whole API operations and shared-host
scheduling, and supports no isolated patch cost or speed comparison.

| Observation | Native active cases | Compiled active cases | After-return controls per guest |
|---|---:|---:|---:|
| Removal/closure finishes before pause release | 16 / 16 | 16 / 16 | 0 / 16 by construction |
| Caller unfinished when removal/closure finishes | 16 / 16 | 16 / 16 | 0 / 16 |
| Old program ID absent before pause release | Unmeasured | 16 / 16 | Unmeasured |
| First helper replacement / second helper original | 16 / 16 | 16 / 16 | 0 / 16; both replacement |
| Following call uses original helper twice | 16 / 16 | 16 / 16 | 16 / 16 |

Each policy runs 16 studied calls and 16 following calls. The controller
checks full 64-bit results for distinct `seed`/`seed + 1` inputs, two helper
invocations per enclosing call, and all 16 volatile caller words and 16
replacement words. All local, helper, result and timeout checks pass. The
caller reports zero BPF recursion misses. Extensions have been closed, so
there is no post-execution extension recursion counter readback. The checked
helper invocation counts and version results are the execution observations.
Program IDs are absent after closure in all 32 compiled trials; `-2` in the
case CSV means no ID observation applies, not an error or an absent ID.

The caller admits after 353 processed instructions with 14 total/peak states,
228 loaded BPF instructions, 1,108 JIT bytes and three machine functions.
All 32 extensions admit after 290 processed instructions with 12 total/peak
states, 194 loaded instructions and 997 JIT bytes in one machine function.
Every verifier trace records the unchanged 1,000,000 work limit. The
replacement's emitted helper body retains its volatile words around the
pause call; it returns zero and writes full results to the reused 56-byte
map value. This uses the preceding prototype's measured return ABI and
explicit target FD/function attachment, without weakening a stock check.

Current kernel source separates removal from the program-ID registry and
RCU-deferred program destruction (`bpf_prog_put_deferred`,
`__bpf_prog_put_noref` in `kernel/kernel/bpf/syscall.c`). That supplies a
source explanation; this experiment does not trace page freeing in the
measured image. ID disappearance is demonstrably compatible with completing
an already-started helper. Neither closure return nor ID disappearance can
serve as the component runtime's completed-code-retirement observation.
Waiting for this caller's return gives a bounded control, not a general
multi-CPU, NMI, sleeping-call, queued-callback or state-migration protocol.
Native code remains in the module; only functional publication results are
compared against that separate Linux oracle.

`extract.py` validates all 64 case rows and 33 admissions, compares the native
and compiled functional columns, and preserves the different ID observations
and raw timings. Compressed source, build commands, IR, disassembly, loaded
translated/JIT bytes, function lengths, verifier logs, controller status,
boot output and kernel logs are retained in the named raw directory. No
guest warning, BUG, Oops or lockup was reported. Temporary build and guest
trees may be removed after this analysis and CSVs are pushed; compressed
primary evidence and the referenced header archive remain.
