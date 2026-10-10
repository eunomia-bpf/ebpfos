# Recoverable kernel loads returned through hard-interrupt entry state

The [hard-interrupt fault prototype](../../experiments/proto/hard-interrupt-faults/README.md)
executed two stock raw tracepoint readers from 768 real hard hrtimer
callbacks in KVM. They delivered all 1,536 compiled interrupt calls,
including 768 reads of a confirmed unmapped guard or a crossing word.
Native exception-table MOV controls recovered 384 interrupt faults.
Native load and complete compiled-entry boundaries preserved IRQ state,
preemption count and explicit RCU depth at inherited levels 0/1/2. Volatile
compiled RCU observations also matched before/after each read at wrapper
levels 1/2/3. Task controls exercised the same programs and addresses.

An IRQ-disabled context still needs the source load's exact fault contract.
The tested native fixup retained its initialized value and flag 1; the typed
compiled read returned zero, and the nofault helper returned zero/`-EFAULT`.
The missing mapping stayed missing. This recovery uses the exception path
and supplies no authority to access a live object or to sleep and populate
a page. Design P4/P7 in [design.md](../design.md) keeps instruction recovery
and entry context obligations together.

This is a bounded observation of native and compiled recovery at kernel
addresses, not a universal context proof. The samples check restored
boundaries; they do not measure every transient flag inside the handler,
NMI, sleeping page faults, concurrent reclamation or isolated load cost.
No product compiler, verifier, JIT or kernel change resulted.

Raw: `results/px3-hard-interrupt-faults-20261010-02/`; the committed CSV
is next to the prototype README. The excluded initial admission failure is
recorded in [the carried-index lesson](truncated-index-check-copy.md).
