/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_POLICY_SELECTION_H
#define RT_POLICY_SELECTION_H
#include <stdint.h>
#include <stdlib.h>
#include <errno.h>
/* Cold application-window selection. This neither admits code nor supplies
 * compatibility: every chosen capability still uses ordinary checked linking.
 * Freeze the result before validation; do not feed validation costs back here. */
struct rt_policy_sample {unsigned group,policy;uint64_t cost;};
struct rt_policy_choice {unsigned policy,samples;uint64_t median;};
static inline int rt_policy_cost_order(const void *a,const void *b)
{uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return (x>y)-(x<y);}
static inline int rt_policy_choose(const struct rt_policy_sample *samples,size_t count,
 unsigned group,unsigned policies,struct rt_policy_choice *choice)
{
 if(!samples||!count||!policies||!choice||count>SIZE_MAX/sizeof(uint64_t))return -EINVAL;
 uint64_t *costs=malloc(count*sizeof(*costs));if(!costs)return -ENOMEM;
 struct rt_policy_choice best={};
 for(unsigned policy=1;policy<=policies;++policy){size_t n=0;
  for(size_t i=0;i<count;++i)if(samples[i].group==group&&samples[i].policy==policy)costs[n++]=samples[i].cost;
  if(!n){free(costs);return -ENODATA;}
  qsort(costs,n,sizeof(*costs),rt_policy_cost_order);
  uint64_t median=costs[n/2];if(!(n&1)){uint64_t lower=costs[n/2-1];median=lower+(median-lower)/2;}
  if(!best.policy||median<best.median)best=(struct rt_policy_choice){policy,n,median};
 }
 free(costs);*choice=best;return 0;
}
#endif
