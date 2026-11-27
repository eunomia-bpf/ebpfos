# Independent result review (linux_memset_result_review)

Fresh read-only review inspected all ten guest archives, plan/source/site
records and scopes. It did not edit files or run tests/guests.

- Run status: valid completed ten-arm/five-pair cohort. All builds, ELF and
  validation checks, service return codes and five phase-integrity checks per
  arm are0; PG failed transactions0. Five candidates actually loaded verified1,
  trusted0, and linked/restored1 with publication/restoration error0. Four
  vCPUs/2048MiB are pinned to0-3. The parent case4-build scope contains the
  nested build cgroup and the controller moved outside before compilation.
- Tested prediction: contradicted for this version/workload. Raw-nanosecond
  paired build differences are +6.780913666,+19.257882332,+1.201071659,
  +256.005291224,+39.554124540s. Median +19.257882332s fails the prewritten<0
  rule: withdraw, not keep.
- Research value: a supporting negative result showing version admission,
  scoped publication, application completion, integrity and restoration.
- Paper impact: this C version and tinyconfig workload, not a universal
  slowdown or a rejection of the overall mechanism.
- Next decision for this cohort: retain every row and withdrawal, no repeat
  or extra cells. No first kept gain through11017.766606s after the profile-job
  anchor (3h03m37.767s); this is not time-to-first-kept-gain.

nginx/PG p99 are higher in each candidate pair; maximum candidate nginx p99 is
987.02ms. Host contention varies, especially pair3's190.156s control, and limits
precise causal attribution. Site14pending remains: verified is not a complete
equivalence proof. The initial profile is a114.331s invalid collection prefix
within429.990s BUILD and mixes co-running tasks. Publication has no per-entry
hit/branch count. Validation does not boot the generated vmlinux. These limits
remain beside the outcome and do not authorize another run of this cohort.
