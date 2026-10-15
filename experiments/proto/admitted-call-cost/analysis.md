# Analysis

Raw `results/proto-admitted-call-cost-20261015-01/` retains the selected 21-body
source, all compiler/controller/module sources, original SC guard and generic
loop cut, object/IR artifacts, commands, failed prerequisites, successful
admission, separate native/BPF guest receipts, samples and actual JIT bytes.
The image is the unchanged #63 historical diagnostic image identified in the
README, not current WK. Native utility bodies come from the same canonical
LLVM source as BPF, compiled by LLVM 18.1.3 into a module; they are not the
resident GCC implementation of those 21 utilities. External gcd/intlog2 and
ramfs callbacks are the actual resident native functions in both arms.

The final 09-admit guest loads all 52 forms. The 11-native and 12-compiled
guests complete successfully, with the C++ controller pinned to vCPU 0 and
kvm-clock recorded. Three resident copies of each form remain alive throughout
timing. All 156 program loads retain BTF/function information and normal
verifier logs, at most 40,012 processed instructions under the 1,000,000 limit.
There are 30,336/190,344 timing windows, 107,424/660,240 completed native/BPF source
invocations plus equal empty-control counts. Every single-call result, batch
sum, final scalar output and owned-buffer hash matches the separate native
oracle. Every fault/exhaustion flag remains zero. Batch intermediates are
not individually observed, so this is bounded differential evidence.

The 24-row comparison uses cohort 3; full four-cohort/per-copy data remains.
Raw hot-window medians include loop, preparation and amortized timer cost.
Single-call p50/p99 values are actual brackets, not p99s of batch averages.
BPF single tails pool 381 observations, native 127; they include guest interrupts
and host scheduling. No outlier is filtered. Paired net values preserve all
negatives, including native _bcd2bin median -0.3125 ns: a timing/control floor,
not negative work. Separate guests, fixed load order, code/data placement,
frequency and uncontrolled host contention limit causal and workload claims.

The largest controlled effects are 5.832–5.852 ms for linear versus indexed
BTF resolution; 734–1,191 ns for indexed versus fixed binding; 568–1,401 ns for
probe-helper versus direct checked byte access; and 341–882 ns for split state/
resumption versus the unsplit budget form. Ranges span cohort 3 per-copy medians,
not confidence intervals. Effects overlap and cannot be added. Grouping step
calls varies -13 to +330 ns, including a sign reversal. Record sizes 128/168 B and
pending counts 84/127/64/127 versus 5/7/4/7 describe the measured source work;
the driver counter itself is inside the timed region. Proven source bounds,
minimal live state and typed direct reads are compiler priorities, not new
product implementations supplied by this study. The budget control has an
explicit error policy and is not universal source equivalence.

The inserted frame NULL guards survive into unverified BPF, but the loaded
JIT body has the same instruction bytes as the plain form except its final
rel32 return displacement. Resolving both jumps yields the same target in all
six comparisons. This observes the ordinary loading/JIT result for always
non-NULL fixture calls, not the cost of a surviving nullable-object guard.
The native-boundary caller gaps mix code generation, argument setup and call
shape. Scalar body sizes 99/59/48 versus 61/25/18 bytes show extra JIT text,
but no controlled compiler variant isolates its execution cost. Fixed-bound
BPF callbacks can beat the native indirect-call control because call shape
and indirect-call thunks differ; callback bodies are native in both arms.

Failures remain distinct in attempts.csv. Attempt 01 fails the host C++ LLVM
API build (Twine/StringRef conversion). Attempt 02 fails module warnings treated
as errors. Attempts 03/04 build successfully; 05 fails module BTF validation at
Trial.cell type_id 0, so its zero loads are not function rejections. Keeping
native body code without unnecessary native-object debug, while retaining
module C interface BTF, repairs that prerequisite. Attempt 07 then has 15 loads
and 37 actual nullable-frame refusals: private helpers had global debug linkage.
Correct local debug linkage restores caller context; actual global frame
entries retain explicit guards. Attempts 08/09 build/admit, 10 pins the controller,
and 11/12 execute native/compiled. The original failed module and object inputs
are retained in 05-admit-inputs.tar.gz and 07-admit-inputs.tar.gz.

After measurement, attempt 13 removes inappropriate allocation promises from
encoded-position GEPs. All 32 affected ELF objects, including BTF, compare
byte-for-byte equal to the admitted/timed objects; no guest rerun is needed.
The original executed recipe remains frozen in 08-build and shape-before-gep.cpp.gz;
the refined recipe/IR/commands/comparison remain in 13-encoded-gep-promises.
A report initially asserted exact JIT-body equality and failed on the return
jump's displacement. Its original stderr was not captured; 14's explicitly
labelled summary records the reporting failure. The final comparison checks
all other bytes and the resolved return target. This is report-only recovery,
not another timing execution or bytecode modification.

Private encoded positions and bounded byte readers are measurement adapters,
not general kernel-memory lowering. These are 21 admitted fixture bodies plus
three call regions, not 24 complete compiled VFS/kernel entries or a WK delta.
Entry/transport/fixture acquisition is outside timing; component runtime
entry, switching, ownership and publication cost must be measured separately
by RT. WK receives priorities and concrete control prices, not whole-kernel
admission or a predicted BusyBox speedup. No Linux C source, product code, verifier/JIT,
image, budget or KOperation is changed.
