# Reset info buffer lengths before requesting only JIT bytes

A first `bpf_obj_get_info_by_fd` query returns translated and JIT lengths. If
that same struct is reused with only a JIT buffer supplied, its nonzero
translated length still requests a copy to the absent translated buffer. The
bootstrap exporter failed that query. A fresh struct with only JIT length and
buffer succeeded and exported the exact 27 bytes. No extra validation rule is
needed; this is API usage in the isolated prototype.

Evidence: failed setup in `results/px3-bootstrap-20261010-01/`; successful
query and KVM execution in `-02/`,
`experiments/proto/bootstrap-precompiled/export.cpp`. Prototype scope remains
in `AGENTS.md`.
