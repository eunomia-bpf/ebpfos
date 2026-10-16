# Refusal and code restoration with the integrated policy

Eight successful KVM guests complete432 fixed jobs,1,400 static resource
cases and224 threaded cases with zero reported failures. All3,278 active and
restored entry-byte snapshots match. One initial setup refusal is retained
separately and receives no execution credit. Six stale-image live refusals
and six scalar-memory live refusals retain valid entries and data/fork/COW
results; each group records2,424,012 after-window calls,4,848,024 combined.
The six scalar-memory attempts all return EACCES(-13); stale-image attempts
return EINVAL(-22). Cold refusals and each raw reason remain separate.

The original/revised memory objects process137/254 verifier instructions with
the unchanged1,000,000 instruction limit; root JIT extents are380/457bytes.
Root extents exclude outlined callees and do not establish faster predicates.

Raw: `results/ev-eval-20261016-13/`. All unsuccessful attempts are retained.
The initial candidate load refuses on an old-image BTF identifier before
publication. Early successful compiled guests also refuse the old faulty
object for this image-reference reason; those refusals are not evidence that
the verifier reached its invalid scalar memory access.

The final safety-fixed guest instead uses the same real faulty body relocated
through the existing C++ image/field tools. It must fail for invalid scalar
memory access while each valid version of the272-function cohort is active.
Three attempts per version check unchanged entry bytes/state, successful data
and fork/COW work, and positive calls to the retained memory body afterward.
The ordinary and counted guests also test invalid generic memory code, an
invalid compiled-function ID, stale updates and native-code restoration.

[All guests](integration-completions.csv), [checks](integration-checks.csv),
[memory admissions](integration-admissions.csv), [each active refusal and reason](integration-refusals.csv).
Refusal reasons stay separate; a negative load result alone is insufficient
to claim a scalar-memory rejection. Full raw verifier diagnostics and entry
snapshots remain under the cited raw directory.

These are bounded refusal and code-restoration observations. This experiment
does not undo state or repeat the earlier lifecycle test: retained fragmentation
and later ENOMEM survived code rollback in both EV12 repetitions. General state
recovery, stack drain, lifetime equivalence and layout migration remain open.
The inherited2,048-subprogram cap remains, versus upstream256; the million-
instruction limit and verifier semantics are unchanged. This is partial native
Linux with selected compiled replacements, not a fully compiled kernel.
