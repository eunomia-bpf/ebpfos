# File-reference release with its original local helper

One more witnessed function has a matched body comparison: **eight KVM boots,
240 passing workload windows and 3,144 retained samples**, with zero observer
recursion losses or argument-read failures. Native Linux boots separately.
Both repeat orders activate and restore the original compiled __file_ref_put.
Both forms use the same monotonic clock and checked TSC clocksource.
[Run counts](scale-summary.csv), [entries and checks](workload-checks.csv).

Each repeat has 30 common job/window/input classes. Native→compiled body
medians are **110→110 ns and 115→115 ns**. Matched sample counts are 785/786
and 786/786; unpaired samples remain retained without prices. All retained
calls in both forms have a non-NULL reference, count UINT64_MAX and result1:
the successful final-reference case. Pointer classes preserve only NULL state,
not reference contents, allocation history or cache state. These observed
spans include tracing and exclude the entry binding jump; rounded equality
does not establish zero ordinary overhead.
[Repeats](scale-function-repeats.csv), [matched inputs](scale-matched-classes-00.csv),
[retained results](sampled-results.csv).

The root grows **13→22 instructions / 50→78 bytes**. Both actual roots contain
one five-byte locked compare-and-exchange instruction. The compiled code adds
entry/frame setup, register moves and a comparison of the returned old value;
native code uses the instruction's condition flags. A backward jump only joins
the common return and is not a loop. No saved loop state, loop checks or native
boundary calls occur. Each root also contains a call to its local bad-count
helper, outside the retained samples' path. Static root size does not price
that helper's execution. [Every root copy](scale-code-counts.csv),
[actual atomic instructions](atomic-code.csv).

The helper grows 13→16 instructions / 49→67 bytes. Thus the complete graph,
excluding the loader, is **26→38 instructions / 99→145 bytes**. Its prepared IR
contains a NULL guard; the actual decoded helper has the source's two
conditional branches and no NULL test. An IR check-site count is not an
executed machine-check count. Neither the bad-count path nor failed atomic
comparisons are represented by these retained calls.
[Compiled bodies](generated-bodies.csv), [native helper](native-helper-code.csv).

All BusyBox, file, pipe, process and other workload windows pass, including
contents, lengths, offsets, child statuses and restoration. The observed
compiled arms record **1,584 entries**, equal to native. Probe-free
compiled/native ratios are 0.974→1.006 for BusyBox, 1.055→1.033 for files,
1.022→1.070 for pipes and 0.812→1.062 for process creation. Whole-command
variation and reversals cannot be attributed to the unresolved short-body
difference. This replaces one function and is not a completed compiled-OS
cost. [All windows](scale-workloads.csv), [ordinary ratios](scale-workload-ratios.csv),
[probe disturbance](scale-observer-cost.csv).

The source refresh uses the existing direct-call closure option to retain
the original local __file_ref_put_badval body. The preceding file-core study
omitted that body and stopped at its unavailable native symbol. All eight
selected roots compile; this one admits and prepares in a scoped admission
KVM. A separate four-boot pilot passes 40 windows and524 samples before the
main comparison. Neither admission nor pilot enters main totals.
[Source outcomes](source-outcomes.csv), [pilot](pilot-summary.csv).

The other seven selected roots expose unavailable callees. One finite wave
adds seven real C providers, with14/15 initial compilations and three complete
admissions including the file-reference control. The older linker's missing
source-closure option is retained as a host setup refusal. Rebuilding the
already existing linker and replaying the saved inputs clears six source-join
refusals. Original syscall bodies then reach later missing functions; other
remaining stops include pointer bounds and incomplete source interfaces.
The provider admissions are not new root prices or new witnessed scope names.
[All source attempts](source-outcomes.csv), [actual joins](provider-joins.csv).

Current coverage is **218/279 body comparisons, 222 sampled and228 active**;
220 have any matched span, including two suspended-only wall spans. Sixty-one
body prices remain missing:51 inactive, six active without completed samples
and four without nonsuspended common inputs. Main comparisons/diagnostics
total **196 KVM boots / 4,308 passing windows**. The original266-name tables
stay frozen. These are separate image/replacement profiles; RQ2 remains
incomplete. [Current coverage](../../../../../experiments/eval/overhead/scale-current-coverage.csv),
[remaining outcomes](../../../../../experiments/eval/overhead/scale-current-stops.csv).

Raw: `results/u-overhead-source-closure-20261019/{source,pilot,primary,provider-wave,provider-current}/`.
Commands, KVM output, actual consumed inputs, clock checks, entry/JIT exports,
samples and every source/provider refusal remain compressed. `derived-inputs.zip`
retains only the selected original/terminal IR and authority, plus the measured
entry's prepared artifacts. `orchestration-source.tar.gz` freezes the provider
orchestrator; `current-linker-source.tar.gz` freezes the existing linker and its
dependencies. The measured file-reference object predates that provider replay
and the subsequent opaque-source-interface repair; neither changes its bytes.
The borrowed frozen compiler source/binary remain in
`results/u-overhead-reg-not-init-20261019/compiler-source.tar.gz`.
`comparison-inputs.zip` freezes readers, decoded code and report inputs.
[Readback](readback.csv) replays all timing tables, code counts and joins.
LLVM18.1.3/BPF and inherited L1 Linux7.1.8 retain their actual verifier checks
and unchanged2,048-subprogram / one-million-instruction limits. No canonical
whole IR, BTF or image was copied and no whole-image batch ran. New compiler
or verifier rules for this price: **0**. Source annotations added: **0**.
WK acceptance of preceding generic compiler changes remains pending.
