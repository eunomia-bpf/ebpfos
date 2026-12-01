# Configured Kbuild component objects

RT adds Kconfig feature discovery to the existing C++ component reader,
`runtime.link.api.Components` and the one RT command. The reader uses GNU make
on declarations recovered from the canonical image's exact kernel commit,
`2d3e88d9fb7725029ffa85e56a6374b204d77a57`, and its saved `.config`. No kernel C
body, LLVM function body, verifier rule, entry binding or call path is changed.
This is host analysis: zero KVM runs, zero kernel links and zero new eBPF
admissions. BPF-object load/link/bind/update/unlink remain pending.

## Result

[Coverage](coverage.csv) records **190 Kconfig feature groups**, covering
**20,537 distinct source functions**. [Function kinds](function-kinds.csv)
separates 12,475 emitted definitions and 8,062 inline-only source identities;
their declared seeds span 629 distinct source objects. [Every feature](features.csv)
records its object, declaration, member and entry counts. The reader retains
the actual build object paths and defining Kbuild lines in the raw catalog.
The [command check](command.csv) confirms that `rt components list --kind kconfig`
and the library return the same 190 complete rows.

All **89 make evaluations** succeed, every represented compilation unit has a
source or generated-object match, and the final reader has zero unresolved
Kbuild records. `kconfig_features_complete=true` describes that fixed input's
reader accounting, not a proof for all kernel configurations or arbitrary make
programs. [Build results](build-evaluations.csv), [generated source](generated-units.csv)
and the empty [unmapped](unmapped-units.csv)/[unresolved](unresolved.csv) tables
retain these distinctions. A generated vDSO source is accepted only after the
selected Kbuild object witnesses its membership; the source file itself does
not exist in the Git archive.

The 369 operations-table instances (362 nonempty) and 57 syscall groups retain
every prior member, entry, import, binding and outside inline caller. They
cover the same 2,164 and 1,388 source functions respectively. There are still
972 compilation-unit groups. Their inline source identities now belong to
every compilation unit holding a copy: 890 member lists change, while the
union stays at all 34,170 source identities. Subsystem boundaries now follow
those compiled units rather than declaration-file directories: 114 groups
become 86 (29 removed, one added), again covering all 34,170 functions. The
[change table](component-changes.csv) and [removed groups](removed-groups.csv)
state these intentional changes. No header-named object group existed in the
prior canonical catalog; the header fallback was exposed by a compiler control.

Every catalog component remains explicitly non-replaceable. Owned types,
complete final-ELF inline/entry coverage, boundary refinement using call
frequency, component BPF objects and their activation checks remain pending.
Grouping grants no write authority. No source-name count is presented as an
actual relinkable count, admission or Linux-body execution.

## Generic rules and the observed correction

GNU make evaluates conditions, variables and includes in a scratch inventory.
The C++ reader adds bookkeeping variables alongside Kconfig assignments in the
same conditional context; original source/build files remain untouched.
Feature-selected objects, composite objects and directory selections become
seeds. A failure in one directory does not discard other directories' groups.
A generated source needs a selected object declaration, not merely a matching
directory. Included conditional object lists remain explicit unresolved cases
when attribution is unavailable; compiler flags are classified using their
resolved relationship to selected objects, without creating component seeds.

The [staged accounting](accounting-stages.csv) preserves the initial unmapped
source, broad included-file diagnostics and the final correction. Initial
recursive expansion misread a selector variable as a nested composite. A
focused diagnostic found two records for one false cycle (object and feature
views) in `fs/ramfs`. Linux's `scripts/Makefile.build` uses `real-search`: selected
`obj-y`/`obj-m` composites expand **once**, using the active suffixes; their parts
are primitive, as are library objects. The corrected rule is generic and has
no ramfs case. Across the whole image it adds one covered source function and
loses none ([gain](composite-gain.csv)), clearing the accounting failure. The
[lesson](../../../lessons/kbuild-object-expansion.md) records the trap.

## Controls and scope

[Controls](controls.csv) records **68 host tests and seven subtests passing**,
with zero skips. These include actual optimized C/LLVM inline copies in two
compilation units, GNU make conditional assignments and composite selection,
a self-naming selector, generated and undeclared sources, failed-directory
isolation, an unresolved included object list, an included compiler-flag list,
and existing link-unit, named-cohort and object-admission controls. The
independent graph oracle still checks 2,000 generated graphs. The tests use
pytest with the current link-unit and native-version readers built into this
workstream's scratch directory.

[Frozen names](frozen-names.csv) retains every one of the old 3,707 and latest
1,997 names. Stock LLVM symbol names and the new catalog match on each list,
with zero losses; all 20,965 emitted definition names also equal the previous
catalog. These are name-preservation controls, not live binding/admission
replays. No actual binding gain is claimed.

[Config](config.json) records the reproduction command, Clang/LLVM 18.1.3, GNU
Make 4.3 and final host duration (74.72 seconds, including the reader build,
analysis and catalog output). That is host discovery time, not runtime link or
call cost. [Inputs](inputs.csv) preserves hashes for the IR, frozen lists,
config, product sources and evaluated build files. Reusable inputs are under
`/workspaces/canonical/rt-component-build-20261027/` and the original canonical
image directory. The frozen source archive is 1.8 GB; it is an input snapshot,
without a Git branch or worktree. Scratch stays under `/var/tmp/ebpfos-rt-components`.
Recorded whole-image starts have at least 20 GB available, above the 6 GB rule.

Raw evidence is `results/rt-component-kbuild-20261027-01/` (untracked): `initial/`,
`before-included-flags/`, `before-one-level/` and `final/` retain the catalogs;
`composite-diagnose.json` retains the false-cycle diagnosis; the matching make
and source archives retain the actual inputs and make stdout/stderr. The
final log, memory, symbol, frozen-loss, CLI and pytest records remain there.
A test invocation that omitted the shared fixture environment produced 37
setup errors with 31 tests/seven subtests passing; its raw log is retained.
The corrected standard setup passed 68 tests. A later standard setup was
interrupted while rebuilding unrelated helpers; only that owned process tree
was stopped. The final focused pytest run uses separate workstream outputs and passes
all 68 tests/seven subtests. No missing fixture, interrupted setup, initial C++17
warning or accounting diagnostic is labelled a verifier rejection. All raw
output is retained after push.

To reproduce, use the command in config.json, or call
`Components.discover(ir, work=..., kbuild_source=..., kbuild_config=...)`.
Inspection is `python3 tools/rt.py components list --catalog CATALOG.json.gz
--kind kconfig`. Component load and activation are not implemented by this step.
