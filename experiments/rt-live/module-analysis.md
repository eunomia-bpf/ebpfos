# Whole scheduler source linking, October 16

**Whole-module functions active together: 0/827.** All 827 original scheduler
bodies now enter one LLVM source unit, with four generated support bodies and
624 owned data objects. This is source linking, not an executable or admitted
module. The earlier [135-entry group](cohort-analysis.md) remains the last
executed partial scheduler set; 22 functions were observed there. No new guest,
activation, function differential or timing study ran in this step.

Raw evidence is `results/rt-whole-scheduler-link-20261016-01/`. The adjacent
[counts](../../archive/experiments/rt-live/module-data/counts.csv), [originals](../../archive/experiments/rt-live/module-data/originals.csv),
[entry requirements](../../archive/experiments/rt-live/module-data/entry-requirements.csv),
[owned data](../../archive/experiments/rt-live/module-data/owned-data.csv), [commands](../../archive/experiments/rt-live/module-data/commands.csv),
[stages](../../archive/experiments/rt-live/module-data/stages.csv), [inputs](../../archive/experiments/rt-live/module-data/identity.csv) and
[controls](../../archive/experiments/rt-live/module-data/controls.csv) preserve the result. This is a focused
`kernel/sched` build, not a whole-image compilation batch.

`tools/componentizer/component_link/module_scope.cpp` reads the complete
827-member selection from `experiments/wk-module-cut/large-members.csv` and
retains every original, including local trace and initialization functions.
It retains the four source units' data and generated support definitions.
Outside executable bodies become declarations. Ordinary DCE removes unrelated
storage; surviving storage keeps its original linkage. An initial implementation
also retained 8,235 unrelated image registration roots from LLVM's used lists.
The corrected implementation filters those retention lists to the module while
preserving actual references and all module bodies/data.

Entry discovery uses the original canonical caller graph separately from the
prepared source, whose outside function bodies were already removed. It finds
503 functions with outside direct callers, address escapes or table references.
This includes `schedule`, `sched_tick`, wakeup paths and the five `sched_class`
tables without naming them in the implementation. These are requirements for
future entry binding, not 503 established live entry contracts or patch sites.
The caller graph contributes references only; its executable bodies are not
imported into the module.

`module_build.py` drives the frozen WK compiler from
`wk-sched-compiler-refresh-20261016T000746Z`, using its matching registered native
ELF/BTF and the normal pass order. It generates one outside boundary from the
full matching-image candidate catalog, excluding all 827 originals and four
support functions together. The boundary stage reports 242 native entries,
1,383 native calls and zero imported native bodies. Every successful compiler
stage is followed by a definition check for all 827 originals; no inside
scheduler body silently becomes a native declaration or disappears.

Source linking, native-boundary lowering, idiom lowering and assembly lowering
succeed. U's real-global/per-CPU path is enabled. It then refuses **328 live
allocations without real kernel storage**, returning SIGABRT/-6 with
`live Linux allocation lacks real kernel storage`. The complete
[storage refusals](../../archive/experiments/rt-live/module-data/unbound-storage.csv) include `next_early_pgt`,
`gdt_page`, `init_struct_pid`, tracepoint strings/tables and captured runtime
storage. This is the actual compiler stop, before final optimization, ABI
lowering, code generation or verifier admission. Unlowered assembly and retained
initializers can conservatively keep dependencies alive; 328 records do not
establish 328 independent missing implementation fixes. Private maps, native
inside-body substitution and weaker storage checks are not used.

Two setup mistakes are retained in the raw diagnostics and corrected in the
final command: forcing the BPF triple before native inline-template restoration
caused a target mismatch, and the smaller image-preparation native list omitted
parts of the runtime boundary. The final run uses the normal stage targets and
the full candidate definition. Earlier preliminary dependency counts from those
commands are not final missing-import verdicts.

The earlier `wk-sched-compiler-refresh-20261015T225224Z/sched` archive had 282
retained final inputs, 380 compiled inputs missing and 165 functions not compiled.
`module_recover.py` reads that run's existing offline compiler receipts and
recovers **380**, producing a separate archive with **662 retained, zero missing
compiled inputs and 165 not compiled**. It preserves every manifest row and
own-body verdict; it does not alter the source archive or gain admissions.
[Recovered input receipts](../../archive/experiments/rt-live/module-data/recovered-inputs.csv) retain the cohort.
The initial zero-recovery diagnostic compared load-prepared object hashes with
pre-link terminal hashes. The corrected lookup uses the actual same-run terminal
input identity and final typed-IR blob; divergent final units remain ambiguous.
Recovery performs no compilation, Linux execution or runtime code caching.

The source-scope controls compile a real two-source native fixture, preserve
its owned state and callback table, remove unrelated bodies/registration roots,
recover external callers from a separate graph, and reject a missing original
without output. All 768 host return pairs match. Recovery controls retain a
rejected final body, leave ambiguous and uncompiled inputs explicit, and verify
that the source archive is unchanged. These are host compiler/archive controls,
not Linux scheduler differentials.

The prior RT image also needs an explicit qualification: its actual
`add_subprog` machine code compares against 2,048, from an earlier kernel budget
change; the upstream parent uses 256. The [limit extract](../../archive/experiments/rt-live/module-data/limits.csv)
records the actual instruction. Previous 156-global object runs are historical
executions on that image, not a fresh upstream-budget replay. This source unit's
831 definitions alone do not determine its final post-inlining BPF subprogram
count. No budget is raised here; whole-module verification under the required
unchanged limits remains unresolved.

The existing entry framework resolves a verified JIT address at switch time
and patches a direct jump; ordinary calls do not invoke a BPF runner or lookup.
Cold ownership metadata still retains loaded program lifetimes. That mechanism
does not yet constitute this whole scheduler linked and switched as an ordinary
native module. Real global storage, final ABI/call closure and verification,
all-CPU publication/old-frame quiescence and set-wide rollback must still be
completed for this unit. The old partial group's rendezvous and binding rollback
do not prove those stronger scheduler-wide properties or undo source effects.

Rebuild the source selector with LLVM 18:

```sh
clang++-18 tools/componentizer/component_link/module_scope.cpp -o module-scope \
  $(llvm-config-18 --cxxflags --ldflags --system-libs --libs core irreader bitwriter ipo transformutils)
python3 tools/componentizer/component_link/test_module_scope.py --tool ./module-scope --out scope-controls
python3 experiments/rt-live/test_module_recover.py
```

The exact real compiler arguments are in `whole-catalog-command.json.gz` and
`whole-catalog/commands.json.gz` under the raw run; the successful stage commands
and failing storage command also survive in the committed commands CSV. Keep
the matching source, compiler, catalog and BTF together when resuming the build.

Code review of the actual storage pass separates the
[328 terminal storage rows](../../archive/experiments/rt-live/module-data/storage-causes.csv): 285 have a missing
or ambiguous image VAR, 37 have no persistent allocation, three are not handled
by the ordinary binding loop, and one each fails flexible-access, source-layout
and runtime-capture checks. These rows still include conservatively live data.
The pass sets opaque liveness for nonempty unrecognized inline assembly; the
module has no file-level assembly, but retains two source locked pointer
compare/exchanges in `wake_q_add`/`wake_q_add_safe` and four generated protected
callbr sequences in scheduler syscalls. Their [six exact IR sites](../../archive/experiments/rt-live/module-data/assembly-sites.csv)
are distinct from the 948 existing bound KOperation sites. The MC inventory
decodes 1,014 of 1,018 other inline sites (including empty barriers); its four
constraint refusals are generated protected calls, not four new source
instruction failures. The initial inventory invocation omitted its required
report environment variable and refused; the corrected read-only invocation
and both logs remain under the raw run. No assembly, storage or verifier check
is weakened to make deadness assumptions here.

The build CLI now returns a failure exit status whenever compilation stops;
the first command had reported the failed stage in JSON but exited zero.
A real source-scope failure control checks that a missing original produces
exit1, a recorded source-link stop and no module object. The compile-status
exit is independent of the later, still-unimplemented admission/activation.

After publication of `377ada2df`, [retirement records](../../archive/experiments/rt-live/module-data/retired.csv)
record removal of 13 outputs/436,107,050 bytes: the recovered archive and
superseded selector/incorrect-boundary intermediates. The final complete source,
boundary, idiom and assembly IR remain in the second RT build root for the
active U/P handoff; the older root retains borrowed native-provider inputs.
