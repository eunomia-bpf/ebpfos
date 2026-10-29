#include "epoch_words.h"
#ifndef EPOCH_ARGUMENT
#define EPOCH_ARGUMENT
#endif
/* Original ordinary leaf bodies, unchanged between native and BPF builds.
 * Static BTF nonnull/sized-memory contracts suffice; no added verifier-scope
 * option, loop contract or call-path guard is used by any leaf. */
__attribute__((noinline)) epoch_u32 epoch_old_key(const struct epoch_old *p EPOCH_ARGUMENT) {return p->key;}
__attribute__((noinline)) epoch_u32 epoch_new_key(const struct epoch_new *p EPOCH_ARGUMENT) {return p->key;}
__attribute__((noinline)) void epoch_new_write(struct epoch_new *p EPOCH_ARGUMENT,epoch_u32 value) {p->key=value;}
#ifndef EPOCH_BPF
/* Cold native illustrations on distinct source/target objects. These helpers
 * are not asserted to have a checked whole-function compiler certificate. */
void epoch_forward(struct epoch_new *target,const struct epoch_old *source)
{*target=(struct epoch_new){7,source->key,source->private_word};}
void epoch_backward(struct epoch_old *target,const struct epoch_new *source)
{*target=(struct epoch_old){source->key,source->private_word};}
#endif
