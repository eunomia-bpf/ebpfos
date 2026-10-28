#define _GNU_SOURCE
#include <pthread.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

struct gates { pthread_barrier_t entered,release; };
struct object { unsigned value; };
/* This original operation has a blocking workload between two direct reads.
 * The waits coordinate the experiment; there is no version or safety test. */
static unsigned operation(const struct object *object,struct gates *gates)
{
 unsigned first=object->value;
 pthread_barrier_wait(&gates->entered);
 pthread_barrier_wait(&gates->release);
 return first+object->value;
}
struct work { const struct object *object;struct gates *gates;unsigned result; };
static void *worker(void *argument)
{
 struct work *work=argument;work->result=operation(work->object,work->gates);return NULL;
}
struct request { unsigned id,count;unsigned *private_edits;bool response; };
static int prepare(struct request *request,unsigned id,unsigned count)
{
 request->id=id;request->count=count;request->response=false;
 request->private_edits=malloc(count*sizeof(*request->private_edits));
 if(!request->private_edits)return 1;
 for(unsigned i=0;i<count;++i)request->private_edits[i]=i+100;
 return 0;
}
static void abort_request(struct request *request)
{
 free(request->private_edits);request->private_edits=NULL;request->response=true;
}
int main(void)
{
 struct object object={11};struct gates gates;pthread_t thread;
 if(pthread_barrier_init(&gates.entered,NULL,2)||pthread_barrier_init(&gates.release,NULL,2))return 1;
 struct work work={&object,&gates,0};
 if(pthread_create(&thread,NULL,worker,&work))return 2;
 pthread_barrier_wait(&gates.entered);
 /* The operation cannot return until the host releases it. Preparation and
  * private abort respond twice, reusing the identifier, before that release. */
 struct request first,second;
 if(prepare(&first,7,4))return 3;
 abort_request(&first);
 if(!first.response||first.private_edits)return 4;
 if(prepare(&second,7,4))return 5;
 abort_request(&second);
 if(!second.response||second.private_edits)return 6;
 puts("control-progress: two abort responses before operation release; identifier reused");
 pthread_barrier_wait(&gates.release);
 if(pthread_join(thread,NULL)||work.result!=22)return 7;
 if(pthread_barrier_destroy(&gates.entered)||pthread_barrier_destroy(&gates.release))return 8;
 printf("control-progress: original operation result=%u\n",work.result);return 0;
}
