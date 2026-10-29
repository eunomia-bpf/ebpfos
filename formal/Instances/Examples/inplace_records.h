#ifndef FORMAL_INPLACE_RECORDS_H
#define FORMAL_INPLACE_RECORDS_H
#include <stddef.h>
#include <stdint.h>
/* Cold stopped conversion on one live uint32_t array. The caller supplies
 * capacity for 3*count words, machine-address fit, lifetime and no concurrent
 * access. Original ordinary readers/writers gain no guards or adapters. */
void inplace_grow(uint32_t *words,size_t count,uint32_t added);
void inplace_compact(uint32_t *words,size_t count);
void inplace_return_clear(uint32_t *words,size_t count);
#endif
