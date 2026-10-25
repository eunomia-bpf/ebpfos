// SPDX-License-Identifier: GPL-2.0-only
/* Packaged SQLite writers sharing a live inode across cooperative view trials. */
#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <string.h>
#include <stdint.h>
#include <signal.h>
#include "../../../runtime/link/include/cooperative_views.h"
#include "cli_process.h"
#include "effect_trials.h"
#include "inverse_trials.h"
#include "memory_unmap.h"
#define ROUNDS 4
static int crash_writer;
static int effect_trials;
static int inverse_failures;
static int memory_unmap;
static int controller_unlink;
static int controller_generation;
struct channels {int command[2],reply[2];};
static int byte(int fd,char *value,int sending){
 ssize_t n;do{n=sending?write(fd,value,1):read(fd,value,1);}while(n<0&&errno==EINTR);return n!=1;
}
static int child_id(int fd,pid_t *child,int sending){
 size_t left=sizeof(*child);char *p=(char*)child;
 while(left){ssize_t n=sending?write(fd,p,left):read(fd,p,left);if(n<0&&errno==EINTR)continue;if(n<=0)return 1;p+=n;left-=n;}return 0;
}
static int line(struct held_cli *cli,const char *wanted){
 char *text=NULL;size_t size=0;ssize_t got=getline(&text,&size,cli->output);int bad=got<0||strcmp(text,wanted);
 if(bad)fprintf(stderr,"child %d wanted %s got %s\n",cli->pid,wanted,got>=0?text:"EOF");free(text);return bad;
}
static int send_sql(struct held_cli *cli,const char *text){return fputs(text,cli->input)<0||fflush(cli->input);}
static int select_view(struct rt_cooperative_views *v,unsigned index,int compiled){return compiled?(rt_cooperative_begin(v,index)||rt_cooperative_finish(v,1)):0;}
static int sleeping_retry(pid_t child,long *observed){
 char path[80],text[256];snprintf(path,sizeof(path),"/proc/%d/syscall",child);
 for(unsigned i=0;i<1000;++i){FILE *f=fopen(path,"r");if(!f)return 1;size_t n=fread(text,1,sizeof(text)-1,f);fclose(f);text[n]=0;
  /* x86-64 nanosleep/clock_nanosleep: record the actual blocked syscall,
   * rather than depending on the unwinder's optional wchan symbol. */
  if(sscanf(text,"%ld",observed)==1&&(*observed==35||*observed==230))return 0;usleep(1000);}
 fprintf(stderr,"pending child %d syscall snapshot: %s\n",child,text);return 1;
}
static int alias_check(int fd,void *first,void *second){
 unsigned char data[4096];struct stat a,b;
 return fstat(fd,&a)||stat("/shared.db",&b)||a.st_dev!=b.st_dev||a.st_ino!=b.st_ino||
  pread(fd,data,sizeof(data),0)!=sizeof(data)||memcmp(first,data,sizeof(data))||memcmp(second,data,sizeof(data));
}
static int worker(unsigned group,int fd,struct channels channels[2],int compiled){
 if(setpgid(0,0))return 10;
 for(unsigned g=0;g<2;++g){close(channels[g].command[1]);close(channels[g].reply[0]);if(g!=group){close(channels[g].command[0]);close(channels[g].reply[1]);}}
 struct rt_cooperative_views views={};if(compiled&&rt_cooperative_open(&views,"/task-manager.o"))return 11;
 unsigned selected=group+1;if(select_view(&views,selected,compiled))return 12;
 void *a=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,0),*b=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,0);
 if(a==MAP_FAILED||b==MAP_FAILED)return 13;
 struct held_cli cli={};if(cli_hold(&cli))return 14;
 if(send_sql(&cli,".bail on\n.open /shared.db\n.timeout 15000\nPRAGMA mmap_size=1073741824;\nSELECT sum(v) FROM counters;\n")||line(&cli,"1073741824\n")||line(&cli,"0\n"))return 15;
 char path[128];snprintf(path,sizeof(path),"/output/mutable-%u.csv",group);FILE *out=fopen(path,"w");if(!out)return 16;
 fprintf(out,"group,round,check,pid,pgrp,child_pid,version,errors\n");int errors=0;unsigned round=0;
 struct stat object;if(fstat(fd,&object))return 16;
 snprintf(path,sizeof(path),"/output/object-%u.csv",group);FILE *identity=fopen(path,"w");if(!identity)return 16;
 fprintf(identity,"group,device,inode,bytes,aliases,errors\n%u,%llu,%llu,%llu,2,0\n",group,(unsigned long long)object.st_dev,(unsigned long long)object.st_ino,(unsigned long long)object.st_size);fclose(identity);
 snprintf(path,sizeof(path),"/output/waits-%u.csv",group);FILE *waits=fopen(path,"w");if(!waits)return 16;
 fprintf(waits,"group,round,child_pid,syscall\n");
 FILE *effects=NULL;if(effect_trials){snprintf(path,sizeof(path),"/output/effects-%u.csv",group);effects=fopen(path,"w");if(!effects)return 16;fprintf(effects,"group,round,check,exercised,rc,expected,errors\n");}
 FILE *inverse=NULL;if(inverse_failures){snprintf(path,sizeof(path),"/output/inverse-%u.csv",group);inverse=fopen(path,"w");if(!inverse)return 16;fprintf(inverse,"group,check,exercised,rc,expected,remaining,active,published,errors\n");}
 FILE *unmap=NULL;if(memory_unmap){snprintf(path,sizeof(path),"/output/unmap-%u.csv",group);unmap=fopen(path,"w");if(!unmap)return 16;fprintf(unmap,"group,version,check,errors\n");}
#define CHECK(name,expression) do{int bad=(expression)!=0;errors+=bad;fprintf(out,"%u,%u,%s,%d,%d,%d,%u,%d\n",group,round,name,getpid(),getpgrp(),cli.pid,compiled?selected:0,bad);fflush(out);if(bad)return 30;}while(0)
 CHECK("initial-alias",alias_check(fd,a,b));char response='R';if(byte(channels[group].reply[1],&response,1)||child_id(channels[group].reply[1],&cli.pid,1))return 17;
 for(;;){char command;if(byte(channels[group].command[0],&command,0))return 18;char sql[1024],expected[128];
  switch(command){
  case 'J':
   CHECK("spill-uncommitted-writer",send_sql(&cli,"PRAGMA cache_size=10; BEGIN IMMEDIATE; UPDATE counters SET v=v+1000 WHERE id IN (0,2); UPDATE padding SET v=randomblob(length(v));\n.print SPILLED\n")||line(&cli,"SPILLED\n"));break;
  case 'K':{
   int status;CHECK("kill-held-writer",kill(cli.pid,SIGKILL)||waitpid(cli.pid,&status,0)!=cli.pid||!WIFSIGNALED(status)||WTERMSIG(status)!=SIGKILL);
   CHECK("killed-writer-stream-drain",fclose(cli.input)||fclose(cli.output));break;}
  case 'R':
   CHECK("replacement-child-start",cli_hold(&cli));
   CHECK("replacement-child-recovered-state",send_sql(&cli,".bail on\n.open /shared.db\n.timeout 15000\nPRAGMA mmap_size=1073741824; SELECT sum(v) FROM counters;\n")||line(&cli,"1073741824\n")||line(&cli,"18\n"));break;
  case 'Z':
   CHECK("crash-recovered-shared-state",send_sql(&cli,"SELECT group_concat(v,',') FROM (SELECT v FROM counters ORDER BY id); SELECT count(*) FROM padding WHERE v!=zeroblob(length(v)); PRAGMA quick_check;\n")||line(&cli,"4,5,9\n")||line(&cli,"0\n")||line(&cli,"ok\n"));
   CHECK("crash-recovered-aliases",alias_check(fd,a,b));break;
  case 'H':
   ++round;snprintf(sql,sizeof(sql),"BEGIN IMMEDIATE; UPDATE counters SET v=v+1 WHERE id IN (%u,2);\n.print HELD\n",group);
   CHECK("writer-held",send_sql(&cli,sql)||line(&cli,"HELD\n"));break;
  case 'P':{
   ++round;snprintf(sql,sizeof(sql),".print TRY\nBEGIN IMMEDIATE; UPDATE counters SET v=v+1 WHERE id IN (%u,2); COMMIT;\n.print DONE\n",group);
   long observed=-1;CHECK("writer-pending",send_sql(&cli,sql)||line(&cli,"TRY\n")||sleeping_retry(cli.pid,&observed));
   fprintf(waits,"%u,%u,%d,%ld\n",group,round,cli.pid,observed);fflush(waits);break;}
  case 'S':{
   int old=compiled?views.owner.current:-1;
   CHECK("trial-while-writers-live",compiled?rt_cooperative_begin(&views,3-selected):0);
   void *trial=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,0);CHECK("trial-existing-inode",trial==MAP_FAILED||memcmp(trial,a,4096));
   if(memory_unmap){int bad=memory_unmap_checks(unmap,group,compiled?3-selected:0,fd,a);fflush(unmap);CHECK("trial-unmap-state",bad);}
   CHECK("rollback-while-writers-live",compiled?(rt_cooperative_finish(&views,0)||views.owner.current!=old):0);
   CHECK("trial-alias-release",munmap(trial,4096));
   if(effect_trials)CHECK("resource-journal-trial",resource_trial(group,round,fd,a,&views,selected,compiled,effects));
   if(inverse_failures&&round==1)CHECK("resource-inverse-refusal",inverse_trial(group,fd,&views,selected,compiled,inverse));break;}
  case 'C':
   snprintf(sql,sizeof(sql),"COMMIT; SELECT v FROM counters WHERE id=%u;\n",group);snprintf(expected,sizeof(expected),"%u\n",round);
   CHECK("holding-writer-committed",send_sql(&cli,sql)||line(&cli,expected));break;
  case 'D':CHECK("pending-writer-committed",line(&cli,"DONE\n"));break;
  case 'A':
   snprintf(sql,sizeof(sql),"BEGIN IMMEDIATE; UPDATE counters SET v=v+100 WHERE id IN (%u,2); ROLLBACK; SELECT v FROM counters WHERE id=%u;\n",group,group);snprintf(expected,sizeof(expected),"%u\n",round);
   CHECK("aborted-writes-absent",send_sql(&cli,sql)||line(&cli,expected));break;
  case 'V':
   snprintf(sql,sizeof(sql),"SELECT group_concat(v,',') FROM (SELECT v FROM counters ORDER BY id); PRAGMA quick_check;\n");snprintf(expected,sizeof(expected),"%u,%u,%u\n",round,round,round*2);
   CHECK("committed-shared-state",send_sql(&cli,sql)||line(&cli,expected)||line(&cli,"ok\n"));
   CHECK("retained-fd-and-two-aliases",alias_check(fd,a,b));break;
  case 'X':
   CHECK("owner-native",select_view(&views,0,compiled));CHECK("owner-close",compiled?rt_cooperative_close(&views):0);
   CHECK("selected-child-after-owner-close",send_sql(&cli,"SELECT sum(v) FROM counters;\n")||line(&cli,crash_writer?"18\n":"16\n"));
   CHECK("final-aliases",alias_check(fd,a,b));CHECK("child-drain",cli_end(&cli));
   CHECK("alias-drain",munmap(a,4096)||munmap(b,4096));close(fd);fclose(out);fclose(waits);if(effects)fclose(effects);if(inverse)fclose(inverse);if(unmap)fclose(unmap);response='D';byte(channels[group].reply[1],&response,1);return errors;
  default:return 19;
  }
  response='D';if(byte(channels[group].reply[1],&response,1))return 20;
 }
#undef CHECK
}
static int request(struct channels *channel,char op){char answer;return byte(channel->command[1],&op,1)||byte(channel->reply[0],&answer,0)||answer!='D';}
/* The existing ready/offer protocol holds this application at a real lock
 * conflict. Controller unlink/rollback affects its own task, while these two
 * already selected process groups keep independent immutable view leases. */
static int released_controller(int fd,pid_t holder,pid_t waiter,int compiled){
 FILE *out=fopen("/output/controller-unlink.csv","w");if(!out)return 1;
 fprintf(out,"check,exercised,errors\n");int errors=0;
#define RELEASE_CHECK(name,expression) do{int bad=!!(expression);fprintf(out,"%s,%d,%d\n",name,compiled,bad);fflush(out);if(bad){errors=1;goto done;}}while(0)
 struct rt_cooperative_views views={};unsigned index=0;long observed=-1;
 RELEASE_CHECK("root-native-before-controller-unlink",compiled&&(rt_cooperative_open(&views,"/task-manager.o")||select_view(&views,0,1)));
 RELEASE_CHECK("waiter-blocked-before-controller-unlink",sleeping_retry(waiter,&observed));
 const char *text=getenv("RT_WORKLOAD_READY_FD");char *end=NULL;errno=0;
 long ready=text?strtol(text,&end,10):-1;int64_t pid=getpid();
 RELEASE_CHECK("ready-handoff",compiled&&(!text||errno||end==text||*end||ready<0||ready>INT_MAX||rt_view_write(ready,&pid,sizeof(pid))||close(ready)));
 RELEASE_CHECK(controller_generation?"accepted-view-after-controller-history-drain":"native-view-after-controller-history-drain",compiled&&(rt_cooperative_receive(&views,&index)||index!=3||(controller_generation?views.descriptors[index]<0:views.descriptors[index]!=-1)));
 if(controller_generation){
  RELEASE_CHECK("accepted-generation-selected",compiled&&select_view(&views,index,1));
  void *alias=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,0);
  RELEASE_CHECK("accepted-generation-maps-shared-inode",alias==MAP_FAILED||alias_check(fd,alias,alias));
  RELEASE_CHECK("accepted-generation-unmaps",munmap(alias,4096));
 }
 RELEASE_CHECK("root-offers-retired",compiled&&(rt_cooperative_retire(&views,1)||rt_cooperative_retire(&views,2)));
 RELEASE_CHECK("root-owner-closed",compiled&&rt_cooperative_close(&views));
 struct flock lock={.l_type=F_WRLCK,.l_whence=SEEK_SET,.l_start=0x40000001,.l_len=1};
 RELEASE_CHECK("writer-lock-survives-controller-history-drain",fcntl(fd,F_GETLK,&lock)||lock.l_type!=F_WRLCK||lock.l_pid!=holder);
 RELEASE_CHECK("waiter-blocked-after-controller-history-drain",sleeping_retry(waiter,&observed));
done:
 fclose(out);return errors;
#undef RELEASE_CHECK
}
int main(int argc,char **argv){
 for(int i=1;i<argc;++i){if(!strcmp(argv[i],"--crash-writer"))crash_writer=1;else if(!strcmp(argv[i],"--effect-trials"))effect_trials=1;else if(!strcmp(argv[i],"--inverse-failures"))inverse_failures=1;else if(!strcmp(argv[i],"--memory-unmap"))memory_unmap=1;else if(!strcmp(argv[i],"--controller-unlink"))controller_unlink=1;else if(!strcmp(argv[i],"--controller-generation"))controller_generation=controller_unlink=1;else return 1;}
 int fd=open("/shared.db",O_RDWR|O_CLOEXEC);if(fd<0)return 1;
 struct channels channels[2];pid_t owners[2],children[2];for(unsigned g=0;g<2;++g)if(pipe2(channels[g].command,O_CLOEXEC)||pipe2(channels[g].reply,O_CLOEXEC))return 2;
 int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;
 for(unsigned g=0;g<2;++g){owners[g]=fork();if(owners[g]<0)return 3;if(!owners[g])_exit(worker(g,fd,channels,compiled));}
 for(unsigned g=0;g<2;++g){close(channels[g].command[0]);close(channels[g].reply[1]);char ready;if(byte(channels[g].reply[0],&ready,0)||ready!='R'||child_id(channels[g].reply[0],&children[g],0))return 4;}
 FILE *locks=fopen("/output/locks.csv","w");if(!locks)return 5;fprintf(locks,"round,holder,waiter,lock_owner,expected_owner,errors\n");
 for(unsigned round=0;round<ROUNDS;++round){unsigned holding=round%2,pending=1-holding;
  if(request(&channels[holding],'H')||request(&channels[pending],'P'))return 6;
  /* SQLite's reserved-byte write lock belongs to the held CLI, not its owner. */
  struct flock lock={.l_type=F_WRLCK,.l_whence=SEEK_SET,.l_start=0x40000001,.l_len=1};
  if(fcntl(fd,F_GETLK,&lock)||lock.l_type!=F_WRLCK)return 7;
  pid_t child=children[holding];
  fprintf(locks,"%u,%u,%u,%d,%d,%d\n",round,holding,pending,lock.l_pid,child,lock.l_pid!=child);fflush(locks);if(lock.l_pid!=child)return 7;
  if(controller_unlink&&!round&&released_controller(fd,child,children[pending],compiled))return 26;
  for(unsigned g=0;g<2;++g)if(request(&channels[g],'S'))return 8;
  if(request(&channels[holding],'C')||request(&channels[pending],'D'))return 8;
  for(unsigned g=0;g<2;++g)if(request(&channels[g],'A')||request(&channels[g],'V'))return 8;
 }
 if(crash_writer){
  unsigned char before[4096],during[4096],magic[8];
  const unsigned char expected[]={0xd9,0xd5,0x05,0xf9,0x20,0xa1,0x63,0xd7};
  /* Sample an overflow payload page. The table-root page can remain dirty
   * in SQLite's cache until commit even after other pages have spilled. */
  const off_t payload_offset=4*1024*1024;
  if(pread(fd,before,sizeof(before),payload_offset)!=sizeof(before)||request(&channels[0],'J')||request(&channels[1],'P'))return 21;
  int journal=open("/shared.db-journal",O_RDONLY|O_CLOEXEC);struct stat saved={};
  int stat_bad=journal<0||fstat(journal,&saved),header_bad=journal<0||pread(journal,magic,8,0)!=8||memcmp(magic,expected,8);
  int page_bad=pread(fd,during,sizeof(during),payload_offset)!=sizeof(during)||!memcmp(before,during,sizeof(before));
  int bad=stat_bad||saved.st_size<=8192||header_bad||page_bad;
  FILE *crash=fopen("/output/crash.csv","w");if(!crash)return 21;
  fprintf(crash,"check,errors\njournal-exists-and-has-pages,%d\nsynced-journal-header,%d\nuncommitted-database-page-differs,%d\n",stat_bad||saved.st_size<=8192,header_bad,page_bad);fflush(crash);
  if(bad){fprintf(stderr,"journal bytes=%lld header=",(long long)saved.st_size);for(unsigned j=0;j<8;++j)fprintf(stderr,"%02x",magic[j]);fprintf(stderr," page_bad=%d\n",page_bad);return 21;}close(journal);
  for(unsigned g=0;g<2;++g)if(request(&channels[g],'S'))return 22;
  if(request(&channels[0],'K')||request(&channels[1],'D')||request(&channels[0],'R'))return 23;
  for(unsigned g=0;g<2;++g)if(request(&channels[g],'Z'))return 24;
  bad=access("/shared.db-journal",F_OK)!=-1||errno!=ENOENT;
  fprintf(crash,"hot-journal-removed,%d\n",bad);fclose(crash);if(bad)return 25;
 }
 fclose(locks);for(unsigned g=0;g<2;++g)if(request(&channels[g],'X'))return 9;
 for(unsigned g=0;g<2;++g){int status;if(waitpid(owners[g],&status,0)!=owners[g]||status)return 9;}
 struct flock lock={.l_type=F_WRLCK,.l_whence=SEEK_SET,.l_start=0x40000001,.l_len=1};if(fcntl(fd,F_GETLK,&lock)||lock.l_type!=F_UNLCK)return 9;
 close(fd);if(crash_writer)puts("crash,commits,9,1\ncrash,killed-writers,1,1\ncrash,view-rollbacks,10,1\ncrash,final-sum,18,1");else puts("mutable,commits,8,1\nmutable,aborts,8,1\nmutable,view-rollbacks,8,1\nmutable,final-sum,16,1");return 0;
}
