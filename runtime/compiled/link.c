/* SPDX-License-Identifier: GPL-2.0-only */
/* Publication-time compatibility policy. No native services or call routing. */
#include "link.h"
#include <linux/errno.h>

static int equal(const ebpfos_u64 a[4], const ebpfos_u64 b[4])
{
 return !((a[0]^b[0]) | (a[1]^b[1]) | (a[2]^b[2]) | (a[3]^b[3]));
}

void ebpfos_link_begin(struct ebpfos_link_scan *scan,
                       const struct ebpfos_link_contract *required,
                       ebpfos_u64 export_count)
{
 for (unsigned int i = 0; i < 4; ++i) {
  scan->required.symbol[i] = required->symbol[i];
  scan->required.prototype[i] = required->prototype[i];
  scan->required.layouts[i] = required->layouts[i];
 }
 scan->selected = 0;
 scan->matches = 0;
 scan->finished = 0;
 scan->error = 0;
 scan->remaining = export_count;
}

int ebpfos_link_consider(struct ebpfos_link_scan *scan,
                         const struct ebpfos_link_contract *candidate,
                         ebpfos_u64 code_handle)
{
 if (scan->finished || !scan->remaining) return -EBUSY;
 if (scan->error) return scan->error;
 --scan->remaining;
 if (!equal(scan->required.symbol, candidate->symbol)) return 0;
 if (scan->matches) {
  scan->selected = 0;
  scan->error = -EEXIST;
  return scan->error;
 }
 scan->matches = 1;
 if (!equal(scan->required.prototype, candidate->prototype) ||
     !equal(scan->required.layouts, candidate->layouts)) {
  scan->error = -EPROTO;
  return scan->error;
 }
 scan->selected = code_handle;
 return 0;
}

int ebpfos_link_finish(struct ebpfos_link_scan *scan)
{
 if (!scan->error && scan->remaining) return -EAGAIN;
 scan->finished = 1;
 if (scan->error) return scan->error;
 if (!scan->matches) {
  scan->error = -ENOENT;
  return scan->error;
 }
 return 0;
}
