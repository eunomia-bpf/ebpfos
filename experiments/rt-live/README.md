# rt-live (history)

This directory records live entry activation,switching and removal experiments with their original source cohorts. The [analysis](analysis.md) and [per-function records](data/functions.csv) retain actual admission,publication and execution outcomes.

The current build, boot and measurement path is the one persistent tree: tools/aot/tree.mk through tools/aot/pipeline_run.sh as queued jobs; each configuration publishes its six numbers into experiments/measure/rungs/<configuration>/.


## Recorded execution and reproduction

The final live-entry cohort verifies20entries,publishes/switches19and executes both versions of14functions,including4scheduler functions. Five published entries have no retained invocation;one verified entry fails attachment with EBUSY. Final BusyBox workload differences are0,and program statistics total51,941calls across controller windows. These isolated replacements are not a simultaneously replaced scheduler. The [counts](data/counts.csv) and [first stops](data/first-stops.csv) retain that distinction.

Run one existing live-replacement guest control:

```sh
python3 -m tools.eval live --tree /workspaces/store/trees/edit-loop-native --raw results/live-entry-example --workers 4
```

The runner requires the matching retained exported maps,runtime and kernel inputs. It produces its own KVM transaction receipts;it does not regenerate the historical selection. Original raw roots include `results/rt-live-20261015-01/`,entry-preflight-01 through-04 and entry-paired-01 through-05 under the same results prefix. The named historical runs,not a single queue job ID,identify this evidence.
