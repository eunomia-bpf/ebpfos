# TCP plan review, 2026-11-30

Fresh reviewer: tcp_plan_review. One review discussion; diagnostics inform
execution and do not select or remove results.

Initial response: native QEMU batching at5/10/20ms is a sound preflight,
distinct from netem delay/rate/loss. The execution uncertainty is actual
socket selection: --objects rejects task contexts and object binding uses
cgroup at the cold path. Connections precede publication. Confirm socket
epoch rebinding and candidate callback execution; do not substitute loader
receipts or cgroup membership for that observation. Frozen ownership-path
inspection continues while the independent RTT calibration runs.

Root action: calibration has no component publication and remains executable.
The component cohort needs executed socket-selection observations. Its
prepared entries remain preparation numbers, with no claimed execution.
