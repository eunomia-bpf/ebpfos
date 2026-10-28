#define _GNU_SOURCE
#include <arpa/inet.h>
#include <errno.h>
#include <pthread.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

/* Version-private state is not a format/version discriminator. Both retained
 * readers perform their original direct load of the common field. */
struct record { uint32_t key, private_word; };
struct reply { uint32_t key, stored, reader; };
static struct record old_encode(uint32_t key) { return (struct record){key,1}; }
static struct record new_encode(uint32_t key) { return (struct record){key,0}; }
static uint32_t old_decode(const struct record *r) { return r->key; }
static uint32_t new_decode(const struct record *r) { return r->key; }
static uint32_t incompatible_decode(const struct record *r) { return r->key+r->private_word; }
static void fail(const char *what) { perror(what); exit(2); }
static void transfer(int fd,void *data,size_t size,int sending)
{
 char *p=data;
 while(size){ssize_t n=sending?write(fd,p,size):read(fd,p,size);
  if(n<0&&errno==EINTR)continue;
  if(n<=0)fail("transfer");
  p+=n;size-=(size_t)n;
 }
}
struct shared_job { struct record record; uint32_t (*decode)(const struct record *); uint32_t result; };
static void *shared_receive(void *arg)
{
 struct shared_job *job=arg;job->result=job->decode(&job->record);return NULL;
}
static void shared_delivery(struct record record,uint32_t (*decode)(const struct record *),uint32_t expected)
{
 /* The producer has finished. The record remains owned while another
  * module's reader runs; pthread join supplies ordinary ownership ordering. */
 struct shared_job job={.record=record,.decode=decode};pthread_t reader;
 if(pthread_create(&reader,NULL,shared_receive,&job)||pthread_join(reader,NULL))fail("pthread");
 if(job.result!=expected)exit(1);
}
static int listener(unsigned short *port)
{
 int fd=socket(AF_INET,SOCK_STREAM,0);if(fd<0)fail("socket");
 struct sockaddr_in a={.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
 if(bind(fd,(void *)&a,sizeof(a))||listen(fd,8))fail("listen");
 socklen_t n=sizeof(a);if(getsockname(fd,(void *)&a,&n))fail("getsockname");
 *port=ntohs(a.sin_port);return fd;
}
static int connect_to(unsigned short port)
{
 int fd=socket(AF_INET,SOCK_STREAM,0);if(fd<0)fail("socket");
 struct sockaddr_in a={.sin_family=AF_INET,.sin_port=htons(port),.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
 if(connect(fd,(void *)&a,sizeof(a)))fail("connect");
 return fd;
}
static uint32_t storage_request(unsigned short port,uint32_t operation,uint32_t key)
{
 int fd=connect_to(port);uint32_t request[2]={operation,key},stored;
 transfer(fd,request,sizeof(request),1);transfer(fd,&stored,sizeof(stored),0);close(fd);return stored;
}
static void storage(int fd)
{
 /* The protocol input contract supplies keys below 64. This is a persistent
  * service during worker changes, not a crash-durable database. */
 uint32_t cells[64]={0};
 for(;;){int client=accept(fd,NULL,NULL);if(client<0){if(errno==EINTR)continue;fail("accept");}
  uint32_t request[2];transfer(client,request,sizeof(request),0);
  if(request[0]==1)cells[request[1]]=1;
  uint32_t stored=cells[request[1]];transfer(client,&stored,sizeof(stored),1);close(client);
 }
}
#define WORKER(NAME, DECODER, VERSION) \
static void NAME(int fd,unsigned short store) \
{ \
 int client=accept(fd,NULL,NULL);if(client<0)fail("accept"); \
 struct record record;transfer(client,&record,sizeof(record),0); \
 uint32_t key=DECODER(&record); \
 struct reply reply={key,storage_request(store,1,key),VERSION}; \
 transfer(client,&reply,sizeof(reply),1);close(client); \
}
WORKER(old_worker,old_decode,1)
WORKER(new_worker,new_decode,2)
#undef WORKER
static void queued_delivery(int listen_fd,unsigned short port,unsigned short store,
 struct record record,void (*worker)(int,unsigned short),uint32_t expected_reader)
{
 int client=connect_to(port);
 transfer(client,&record,sizeof(record),1);
 /* All producer bytes have been submitted before the consumer version is
  * deployed. The original listening socket retains the pending connection. */
 pid_t child=fork();if(child<0)fail("fork");
 if(!child){worker(listen_fd,store);_exit(0);}
 struct reply reply;transfer(client,&reply,sizeof(reply),0);close(client);
 int status;if(waitpid(child,&status,0)!=child||!WIFEXITED(status)||WEXITSTATUS(status))exit(1);
 if(reply.key!=record.key||reply.stored!=1||reply.reader!=expected_reader)exit(1);
 printf("queued key=%u produced_before_deployment reader=%u stored=%u\n",reply.key,reply.reader,reply.stored);
}
int main(void)
{
 struct record old=old_encode(11),newer=new_encode(22);
 shared_delivery(old,new_decode,11);shared_delivery(newer,old_decode,22);
 puts("shared queue: old producer/new reader and new producer/old reader passed");
 /* A diagnostic of the incompatible original body, not a deployed runtime
  * guard or a claim that a native link-time checker exists. */
 uint32_t wrong=incompatible_decode(&old);if(wrong!=12)return 1;
 printf("neighbor-only mismatch: expected=%u decoded=%u\n",old.key,wrong);
 unsigned short store_port,node_port;int store_fd=listener(&store_port),node_fd=listener(&node_port);
 pid_t store=fork();if(store<0)fail("fork");if(!store){storage(store_fd);_exit(0);}
 queued_delivery(node_fd,node_port,store_port,old,new_worker,2);
 queued_delivery(node_fd,node_port,store_port,newer,old_worker,1);
 if(storage_request(store_port,0,11)!=1||storage_request(store_port,0,22)!=1)return 1;
 if(kill(store,SIGTERM))fail("kill");
 int status;if(waitpid(store,&status,0)!=store)fail("waitpid");
 close(node_fd);close(store_fd);
 puts("queued TCP: upgrade, retained-reader return and acknowledged storage passed");return 0;
}
