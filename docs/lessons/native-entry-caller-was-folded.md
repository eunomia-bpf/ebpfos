# An entry patch had no caller left to observe it

The [entry-slot mechanism](../../experiments/sc-static-calls/NATIVE-ENTRY-SLOTS-20261017.md) reaches its generation-two output check with a successful cold switch, then returns 17 where the diagnostic expects 58. The native zero-argument fixture is marked `noinline`, but LLVM folds the caller to its constant result. Disassembly of `sc_slot_ioctl` contains calls to the other eight targets and no call to `sc_slot_fixture_0`.

An empty compiler memory barrier retains the BPF loader call. On the native side it retains the call but the join still substitutes constant 17 for its result. A volatile typed function pointer in the native caller preserves both the call and its returned value. `noinline` alone does not prevent interprocedural constant-return folding. The final caller's disassembly and KVM results must establish that this correction reached the actual image. This changes the test family only; all 56 original scheduler inputs retain their bodies.

Raw `results/sc-slot-consumer-20261017/` retains `folded-native-caller.json.gz`, the failed `kvm-corrected/` output and the subsequent corrected image/guest. Its adjacent analysis and CSV distinguish site discovery, fixture publication and original-function admission. The successful first-generation result equals the native constant, so it alone cannot establish that this caller entered the compiled body.

The final linked caller retains an indirect call and stores its returned value. The separate native boot and full nine-entry KVM test pass, including all tagged generations, reordered rebinding, mixed-backend rollback and concurrent switching. The analysis retains the failed call-elimination and retained-call/constant-result variants separately.
