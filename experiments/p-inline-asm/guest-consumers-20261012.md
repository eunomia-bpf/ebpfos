# Remaining guest consumers

Raw: `results/p-guest-consumers-20261012/` (gzip throughout).
[Key CSV](guest-consumers-20261012.csv).

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Shared owned launcher in ten U/V/SC and typed-memory/store consumers | 0 claimed | Transport KVM: timeout 20.061 s; controller SIGKILL, zero survivors; power-off request and host reclamation 7.159 s |
| Read final serial after guest exit; record actual host reclamation | 0 claimed | Host only: four actual collection tails, failing before / passing after |

All ten consumers now have an independent 180-second timeout, parent-death
ownership, guest sync/sleep/power-off and bounded process-group cleanup in
`finally`. Ten syntax/import checks and seven host lifecycle controls pass.
An already-exited guest exposes three false completion failures and one false
status record; the final read repairs all four. The host diagnostic's initial
tail extraction omitted pre-launch locals; its failure and corrected before/
after outputs remain in raw.
The three KVM controls use the existing canonical Linux 7.1.8 #10 image in
place, sequentially, with one CPU and 512 MB. This image halts at its power-off
request; the host reclaims it. No QEMU remained in the final process inventory.

Coordinator: the named U/V/SC gaps and three typed-memory/store launchers are
fixed; the CSV lists every consumer. Their compiler workloads were not rerun,
and the historical broad launcher inventory still needs review beyond these
ten paths. No lifting, KOperation, original admission or whole-image run.
