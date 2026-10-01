# U status

- Works: ELF/LLVM undefined-symbol inventory and BTF-rendered native wrapper
  candidates from four unchanged Linux translation units. C generator builds
  with `-Werror`; LLVM/BPF compiler is Ubuntu clang 18.1.3.
- M2's generic arena ABI pass now emits the complete dummy BPF ELF after
  packing the six-argument call; raw `results/u-imports-round2-20261001/`.
  Its 25 effective imports include the packed call and arena kfuncs.
- Raw evidence: `results/u-imports-repro-20261001/` (`bindings.tsv`,
  `candidates.c`, compile logs); guest probe in `results/u-imports-20261001/`
  (`guest.log`, `qemu-exit-code.txt`). Guest:
  Linux 7.1.8-00156-gdffaffb6e134-dirty, four vCPUs, stock verifier logic.
- Counts: eventfd 28 imports/25 BTF function prototypes; pipe 65/58;
  brd 33/26; dummy 23/19. Total 149 occurrences, 117 distinct names.
  No new native import is safely bound automatically yet; 10 occurrences
  already name existing L1 effects and need no generated wrapper.
- Guest: source-derived `round_pipe_size` verified. `eventfd_read` failed
  libbpf open on `.spinlock.text`; `anon_pipe_read` on `mutex_lock`;
  `brd_submit_bio` on `xas_load`; dummy provider on an L1 net effect.
  No newly generated candidate was loaded or executed.
- Blocked: BTF prototypes lack ownership, lifetime, sleepability and lock
  semantics. `KF_ACQUIRE`/`KF_RELEASE` cannot annotate the unchanged void
  lock/unlock signatures; a generated guard protocol is required.
- The packed dummy ELF still has unresolved native imports and pointer
  provenance; it is a diagnostic object, not a verified component.
- Next: obtain machine-readable ownership/effect contracts from the planner
  and arch port, then register only candidates with validated contracts;
  regenerate the four bindings and retry guest admission.
