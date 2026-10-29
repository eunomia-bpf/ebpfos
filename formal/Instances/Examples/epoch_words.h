#ifndef FORMAL_EPOCH_WORDS_H
#define FORMAL_EPOCH_WORDS_H
typedef unsigned int epoch_u32;
struct epoch_old {epoch_u32 key,private_word;};
struct epoch_new {epoch_u32 added,key,private_word;};
union epoch_payload {struct epoch_old old;struct epoch_new new;};
epoch_u32 epoch_old_key(const struct epoch_old *p);
epoch_u32 epoch_new_key(const struct epoch_new *p);
void epoch_new_write(struct epoch_new *p,epoch_u32 value);
void epoch_forward(struct epoch_new *target,const struct epoch_old *source);
void epoch_backward(struct epoch_old *target,const struct epoch_new *source);
#endif
