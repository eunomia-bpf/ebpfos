#define _GNU_SOURCE
#include <stdatomic.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct object;
struct operations { unsigned (*read)(const struct object *); void (*destroy)(struct object *); };
struct object { const struct operations *operations; _Atomic unsigned references; };
struct old_object { struct object header; unsigned value; };
struct new_object { struct object header; uint64_t extra[4]; unsigned value; };
typedef struct object *(*constructor)(unsigned);

/* The versions perform their original direct field read. There is no
 * permission, layout or version check, and the operation table is immutable. */
static unsigned read_old(const struct object *object)
{ return ((const struct old_object *)object)->value; }
static unsigned read_new(const struct object *object)
{ return ((const struct new_object *)object)->value; }
static void destroy_old(struct object *object) { free(object); }
static void destroy_new(struct object *object) { free(object); }
static const struct operations old_operations = {read_old,destroy_old};
static const struct operations new_operations = {read_new,destroy_new};
static struct object *make_old(unsigned value)
{
 struct old_object *object = malloc(sizeof(*object));if(!object)abort();
 object->header = (struct object){&old_operations,1};object->value=value;return &object->header;
}
static struct object *make_new(unsigned value)
{
 struct new_object *object = malloc(sizeof(*object));if(!object)abort();
 object->header = (struct object){&new_operations,1};
 for(unsigned i=0;i<4;++i)object->extra[i]=i+100;
 object->value=value;return &object->header;
}
static _Atomic(constructor) factory = make_old;
static struct object *create(unsigned value) { return atomic_load(&factory)(value); }
/* Ordinary host reference ownership, shared by both versions. Calls do not
 * add a counter: a worker holds one existing reference for its whole batch. */
static struct object *get(struct object *object)
{ atomic_fetch_add(&object->references,1);return object; }
static unsigned put(struct object *object)
{
 if(atomic_fetch_sub(&object->references,1)==1){object->operations->destroy(object);return 1;}
 return 0;
}
struct batch { struct object *object; pthread_barrier_t *start,*half; uint64_t sum; unsigned freed; };
static void *reads(void *argument)
{
 struct batch *batch=argument;
 pthread_barrier_wait(batch->start);
 for(unsigned i=0;i<5000;++i)batch->sum+=batch->object->operations->read(batch->object);
 pthread_barrier_wait(batch->half);
 for(unsigned i=0;i<5000;++i)batch->sum+=batch->object->operations->read(batch->object);
 batch->freed=put(batch->object);return NULL;
}
int main(void)
{
 struct object *old=create(11);
 atomic_store(&factory,make_new);struct object *next=create(22),*alias=get(next);
 pthread_barrier_t start,half;
 if(pthread_barrier_init(&start,NULL,3)||pthread_barrier_init(&half,NULL,3))return 2;
 struct batch batches[2]={{get(old),&start,&half,0,0},{get(next),&start,&half,0,0}};
 pthread_t threads[2];
 if(pthread_create(&threads[0],NULL,reads,&batches[0])||pthread_create(&threads[1],NULL,reads,&batches[1]))return 2;
 pthread_barrier_wait(&start);
 if(put(old)||put(next))return 1;
 /* Returning the factory affects future objects, including a third object
  * absent from the old checkpoint. Existing operations keep their tables. */
 atomic_store(&factory,make_old);struct object *returned=create(33);
 if(alias->operations->read(alias)!=22||returned->operations->read(returned)!=33)return 1;
 pthread_barrier_wait(&half);
 if(pthread_join(threads[0],NULL)||pthread_join(threads[1],NULL))return 2;
 if(batches[0].sum!=110000||batches[1].sum!=220000||batches[0].freed!=1||batches[1].freed!=0)return 1;
 if(alias->operations->read(alias)!=22)return 1;
 if(put(alias)!=1||put(returned)!=1)return 1;
 pthread_barrier_destroy(&start);pthread_barrier_destroy(&half);
 printf("object layouts old=%zu new=%zu; read sums=110000,220000; returned value=33\n",sizeof(struct old_object),sizeof(struct new_object));
 puts("objects: immutable methods, transferred ownership, factory return and draining passed");return 0;
}
