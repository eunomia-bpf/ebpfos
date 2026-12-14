# TCP congestion control entry types

Can the TCP subsystem establish the socket type needed by the original Reno and CUBIC callbacks? Does that entry type also authorize writes?

## Setup

The experiment uses the prepared one-argument callbacks from the shared 04-isolation Native build, kernel `b3793db081bbe`, four virtual CPUs and 2048 MiB. It links each retained body into its own TCP slot. The subsystem supplies argument zero. The fixture adds no write permissions and requests no trusted retry.

To repeat the callback loads from the project root, set `TREE` to the existing build tree and `OUT` to a fresh results directory. The prepared inputs must include the source provider index and the five object argument bitcode files. The expected store offsets and widths describe this build.

```sh
.venv/bin/python -m pytest -q --guest --runtime-tree="$TREE" \
  --kernel-image="$TREE/inputs/native.bzImage" --guest-results="$OUT" \
  experiments/v-verifier/tcp-readers/callbacks.py
```

## Observations

Job 4385 paired ordinary process-scoped publication with callback loading in the same boot. Job 4386 repeated the callback loads independently. The [results](results.csv) record both policies from the paired boot. The ordinary and callback columns describe different operations.

| Function | Ordinary safe publication | Safe TCP callback load |
| --- | --- | --- |
| tcp_reno_ssthresh | Outside 728-byte sock | Verified |
| tcp_reno_undo_cwnd | Outside 728-byte sock | Verified |
| cubictcp_recalc_ssthresh | Nullable argument | Write denied at 1252, width 4 |
| cubictcp_cwnd_event_tx_start | Nullable argument | Write denied at 1252, width 4 |
| cubictcp_init | Verified | Write denied at 1256, width 8 |

All five livepatch publications and all five livepatch callback loads verified. All six successful publications rolled back with matching IDs. The final listing was empty.

In the paired boot, each TCP entry had one extra context load. The remaining instructions and relocations matched the ordinary bodies after accounting for this displacement and the exchange of registers 1 and 2 in the undo callback. None called a helper or another function.

## Limits

The verifier obtained a typed TCP socket in all five slot loads. This resolved both Reno field reads. All three CUBIC callbacks reached shared-field write restrictions, including the initializer that published at the ordinary entry. These results do not justify transferring the TCP contract to arbitrary callers. The callbacks were never attached or executed, so the experiment establishes no live dispatch or latency result.
