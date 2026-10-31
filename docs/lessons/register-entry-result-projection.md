# A projected C view lost the original register entry

The [source-preservation PoC](../../experiments/p-compiler/register-entry-preservation/analysis.md)
retains the October 31 negative control: batch projection changes an assembly
entry returning both a scalar and its unchanged RSP input into a scalar-only
function. Creating an original-entry clone later in AOT packaging copies that
already reduced function; its argument and result registers cannot be inferred
from the remaining C prototype.

The existing shared assembly result module now creates the C-callable clone
before projection. Both batch and standalone lifters keep the original entry's
full translated body and explicit input/output register locations. Only the
callable view receives result/argument projection. Existing source calls bind
the view directly, without a forwarding call.

Focused original-body, batch, standalone and AOT packaging controls pass.
The existing real KVM RCX-copy fixture exports and executes the trusted C
caller/view, matching the native C/assembly oracle. The actual original-entry
JIT export still refuses with errno 95 and keeps that function native in place.
This is source preservation, not completed original-convention JIT emission.
Register locations alone do not prove clobbers, flags, frame or caller-context
requirements. The analysis and CSV retain the raw failures and final guest.

An initial KVM setup used the older detached exporter without `jit_error` in
its CSV. It returned failure for the expected JIT refusal. The existing SECTION
exporter records that decision correctly; changing the consumer did not turn
the original entry into an exported body. Keep transport failure distinct from
a genuine compiler/JIT body decision, and check the preserved original type
before testing a later calling-convention implementation.
