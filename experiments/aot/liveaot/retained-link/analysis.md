# Reuse the retained Kbuild link graph

Question: can the existing AOT link reuse the captured Native2 machine input
after unused frontend archives are cleaned, while preserving its actual
initcall ordering and the ordinary Kbuild link?

The same repaired rung-1 Native2 cohort and completed full source-export
manifest are used. The prepared Kbuild tree retains the 15,253-byte
`.tmp_initcalls.lds` and its producer record. Its `vmlinux.a` is absent; the
captured `native.o` remains the source of the AOT substitution. There is no
new native capture, source variant, kernel configuration change or fabricated
archive/script.

The original attempt fails before linking: the recursive
`scripts/Makefile.vmlinux_o` tries to regenerate `.tmp_initcalls.lds` from the
missing archive. GNU make omits `-o` options from inherited `MAKEFLAGS`, so
marking native inputs old only at the top level does not preserve that graph
inside Kbuild's next recursive make.

The existing build module now discovers retained linker-script inputs from
the same saved linker command that already supplies archive/object inputs.
It passes those existing old-input options explicitly through Kbuild's
recursive `MAKE` command. There is no second list of initcall scripts and no
new build pipeline. The existing GNU-make host control is extended rather
than adding a pytest item.

| Actual check | Result |
|---|---|
| Original complete Native2 AOT build | Fails before LD because `vmlinux.a` is needed by `.tmp_initcalls.lds` |
| Focused real recursive GNU-make host control | Passes with archive absent; nonempty ordering bytes and retained native input survive |
| Complete Native2 AOT retry | Runs LD `vmlinux.o`, kallsyms, BTF, final ELF link, BTF IDs and sort; then stops on a separately missing required decompressor archive |

The actual retry preserves the original initcall script byte-for-byte. Its
main ELF is produced; this is not a successful B-function or KVM boot. The
next actual failure is `arch/x86/boot/startup/lib.a`, which is a real input to
the decompressor. Unlike the unused native frontend archive, it must be
rebuilt through its existing Kbuild producer, not merely marked old. Its
saved producer contains only assembly `la57toggle.o`; startup C `.pi` inputs
belong to a separate producer. At the first publication that recovery was pending; its completed follow-up
is recorded below.

Focused host output: `host-final.log` (one item, 0.94 seconds). Actual full-ELF
progress and subsequent failure are retained in
`actual-elf-link-boot-library-failure.log`, with original ordering bytes and
saved owned patches under the raw directory. The original before-LD failure
is retained in `link-01-minimal/0-previous-000/0.log`.

No AOT boot, publication, restoration, per-scope behavior or live-replaceable
count is claimed by this host dependency repair.

## Required boot archive and actual boot completion

The existing decompressor link record supplies its real `.a` prerequisites.
The build module now asks Kbuild to build any of those actual missing archive
targets before suppressing the unused native frontend graph. No archive name
is copied into a second catalog, and no missing input is faked or merely
marked old. The existing host control uses a real archive made by `ar` at a
different recorded path, so it checks discovery rather than a startup-name
special case (one item, 0.87 seconds).

The actual complete-cohort retry uses Kbuild to assemble `la57toggle.o` and
archive `arch/x86/boot/startup/lib.a`, then performs the retained native link,
BTF/kallsyms processing and ordinary boot-image compression. It does not
recapture the native kernel under the old Native2 identity. The original
15,253-byte initcall script remains byte-for-byte unchanged.

The complete `test_rung_aot_boot_matches_native` invocation ends with rc 0.
Its separate KVM receipts identify Native #2 and the newly built AOT #4.
Both arms have launch rc 0, and BusyBox plus virtio-console/block workloads
have rc 0. Workload stdout matches byte-for-byte, both stderr streams are
empty, and captured console bytes match. `comparison.csv` marks all three
comparisons true: BusyBox, virtio and the independent console stream.

Exact evidence is under
`results/live-aot-rung1-repaired/boot-01-minimal/`: `config.json`,
`comparison.csv`, both per-arm `version.gz`, `launch.rc.gz`, workload
`*.rc.gz`/`*.stdout.gz`/`*.stderr.gz`, and
`00-{native,aot}-chardev-rungconsole.bytes`. The terminal function receipt is
`results/live-aot-rung1-repaired/boot-archive-link-status.json`; the focused
read of actual receipts and preserved ordering is retained as
`retained-link-control/actual-boot-validation.json`.

Conclusion: the complete retained rung-1 cohort now links and boots through
the existing production AOT path, with matching configured native workloads.
This closes the two observed host dependency faults. Entry publication,
rollback, per-scope behavior, rung-2 acceptance and live-replaceable counts
remain separate work; this is not their acceptance evidence.
