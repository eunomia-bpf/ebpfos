#define _GNU_SOURCE
#include <arpa/inet.h>
#include <errno.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/socket.h>
#include <sys/wait.h>
#include <unistd.h>

/* Separate node and storage processes communicate through TCP. The storage
 * service outlives node replacement. Machine/storage crashes are outside the
 * model; this is not a crash-durable database implementation. */
struct message { uint32_t operation, key, stored, version; };
static void fail(const char *what) { perror(what); exit(2); }
static void transfer(int fd, void *data, size_t size, int sending)
{
 char *p = data;
 while (size) {
  ssize_t n = sending ? write(fd,p,size) : read(fd,p,size);
  if (n < 0 && errno == EINTR) continue;
  if (n <= 0) fail("transfer");
  p += n; size -= (size_t)n;
 }
}
static int listener(unsigned short *port)
{
 int fd = socket(AF_INET,SOCK_STREAM,0); if (fd < 0) fail("socket");
 struct sockaddr_in a = {.sin_family=AF_INET,.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
 if (bind(fd,(void *)&a,sizeof(a)) || listen(fd,16)) fail("listen");
 socklen_t n=sizeof(a); if (getsockname(fd,(void *)&a,&n)) fail("getsockname");
 *port=ntohs(a.sin_port); return fd;
}
static struct message request(unsigned short port, struct message m)
{
 int fd=socket(AF_INET,SOCK_STREAM,0); if(fd<0) fail("socket");
 struct sockaddr_in a={.sin_family=AF_INET,.sin_port=htons(port),.sin_addr.s_addr=htonl(INADDR_LOOPBACK)};
 if(connect(fd,(void *)&a,sizeof(a))) fail("connect");
 transfer(fd,&m,sizeof(m),1); transfer(fd,&m,sizeof(m),0); close(fd); return m;
}
static void storage(int fd)
{
 unsigned char cells[64]={0};
 for (;;) {
  int client=accept(fd,NULL,NULL); if(client<0) {if(errno==EINTR)continue;fail("accept");}
  struct message m; transfer(client,&m,sizeof(m),0);
  /* Key range is a client protocol precondition, not an upgrade guard. */
  if(m.operation==1) cells[m.key]=1;
  m.stored=cells[m.key]; transfer(client,&m,sizeof(m),1); close(client);
 }
}
/* Separate compiled worker implementations. Version selection happens once
 * during deployment; each request executes its version's ordinary loop. */
#define WORKER(NAME, VERSION) \
__attribute__((noinline,noreturn)) static void NAME(int fd,unsigned short store) \
{ \
 for (;;) { \
  int client=accept(fd,NULL,NULL);if(client<0){if(errno==EINTR)continue;fail("accept");} \
  struct message m; transfer(client,&m,sizeof(m),0); \
  m=request(store,m); m.version=VERSION; \
  transfer(client,&m,sizeof(m),1); close(client); \
 } \
}
WORKER(old_worker,1)
WORKER(new_worker,2)
#undef WORKER
static pid_t node(int fd,unsigned short store,unsigned version)
{
 pid_t child=fork(); if(child<0)fail("fork"); if(child)return child;
 if(version==1)old_worker(fd,store);
 new_worker(fd,store);
}
static void stop(pid_t child)
{
 if(kill(child,SIGTERM))fail("kill");
 int status;if(waitpid(child,&status,0)!=child)fail("waitpid");
}
int main(void)
{
 unsigned short store_port,ports[2];
 int store_fd=listener(&store_port),fds[2]={listener(&ports[0]),listener(&ports[1])};
 pid_t store=fork();if(store<0)fail("fork");if(!store)storage(store_fd);
 pid_t nodes[2]={node(fds[0],store_port,1),node(fds[1],store_port,2)};
 const unsigned versions[3][2]={{1,2},{2,2},{1,2}};
 for(unsigned phase=0;phase<3;++phase){
  /* Check retained work before new writes can mask a lost store. */
  if(phase){
   for(unsigned i=0;i<64;++i){
    struct message m=request(ports[0],(struct message){.operation=0,.key=i});
    if(m.stored!=1||m.version!=versions[phase][0])return 1;
   }
  }
  pid_t clients[2];
  for(unsigned t=0;t<2;++t){
   clients[t]=fork();if(clients[t]<0)fail("fork");
   if(!clients[t]){
    for(unsigned i=0;i<64;++i){
     struct message m=request(ports[t],(struct message){.operation=1,.key=i});
     if(m.stored!=1||m.version!=versions[phase][t])_exit(1);
    }
    _exit(0);
   }
  }
  for(unsigned t=0;t<2;++t){int status;if(waitpid(clients[t],&status,0)!=clients[t]||!WIFEXITED(status)||WEXITSTATUS(status))return 1;}
  for(unsigned i=0;i<64;++i){
   struct message m=request(ports[0],(struct message){.operation=0,.key=i});
   if(m.stored!=1||m.version!=versions[phase][0])return 1;
  }
  printf("rolling phase=%u node0=%u node1=%u retained_storage=all_acknowledged_keys\n",phase,versions[phase][0],versions[phase][1]);
  if(phase<2){stop(nodes[0]);nodes[0]=node(fds[0],store_port,versions[phase+1][0]);}
 }
 stop(nodes[0]);stop(nodes[1]);stop(store);
 puts("rolling: concurrent TCP nodes, upgrade and old-reader return passed");return 0;
}
