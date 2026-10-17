// SPDX-License-Identifier: GPL-2.0
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <sched.h>
#include <cstdio>
#include "abi.h"
int main()
{
 cpu_set_t cpus; CPU_ZERO(&cpus); CPU_SET(0, &cpus);
 if (sched_setaffinity(0, sizeof(cpus), &cpus)) return 2;
 int fd = open("/dev/px3-remote-tlb", O_RDWR);
 if (fd < 0) return 2;
 px3_request data = {};
 if (ioctl(fd, PX3_RUN, &data)) return 2;
 unsigned failures = data.carrier_error != 0, calls = 0, stale_reads = 0, stale_writes = 0, early_stale_reads = 0, early_stale_writes = 0;
 printf("PX3_REMOTE_MAPPING address=%llx pfn_a=%llx pfn_b=%llx original_pte=%llx b_pte=%llx carrier_error=%d\n",
        data.address,data.pfn_a,data.pfn_b,data.original_pte,data.b_pte,data.carrier_error);
 for (unsigned cpu = 1; cpu < 4; cpu++) for (unsigned phase = 0; phase < 2; phase++) {
  const auto &n = data.cell[(cpu-1)*2+phase];
  failures += n.calls != PX3_ROUNDS || n.queued != n.calls || n.pending_returns != n.calls ||
   n.callbacks != n.calls || n.callback_unlocked != n.calls || n.callback_pending != n.calls ||
   n.callback_irq_disabled != n.calls || n.callback_hard > n.calls || n.callback_context_changed ||
   n.warm_errors || n.pre_ack_errors || n.post_read_errors || n.post_write_errors ||
   n.context_changed || n.errors || n.timeouts || n.before != static_cast<int>(phase*2) || n.after != n.before ||
   n.early_read_a+n.early_read_b != n.calls || n.early_write_a+n.early_write_b != n.calls ||
   n.pre_read_a+n.pre_read_b != n.calls || n.pre_write_a+n.pre_write_b != n.calls;
  early_stale_reads += n.early_read_a; early_stale_writes += n.early_write_a;
  calls += n.calls; stale_reads += n.pre_read_a; stale_writes += n.pre_write_a;
  printf("PX3_REMOTE_CASE cpu=%u phase=%u calls=%llu queued=%llu pending_returns=%llu callbacks=%llu callback_unlocked=%llu callback_pending=%llu callback_hard=%llu callback_irq_disabled=%llu callback_context_changed=%llu warm_errors=%llu pre_ack_errors=%llu pre_read_a=%llu pre_read_b=%llu pre_write_a=%llu pre_write_b=%llu post_read_errors=%llu post_write_errors=%llu context_changed=%llu errors=%llu timeouts=%llu early_read_a=%llu early_read_b=%llu early_write_a=%llu early_write_b=%llu early_value=%016llx early_a=%016llx early_b=%016llx before=%d after=%d warm=%016llx pre_value=%016llx post_value=%016llx pre_a=%016llx pre_b=%016llx post_a=%016llx post_b=%016llx\n",
   cpu,phase,n.calls,n.queued,n.pending_returns,n.callbacks,n.callback_unlocked,n.callback_pending,
   n.callback_hard,n.callback_irq_disabled,n.callback_context_changed,n.warm_errors,n.pre_ack_errors,
   n.pre_read_a,n.pre_read_b,n.pre_write_a,n.pre_write_b,n.post_read_errors,n.post_write_errors,
   n.context_changed,n.errors,n.timeouts,n.early_read_a,n.early_read_b,n.early_write_a,n.early_write_b,n.early_value,n.early_a,n.early_b,n.before,n.after,n.warm,n.pre_value,n.post_value,n.pre_a,n.pre_b,n.post_a,n.post_b);
 }
 printf("PX3_REMOTE_DONE calls=%u pairs=%u stale_reads=%u stale_writes=%u early_stale_reads=%u early_stale_writes=%u failures=%u\n",calls,calls*3,stale_reads,stale_writes,early_stale_reads,early_stale_writes,failures);
 close(fd); return failures ? 2 : 0;
}
