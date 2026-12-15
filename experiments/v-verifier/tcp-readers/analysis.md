# TCP congestion control entry types

Can the TCP subsystem establish the socket type needed by the original Reno and CUBIC callbacks? Does that entry type also authorize writes? Can the two Reno readers run during TCP recovery with the original growth callback?

## Setup

The original runs used prepared callbacks from the shared 04-isolation Native build on kernel `b3793db081bbe`, four virtual CPUs and 2048 MiB. Running the readers from the mixed object requires the loader change in `133f90ec47c7`. The experiment links each retained body into its own TCP slot. The subsystem supplies the socket and, where applicable, a state or ACK sample. The fixture adds no write permissions and requests no trusted retry.

To repeat the callback loads and loopback recovery from the project root, set `TREE` to the existing build tree and `OUT` to a fresh results directory. The prepared inputs must include the source provider index and the final `load.bc` for each of the seven individual callbacks and the three growth functions below. The preparation step writes the object descriptions back to `load.bc`. Its intermediate `object-arguments.bc` may no longer exist. The recovery executable builds the static library on demand, so a prior publication run is unnecessary.

Operation IDs are resolved against the matching `inputs/native.vmlinux`. The expected store offsets and widths describe this build.

```sh
.venv/bin/python -m pytest -q --guest --runtime-tree="$TREE" \
  --kernel-image="$TREE/inputs/native.bzImage" --guest-results="$OUT" \
  experiments/v-verifier/tcp-readers/callbacks.py
```

## Observations

Job 4385 paired ordinary process-scoped publication with callback loading in the same boot. Job 4386 repeated the callback loads independently. The [results](results.csv) record both policies from job 4385 and the two additional methods in job 4466. The ordinary and callback columns describe different operations.

| Function | Ordinary safe publication | Safe TCP callback load |
| --- | --- | --- |
| tcp_reno_ssthresh | Outside 728-byte sock | Verified |
| tcp_reno_undo_cwnd | Outside 728-byte sock | Verified |
| cubictcp_recalc_ssthresh | Nullable argument | Write denied at 1252, width 4 |
| cubictcp_cwnd_event_tx_start | Nullable argument | Write denied at 1252, width 4 |
| cubictcp_init | Verified | Write denied at 1256, width 8 |

All five livepatch publications and all five livepatch callback loads verified. All six successful publications rolled back with matching IDs. The final listing was empty.

In the paired boot, each TCP entry had one extra context load. The remaining instructions and relocations matched the ordinary bodies after accounting for this displacement and the exchange of registers 1 and 2 in the undo callback. None called a helper or another function.

## Two-argument methods

Job 4460 stopped before the first ACK instruction because a retained operation ID no longer named a function. Job 4466 repeated both methods after resolving operation names against this kernel. Only the four per-CPU accounting call IDs changed. The linked Reno inputs repeat identical operation records, which the fixture consolidates before resolution.

| Method | Ordinary safe publication | Safe TCP callback load | Livepatch publication and load |
| --- | --- | --- | --- |
| cubictcp_state | Verified | Write denied at 1272, width 4 | Both verified |
| cubictcp_acked | Nullable socket | Write denied at 1248, width 4 | Both refused a nullable network namespace |

Both successful publications rolled back with matching IDs. Both policies identified the ACK arguments as a TCP socket and an ACK sample. Livepatch read a nullable network namespace at socket offset 48, then rejected the access at namespace offset 728. Typing the entry arguments does not establish that the nested pointer is non-null. Neither method ran in this boot.

## Loopback recovery

Job 4409 repeated all ten callback loads and ran a second guest with the two Reno readers in one TCP operations table. Both readers matched their individually loaded instructions byte for byte. TCP registration also requires a congestion avoidance method. The test supplies a single exit instruction in that slot, so this is a recovery experiment with no window growth. All three programs reported the safe policy, verified tier and JIT code.

Each trial used a new pair of loopback sockets. Socket filters withheld the acknowledgment and kept retransmissions from reaching the peer. After the sender entered loss recovery the test removed both filters and the peer replied. The returned acknowledgment carried the original timestamp. An earlier run that withheld only acknowledgments invoked the threshold callback once and never invoked undo.

| Connection | Threshold calls | Undo calls | Congestion window before / loss / after |
| --- | ---: | ---: | --- |
| Native Reno with timeout | 0 | 0 | 10 / 1 / 10 |
| Test table without timeout | 0 | 0 | 10 / 10 / 10 |
| Test table with timeout, three connections | 3 | 3 | 10 / 1 / 10 each |

The table counts only the two loaded programs. In each timeout trial the slow-start threshold dropped from 2147483647 to 5 and returned to its initial value. After detach a new socket could no longer select the test algorithm. The [cumulative kernel counters](recovery.csv) give successive threshold times of 210, 190 and 150 ns and undo times of 70, 50 and 60 ns by subtraction.

## Reno window growth

Job 4443 repeated the ten loads and compared two tables. The second table replaces the single exit with `tcp_reno_cong_avoid`, including the inlined `tcp_slow_start` and `tcp_cong_avoid_ai`. Both tables start with the same 12 instruction slots for the two readers. The 61 growth slots retain four native sequences for the resumable warnings in `tcp_snd_cwnd_set`.

In job 4443 the loader passed the object's 4288-byte native payload with the first program. Preparation succeeded, then the kernel refused the intact table under safe policy with EINVAL at `read_socket`. That reader contains no native call. The refusal occurred before verification of the growth stores. The guest ran the safe control and livepatch table in separate processes with explicit policies. All six loaded programs reported verified tier and JIT code.

| Table | Clean transfer, 32 KiB | Growth calls during transfer | Threshold / undo calls over three timeouts |
| --- | --- | ---: | ---: |
| Native Reno reference | 10 to 40 | 0 | No loaded program ran |
| Safe recovery control | 10 to 10 | 5 single exits | 3 / 3 |
| Livepatch Reno | 10 to 40 | 4 | 3 / 3 |

Only loaded programs are counted. Each process used one native timeout and one native clean transfer before exercising its own table. Each test timeout recovered the window from 10 through 1 to 10 and the threshold from 2147483647 through 5 to its original value. Both detach probes returned ENOENT. The [cumulative counters](growth.csv) recorded 680 ns over the four livepatch growth calls on the clean connection.

Job 4472 repeated all fourteen individual loads and both loopback cases. The seven disassemblies and relocations matched their respective paired runs. The livepatch growth method again ran four times on the clean transfer, taking 510 ns in aggregate. Each table again recorded three threshold calls and three undo calls.

## Recovery with the warning records present

Can the safe readers run from the same object as the original growth callback? Both tables now share the two readers. Before loading, the guest selects either the single exit or the original growth method. The four warning records stay in the object in both cases.

Job 5130 on `c56e321c9e33` refused even the control at `read_socket`. Job 5132 used the same image with the loader from `133f90ec47c7`. The control ran and the full safe load stopped at `grow_window` with EINVAL. The two readers, the exit, the 61 growth slots and all 4288 warning bytes matched the separate objects from job 5127.

Job 5144 repeated the experiment on `574c81e469d6`. The [callback counts](mixed.csv) show three calls to each reader per policy. On the clean transfer the safe control ran five exits and held the window at 10. Livepatch ran the original method four times and grew the window from 10 to 40. The full safe load again stopped at growth. Each of the four warning sites precedes a store to `snd_cwnd` at offset 1372. The load stopped before the verifier checked those stores.

## Rejecting growth during recovery

A refusal before opening the socket leaves a question unanswered. Can the same safe table finish recovery if the full load fails between the two reader calls?

Job 5211 at `fc18c5d51b` on `574c81e469d6` kept acknowledgments blocked during the first timeout. The sender remained in loss when the full safe load returned EINVAL at `grow_window`. The three active program IDs and their run counts were unchanged across the refusal.

| First timeout | Threshold calls (ID 6) | Undo calls (ID 8) | Single exits (ID 9) |
| --- | ---: | ---: | ---: |
| Before the load | 1 | 0 | 5 |
| After refusal | 1 | 0 | 5 |
| After the reply | 1 | 1 | 7 |

The same socket recovered its window from 1 to 10 and its threshold from 5 to 2147483647. Both readers ran once on each of the next two timeouts.

Job 5219 repeated the check in five windows, one before global publication, three while active and one after rollback. Each refusal fell between the first threshold and undo calls. The 13 verified entries and their internal callee kept the same compiled addresses through all three active windows. Rollback matched the publication ID and left an empty list. One active window counted 48 compiled send, 40 delivery and 36 loss detection calls alongside 64 original `tcp_segs_in` calls outside the component. Counts include the guest’s reference traffic.

## Limits

The TCP entry contract does not extend to arbitrary callers. Callback counts do not show whether any warning branch ran. Times include accounting overhead and provide no speed comparison with native Reno.

## Conclusion

The TCP socket type let the safe verifier accept `tcp_reno_ssthresh` and `tcp_reno_undo_cwnd`. It granted no write access. All five CUBIC callbacks stopped at the shared-field write check. Both Reno readers ran during recovery under both policies. Only livepatch ran the original Reno growth callback.
