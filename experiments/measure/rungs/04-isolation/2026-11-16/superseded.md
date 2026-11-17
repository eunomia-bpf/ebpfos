# Superseded by 2026-11-16-09

This run's `refusal-histogram.csv` records the whole image as one bucket:

    class,definitions,top_cause,causes,examples
    other,31746,unrecorded verifier rejection,1,BUG_func; HAS_UNMAPPED_ID; IO_APIC_get_PCI_irq_vector

Every definition lands in `other` with a single `unrecorded verifier
rejection`, so the file says nothing about why anything was refused.

`2026-11-16-09/` classifies the same image's 31,748 definitions into 18
classes (the largest, `pointer_provenance`, 4,073 definitions / 157 causes).
Read its `refusal-histogram.csv` instead.

Marked superseded by CONFIGS, 2026-11-17, on the coordinator's instruction.
The raw output above is unchanged and stays where it is.
