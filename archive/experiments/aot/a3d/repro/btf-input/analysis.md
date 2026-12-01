# Native BTF packaging with retained frontend inputs

The seventh ordinary rebuild stopped during Native linking, before Source began.
Its `results/repro-rung1/native.log` reports successful pahole encoding and storage
normalization, a warning about `cpuidle_play_dead`, then Clang's
`error: unknown argument: '-.i'`. This is a compiler-driver input-name fault while
packaging the BTF object; neither the earlier warning nor pahole caused that exit.

The exact failing command originates in the existing kernel
`scripts/gen-btf.sh::gen_btf_o`. It compiles an empty translation unit from standard
input into the relative leading-dot name `.tmp_vmlinux1.btf.o`. This rebuild keeps
original Native optimizer inputs using `-save-temps=obj` and optimization remarks
in ordinary KCFLAGS. With those actual flags, Clang18 generates an intermediate
name `-.i` for this stdin/leading-dot-output combination and then interprets it as
an invalid option. An absolute output pathname succeeds with the same flags;
stdin alone is not sufficient to trigger the failure.

Kernel commit `edebd4e75c37bab551a9db96260934c315471a73` changes only that existing
empty-C compilation's input from `echo "" | ... -` to `... /dev/null`. It keeps
all compiler flags, original-input capture, pahole features, storage normalization,
BTF ID resolution, section flags and final object construction. No BTF disable,
new wrapper, compatibility flag or runtime operation is introduced. It applies
to every invocation of this ordinary BTF packaging step. The recorded kernel
branch `ebpfos/v7.1.8` was retained and pushed before the parent updates its gitlink.

## Real-command validation

The input is the actual failed rebuild's88MB
`/workspaces/repro-inputs/build/.tmp_vmlinux1`, copied to the workstream's owned validation
directory. Kbuild's actual expanded variables were obtained from the same
configured build and Native KCFLAGS using a transient Makefile evaluation target;
its argv and selected variables are archived. The replay uses the rebuild's own
`pahole/build/pahole`, existing `resolve_btfids`, Native frontend/type capture and
LLVM tools. No original build output was modified and no full rebuild was started.
Available memory was15GiB before this sequential replay.

The entire original `gen-btf.sh`, not an isolated empty-input toy, was run on one
copy; the candidate script was run on an identical copy. `KBUILD_VERBOSE=1`
records the expanded commands. The original exits1 at precisely `-.i`. The
candidate exits0 after the same encoding and normalization, creates the BTF ELF
object, adds the `.BTF` section, strips other sections and sets `ET_REL`.
Both record the same storage-normalization summary and the same unresolved-symbol
warning. The resulting `.BTF` has flags `A` without write or execute permissions;
its ELF contains only the null, string-table and BTF section headers.

| Actual failed-image BTF replay | Exit | BTF object |
| --- | --- | --- |
| Existing stdin input | 1 | Absent; Clang rejects `-.i` |
| Empty `/dev/null` input | 0 | Present; allocated, read-only `.BTF`, `ET_REL` |

Raw evidence is in `results/repro-rung1/btf-command-repair`: before/after verbose
logs, `results.json`, `after-sections.txt`, selected Kbuild environment and the
archived disposable replay recipe. The original input and successful BTF object
remain under `/workspaces/repro-inputs/btf-command-repair` for inspection.
The candidate replay script and the committed kernel script have identical bytes.
No extra permanent command or test wrapper was added.

This proves the failed real BTF command now completes with the retained Native
capture flags. It does not establish a successful whole Native rebuild, boot,
Source completion or rung A/B verdict. Those remain the parent's ordinary-command
retry. The parent owns the precise gitlink update to this pushed kernel commit.
