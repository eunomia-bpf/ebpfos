# Can a returning warning keep its original site?

Can the compiler remove the native instruction records from a returning
warning, preserve its continuation and identify the same site in two
components? Does the resulting component load under the safe policy?

## Baseline without a resident warning function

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

Runs 5559 and 5595 used revisions `279b63cb37` and `566de161b7`
respectively. Each used native kernel `574c81e469d6`, four virtual CPUs,
1024 MiB and one boot. Both versions used the same
bindings, members and entry point. Each publication targeted the guest
shell's PID under `safe`. The two TCP roots include the same two growth
callees. The fair entry includes its load-average subprogram.

Run from the repository root with the matching prepared tree and built
compiler binaries. The original command for run 5559 was

```sh
PYTHONPATH="$PWD" .venv/bin/python experiments/v-verifier/resumable-warnings/run.py /workspaces/store/trees/edit-loop-native /tmp/vs-resume.QK6U3fn0/checked-out
```

Run 5595 used `/tmp/vs-sites.CGyqfIjQ` for `d`. For another run,
substitute its job number in the report.

```sh
d=$(mktemp -d /tmp/vs-sites.XXXXXXXX)
export PYTHONPATH="$PWD" TMPDIR="$d" PYTHONDONTWRITEBYTECODE=1
run=experiments/v-verifier/resumable-warnings/run.py
.venv/bin/python "$run" /workspaces/store/trees/edit-loop-native "$d/paired-run"
.venv/bin/python "$run" --report 5595 "$d/paired-run" > "$d/new.csv"
```

The report reads the saved objects and guest logs without another boot.
It sums the bytes in `.bpf.native` and counts eight-byte slots in every
executable section, including `.text`. It checks each warning relocation
against a call instruction and compares its constant argument with the
request at the same position in the fixture.
The publication column comes from the guest exit status after checking
the diagnostic or the verified entry and rollback ID. To reconstruct
the first eight rows, use `--report 5559` with the saved output directory
of run 5559. This reproduced those rows byte for byte. Run 5595 matched
every field except the job number.

Before boot, the runner disassembles the clock input and checks that
the unchanged copy lowers successfully. Duplicate indices and duplicate
locations each returned 2. A missing site, changes to path, column or
owner, a terminal trap, a repeatable warning, and changes to record size,
line or format each returned 3. None of the eleven refusals emitted
bitcode. The inputs remain in `refusals/` under the output directory.

Run 5803 also checked the table boundaries against the linked start and
stop symbols. The index counts every static record, starting at zero.
Selecting the clock alone or reversing the input rows preserved index
963 on this image. A negative index and an index of 2^32 both returned
2 without output. All eight objects matched the previous run and the
guest reported the same eight load failures.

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
On that image the missing resident function prevented safe admission. No trusted
or livepatch retry was used.

## Resident grants and entry publication

With kernel `81f3c1f685`, run 3880 at `f33907d571` checked 42 publication
attempts in five fresh guests. Ten published under `safe` and rolled back
by ID. The other 32 failed before publication. No trusted or native retry
ran. Each attempt ended with an empty publication list. The target was a
sleeping process. These results cover admission and rollback only.

| Entry | Site indices on this build | Default | Exact grants |
| --- | --- | --- | --- |
| tcp_slow_start | 7740 | refused | verified |
| tcp_cong_avoid_ai | 7738, 7739, 7737 | refused | verified |
| _update_idle_rq_clock_pelt | 966, 967, 968 | refused | verified |

Three of the five boots omitted one grant at a time per entry. Each of the
seven refusals named the omitted owner and index. A grant to another
owner of the same site did not authorize the call. The single-site TCP
entry still published in the two boots where its grant was complete.
The warning-free control published in all five guests. All seven original
objects with native payloads failed in both full comparisons.

The idle update places its cold blocks after the main path. Its three
calls occur in object order 968, 966, 967. The check joins each call's
inline locations to the resident record and obtains its enclosing function
from the object symbol table. The other four original experiment groups
retain their ordered checks.

Granting warnings did not satisfy independent checks. The standalone
Reno entry stopped at the argument contract for `tcp_slow_start`, CUBIC
at a nullable pointer access, and the two scheduler roots at six
unverified calls. These standalone entries differ from the inlined TCP
operations table.

Run 3884 at `0a402be221` compared `update_rq_clock` alone and with the
body of `_update_idle_rq_clock_pelt` linked into the same component. Both
bodies retained their instruction bytes and relocation targets. The idle
callee changed from an import to a definition. The idle entry published
on its own. Linking it removed that call from the root's diagnostics.
The root still failed on `sched_clock_cpu` before instruction verification.
The seven attempts included two verified publications and five refusals.

Run from the project root with the prepared tree in `T` and fresh output
paths. Each boot checks the running type data and kernel notes against
the selected image. Indices must be derived again after a rebuild.

```sh
p=experiments/v-verifier/resumable-warnings
export PYTHONPATH="$PWD/$p:$PYTHONPATH"
python3 "$p/run.py" --entries "$T" "$out/entries"
python3 "$p/run.py" --replay-entries "$T" "$out/entries"
python3 "$p/run.py" --clock-pair "$T" "$out/clock"
python3 "$p/run.py" --replay-clock-pair "$T" "$out/clock"
```
