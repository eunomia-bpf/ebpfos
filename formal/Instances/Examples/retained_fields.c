#define _GNU_SOURCE
#include <pthread.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct original { unsigned value; };
struct extended { unsigned extra, value; };
typedef unsigned (*reader)(const void *);

/* These bodies contain their original direct field loads. Their pointers and
 * code are selected once at the joined phase boundary, without a layout test. */
static unsigned read_original(const void *object)
{ return ((const struct original *)object)->value; }
static unsigned read_extended(const void *object)
{ return ((const struct extended *)object)->value; }

struct work { const void *object; reader read; pthread_barrier_t *start; uint64_t sum; };
static void *worker(void *argument)
{
 struct work *work=argument;
 pthread_barrier_wait(work->start);
 for(unsigned i=0;i<10000;++i)work->sum+=work->read(work->object);
 return NULL;
}
static int phase(const void *object,reader read,unsigned expected)
{
 pthread_barrier_t start;pthread_t threads[2];struct work work[2];
 if(pthread_barrier_init(&start,NULL,3))return 1;
 for(unsigned i=0;i<2;++i){
  work[i]=(struct work){object,read,&start,0};
  if(pthread_create(&threads[i],NULL,worker,&work[i]))abort();
 }
 pthread_barrier_wait(&start);
 for(unsigned i=0;i<2;++i){
  if(pthread_join(threads[i],NULL))abort();
  if(work[i].sum!=(uint64_t)expected*10000)return 1;
 }
 return pthread_barrier_destroy(&start)!=0;
}

int main(void)
{
 struct original *old=malloc(sizeof(*old));if(!old)return 1;
 old->value=11;
 if(phase(old,read_original,11))return 2;
 /* Both original workers have drained. Transfer retained data, initialize
  * the private field, then install the new pointer/code for future workers. */
 struct extended *next=malloc(sizeof(*next));if(!next)return 3;
 next->extra=99;next->value=old->value;free(old);
 if(next->extra!=99||next->value!=11)return 4;
 next->extra=123;next->value=22;
 if(phase(next,read_extended,22))return 5;
 /* Representation return converts current data, rather than an old snapshot. */
 struct original *returned=malloc(sizeof(*returned));if(!returned)return 6;
 returned->value=next->value;free(next);
 if(phase(returned,read_original,22))return 7;
 printf("retained-fields: offsets=%zu/%zu default=99 private-write=123 return=%u\n",
  offsetof(struct original,value),offsetof(struct extended,value),returned->value);
 free(returned);return 0;
}
