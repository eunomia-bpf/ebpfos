/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef EBPFOS_COMPILED_LINK_H
#define EBPFOS_COMPILED_LINK_H
typedef unsigned long long ebpfos_u64;

/* SHA256 of the compiler's canonical symbol, BTF callable prototype, and
 * interface type-version dictionary. This is compatibility metadata, not
 * verifier evidence. The loader separately owns verified code references.
 */
struct ebpfos_link_contract {
 ebpfos_u64 symbol[4], prototype[4], layouts[4];
};
struct ebpfos_link_scan {
 struct ebpfos_link_contract required;
 ebpfos_u64 selected;
 unsigned int matches, finished;
 int error;
 ebpfos_u64 remaining;
};

/* One manager owns a scan. Iterate the complete export registry in bounded
 * steps before publication. export_count comes from that immutable registry;
 * finish refuses a scan with remaining exports. Registry size has no imposed maximum here.
 * No ordinary component call invokes these functions.
 */
void ebpfos_link_begin(struct ebpfos_link_scan *, const struct ebpfos_link_contract *,
                       ebpfos_u64 export_count);
int ebpfos_link_consider(struct ebpfos_link_scan *, const struct ebpfos_link_contract *,
                         ebpfos_u64 code_handle);
int ebpfos_link_finish(struct ebpfos_link_scan *);
#endif
