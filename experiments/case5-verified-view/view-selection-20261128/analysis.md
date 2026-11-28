# Container function versions

Question: which functions on the container paths actually have a verified version in the retained 1622 view, and which later upstream fixes supply a userspace test that can distinguish the two arms?

Setup: frozen kernel c6426300d83284b1a41d6fc039ca20944912e017, existing Native and image, existing 1622 publication. `publication-1622.csv` joins the actual publication.json functions to the retained definition sources; its bound column is the publication result, not inferred reachability. This list has 1,368 verified functions, with 1,334 published entries. No new guest or image build has run for this selection.

The complete function list is in publication-1622.csv. Overlayfs includes ovl_permission, ovl_create_real, ovl_lookup_single, ovl_copy_xattr, ovl_get_nlink, ovl_get_origin_fh, ovl_check_setxattr, ovl_check_follow_redirect, ovl_get_index_name and the read/write/fsync helpers. The earlier memfd_pos pair does not exercise a replacement of the changed memfd function, so it supplies no positive example.

The first retained scan covers fs/overlayfs after the v7.1.8 release (2026-08-09). Upstream patch records are evidence only. A hunk-context name is a search candidate, not proof that a fix changes that definition. Merge patches can aggregate unrelated changes; subsequent scans omit multi-parent commits and retain the original evidence. No test is selected yet. The next step inspects fixes to the published VFS, memory and container helpers and records a commit/function/test rationale before submitting a guest.

Limits: a verified body is not a claim that every callee is verified or that a later semantic fix is already present. An unchanged buggy body need not produce a different userspace result merely because its tier is verified. The selection must establish the changed version and actual binding rather than assume the desired outcome.
