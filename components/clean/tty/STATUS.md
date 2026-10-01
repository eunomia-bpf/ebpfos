# Clean console tty write lane

- Source: `tty.bpf.c` implements canonical method 2 with bounded synchronous
  buffering, O_NONBLOCK forwarding, partial emit accounting and iterator rewind.
  V2 uses a 256-byte chunk instead of V1's 128-byte chunk. No bytes remain
  buffered between calls, so a quiesced V1→V2 swap has no state to migrate.
- Host-only evidence: `results/tty-20261001/host-build.log` records Clang
  18.1.3 BPF compilation of both versions. `kernel-btf.raw` contains
  `copy_from_iter` but neither missing effect. No guest execution claim.
- Blocker: the pinned L1 service set has neither `tty_emit` nor `iter_revert`.
  This lane is prohibited from editing `kernel/`; E1/R must add these generic
  typed effects and E3 must attach the BusyBox console fd to the route.
- Next: load on the stock verifier in a 4-vCPU guest, then run the
  continuous-output V1→V2 oracle with retired tty entries counted. The
  terminal service must account for tty output processing before the component
  can claim general tty write equivalence.
