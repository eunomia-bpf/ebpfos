# rt-signal-layout-20261014-01.tar.gz

Recorded 2026-10-10 from `results/rt-signal-layout-20261014-01.tar.gz`. Run date 2026-10-14 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/rt-component-runtime/signal-layout-analysis.md](../../archive/experiments/rt-component-runtime/signal-layout-analysis.md):

> - `results/rt-signal-layout-probe-20261014-01/`: retained header/schema and old
>   generator inventory with empty void/RCU domains; later selected-manager BTF
>   inspection. Host diagnostics only.
> - `results/rt-signal-layout-20261014-01/`: initial host default-policy control
>   refusal. No guest.
> - `results/rt-signal-layout-20261014-02/`: passing native guest and real compiled
>   stack rejection, with no compiled component requests. The executed control
>   header adds the three reference controls after the initial flat snapshot;
>   its actual source snapshot is retained separately.
> - `results/rt-signal-layout-20261014-03/`: final two KVM guests, 35-check extract,
>   exact plan comparison and preceding default-output controls. The final large
>   host control was added after the initial flat snapshot and retains a separate
>   tested source snapshot and command/output.
> - `results/rt-signal-layout-regression-20261014-01/`: fresh separate code-only
>   guests with preceding histories and executable sections unchanged.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `rt-signal-layout-20261014-01/open-selection.json.gz`: [0].failed_subprogram=null
- `rt-signal-layout-20261014-01/open-selection.json.gz`: [1].failed_subprogram=null
- `rt-signal-layout-20261014-01/compiler-record.json.gz`: compiler.loop-counts.so=bf18632e73ea107a12093662bb8ab787557838649cc8dc27cdb582790914d5e1
- `rt-signal-layout-20261014-01/open-selection.json.gz`: [0].admitted=true
- `rt-signal-layout-20261014-01/runner-stdout.log.gz`: AssertionError: test: /tmp/rt-bitfield-z5bz7a1w/test.c:12: int main(void): Assertion `rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z))' failed.
- `rt-signal-layout-20261014-01/failure.log.gz`: RuntimeError: host-bitfield: Traceback (most recent call last):
- `rt-signal-layout-20261014-01/failure.log.gz`: AssertionError: test: /tmp/rt-bitfield-z5bz7a1w/test.c:12: int main(void): Assertion `rt_migrate_forward(&a,&z)==-34&&!memcmp(before,&z,sizeof(z))' failed.

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 99 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-signal-layout-20261014-01.tar.gz.001.csv](rt-signal-layout-20261014-01.tar.gz.001.csv).
