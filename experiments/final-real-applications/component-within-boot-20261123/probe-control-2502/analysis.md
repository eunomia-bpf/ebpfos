# Release-probe stage control, job 2502

Question: does registration or event enabling fail?

Setup: unchanged frozen Native image, nginx/Redis 30-second application control, four CPUs and 2 GiB, no component package or build. The complete guest archive, serial and application outputs are retained here.

| Result | Value |
|---|---:|
| Application verdict | pass |
| Probe attempts failing before enabling | 10 / 10 |
| Enabled probes / release events | 0 / 0 |
| Frozen CC / LD / AR | 0 / 0 / 0 |

The observer reports stage=register for every EINVAL. The kprobe_events and error_log readbacks are empty; kernel messages contain no probe-registration warning. This stage includes the Python append-file open, so the evidence does not yet show a kernel registration refusal. Python FileIO append mode seeks to SEEK_END, which seq_lseek rejects for tracefs sequence files. The next control writes through os.open with O_APPEND and os.write, retaining open/write/enable outcomes separately. This is a tool diagnosis, with no callback-lifetime or performance conclusion; Native2472 remains unresolved.
