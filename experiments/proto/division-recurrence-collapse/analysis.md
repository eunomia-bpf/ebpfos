# Exact arithmetic across mixed-width loop state

The question is whether WK's tiny `iter_div_u64_rem` failure is an arithmetic
recognition gap, and which verification contract remains after summarizing it.
This is one selected source function, not a whole-image compiler run.
Raw is retained under `results/proto-division-recurrence-collapse-20261011/`.
[WK rows](wk.csv) project the saved `002309` input and the later `020934`
failure; both report eight root slots, eighteen loaded slots and 1,000,001
processed instructions. Their own-body attribution is `not_checked`, not an
independent success.

The saved unit comes from cache key
`f0f43347ac3dd170dc6a6ee47943614bdb45596f763773cc2dd73531d754f071`.
`wk-row.json.gz`, `latest-wk-row.json.gz`, `cache-record.json.gz` and
`unit.bc.gz` retain the selected report/cache observations. The current source
files `kernel/lib/math/div64.c` and `kernel/include/vdso/math64.h` match the
saved debug checksums, respectively `fa61658cacdec39015f6a0f83fed8e2f` and
`f7c72d78971bd4c350f9381d47b828bf`. Their compressed copies are `div64.c.gz`
and `math64.h.gz`; the native header control includes the latter source
directly. Canonical BTF and image are read in place, not copied.

For positive u32 divisor D and initial u64 dividend N, let Q=floor(N/D).
After k source subtractions, the remaining dividend is N−kD and the u32
counter is k modulo 2³². The unsigned guard prevents underflow, and the loop
finishes at k=Q with remainder N modulo D. Consequently its return is
`u32(N / D)` and its one output store is `N % D`. Q fits u64 even when it
does not fit u32. This arithmetic argument covers positive divisors across
the type domain; finite native coverage is a separate check of emitted code.

The source contains an empty read/write inline-assembly statement explicitly
intended to prevent ordinary compiler modulo optimization. The saved lowered
unit has no remaining per-iteration call or memory effect, and has
`llvm.loop.mustprogress`. The native header control keeps the assembly. The
prototype does not use the lowered metadata to discard the source's zero
path: with D=0, N does not decrease and the source guard never exits. It
adds a positive-divisor arithmetic branch and retains the original loop for
zero, its source output store, argument metadata, return type and debug
ownership. There is no imposed loop deadline or native callee in BPF.

`shape.cpp` recognizes this selected single-block recurrence, including its
two PHIs, unsigned entry/exit guards and one nonvolatile u64 output store.
This is a prototype of mixed-width summarization, not a general installed
pass. The existing product summary in
`tools/componentizer/idioms/subtraction_loops.h` requires accumulator PHIs
to have the same type as the remainder PHI; this body's u32/u64 pair does
not meet that predicate. Extending recognition must preserve modular
accumulator width and separately resolve its nonzero contract.

The six initial stock controls retain the original body as a global, use
static original bodies behind two diagnostic caller constructions, or use
the summarized body with global/static linkage. A positive caller returns
without invoking the function when its selected divisor is zero. The
bounded callers form `N=(raw % (limit+1))*D + (raw % D)` after that check;
their mathematical quotient is at most 64 or 4,096 and the arithmetic fits
u64. These are selected test inputs, not facts about all Linux callers.
Only linkage/debug local-to-unit flags and the diagnostic entry differ
within each three-object group: extraction checks that their root
instruction bytes are identical. [Function sizes](functions.csv),
[LLVM shapes](shape.csv) and [BTF functions](btf.csv) retain the host
diagnostics. Both original and summarized roots use zero LLVM stack bytes.

Stock counts and verdicts are in [admission.csv](admission.csv):

| Form | Root slots | Load/translated slots | Processed instructions | Total/peak states | Result |
|---|---:|---:|---:|---:|---|
| Original global, unrestricted | 8 | 18 | 1,000,001 | 12,503 / 12,503 | Work limit |
| Original static, quotient ≤64 | 8 | 28 | 1,000,001 | 12,504 / 12,504 | Work limit |
| Original static, quotient ≤4,096 | 8 | 28 | 1,000,001 | 12,504 / 12,504 | Work limit |
| Summary global, unrestricted | 16 | 26 | 1,000,001 | 25,002 / 25,002 | Work limit, compact retry |
| Summary global, positive caller | 16 | 30 | 1,000,001 | 25,002 / 25,002 | Work limit, compact retry |
| Summary static, positive caller | 16 | 25 | 20 | 2 / 2 | Admitted |

All five terminal work failures return `-E2BIG`, with four maximum states
per instruction. Successful whole-object admission is `rc=0`; its leftover
`errno=22` is not a failed load. Only the translated successful count is
queried from the kernel. The successful object's one global is its diagnostic
entry; its root has static BTF linkage. There is no named independent root
success. The retained trace follows its caller divisor range 1..UINT32_MAX
into frame 1 and takes only the arithmetic branch. The zero-path loops in
the saturated global traces have frame 0 with divisor register R2=0 and
output R3=`mem(sz=8)`, rather than the static caller's private-map argument.
Independent verification does not inherit the positive caller condition.

The static successful trace also prints `arg#2 type tag is not supported in
static functions`; its actual output pointer is the caller's checked
eight-byte region at offset 16 in a 24-byte private map. This admission
does not demonstrate a tag-enforced independent writer contract, typed
kernel-pointer storage, or the approved extended store rule. BTF is loaded;
there is no optional-BTF fallback.

The admitted
static form uses the caller's positive-divisor fact; it does not establish
independent global admission or an all-caller nonzero proof. Mathematical
quotient bounds constructed from correlated scalar arguments need not
become a useful verifier bound on this subtraction recurrence. In the
64-quotient trace, callee entry R2 retains its positive u32 interval but R1
is simply `scalar()`, with no retained dividend/divisor relation. This is a
stock outcome for these representations, not a statement that every possible
bound representation fails.

Two global summarized controls saturated their level-2 diagnostic buffers
at exactly 268,435,455 bytes apiece. Their initial loads and incomplete
diagnostics are retained in `loads/`, `stock-guest-output.tar.gz` and
`stock-serial.log.gz`; [diagnostics.csv](diagnostics.csv) reports their
actual return values separately. `retry_stats.py` reloads only these two
unchanged saved ELF objects, with a 64-KiB buffer and stock statistics-only
level 4. `stats-loads/` and `stock-stats-serial.log.gz` retain that round.
The other four original checks and native controls are not repeated.
The retained level-2 traces provide only the actually surviving
[named checks](named-checks.csv): original global check started and failed.
The saturated traces lost their beginning; statistics logs cannot recreate
omitted named checks. Neither logging choice changes
verifier semantics, instruction/state budgets or program bytes.

[Native summary](native-summary.csv) records 77,952 cases and 225,576
correct result comparisons: 65,280 exhaustive 8-bit pairs with nonzero
divisor, 324 constructed width cases, 8,192 bounded random cases, 60
wide-quotient cases and 4,096 unrestricted u64 random cases. The actual
header and saved loop each execute on 73,812 cases whose quotient is at
most 4,096. All 77,952 run the summarized native LLVM body. The remaining
4,140 wide cases compare only it with unsigned division/remainder; no
billions-of-iterations source execution is claimed. All guards around the
output word remain intact. `native/0.csv.gz` retains every case, while
[selected cases](selected-cases.csv) retain small reproducible examples.
These native bodies run on private userspace words, not a live kernel export.

The native-only wrong control narrows Q to u32 before deriving
`N−u64(u32(Q))*D`; its returned quotient is still correct, but 2,120
remainders are wrong. [Counterexamples](wrong-remainder.csv) include N=2³²,
D=1: expected return/remainder 0/0, wrong remainder 2³². The admitted object
never contains this control. [Zero controls](zero.csv) record nine separate
child processes covering N=0, 17 and UINT64_MAX for source, saved and
summarized forms. None completes or changes its shared output sentinel
within the 100 ms watchdog window; each is then killed and reaped. This
observes lack of completion over a finite window. The source arithmetic,
not the watchdog, establishes its zero-divisor nontermination.

[Guests](guests.csv) record three completed four-vCPU, 4-GiB KVM boots of
canonical stock Linux 7.1.8 #10 SMP PREEMPT, QEMU 8.2.2. LLVM/Clang 18.1.3
builds the x86-64 native controls and BPF v3 objects; the static libbpf C API
loader is the existing canonical build. [Attempts](attempts.csv) retain six
initial loads and two compact retries, with zero BPF entry executions.
`*-qemu-command.json.gz`, `*-serial.log.gz`, `*-guest-output.tar.gz`,
compiler/code-generation logs, frozen loader/transport sources and compressed
IR/ELF/BTF/stack observations retain those identities and raw results.
`full-trace-work.tar.gz` preserves the first round's scratch tree;
`work.tar.gz` also includes the statistics retry. Scratch is retired only
after analysis and CSVs are pushed and the final archive is compared with it.

The measured scope leaves all-caller nonzero proof, independent admission,
compiled BPF execution, runtime division cost and any WK gain unresolved.
Arithmetic summarization with a correct mixed-width result is the candidate
compiler change; caller-conditioned verification is the demonstrated
contract boundary. No product change or verifier extension is made here.
