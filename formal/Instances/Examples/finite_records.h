#ifndef FORMAL_FINITE_RECORDS_H
#define FORMAL_FINITE_RECORDS_H
#include <stddef.h>
#include "epoch_words.h"
/* Cold stopped conversions. Separate live source/target arrays of count
 * records are the caller's contract; no checks enter any original leaf. */
void epoch_forward_population(struct epoch_new *target,const struct epoch_old *source,size_t count);
void epoch_return_population(struct epoch_old *target,const struct epoch_new *current,size_t count);
#endif
