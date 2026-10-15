# Native object requirements survive earlier calls

| Rule / scheduler class | Size | Advanced | Newly admitted | Lost admissions | Differential |
|---|---:|---:|---:|---:|---|
| Refine inferred readers to checked native-object inputs | 5 | 1 | 1 | 0 | 4,096 interface matches |

[Every function](NATIVE-OBJECT-DEMAND-20261015.csv): all five WK093420 ownership
failures plus three admitted controls,16 paired KVM loads. `__cond_resched_lock`
admits. Two rwlock bodies instead hit **earlier caller refusals**:
`tasklist_lock` carries TYPEDEF59539 (`rwlock_t`), while their formal requires
STRUCT59538 (`rwlock`). They receive no advancement credit. The two
`task_rq_unlock` variants retain their prior stops. Next: U’s canonical
storage type IDs and the remaining task-object input requirement.

A mandatory object access on every normally returning source path can follow
an earlier call. This demands an object, never proves non-NULL. Later native
binding/layout recovery may refine only a compiler-marked inferred read
interface; explicit source tags and writable-buffer roles remain protected.
Every caller, field, native prototype and lifetime obligation stays checked.
83 host controls pass each ordinary/early pipeline, including retained inferred
interfaces and explicit source counterexamples. All eight source bodies and
all executable ELF sections compare equal between arms.

[Per-function costs](NATIVE-OBJECT-DEMAND-20261015-costs.csv): **zero additional
NULL checks or BPF slots**. Existing root checks range1–3; diagnostic caller
checks are separate. Runtime cycles are unmeasured.
[Counts and scope](NATIVE-OBJECT-DEMAND-20261015-counts.csv).

The class-interface differential seeds the compiler’s retained *untrusted*
read marker on a matching-image task description, then checks refinement
through a scalar prefix, a source NULL check/read and conditional real native
`ptrace_may_access`. The compiled call matches a direct-native-call program
for4,096 observations/eight modes. Baseline inference and private-map callers
reject; a wrong-type symbol refuses at libbpf opening. Source guards make
inserted checks zero. This is a prepared-interface test, **not execution of
an original scheduler function through its existing caller**.

Raw `results/v-typed-load-origins-20261015/`: exact WK inputs, paired source
authority/verdicts, compressed KVM output and checked build archive. Both arms
borrow ELF988f12e4169d /bootc431e6a202d5; baseline binaries are81802fe06’s
retained candidates, with common tools/limits. Failed setup, terminal-trap
TEST_RUN refusal and a non-discriminating differential variant are retained
without credit. No kernel, storage, per-CPU or KOperation change.
WK acceptance and common in-place execution remain pending.
