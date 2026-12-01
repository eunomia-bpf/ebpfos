# Keep the existing field-metadata source alias on its moved implementation

After Native and matching-image feature capture passed, the ordinary rung1
command failed in `run.build_all` while asking Clang for field-tool dependencies.
The exact production `-MM` replay reports the source pathname missing. It is a
tracked symlink, `tools/componentizer/idioms/effect_field_writes.cpp`, whose old
target `../effects/field_writes.cpp` no longer exists.

Commit `e86f963212` moved the implementation to the existing canonical
`idioms/effect_field_writes.cpp` and updated its standalone builder. It did not
retire metadata emission. Active whole-image metadata consumers and two existing
C++ test includes still use field-tool/the alias. Removing those consumers would
have deleted live behavior rather than repaired the relocation.

The only implementation change retargets this existing symlink to its sibling
`effect_field_writes.cpp`. Every existing alias consumer now reaches the same
canonical implementation; no implementation, checker, wrapper, alias entity,
function filter or command is added. Foreign dirty `run.py` changes remain
untouched. Independent read-only review confirmed the rename, relative include
updates and active consumers, with no further cleanup justified by this fault.

## Real bootstrap validation

The exact failed production dependency invocation changes from exit1 to exit0
with the same compiler, LLVM flags and Native libbpf SDK. Then the existing
`run.build_all` producer completed successfully against the actual current
`/workspaces/repro-inputs/compiler`, Native SDK and content cache, including its
final linker. It used the ordinary rung import path, KERNEL_BUILD, LLVM cache
context and eight workers. Available memory was26GiB before this validation.
No second full rung was started for this focused build proof.

The first diagnostic-only inline fixture omitted the normal rung import-path
setup and failed before invoking the producer; its ModuleNotFoundError log is
retained. Correcting that fixture did not change product code. The production
failure was the stale source symlink, not the fixture's import setup.

Raw compiler invocations, before/after dependency output and full producer
completion are retained under `results/repro-rung1/compiler-dependency-failure`.
This proves actual tool bootstrap from its real sources, beyond checking that
a symlink exists. It does not establish completed Source or A/B. Native/feature
outputs and valid incremental inputs remain; the ordinary command continues
through its existing path without borrowing another workstream's inputs or relying on
a stale success receipt.
