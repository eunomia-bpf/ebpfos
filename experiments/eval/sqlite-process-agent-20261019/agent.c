// SPDX-License-Identifier: GPL-2.0-only
/* Deployment measurement using the public cooperative owner and unchanged CLI. */
#define main retained_sqlite_main
#include "rt_application.c"
#undef main

#ifndef WK_SQLITE_SCAN_UNITS
#define WK_SQLITE_SCAN_UNITS 8
#endif
#ifndef WK_SQLITE_LOOKUP_UNITS
#define WK_SQLITE_LOOKUP_UNITS 100
#endif
_Static_assert(WK_SQLITE_SCAN_UNITS > 0 && WK_SQLITE_LOOKUP_UNITS > 0,
               "both packaged application populations must be nonempty");
static unsigned application_units(unsigned group){
 return group ? WK_SQLITE_LOOKUP_UNITS : WK_SQLITE_SCAN_UNITS;
}

static uint64_t ordinary(unsigned fd,struct sample *r){
 unsigned char expected=0;if(pread(fd,&expected,1,0)!=1)return 1;
 r->cpu=sched_getcpu();r->begin=now();
 for(unsigned i=0;i<128;i++){
  void *p=(void*)syscall(SYS_mmap,0UL,4096UL,(unsigned long)PROT_READ,(unsigned long)MAP_SHARED,(unsigned long)fd,0UL);
  if(p==MAP_FAILED){r->errors++;continue;}
  unsigned char value=*(volatile unsigned char*)p;r->checksum+=value;r->errors+=value!=expected;
  r->errors+=munmap(p,4096)!=0;r->queries++;
 }
 r->end=now();r->errors+=sched_getcpu()!=r->cpu;return 0;
}

static int agent_worker(unsigned group,int backing,struct shared *state,struct channel *channels,int compiled){
 if(setpgid(0,0))return 85;
 for(unsigned g=0;g<2;g++){close(channels[g].command[1]);close(channels[g].start[1]);close(channels[g].report[0]);if(g!=group){close(channels[g].command[0]);close(channels[g].start[0]);close(channels[g].report[1]);}}
 struct channel *ch=&channels[group];struct rt_cooperative_views views={};
 if(compiled&&rt_cooperative_open(&views,"/task-manager.o"))return 86;
 if(controls(group,backing,&views,compiled))return 87;
 char script[128];if(cli_script(group,1,script,sizeof(script))||cli_script(group,application_units(group),script,sizeof(script)))return 96;
 struct sample warm=application(group,1,backing);if(warm.errors)return 88;
 char path[128];snprintf(path,sizeof(path),"/output/applications-%u.csv",group);FILE *app=fopen(path,"w");
 snprintf(path,sizeof(path),"/output/ordinary-%u.csv",group);FILE *calls=fopen(path,"w");
 snprintf(path,sizeof(path),"/output/selection-%u.csv",group);FILE *select=fopen(path,"w");if(!app||!calls||!select)return 89;
 const char *header="block,cell,sequence,group,pid,version,units,queries,begin_ns,end_ns,checksum,cpu,errors\n";fputs(header,app);fputs(header,calls);
 fputs("sequence,group,requested_version,compiled,begin_ns,end_ns,rc\n",select);
 if(token(ch->report[1],'R'))return 90;
 int errors=0;
 for(;;){char command;if(receive(ch->command[0],&command))return 90;if(command=='F')break;if(command!='C'&&command!='O')return 90;
  unsigned cell=state->cell,block=state->block,version=cell==0?0:cell==1?1:cell==2?2:cell==3?(group?1:2):(group?2:1);
  cpu_set_t cpus;CPU_ZERO(&cpus);CPU_SET(1+((group+block)%2),&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 91;
  uint64_t begin=now();int rc=choose(&views,version,compiled);uint64_t end=now();
  fprintf(select,"%u,%u,%u,%d,%llu,%llu,%d\n",state->sequence,group,version,compiled,(unsigned long long)begin,(unsigned long long)end,rc);fflush(select);if(rc)return 92;
  if(token(ch->report[1],'S')||expect(ch->start[0],'G'))return 92;
  unsigned units=command=='O'?128:application_units(group);struct sample r={};
  if(command=='O'){if(ordinary(backing,&r))r.errors++;}else r=application(group,units,backing);state->result[group]=r;
  fprintf(command=='O'?calls:app,"%u,%s,%u,%u,%d,%u,%u,%u,%llu,%llu,%llu,%d,%u\n",block,cells[cell],state->sequence,group,getpid(),compiled?version:0,units,r.queries,(unsigned long long)r.begin,(unsigned long long)r.end,(unsigned long long)r.checksum,r.cpu,r.errors);fflush(command=='O'?calls:app);errors+=r.errors;
  if(token(ch->report[1],'D'))return 92;
 }
 if(compiled&&rt_cooperative_close(&views))return 93;
 fclose(app);fclose(calls);fclose(select);close(backing);return errors;
}

static int ordered_u64(const void *a,const void *b){uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return(x>y)-(x<y);}
static uint64_t median(uint64_t *v,unsigned n){uint64_t copy[32];memcpy(copy,v,n*sizeof(*v));qsort(copy,n,sizeof(*v),ordered_u64);return copy[n/2];}
static uint64_t pair(struct shared *s,struct channel *ch,FILE *out,const char *stage,unsigned block,unsigned cell,unsigned *sequence,int ordinary_calls,int *errors){
 s->block=block;s->cell=cell;s->sequence=++*sequence;
 for(unsigned g=0;g<2;g++)if(token(ch[g].command[1],ordinary_calls?'O':'C'))_exit(8);
 for(unsigned g=0;g<2;g++)if(expect(ch[g].report[0],'S'))_exit(8);
 uint64_t begin=now();for(unsigned g=0;g<2;g++)if(token(ch[g].start[1],'G'))_exit(8);
 for(unsigned g=0;g<2;g++)if(expect(ch[g].report[0],'D'))_exit(8);
 uint64_t end=now();struct sample a=s->result[0],b=s->result[1];
 long long overlap=(long long)(a.end<b.end?a.end:b.end)-(long long)(a.begin>b.begin?a.begin:b.begin);
 fprintf(out,"%s,%u,%s,%u,%llu,%llu,%llu,%lld,%u\n",stage,block,cells[cell],*sequence,(unsigned long long)begin,(unsigned long long)end,(unsigned long long)(end-begin),overlap,a.errors+b.errors);fflush(out);*errors+=a.errors+b.errors;return end-begin;
}

int main(int argc,char **argv){
 if(argc!=5)return 2;unsigned blocks=strtoul(argv[1],NULL,10),future=strtoul(argv[2],NULL,10);uint64_t prep=strtoull(argv[3],NULL,10);int priced=!strcmp(argv[4],"priced");
 if((blocks!=1&&blocks!=32)||!future||future>10000||(!priced&&strcmp(argv[4],"counted")))return 2;
 sqlite_cli=1;int compiled=getenv("RT_WORKLOAD_VIEW_FDS")!=NULL;uint64_t start=now();struct rt_cooperative_views root={};
 if(compiled&&rt_cooperative_open(&root,"/task-manager.o"))return 3;if(file_hash("/output/database-before.sha256"))return 3;
 int backing=open("/shared.db",O_RDONLY);if(backing<0)return 4;struct shared *s=mmap(NULL,4096,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);if(s==MAP_FAILED)return 4;
 struct channel ch[2];for(unsigned g=0;g<2;g++)if(pipe2(ch[g].command,O_CLOEXEC)||pipe2(ch[g].start,O_CLOEXEC)||pipe2(ch[g].report,O_CLOEXEC))return 4;
 pid_t pids[2];for(unsigned g=0;g<2;g++){pids[g]=fork();if(pids[g]<0)return 5;if(!pids[g])_exit(agent_worker(g,backing,s,ch,compiled));}
 for(unsigned g=0;g<2;g++){close(ch[g].command[0]);close(ch[g].start[0]);close(ch[g].report[1]);if(expect(ch[g].report[0],'R'))return 6;}
 FILE *out=fopen("/output/pairs.csv","w");if(!out)return 7;fputs("stage,block,cell,sequence,begin_ns,end_ns,makespan_ns,overlap_ns,errors\n",out);
 uint64_t prices[5][32]={},reference[32]={};unsigned sequence=0;int errors=0;
 for(unsigned block=0;block<blocks;block++)for(unsigned order=0;order<5;order++){unsigned cell=(order+block)%5;prices[cell][block]=pair(s,ch,out,"qualification",block,cell,&sequence,0,&errors);}
 unsigned wins=0;for(unsigned block=0;block<blocks;block++){uint64_t ref=prices[0][block];for(unsigned cell=1;cell<3;cell++)if(prices[cell][block]<ref)ref=prices[cell][block];reference[block]=ref;wins+=(long double)prices[3][block]<=.95L*ref;}
 uint64_t ref=median(reference,blocks),candidate=median(prices[3],blocks),qualified=now()-start,charged=prep+qualified,credit=candidate<ref?(ref-candidate)*(uint64_t)future:0;
 long double gain=1.L-(long double)candidate/ref;int keep=compiled&&priced&&blocks==32&&!errors&&gain>=.05L&&wins>=24&&credit>charged;
 FILE *decision=fopen("/output/decision.csv","w");if(!decision)return 7;
 fputs("compiled,priced,blocks,future_pairs,prep_ns,qualification_ns,charged_ns,reference_median_ns,candidate_median_ns,gain_percent,wins,projected_credit_ns,keep,errors\n",decision);
 fprintf(decision,"%d,%d,%u,%u,%llu,%llu,%llu,%llu,%llu,%.12Lf,%u,%llu,%d,%d\n",compiled,priced,blocks,future,(unsigned long long)prep,(unsigned long long)qualified,(unsigned long long)charged,(unsigned long long)ref,(unsigned long long)candidate,gain*100.L,wins,(unsigned long long)credit,keep,errors);fclose(decision);
 for(unsigned i=0;i<future;i++)pair(s,ch,out,"future",i,keep?3:0,&sequence,0,&errors);
 for(unsigned block=0;block<2;block++)for(unsigned order=0;order<5;order++)pair(s,ch,out,"ordinary",block,(order+block)%5,&sequence,1,&errors);
 for(unsigned g=0;g<2;g++)if(token(ch[g].command[1],'F'))return 9;
 for(unsigned g=0;g<2;g++){int status=0;if(waitpid(pids[g],&status,0)!=pids[g]||status)errors++;}
 if(compiled&&rt_cooperative_close(&root))return 10;if(file_hash("/output/database-after.sha256"))return 10;
 printf("blocks,%u,future_pairs,%u,CLI_jobs,%u,scan_queries,%u,indexed_queries,%u,ordinary_cycles,2560,errors,%d\n",blocks,future,2*(blocks*5+future),application_units(0)*(blocks*5+future),application_units(1)*(blocks*5+future),errors);
 fclose(out);munmap(s,4096);close(backing);return errors?12:0;
}
