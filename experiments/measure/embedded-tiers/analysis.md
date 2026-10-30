# Final-ELF tier reader

Question: can MEASURE read the running image's placement table directly after
native/AOT output comparison, with no counting dependency on the shared boot
tool's external CSV reader?

Setup: the shared boot tool now supplies output comparison only. MEASURE
reads all rows between the final ELF's existing tier-table boundary symbols.
[The current control config](config-v9.json) uses copied AOTALL image-v9
native/AOT inputs under `/workspaces/measure-inputs/control-v9`, one cycle,
2 GB RAM and four vCPUs. The kernel reports:

`Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-bjggn) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #36 SMP PREEMPT Fri Oct 30 02:17:34 UTC 2026`

Real QEMU commands use `-enable-kvm`. Raw commands, outputs and the final
reader result are under `results/measure-embedded-tier-v9-20261030/`.

| Check | Result |
|---|---|
| Focused command/CLI unit controls | Pass |
| Linked ELF contains verified, trusted and native rows | Pass |
| Linked eBPF body supersedes an older failed compile receipt | Pass in unit control |
| Missing placement keeps running and native totals unknown | Pass in unit control |
| BusyBox stable stdout and stderr | Pass in KVM |
| Syscall, page-fault and context-switch stable stdout/stderr | Pass in KVM |
| Final ELF table read after those comparisons | Pass |

The original reader controls pass; the final rung and interruption controls also pass. The complete KVM comparison and ELF read
finish in 61.739 seconds. [Results](results.csv) retain verdicts and timings.

The first replay could not start a guest because the earlier A2 input path
had been retired. An AOTINIT input then reported `tsc-early`; the shared
fixture rejected that before launching workloads. Neither attempt is called
a passing comparison. Their raw failures remain listed in results.csv and
are handed to AOTLINK and NOREFUSE respectively. The successful control uses
the copied AOTALL pair, with its own explicit config.

Limits: this is a focused control of the measurement command. It does not
establish current complete-image coverage, execution of every C body or
live-replacement support. The daily complete-image attempt is separate.
The first full make test stopped without a final receipt; no passing result
is claimed. A full check was restarted for the final rung changes.

Conclusion: MEASURE owns placement counting and reads the final ELF rather
than a detached tier CSV. The change introduces no compiler, verifier, JIT,
link or guest admission rule. M1 remains in progress while the daily attempt
and full test check finish.

A3d uses --rung or measurement_rung to keep every configuration in a separate
report directory and daily schedule. Its native ELF, C inventory and compile
receipts are the supplied rung's own inputs. A unit control checks that an
already measured minimal rung does not suppress the network rung and that
the network recipe keeps its own ELF and C inventory. The complete current
command/CLI controls pass; raw results are in
results/measure-development/rung-controls.log. The earlier KVM control above
exercises the same final-ELF reader and paired-output path.

An interrupted build previously left only config.json. Resume selected the
older completed date because no current result receipt existed. The command
now writes a running receipt before reading inputs. A focused interruption
control preserves the date, raw path and schedule state even when input
reading is interrupted. The wrong old projection is retained under
results/measure-development/wrong-resume-projection/; the published old report
is restored unchanged. Today's saved attempt is resumed explicitly through
its recovered receipt. This changes reporting only, with no repeated failed
stage or tier-selection policy.

Publication: code steps 9d795dbf7442 and 3fc6dac2f95f are committed locally.
Push is currently blocked by GitHub credentials: git fetch origin reports
`could not read Username for https://github.com`. Credentials were not read
or changed. The current full test log is
results/measure-development/make-test-rungs.log; its final verdict is pending.

The preparation queue has a focused control using distinct fake ELF results
for two configured rungs. It resolves all configurations before building,
and retains the independent denominators. This is a host orchestration test,
not a real kernel-build or KVM claim. Final focused controls are retained in
results/measure-development/ladder-prepare-controls-current.log. Real native
rung builds are now in progress through the shared source-image command.

The current rung-input controls also pass for ordered Kconfig commands,
independent inventories prepared before compiler passes, continued preparation
after a compiler failure, and interruption recovery. The command consumes the
shared AOT compiler's `compilation.json` directly; a pipeline failure before
backend emission leaves compilation unknown. A supplied native/AOT pair can
be measured without rebuilding it. The ladder option invokes the same
measurement for each supplied rung recipe, retaining each daily schedule and
printing missing inputs without a separate readiness report. No queue, wait,
compiler screen or tier decision is added.

The fresh retained-v9 KVM comparison passes BusyBox, syscall, page-fault and
context-switch stdout/stderr, followed by the ELF reader. Raw output is in
`results/measure-command-kvm-20261030-inventory-first-v9/`; current controls and
the missing-image/early-clock failures are retained in
[ladder/runs.csv](../ladder/runs.csv). These controls do not establish a
completed ladder measurement. The first full test session disappeared after
reporting migration/packaging failures, both of which pass in a fresh process.
The serialized full `make test` failed during shared native_epoch tool setup;
its exit record is under `results/measure-development/make-test-current-status.json`.
A separate retry follows the shared header repair; full-suite success remains
unclaimed. Current native intake, source inventories and their limits are in
[ladder/analysis.md](../ladder/analysis.md). Interrupted native preparation is
resumed separately, and a retry now preserves incomplete stage output.
