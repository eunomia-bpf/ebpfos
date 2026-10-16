# Explicit-check scheduler hedge: first measured step

The instruction-cost diagnostic completes in real four-CPU/2-GiB KVM using
WK's retained `4523b5a21be1` image, LLVM18.1.3/BPFv4. No verifier, JIT or budget
is modified. This historical image retains the previously reported 2,048
subprogram cap versus upstream256; the diagnostic programs have two functions
and do not test that difference. Upstream-budget scheduler coverage is not
established by this image. Actual TSC clock readbacks before/after match.

The source-bound reference uses one range branch and a variable array load.
The new form also selects a constant address for each index, because some
typed kernel pointers cannot accept even a bounded variable offset. This
fixture uses ordinary private program arrays, never copies of Linux globals;
the scheduler census instead keeps actual typed Linux storage. Seven host
controls check widths/volatility, fixed versus dynamic indices, oversized and
unbounded cases, multiple dynamic indices and repeat-pass stability. Host
checks are not KVM execution or admission claims.

All 1,050 paired windows match the arithmetic oracle across three loaded copies.
There are 128 worker calls per window and 35 pairs per copy/input. The CSV
reports median and empirical p95 of each form and of paired additions. These
are batch elapsed ns divided by128, not a distribution of individually timed
calls. Negative additions on early error inputs are retained; they do not
establish an optimization. Constant-address selection adds 58 or915 JIT bytes
to the containing program. It contributes 0.31–0.55ns on tested valid 4-element
inputs and0.86–2.34ns for32 elements. No per-call lookup, native call, saved
loop state or instrumentation counter is added by this array rule.

The unbounded reader has no original range branch. Its transformed version
returns original values for0/31 and `-ERANGE` for32/UINT_MAX in each copy.
The six error cases execute the added default branch. The checker verifies
that branch and every constant load. Resource/lock constraints may still
reject this return in actual source functions. It is not a general unwinding
or error-propagation mechanism.

Raw `results/proto-sched-explicit-checks-20261016-01/cost/` retains the successful
KVM command, compressed serial/output, clock readbacks, program counts and
every timing/error row. `attempts/cost-verbose-log-refusal/` retains the first
full verbose-log refusal; the limit remained1,000,000 and the diagnostic log
filled, so verbosity was reduced rather than increasing verifier work.
`attempts/cost-optional-btf-static-diagnostic/` retains an earlier completed
caller-context diagnostic with rejected optional BTF, excluded here.
`attempts/cost-named-linkage-refusal/` retains the subsequent explicit BTF-record
refusal. The final fixture names every entry parameter, uses C function
linkage and checks that each program retains both function records. The shared
LLVM plugin uses shared libbpf; a non-PIC standalone archive cannot provide a
shared-plugin input. None of these preparation failures earns admission credit.

The full census uses frozen source/checker inputs, not the still-pending newer
WK compiler refresh. WK's published209 own-admitted bodies already include
NULL and loop checks and must not be labeled a pure proof baseline. The new
paired proof arm removes those two inserted-check passes. Compilation, actual
named body checks, complete loads, closure and real entry execution remain
distinct. Census results and the U/V/P handoff follow in the next verified step.

No own `.build` tree was created or removed; previous PX2 raw/build retirements
are already pushed. Only this active run's inputs and raw evidence are retained.
