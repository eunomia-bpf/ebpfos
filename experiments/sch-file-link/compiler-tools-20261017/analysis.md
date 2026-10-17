# Scheduler compiler handoff repair

**Linked in place remains239/827; this step adds0 links and0 KVM loads.**
Core92/331, fair27/87, rt5/42 and deadline17/76 remain unchanged;
[all23 file ratios](files.csv) retain the actual RT publication. The preceding
[constant-table rule](../table-prebind-20261017/analysis.md) still has six
admitted named bodies, one admitted complete program and zero new links.

WK221501 reports812/827 compiled. Its actual `sched_balance_rq` emission
command still selects `llc-18`, and that missing provider directly stops35
callers. [Retained direct-blocker row](wk-direct-blocker.csv). This does not
test SCH's already committed C++ stack-layout backend. A second concrete
orchestration bug prevents an explicit backend handoff: compiler snapshot
restoration iterates only the old artifact names, silently dropping a
requested artifact that was introduced later. A subsequent single-pass request
also indexes the missing old name and would raise a KeyError.

The generic repair restores the union of saved and explicitly requested tool
names. Saved artifacts still restore byte-for-byte unless explicitly replaced;
the saved pass list stays unchanged. The single-pass request records an absent
old tool as JSON null rather than inventing its hash. Existing command and
preparation caches already key the selected emitter and its actual bytes;
their25 controls pass. This is Python compiler orchestration; the emitted
program transformation remains the existing C++ LLVM implementation.

The paired host check explicitly requests the actual retained `bpf-codegen`
against a small old-style bundle. Before the repair, the request disappears,
`codegen_binary()` chooses actual `/usr/bin/llc-18`, and the retained lowered
`sched_balance_rq` fails emission. Afterward it selects the requested backend,
emits the function, and its maximum frame-pointer displacement is488 bytes
under the unchanged512-byte limit. The complete output ELF is byte-for-byte
equal to the already published SCH09 object. [Exact selected tools, hashes and
outcomes](restoration.csv), [input identities](inputs.csv).

This uses the exact previously lowered SCH09 source, including its earlier
stack-record/SROA transformation; it is not a new compilation of WK221501's
changed source. The small restoration fixture borrows a retained older driver
that is never executed, records its own hash, and does not claim equality with
WK221501's different driver. Two new restoration tests,25 preparation-cache
tests and nine pipeline tests pass. [All36 controls](controls.csv).

WK must explicitly adopt both the current pass recipe, including stack-record
lowering, and the new code generator in its next coherent compiler run. This
repair ensures that an explicitly requested new tool actually arrives; it
does not silently change an old pass recipe or establish35 admission gains.
The real `sched_balance_rq` still needs verification of its pointer/write
obligations. No whole-image batch, guest execution, activation or timing was
run for this handoff check.

The alternative reviewed in this step was14 pointer-return globals. Their
[actual retained failures](pointer-return-review.csv) remain classified by
the real WK return kind and instruction. The design permits a private helper
to be checked with its caller, but RT's existing entry preparation also refuses
native pointer results. Changing visibility alone therefore cannot supply an
in-place ABI, and is not implemented or credited. P/V/RT retain the return
interface obligation and the actual caller-context checks.

Raw commands, output, the actual historical WK emission command, paired
orchestration sources, the exact backend and lowered source live under
`results/sch-compiler-tools-20261017-13/`. Initial host-harness assertions
stopped on a wrongly equated driver identity and a decimal-only parser of
hexadecimal objdump offsets; both corrections are explicitly described in the
raw record and receive no separate result credit. [Counts](counts.csv) and
[input archive](archives.csv) retain the small extracts. Owned scratch is
pending post-push retirement; prior raw KVM evidence/providers stay available.

WK can consume the [retained backend artifact](handoff.csv) directly after scratch retirement; it is the exact emitter used in the paired host check. This is an artifact handoff, not an instruction to run another whole-image batch from SCH.

After evidence commit `7352252e0` reached origin/main, a second full archive CRC and byte comparison of all16 scratch files passed. Removed only `.build/sch-compiler-tools-20261017-13`: 7,901,184 allocated file bytes; 0 SCH build trees remain. Raw output, exact source/tool inputs and the stable backend remain. [Retirement extract](retirement.csv).
