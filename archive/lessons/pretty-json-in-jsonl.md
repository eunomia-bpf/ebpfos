# Pretty-printed JSON objects violated the line-record format

A parser that accepts a stream of JSON values can hide a writer’s violation of a one-object-per-line contract. The strict downstream consumer then fails after expensive execution has completed.

## What happened

The [2026-07-27 formal-v2 report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-agent-workspace-rq2-formal-v2-analysis-failure.md) records all twenty KVM boots and workload checks completing before analysis failed on launch-order.jsonl line one. jq -n emitted multi-line objects and jq -s accepted them; the line parser rejected them. The writer changed to jq -c -n and validated two lines per block. Raw `results/experiments/agent-workspace-rq2/20260727T-agent-workspace-rq2-formal-v2/`; it remained a failed analysis, not a performance verdict.

## Root cause

The finalizer validated JSON syntax with different record boundaries from the consumer.

## Options and trade-offs

Compact line records permit streaming with modest effort. A whole-document format can also work if every consumer agrees, at different memory/processing cost. Editing old raw output to manufacture a pass obscures the actual run; repairing the writer and reanalyzing/repeating affected evidence preserves scope. This is orchestration failure, not Linux, verifier or performance failure.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) require the claimed operation to be observed. The historical namei route was retired; its diagnostic is not stock compilation or general replacement evidence.

## Notice it early

Round-trip output through the actual downstream parser on a small complete fixture. Check record boundaries as well as JSON syntax.

The 2026-10-10 [addressable-effects record](../history/data/sc-addressable-effects-20261010.md) exposed the converse reader defect: compact `before.jsonl` call-effect records were selected as text but never parsed as structured data. The reporting reader now parses actual line records and retains their fields under original `source_lines` coordinates. A saved whole JSON object is still read as a whole object; its filename alone does not establish a line-record contract. Malformed records retain an explicit extraction limit. The saved C++ `probe.cpp` writer establishes function, instruction, callee, read/write effects, memory categories and attribute flags. These are scoped source-analysis results, not guest execution or a closed callback target set. No canonical input was copied or compiler rerun performed.

The retained [October 1 import inventory](../history/data/u-imports-final-20261001.tar.gz.md) supplies another record-boundary mismatch. Its filtered Clang AST `.json` members contain consecutive pretty-printed values; others are empty. The [historical discovery command](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/archive/experiments/u-imports/discover.py) requests `-ast-dump=json` with a name filter, and [the C++ consumer](https://github.com/eunomia-bpf/ebpfos/blob/072b381e/tools/componentizer/imports/semantics.cpp) deliberately decodes complete objects one after another. The later data reader instead used one whole-file parse and reported extra data. Sequential value decoding now preserves the previously rejected declaration fields and AST categories in a [supplemental CSV](../history/data/u-imports-final-20261001.tar.gz.diagnostics.csv), with complete input consumption and source coordinates; empty outputs stay explicit. The original extracts are preserved, no generic reader change is claimed, and no source probe or guest was rerun. This recovers compiler input diagnostics, not stock admission or an import ownership contract.
