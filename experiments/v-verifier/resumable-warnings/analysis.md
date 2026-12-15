# Can a returning warning keep its original site?

Can the compiler remove the native instruction records from a returning
warning, preserve its continuation and identify the same site in two
components? Does the resulting component load under the safe policy?

## Result

All four original loads returned `-EINVAL`. All four replacements reached
`cannot find address for kernel function bpf_ebpfos_warn_once` and processed
zero instructions. None published or ran. Each listing was empty.
The [measurements](results.csv) count all executable sections including
subprograms. They measure code size and admission only.

| Entry | Native bytes before / after | Slots before / after | Requested sites in source traversal order |
| --- | ---: | ---: | --- |
| tcp_reno_cong_avoid | 4288 / 0 | 68 / 76 | 7740, 7738, 7739, 7737 |
| cubictcp_cong_avoid | 4288 / 0 | 382 / 390 | 7740, 7738, 7739, 7737 |
| set_next_task_fair | 4288 / 0 | 299 / 307 | 1039, 1037, 1038, 1040 |
| update_rq_clock | 1072 / 0 | 62 / 63 | 963 |

## Setup

Run 5559 used revision `279b63cb37`, native kernel `574c81e469d6`,
four virtual CPUs, 1024 MiB and one boot. Both versions used the same
bindings, members and entry point. Each publication targeted the guest
shell's PID under `safe`. The two TCP roots include the same two growth
callees. The fair entry includes its load-average subprogram.

Run from the repository root with the matching prepared tree and built
compiler binaries. Use a fresh output directory.

```sh
PYTHONPATH="$PWD" .venv/bin/python experiments/v-verifier/resumable-warnings/run.py /workspaces/store/trees/edit-loop-native /tmp/vs-resume.QK6U3fn0/checked-out
```

The experiment reads the image's relative bug table and matches the full
inline chain, including file, line, column and discriminator. It accepts
only the no-message x86 warning form with flags `0x903`, a 12-byte record,
a matching source location and a unique candidate. Each call retains its
successor. The clock continues to a load and the other twelve sites to
branches. The output includes the candidate table, requests, disassembly
and guest logs.

Run 5546 stopped at a missing manifest path. Run 5547 used the complete
fair manifest and recorded the same four unresolved calls. Its positive
control published and rolled back with a matching ID. Run 5553 rejected
eleven changes to the table, location or instruction form. Run 5556
stopped before boot on the launch argument type. Run 5557 collected the
load errors but looked for the diagnostic on standard error. Run 5559
retained the separate kernel logs.

## Limits and conclusion

The thirteen calls resolve to nine candidate records. Both TCP objects
request the same four records. The indices are specific to this image.
A submitted index and source coordinates carry no authority. An approved
resident implementation must independently bind the requesting entry and
call site, enforce context restrictions, share the original once state,
and preserve reporting, taint, panic policy and normal continuation.
Other call and store checks remain in force.

The prototype removed the native payloads and preserved the continuations.
The missing resident function still prevents safe admission. No trusted
or livepatch retry was used.
