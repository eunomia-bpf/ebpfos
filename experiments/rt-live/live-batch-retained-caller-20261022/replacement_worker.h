// SPDX-License-Identifier: GPL-2.0-only
static unsigned replacement_queries(struct shared *s,unsigned index)
{
 unsigned slot=2,checks=priority_errors(s,2,index),uid[3],gid[3],cpu=UINT_MAX,node=UINT_MAX;gid_t groups[4]={UINT_MAX,UINT_MAX,UINT_MAX,UINT_MAX};
 CHECK(syscall(SYS_getuid)==0);CHECK(syscall(SYS_geteuid)==0);CHECK(syscall(SYS_getgid)==0);CHECK(syscall(SYS_getegid)==0);
 CHECK(syscall(SYS_getresuid,uid,uid+1,uid+2)==0);CHECK(uid[0]==0&&uid[1]==0&&uid[2]==0);
 CHECK(syscall(SYS_getresgid,gid,gid+1,gid+2)==0);CHECK(gid[0]==0&&gid[1]==0&&gid[2]==0);
 CHECK(syscall(SYS_getgroups,4,groups)==0);CHECK(groups[0]==UINT_MAX&&groups[3]==UINT_MAX);
 CHECK(syscall(SYS_getcpu,&cpu,&node,NULL)==0);CHECK(cpu<CPU_SETSIZE&&node==0);
 return checks;
}
static int replacement_control(const char *mode)
{
 alarm(15);struct shared *s=progress(1);if(s==MAP_FAILED)return 2;
 if(!strcmp(mode,"--replacement-live"))atomic_store(&s->replacement_start,1);
 while(!atomic_load(&s->replacement_ready)&&!atomic_load(&s->failure))usleep(1000);
 uint64_t before=atomic_load(&s->replacement_rounds);
 while(atomic_load(&s->replacement_rounds)<=before+1&&!atomic_load(&s->failure))usleep(1000);
 if(!strcmp(mode,"--replacement-stop")){
  atomic_store(&s->replacement_stop,1);
  while(!atomic_load(&s->replacement_closed)&&!atomic_load(&s->failure))usleep(1000);
  puts("stopped,errors\n1,0");
 }else puts("running,progress,errors\n1,1,0");
 int errors=atomic_load(&s->failure);return munmap(s,4096)?2:errors?1:0;
}
static int replacement_tick(struct shared *s,struct rt_cooperative_views *views,int compiled)
{
 if(atomic_load(&s->replacement_closed))return 0;
 if(!atomic_load(&s->replacement_ready)){
  if(compiled){
   struct pollfd wait={.fd=views->channel-1,.events=POLLIN};int ready=poll(&wait,1,0);if(ready<0)return -errno;if(!ready)return 0;
   unsigned index=UINT_MAX;int error=rt_cooperative_receive(views,&index);if(error)return error;if(index!=2)return -EPROTO;
   if((error=rt_cooperative_begin(views,index)))return error;
  }else if(!atomic_load(&s->replacement_start))return 0;
  s->replacement_begin_ns=now();atomic_store(&s->replacement_ready,1);
 }
 if(atomic_load(&s->replacement_stop)){
  if(compiled){int error=rt_cooperative_finish(views,0);if(!error)error=rt_cooperative_retire(views,2);if(!error)error=rt_cooperative_close(views);if(error)return error;}
  s->replacement_end_ns=now();FILE *out=fopen("/output/replacement-worker.csv","w");if(!out)return -errno;
  fprintf(out,"pid,rounds,checks,begin_ns,end_ns,errors\n%d,%llu,%u,%llu,%llu,0\n",getpid(),(unsigned long long)atomic_load(&s->replacement_rounds),s->replacement_checks,(unsigned long long)s->replacement_begin_ns,(unsigned long long)s->replacement_end_ns);
  if(fclose(out))return -errno;atomic_store(&s->replacement_closed,1);return 0;
 }
 s->replacement_checks=replacement_queries(s,atomic_load(&s->replacement_rounds));atomic_fetch_add(&s->replacement_rounds,1);return 0;
}
