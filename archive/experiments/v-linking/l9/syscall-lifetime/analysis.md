# Syscall holders retain stored private callbacks

Question: can a Source syscall holder initialize private callbacks through its
original stores, then release its rule and loader without freeing those callbacks?

Setup: the matched Linux guest, compiler, prepared inputs and commands are in
`config.json`. The existing Source fixture supplies a diagnostic syscall root
with the real Native register argument type. It obtains a fresh Native fixture
object from a file descriptor and calls its unpatchable constructor. That
constructor's original stores initialize method, delayed-work and timer function
fields. The existing shared component reader derives the private constructor and
callback members; the Source compiler packages the graph through the existing
image pipeline. The matching Native property ELF is a discovery input only.
The actual Native fixture remains the differential control.

Task views previously rejected every loaded graph containing private function
addresses. Removing that rejection alone could release code still referenced by
objects. Preparation now obtains the same independent code lease that operations
maps already use. Task-view retirement drops its binding references and hands the
code lease to the existing entry journal. There is no second journal or code
cache. The existing stack and escaped-address rules decide retirement. Failed
preparation unwinds the view and transfers any acquired lease through that same
path. The disabled-entry configuration has a matching empty release helper.
Everything added to the product runs during preparation or retirement. No entry
padding, Native text mapping, callback capture, wrapper, call-path check or owner
adoption is added.

| Control | Result |
|---|---|
| Previous kernel, same Source image | Trusted load and JIT succeed; publication rejects the address-taking graph |
| Shared Source discovery and compilation | Constructor and callback members stay private to the syscall holder |
| Selected group | Source root initializes private method, work and timer addresses |
| Independent group and preexisting Native object | Keep Native behavior |
| Rule removal and loader exit | Syscall returns to Native; retained object keeps private callbacks |
| Actual delayed work and timer, queued before removal | Execute private callbacks after removal and a retirement pause |
| Fresh object after rollback | Native callback addresses and behavior |
| Initializer-table caller-path control | Pass with the same kernel |
| Actual cold preparation/free functions with reference mocks | Independent code references survive view storage; allocation and file failures unwind |
| Entry linking disabled | Release header compiles and runs |

The raw baseline is `results/autobind-l9/syscall-holder-before-kvm/`; final real
KVM evidence is `results/autobind-l9/syscall-holder-final-kvm/`. The ordinary
verifier rejects the graph, including incomplete Native memory contracts and
argument write-authority requirements. The image loader records that raw failure
and retries in the trusted tier. Successful execution is trusted eBPF through
the upstream JIT, not a verified Source syscall admission. Host reference mocks
check cold ownership and failure paths only; they are not execution evidence.
An earlier disabled-header unit had an incomplete mock missing the boolean type;
its failure log is retained and the corrected mock passes.

Limits: the journal conservatively retains address-taken graphs indefinitely.
This change establishes no eventual reclamation or complete lifetime proof. The
retirement pause is a bounded test, not proof that every possible old frame has
drained. The new root is a diagnostic Source body, not the Linux implementation
of that syscall. Object constructors still perform the original callback stores;
work initialized outside the selected operation and arbitrary mutable-field
rebinding remain open. Existing paging and task-view restrictions remain. Full
Source ext4, socket, scheduler and workqueue acceptance is unfinished. No full
`make test`, census, coverage measurement or performance claim is made.

Conclusion: syscall views can retain private callback graphs independently of
rule storage and loader handles, using the existing code journal. This removes
the address-taking publication barrier without adding ordinary call-path work.
General L9 acceptance and L5 remain unfinished.
