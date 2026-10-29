#include "finite_records.h"
/* Native illustrations of the finite-record algorithm. Lean proves its byte
 * semantics; extraction of these C loops and native allocation stays open. */
void epoch_forward_population(struct epoch_new *target,const struct epoch_old *source,size_t count)
{for(size_t i=0;i<count;++i)epoch_forward(target+i,source+i);}
void epoch_return_population(struct epoch_old *target,const struct epoch_new *current,size_t count)
{for(size_t i=0;i<count;++i)epoch_backward(target+i,current+i);}
