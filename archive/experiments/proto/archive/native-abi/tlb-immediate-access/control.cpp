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
 int fd = open("/dev/px3-tlb-immediate", O_RDWR);
 if (fd < 0) return 2;
 px3_request data = {};
 if (ioctl(fd, PX3_RUN, &data)) return 2;
 unsigned failures = 0, calls = 0, hard = 0, stale_reads = 0, stale_writes = 0;
 for (unsigned cpu = 0; cpu < 4; cpu++) {
  const auto &m = data.mapping[cpu];
  failures += !m.mapped || !(m.cr0 & (1ULL << 16)) || m.pfn_a == m.pfn_b;
  printf("PX3_IMMEDIATE_MAPPING cpu=%u address=%llx pfn_a=%llx pfn_b=%llx original_pte=%llx ro_pte=%llx b_pte=%llx cr0=%llx cr4=%llx parent_depth=%d mapped=%u\n",
         cpu,m.address,m.pfn_a,m.pfn_b,m.original_pte,m.ro_pte,m.b_pte,m.cr0,m.cr4,m.parent_depth,m.mapped);
  for (unsigned target = 0; target < 3; target++) for (unsigned flush = 0; flush < 2; flush++)
   for (unsigned phase = 0; phase < 2; phase++) {
    unsigned index = cpu * 12 + target * 4 + flush * 2 + phase;
    const auto &n = data.cell[index];
    failures += n.calls != PX3_ROUNDS || n.errors || n.warm_errors || n.context_changed ||
                n.irq_disabled != n.calls || n.hard > n.calls ||
                n.before != m.parent_depth + static_cast<int>(phase*2) || n.after != n.before ||
                n.read_a+n.read_b+n.read_faults != n.calls || n.write_a+n.write_b+n.write_faults != n.calls;
    if (flush) failures += n.stale_reads || n.stale_writes;
    calls += n.calls; hard += n.hard; stale_reads += n.stale_reads; stale_writes += n.stale_writes;
    printf("PX3_IMMEDIATE_CASE cpu=%u target=%u flush=%u phase=%u calls=%llu errors=%llu warm_errors=%llu context_changed=%llu hard=%llu irq_disabled=%llu before=%d after=%d warm=%016llx value=%016llx read_status=%lld store_status=%lld a=%016llx b=%016llx read_a=%llu read_b=%llu read_faults=%llu write_a=%llu write_b=%llu write_faults=%llu stale_reads=%llu stale_writes=%llu\n",
           cpu,target,flush,phase,n.calls,n.errors,n.warm_errors,n.context_changed,n.hard,n.irq_disabled,n.before,n.after,
           n.warm,n.value,n.read_status,n.store_status,n.a,n.b,n.read_a,n.read_b,n.read_faults,n.write_a,n.write_b,n.write_faults,n.stale_reads,n.stale_writes);
   }
 }
 printf("PX3_IMMEDIATE_DONE calls=%u hard_calls=%u stale_reads=%u stale_writes=%u failures=%u\n",calls,hard,stale_reads,stale_writes,failures);
 close(fd); return failures ? 2 : 0;
}
