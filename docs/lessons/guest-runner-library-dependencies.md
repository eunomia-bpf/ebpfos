# A present guest runner still needed its ELF interpreter

The [checked user-read family/CSVs](../../experiments/p-asm-files/native-user-read-20261013.md)
copied an executable into a BusyBox-only initramfs, but `/execute` reported
“not found”: its dynamic ELF interpreter was absent. That completed guest
ran zero cases. Building statically then exposed libelf's zstd compression
dependency; adding the actual `-lzstd` link dependency produced the runnable
artifact. Both failures remain in `results/p-native-user-read-20261013/`.

File presence and executable mode do not establish loadability. Package the
actual interpreter/libraries or use a complete static link for this transport;
do not classify missing runtime dependencies as compiler/verifier failures.
The corrected native and compiled guests match 1,408 records and exit.

This is an infrastructure recurrence to detect during runner preparation,
not a reason to change kernel semantics, verifier budgets or program bytes.
[Execution evidence](../../AGENTS.md) governs the recorded claim.

The [October16 literal-format boundary family/CSVs](../../experiments/p-asm-files/native-literal-words-20261016/analysis.md)
repeats the static libelf `ZSTD_*` link failure. Retaining `-lzstd` after
libelf builds the real loader; its KVM run executes the new checked native
entry. The failed and corrected link commands are retained with the family
raw, separately from the later intentional wrong-prototype refusal.

The [October19 accepted-generation run](../../experiments/rt-live/memory-generation-20261019-01-analysis.md) repeats this with a dynamically linked application and absent libelf/libzstd in the guest. Native exits127;the whole initial pair gets no execution credit. The application was also rebuilt during active staging and restored,so its attempt remains diagnostic regardless of individual outputs. Retain both binaries and launch commands,and start the corrected static application in fresh work/output paths. The final fixed pairs pass;no verifier or kernel change was needed.
