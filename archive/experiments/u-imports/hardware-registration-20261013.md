# Existing hardware-service registration — paused by coordinator

[Later buffer/common-hook check](buffer-registration-20261013.md): kernel
f99b9b3df reuses the same syscall-only registration rule for the existing
buffer family. The new image de9f4517e75f also contains the earlier MSR/window
repair; actual KVM initcalls for both MSRs and the window now return0. Twelve
buffer proof services execute, twelve raw-tracepoint calls reject. This adds
no earlier original-caller admission credit: the final xstate check still
cannot open its unresolved __raw_xsave_addr dependency. The historical build
interruption and its lack of repaired-image evidence below remain unchanged.

The baseline WK image (`533673dfcfd0`) returns `-E2BIG` from all three
MSR/read, MSR/write and access-window initialization routines in a real KVM
boot with `initcall_debug`. These account for ten named U registration losses.
They use the syscall registration hook, whose fixed table is full; missing
raw-tracepoint registration was an incorrect initial diagnosis, withdrawn.

The kernel change uses the existing common registration hook and a shared
filter that permits the same syscall program type for exactly these services.
Unrelated IDs keep their own filters. Descriptor bytes, proof instructions,
argument/lifetime checks and every table/verifier limit remain unchanged.
Three changed kernel C files compile successfully with retained configured
Linux build commands. **Repaired registration and original caller admission
have not been measured.** A diagnostic relink failed on a retired command
file; its corrected successor was interrupted by the coordinator's priority
change. This change is committed as requested; it is not an accepted rule.

Raw: `results/u-hardware-registration-20261013/`; [six key records](hardware-registration-20261013.csv).
No execution differential, new KOperation or annotation; annotations +0 / total1.
Registration work now waits. U's only active tasks are `_find_next_bit` and
`pcpu_next_md_free_region`, with real-caller scoped KVM admission required.
The bitmap's wrapped index lacks an unrestricted finite source bound; the
allocator's synchronous loop split reaches a nullable metadata-pointer stop.
These two functions are not claimed admitted.
