# X4: native scalar output arguments

## Question and setup

Can a generic context rule recover normal verification for scalar output
arguments in the largest ranked context family, without changing Linux bodies
or adding a run-time check?

WK W6 ranks `program_context` fourth, with the compiler/storage classes ahead
owned elsewhere. U's merged alignment rule already repairs the older byte-load
errors. Fresh compilation exposes missing pointer views and global argument
contracts. This comparison covers 163 ranked entry components: all 115 with
scalar native argument prototypes, plus 48 additional candidates from a full
source-access inventory. It is a conservative class selection, not the entire
W6 context population.

The complete selection was freshly compiled from
`/workspaces/wk-inputs/w2-context/linked-ir.bc`. The retained extractor, lowerer,
storage pass, driver and packager use the shared production path. Code generation
uses LLVM 18.1.3 and the patched upstream BPF target; fixtures use Clang 18's BPF
target. The actual catalog, recipe and objects remain under
`/workspaces/verify3-inputs/context-current`.

The matched KVM images use kernel source
`765d0570f91dbc992406fa83b8534f383e6f3583` with the previously tested scalar-global
patch from `d6909cfacfadae20f46f7c024616fcd311a2eda3`. The candidate adds only
VERIFY3's scalar-context rule, published as
`31a8213c358bbac00feddd47e5cad79f17a52904`. Both use the retained full-LTO
configuration and the single kernel build directory in
`/workspaces/verify3-inputs`. These are not builds of the moving combined kernel
HEAD. Class guests have 4 GiB; fixture guests have 2 GiB. Native BTF targets are
resolved by name in each guest, preserving the earlier BTF-ID-drift repair.

## Rule and safety argument

The compiler identifies a complete scalar output whose full-width original
store or atomic read/modify/write occurs on every returning path. Its complete
use graph must stay inside that scalar object, without NULL tests or escapes.
Reads, partial or conditional writes, checked callee requirements, variable
arguments and aggregate argument forms supply no such source fact.

The generated load-only entry describes that original argument as
`ctx:scalar_rw:OFFSET:BYTES`. The upstream verifier requires an administrator's
source component, native entry or replacement loading, a full context word and
an actual native integer/enum pointee of exactly that size. Const, type tags,
nullable native arguments, arrays, records and nested pointers gain no view.
The resulting register carries only that scalar's bounded memory region.

This uses source invariant **B**: the original call supplies a live writable
scalar object. The source store identifies that precondition; it is not a proof
of pointer lifetime. The compiler and source-invariant annotations remain
trusted interfaces. Ordinary bounds and pointer rules remain enforced.

The same formal receives the checked `arg:nonnull` requirement for independent
global verification. Every BPF caller must still prove its actual argument.
Generated requirements retain their origin, preserve original contracts and
add no LLVM non-NULL fact. Source instruction counts stay unchanged. Neither
the verifier rule nor compiler emission adds a source call-path instruction or
run-time check. The scope parser attributes B to the original native entry.

## Results

| Matched 163-entry class | Verified | Trusted | Native |
|---|---:|---:|---:|
| Before | 0 | 163 | 0 |
| After | 1 | 162 | 0 |

**One distinct ranked entry function moves from trusted to verified:**
`fpu_thread_struct_whitelist`. Its original global body is independently
admitted, and the complete normal component load succeeds. The actual scope
record is B. There is no loss among these measured entries.
[functions.csv](functions.csv) retains every verdict; [runs.csv](runs.csv)
retains timings and superseded diagnostics.

| Final paired KVM controls | Before | After |
|---|---|---|
| Four scalar widths and a checked global caller | All reject | All verify and execute; observed value 18 |
| Matching native replacement export | Rejects | Verifies and loads |
| Sixteen unsafe controls | All reject | All reject |

Unsafe cases include missing/wrong facts, excess bounds, const/user/nullable
qualifiers, records and pointer fields, partial context reads, other attach
forms, ordinary programs, and actual NULL or short global callers. Accepted
programs report the verified tier with nonzero verified-instruction counts.
Unsafe controls never execute. [controls.csv](controls.csv) keeps the complete
paired results.

The final complete `make test` passes: 1785 host cases, 29 skips;
361 compiler passes and 198 unsupported cases. The full run also
checks the corrected launcher fixture and source-memory deferral described
in [config.json](config.json).

## Limits and conclusion

This is one new entry-function admission under B, not a new whole-image
weakest-copy count or an unconditional proof. Other copies keep their measured
tiers; WK owns the next full census. The Linux function was loaded, not called
or switched. Fixture execution is no Linux-function equivalence or performance
claim, and finite controls are not a formal proof of the generic rule.

Earlier candidates covered tracing only, omitted the independent global's
non-NULL requirement, or used a replacement fixture without its matching
export. Their zero gains and cold rejection remain visible. Earlier full suites
also encountered shared source integration issues, low-memory guards and a
stale launcher test. The scanner now waits for the existing memory minimum
rather than reporting a source failure. No OOM cause is claimed. All failed and
stopped raw runs remain under `results/verify3-context-current/`.

The scalar-output rule is accepted by this measured gain. The context family
remains open. Its newest completed records rank pointer arguments first;
[failure-ranking.csv](failure-ranking.csv) records 117 such entries, followed by
44 prototype failures and one native-call permission failure owned by VERIFY2.
