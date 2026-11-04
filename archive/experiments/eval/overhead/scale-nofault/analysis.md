# Numeric address inputs and the no-fault read predicate

The longer comparison passes **eight KVM boots/264 checked workload windows**
in both run orders. It retains 4,896 samples, with twelve common non-suspended
classes and zero recursive observer misses, unmatched returns, migrations or
read failures. Both bindings activate and restore. All 3,072 banner reads and
3,072 expected NULL failures pass, alongside the ordinary workloads. This adds
one real-entry comparison: **199/274 witnessed functions now have body prices**,
203 have compiled samples and 210 have active bindings across separate protocols.
Two further names have matched suspended wall spans; 75 lack body prices.
[Actual functions](scale-functions.csv), [sampling counters](scale-counter-totals.csv),
[all current names](../../../../../experiments/eval/overhead/scale-current-coverage.csv).

Native/compiled body medians round to 30/30 ns in both repeats. Native ELF and
actual JIT roots are 23/39 instructions and 85/149 bytes. Neither has calls or
loop checks; the compiled root has no remaining IR checked-read call, explicit
NULL-guard branch, loop state or outlined frame. It still has a generated memory
range check: the native byte load of CPU address-width state corresponds to an
eleven-instruction JIT sequence including address setup, range test, read and
failure path. That is ten extra static instructions around one load; frame,
result and other code differences make up the net sixteen-instruction growth.
The range guard is visible in the actual machine code even though the source
IR check counters are zero. Static counts and rounded spans do not isolate a
nanosecond cost for those instructions. [Code counts](scale-code-counts.csv).

Probe-free compiled/native ratios are 0.910–0.952 for BusyBox, 0.744–1.025 for
files, 0.943–1.008 for pipes, 0.645–1.089 for process creation and 0.892–0.951
for the new BPF read job. The large spread and reversals do not support a
compiler speedup claim. These runs replace only this predicate, with other code
native; they are not an eBPF-kernel cost. Call probes include tracing and exclude
the binding jump; whole-job ordinary arms have no call probes.
[Repeat prices](scale-function-repeats.csv), [workload ratios](scale-workload-ratios.csv),
[observer disturbance](scale-observer-cost.csv).

The main comparisons/helper diagnostics now total **124 KVM boots/2,220 checked
windows**, with pilots, admissions and failed attempts separate. Twenty distinct
report controls and twelve compiler argument-packet control groups pass. Pilot
and main report tables replay byte for byte, the native/JIT counts replay and
six consumed-input/report archives pass CRC. Old 266-name coverage tables and
all prior prices remain unchanged; the new column is a separate protocol.
[Readback](readback.csv). `address-primary/` retains actual sources, consumed
inputs and compressed KVM output; `address-report-inputs.zip` freezes the report
modules and decoded machine text.

## Source refresh and pilot

The existing compiler rule for address words recovers the no-fault predicate
when applied before argument packing. Fresh configured Linux C now emits and
admits copy_from_kernel_nofault_allowed on the existing image. The preceding
retained graph had lost that descriptor and failed the verifier's opaque-pointer
size check. No compiler rule, native registration, source annotation or verifier
change is added here. The other two refreshed source candidates still stop:
the BPF load-check helper has a source-prototype layout mismatch; the memory
protection helper requires the unregistered real callee pte_mkwrite.
[Source outcomes](source-outcomes.csv).

The four-boot corrected observer pilot passes 44 workload windows and retains
816 call samples with zero recursive observer misses, unmatched returns,
migrations or read failures. It has two common non-suspended input classes for
the predicate, with equal rounded 30/30 ns native/compiled medians. These are
traced pilot observations, not a zero ordinary-overhead proof.
[Pilot counts](typed-pilot-summary.csv), [actual counters](typed-pilot-counter-totals.csv),
[repeat costs](typed-pilot-function-repeats.csv).

The C++ workload loads two ordinary BPF syscall programs through Linux and runs
each 128 times per job. One uses Linux's BPF read helper to read the immutable
first eight banner bytes and checks the exact value `Linux ve`; the other passes
NULL and checks the exact `-ERANGE` failure. Both reach the original Linux
predicate through its normal helper caller. They do not call its address as a
test function. The client discovers the banner address from the guest's symbol
table, checks every program result and closes both programs. BusyBox, files,
pipes, process creation and the other ordinary jobs remain in each boot.
Native Linux boots separately with the same requests and matching output.

The predicate consumes the full numeric address, so matching only NULL state
would erase an input it observes. The C++ controller uses the compiler's existing
physical BTF address-word type to retain all those bits in both arms. The two
pilot classes match exactly on the actual banner address and zero, and on the
recorded remaining words; predicate results are true and false respectively.
The source's second formal is unused. Its native register slot can retain an
earlier address rather than a materialized size; the fixed eight-byte helper
request is established by the workload program, not inferred from that slot.
No mutable pointee contents are equated. Other real pointers keep their previous
NULL-state joins. Both forms use the same monotonic clock with TSC readbacks.
The raw method summary still has the older generic NULL-state sentence; its
actual per-arm input tables have pointer mask zero and retain full addresses.
The summary text is corrected for future runs without changing these records.

## Observer counterexample and repair

The earlier observer reads task-switch counters with a no-fault helper. While
observing this very predicate, those reads recursively enter it. Entry-probe
recursion suppression does not suppress the separate return probe: the four
otherwise passing boots produce 3,108 recursion misses, 1,554 unmatched returns
per observed arm and **zero usable samples**. They supply no body price.
The repaired observer gets the verifier's typed current-task pointer and reads
the two counters directly with their existing type relocations. The four-boot
replay keeps all 777 entries/returns per observed boot paired, with zero losses.
This changes the observer, so old prices are not relabeled or pooled.
[Earlier counter failure](recursive-pilot-counter-totals.csv),
[earlier losses](recursive-pilot-observer-loss.csv), [all attempts](attempts.csv).

The first native-only workload pilot also fails because the test initially
expects `-EFAULT` for NULL. Linux rejects that address range before accessing
memory and returns `-ERANGE`; the corrected client checks that actual interface
result. Its successful 128 banner reads and ten preceding jobs do not turn the
failed final window into a passing timing arm. The initial compiler-tool build
lacks libbpf include paths; the rebuilt tool uses the matching headers and
library. An initial argument-test invocation omits its required linker option;
the corrected suite passes all twelve control groups. These setup/client errors
are separate from source compilation and verifier failures.

Raw is `results/u-overhead-witnesses-20261019/`, including
`configured-address/` (one admission-test KVM boot), `address-pilot/` (the one
failed native timing boot), `address-pilot-fixed/` (four recursive-observer
boots) and `address-typed-pilot/` (four corrected observer boots).
`address-derived-inputs.zip` retains only the selected source/prepared IR,
objects, authority and host-control outputs; `arg-packets-source.tar.gz` keeps
the rebuilt tool's actual source dependencies. Commands, compiler diagnostics,
client failure, consumed binary/source bundles and compressed KVM output stay
beside them. Canonical whole IR, BTF and images are referenced in place.
LLVM 18.1.3/BPF and the inherited L1 Linux 7.1.8 image retain their existing
approved extensions, 2,048-subprogram/one-million-instruction limits and native
registrations. Source annotations added: **0**; the observer reuses its existing
type-relocation attribute. RQ2 remains incomplete.
