# Field permission does not verify the value stored into it

The experimental typed-memory hook admits `*(list->next).prev = 7` when the field
table grants `list_head.prev`; missing or wrong-field tables reject. The admitted
case was never executed. Evidence: calibration 0–3 in
`results/proto-typed-memory-gap-sysfs-20261010/guest-output.tar.gz`.
The hook sees the destination type/offset/width, not the stored-value register or
current subprogram. A field table alone cannot establish the design's typed
memory safety; U owns the model decision, and stock semantics remain required.
