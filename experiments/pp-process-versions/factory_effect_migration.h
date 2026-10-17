/* BTF-generated; caller supplies disjoint, live, stable source and inactive destination. */
#include "factory_effect_layout.h"
_Static_assert(sizeof(struct rt_effect_old)==16,"BTF object extent");
_Static_assert(__builtin_offsetof(struct rt_effect_old,accepted)==0,"BTF member offset");
_Static_assert(__builtin_offsetof(struct rt_effect_old,delivered)==8,"BTF member offset");
_Static_assert(sizeof(struct rt_effect_new)==24,"BTF object extent");
_Static_assert(__builtin_offsetof(struct rt_effect_new,reserved)==0,"BTF member offset");
_Static_assert(__builtin_offsetof(struct rt_effect_new,delivered)==8,"BTF member offset");
_Static_assert(__builtin_offsetof(struct rt_effect_new,accepted)==16,"BTF member offset");
int rt_migrate_forward(const struct rt_effect_old *restrict source, struct rt_effect_new *restrict target) {
 if (!source || !target) return -22;
 __builtin_memset(target,0,sizeof(*target));
 __builtin_memcpy(&target->delivered,&source->delivered,sizeof(target->delivered));
 __builtin_memcpy(&target->accepted,&source->accepted,sizeof(target->accepted));
 target->reserved=0ULL;
 return 0;
}
int rt_migrate_reverse(const struct rt_effect_new *restrict source, struct rt_effect_old *restrict target) {
 if (!source || !target) return -22;
 if (source->reserved!=0ULL) return -34;
 __builtin_memset(target,0,sizeof(*target));
 __builtin_memcpy(&target->delivered,&source->delivered,sizeof(target->delivered));
 __builtin_memcpy(&target->accepted,&source->accepted,sizeof(target->accepted));
 return 0;
}
