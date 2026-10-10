# Exported agent transcripts lacked explicit replay commands

A downloadable transcript can retain observations while omitting the command invocations needed for deterministic workload replay. Availability and transcript size do not establish executable input fidelity.

## What happened

The June 19 [command survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-19-agent-command-trace-workload-survey.md) proposed normalizing trajectories into a new command schema. The June 29 [export probe](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-29-agent-trajectory-export-probe.md) found pageable Docent data, but sampled assistant messages had `tool_calls: null` and observations appeared as user text. It selected Open-SWE-Traces native tool-call arguments instead, with a thin reader and generated intermediate data. Raw: `results/research-probes/20260620T-agent-trace-download-probe/`; the report explicitly dates this follow-up June 29 despite the directory name. This was an export probe, not a KVM replay.

## Root cause

The sampled source retained a conversation rather than first-class actions. A newly invented schema could not restore missing command information; extrapolating this sample to every transcript would also be unsupported.

## Options and trade-offs

Parsing action text may recover some commands but adds ambiguity and effort. Native tool-call arguments preserve an explicit invocation contract and reduce conversion work; replay still needs the task environment and fresh filesystem observations. Re-running live agents changes inputs and costs time. These are orchestration choices: they do not replace unmodified Linux, stock admission or the separate native oracle in today’s design.

## Decision and rule location

The probe kept Docent for transcript/provenance comparison and selected command-bearing source formats for replay. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own the current evidence boundary. Neither a transcript nor generated command data alone proves that source behavior executed.

## Notice it early

Before downloading a corpus, inspect representative action records and verify command arguments, working directory, environment and task dependencies. Keep source records available; distinguish workload commands from locally collected syscall evidence.
