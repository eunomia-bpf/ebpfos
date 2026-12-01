# Compiled inspection of execution holders before publication

`runtime/link/compiled/drain.c` is a cold runtime operation, compiled through the
project's LLVM passes and admitted together with the unchanged Linux min/max
closure. It inspects one execution record per bounded step. An executing
segment, saved return or pending entry for the retiring code version blocks
completion, whether its record belongs to a CPU, task, hard IRQ, softirq,
NMI or device context. An idle CPU record does not replace inspection of its
suspended tasks. There is no fixed inventory capacity or work on ordinary
component calls.

The complete record count and inventory generation come from the producer.
Finishing an unexamined suffix returns `-EAGAIN` and leaves it examinable.
Changed inventory generations return `-ESTALE`; unsupported holder/context
descriptions refuse rather than being treated as quiescent. Six live records
of all supported context kinds give six blockers and the corresponding kind
mask. The manager must already close affected admission, own the complete
record inventory and exclude its mutation through final publication. These
functions neither obtain that exclusion nor prove inventory completeness.
Zero is an inspection result, not permission to patch or retire code.

Raw: `results/rt-drain-scan-20261012-01/`, untracked. The first build and both
KVM boots succeeded. Sources, selected original IR, commands, frozen compiler
recipe, emitted LLVM/BPF object/disassembly, admission log, KVM serial,
context and complete observations are compressed. [Key CSV](drain.csv) and
[all snapshots](drain-cases.csv) are below 1 MB. `extract_drain.py` reproduces
both from this retained run. Canonical IR/BTF and the L1 image are read in
place; no whole-image batch, canonical copy or kernel change occurs here.

The run uses the archived WK `20261011T235356Z` plugins and recipe, LLVM
18.1.3, and the same four-vCPU KVM L1 image as the preceding RT measurements:
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Both guests report Linux 7.1.8, Clang/LLD 18.1.3, build #2 dated October 11.
The selected min/max source bitcode comes from the earlier small RT extract,
not another canonical-image extraction. The complete compiled test closure
admits: 360 verifier-processed instructions, 29 total/peak states, unchanged
1,000,000 budget. Loaded code has 315 BPF instructions, 1,494 JIT bytes and
seven JIT functions. As with prior individual-object loads, libbpf skips
native `.eh_frame` metadata; this fixture does not perform static ELF linking.

Native and compiled modes run in separate guests. The native policy is this
same C runtime operation built for x86; independent expected results in the
controller test its errors. The component oracle calls the original Linux
export directly, independently of the BPF fixture entry. The test executes
69 cases, 352 complete scan/component snapshots and 138 actual min/max calls
per guest. Zero assertion failures and zero native/compiled differences.
Every inspection operation preserves the entire component observation.
Source calls before and after inspection/refusal retain completed work,
including time wraparound and window advancement; no pre-inspection state
is restored on failure.

The decisive explicit-input cases are:

| Input history | Finish result | Remaining | Blockers |
|---|---:|---:|---:|
| Idle CPU, saved task return in old code | -EBUSY | 0 | 1 |
| Idle CPU, saved hard-IRQ return in old code | -EBUSY | 0 | 1 |
| Only the idle prefix of two records inspected | -EAGAIN | 1 | 0 |
| The saved task return in that suffix then inspected | -EBUSY | 0 | 1 |
| Inventory changes before the second inspection | -ESTALE | 1 | 0 |
| Inventory changes after inspection, before finish | -ESTALE | 0 | 0 |
| All six execution kinds hold old code | -EBUSY | 0 | 6 |
| One record inspected from a 2^64−1 record inventory | -EAGAIN | 2^64−2 | 0 |

The version identifiers and execution records are explicit diagnostic
inputs, not discovered resident frames or code capabilities. These cases
execute the product scanner, but do not demonstrate an actual in-flight
call, suspended BPF frame, interrupt/device drain, CPU hotplug or a version
switch. The native policy comparison is not Linux scheduler quiescence
evidence. Record production by compiled entry/scheduling/re-entry code,
exclusion of a pre-entry race, joint direct-call publication, code-reference
retirement, effect producers and migration remain open. No lookup, counter
or call to this scanner is inserted in the Linux min/max functions; no
ordinary-call cost or switch latency is measured.

This is the next admitted runtime part toward step 3, rather than completion
of step 3. The historical native executor gate and freplace mechanisms are
not used. The frozen obligations still require an actual compiled closure
that closes admission and enumerates all live execution/reference holders.

Product/evidence commit `3231c4e19` contains the thirteen RT paths. The shared
plan-row patch attempt stages nothing; V's concurrent `cb32a35c1` then
captures that RT row before the retry. Committed readback confirms the row
and its open integration scope. Raw `publication-plan-commit.diff.gz` and
`publication-plan.log.gz` retain the actual capture and empty retry; the
[existing shared-checkout lesson](../../../docs/dev/lessons/shared-checkout-commits.md)
records the recurrence. RT validates its row, not V's buffer measurements.
