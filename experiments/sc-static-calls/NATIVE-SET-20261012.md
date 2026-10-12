# Six native kfunc boundaries

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Shared native list, actual-image prototypes and registration; preserve imports through static lowering | Scoped: `lapic_get_maxlvt`, `lapic_next_event`, `romsignature`; WK pending | Not executed; four-vCPU KVM load controls |
| Forward an unchanged user address to a native address-only argument; preserve its qualifier | Scoped: `get_timespec64`; WK pending | Not executed; 3 positive/15 excluded host forwarding cases |
| Preserve bodyless buffer declarations and normalize exact direct fast calls | No additional gain counted | 11 buffer-body/declaration controls; original ringbuffer caller still rejects |

Kernel **`1870dc60f`**, LLVM **18.1.3**, image
**`122c6444e8aa770b6e12bcd1d1b902f488b370d8714afdecc0037c3efe8da194`**.
All six imports resolve. The final protocol matrix admits six valid callers and
rejects ten invalid callers; the four original admissions above were absent in
completed WK `115821Z`. These are scoped loads with unchanged native bodies and
verifier limits. No BPF program or differential workload executed; no whole-image
round was launched.

The original `prb_read_valid` rejects with `R1 must be referenced or trusted`
after 11 instructions. Its earlier WK own-body admission had an incomplete
closure. Zone/ringbuffer callers still require valid trusted producers; ordinary
kernel-global addresses supply neither an initialized object proof nor trust.
Three first-attempt harness expectations stopped before the intended check;
their failures remain recorded. The unrelated existing `guarded_left` suffix
control passes with WK's frozen plugin but fails under the newer byte-count
inference; the declaration fix changes only declarations.

[Key data](native-set-20261012.csv). Compressed raw:
`results/sc-native-set-20261012/` (kernel build, exact inputs, host controls,
five scoped KVM boots, objects, verifier logs and earlier failures). One console
notice corrupted the first final export; exact notice removal recovers all
38 members with a valid gzip CRC. The corrected runner's fresh export also
passes the full CRC/member check; both wire streams remain intact.
WK's next fresh L1 preparation uses `--native-set --kernel-build
.build/sc-native-set/image`; its libbpf archive is
`.build/sc-native-set/image/tools/bpf/resolve_btfids/libbpf/libbpf.a` through
`EBPFOS_LIBBPF_ARCHIVE`. The executable list currently registers the first six;
the larger ranked/native-boundary selection remains separate pending work.
