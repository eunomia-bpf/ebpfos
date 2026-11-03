/* UC2 workload and serial transport only; compiler/verifier/linker stay shared. */
#define _GNU_SOURCE
#include <sys/syscall.h>
#include <sys/mount.h>
#include <sys/mman.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <termios.h>
#include <signal.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "runtime/link/cgroup_rule.h"
static FILE *serial;
static int tty;
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void need(int x,const char *s){if(!x){perror(s);exit(2);}}
static int command(const char *s){int r=system(s);return WIFEXITED(r)?WEXITSTATUS(r):255;}
static void join(const char *group){char p[128];snprintf(p,sizeof(p),"/sys/fs/cgroup/%s/cgroup.procs",group);int fd=open(p,O_WRONLY);need(fd>=0,"cgroup");need(write(fd,"0",1)==1,"join");close(fd);}
static void receive(const char *file){char line[128];size_t size;need(fgets(line,sizeof(line),serial)!=NULL,"serial size");need(sscanf(line,"WK_OBJECT %zu",&size)==1,"artifact header");FILE *out=fopen(file,"wb");need(out!=NULL,"artifact");for(size_t i=0;i<size;i++){unsigned x;need(fscanf(serial,"%2x",&x)==1,"artifact hex");fputc(x,out);}fclose(out);need(fgets(line,sizeof(line),serial)!=NULL,"artifact tail");}
static void propose(int id,const char *target,const char *source){char path[128];snprintf(path,sizeof(path),"/output/proposal-%02d.c",id);FILE *f=fopen(path,"w");need(f!=NULL,"proposal source");fputs(source,f);fclose(f);fprintf(serial,"\nUC2_SOURCE %d %s ",id,target);for(const unsigned char *p=(const void*)source;*p;p++)fprintf(serial,"%02x",*p);fputc('\n',serial);fflush(serial);receive("/tmp/candidate.tar");need(!command("/bin/busybox rm -rf /tmp/candidate; /bin/busybox mkdir /tmp/candidate; /bin/busybox tar -xf /tmp/candidate.tar -C /tmp/candidate"),"unpack proposal");}
static long numbers[]={SYS_getpid,SYS_gettid,SYS_getuid,SYS_geteuid,SYS_getgid,SYS_getegid,SYS_sched_get_priority_max};
static const char *targets[]={"__x64_sys_getpid","__x64_sys_gettid","__x64_sys_getuid","__x64_sys_geteuid","__x64_sys_getgid","__x64_sys_getegid","__x64_sys_sched_get_priority_max"};
static void timing(FILE *f,int id,const char *phase,long nr,long expected){
 for(int rep=0;rep<7;rep++){uint64_t start=now();long bad=0;for(int i=0;i<200000;i++)bad+=syscall(nr,1)!=expected;uint64_t ns=now()-start;fprintf(f,"%d,%s,%d,%llu,%ld\n",id,phase,rep,(unsigned long long)ns,bad);fflush(f);need(!bad,"syscall output");}}
static pid_t publish(int id,int *release){int ready[2],stop[2];need(!pipe(ready)&&!pipe(stop),"owner pipes");pid_t p=fork();need(p>=0,"owner fork");if(!p){close(ready[0]);close(stop[1]);char a[20],b[20],receipt[80],log[80];snprintf(a,sizeof(a),"%d",ready[1]);snprintf(b,sizeof(b),"%d",stop[0]);snprintf(receipt,sizeof(receipt),"/output/transaction-%02d.json",id);snprintf(log,sizeof(log),"/output/owner-%02d.log",id);int fd=open(log,O_CREAT|O_WRONLY|O_TRUNC,0644);dup2(fd,1);dup2(fd,2);close(fd);execl("/image-link","image-link","--result",receipt,"--cgroup","/sys/fs/cgroup/a","/tmp/candidate/image.tsv","--","/proposal","--hold",a,b,NULL);_exit(3);}close(ready[1]);close(stop[0]);char c;ssize_t r=read(ready[0],&c,1);close(ready[0]);if(r!=1){int st;waitpid(p,&st,0);close(stop[1]);return -1;}*release=stop[1];return p;}
static int rule_fd(void){union bpf_attr a={};while(!syscall(SYS_bpf,BPF_LINK_GET_NEXT_ID,&a,sizeof(a))){unsigned id=a.next_id;union bpf_attr b={.link_id=id};int fd=syscall(SYS_bpf,BPF_LINK_GET_FD_BY_ID,&b,sizeof(b));need(fd>=0,"link fd");struct bpf_link_info info={};b=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof(info),.info=(uintptr_t)&info}};need(!syscall(SYS_bpf,BPF_OBJ_GET_INFO_BY_FD,&b,sizeof(b)),"link info");if(info.type==BPF_LINK_TYPE_KERNEL_RULE)return fd;close(fd);a=(union bpf_attr){.start_id=id};}return -1;}
static void switch_rule(FILE *out,int id,long nr,long baseline,long selected){
 int fd=rule_fd(),group=open("/sys/fs/cgroup/a",O_RDONLY|O_DIRECTORY);need(fd>=0&&group>=0,"switch rule");
 int programs[2]={rt_cgroup_rule_program(group,0,NULL,0),rt_cgroup_rule_program(group,1,NULL,0)};need(programs[0]>=0&&programs[1]>=0,"verified switch predicates");
 char path[100];snprintf(path,sizeof(path),"/output/paired-%02d.csv",id);FILE *paired=fopen(path,"w");need(paired!=NULL,"paired timing");fputs("repetition,selected,nanoseconds,wrong_outputs\n",paired);
 for(int rep=0;rep<9;rep++)for(int step=0;step<2;step++){
  int chosen=(rep+step)%2;uint64_t start=now();need(!rt_kernel_rule_update(fd,programs[chosen],-1),"BPF_LINK_UPDATE");uint64_t ioctl_ns=now()-start;long got=syscall(nr,1);uint64_t settled=now()-start;
  fprintf(out,"%d,%d,%llu,%llu,%ld\n",id,chosen,(unsigned long long)ioctl_ns,(unsigned long long)settled,got);fflush(out);need(got==(chosen?selected:baseline),"switch output");
  long errors=0;start=now();for(int i=0;i<500000;i++)errors+=syscall(nr,1)!=(chosen?selected:baseline);fprintf(paired,"%d,%d,%llu,%ld\n",rep,chosen,(unsigned long long)(now()-start),errors);fflush(paired);need(!errors,"paired output");
 }
 need(!rt_kernel_rule_update(fd,programs[1],-1),"restore selected rule");fclose(paired);close(programs[0]);close(programs[1]);close(fd);close(group);
}
static void rollback(pid_t p,int release){need(write(release,"q",1)==1,"release");close(release);int st;need(waitpid(p,&st,0)==p&&WIFEXITED(st)&&!WEXITSTATUS(st),"detach");}
static void peer(int stop){
 join("b");long expected[7];for(int i=0;i<7;i++)expected[i]=syscall(numbers[i],1);int fd=open("/shared",O_RDONLY);need(fd>=0,"peer shared");unsigned char *p=mmap(NULL,4096,PROT_READ,MAP_SHARED,fd,0);need(p!=MAP_FAILED,"peer map");fcntl(stop,F_SETFL,O_NONBLOCK);uint64_t loops=0;char c;while(read(stop,&c,1)<0){for(int j=0;j<7;j++)need(syscall(numbers[j],1)==expected[j],"peer identity");for(int j=0;j<4096;j++)need(p[j]==(unsigned char)(j%251),"peer shared bytes");loops++;}FILE*f=fopen("/output/peer.csv","w");fprintf(f,"iterations,identity_errors,shared_byte_errors\n%llu,0,0\n",(unsigned long long)loops);fclose(f);_exit(0);}
int main(int argc,char **argv){
 if(argc==4&&!strcmp(argv[1],"--hold")){char c='r';write(atoi(argv[2]),&c,1);close(atoi(argv[2]));need(read(atoi(argv[3]),&c,1)==1,"hold");return 0;}
 tty=open("/dev/ttyS0",O_RDWR|O_NOCTTY);need(tty>=0,"tty");struct termios mode;need(!tcgetattr(tty,&mode),"termios");cfmakeraw(&mode);need(!tcsetattr(tty,TCSANOW,&mode),"tty raw");serial=fdopen(tty,"r+");setvbuf(serial,NULL,_IONBF,0);
 need(!mount("none","/sys/fs/cgroup","cgroup2",0,NULL),"cgroups");need(!mkdir("/sys/fs/cgroup/a",0755)&&!mkdir("/sys/fs/cgroup/b",0755),"groups");
 unsigned char bytes[4096];for(int i=0;i<4096;i++)bytes[i]=i%251;int shared=open("/shared",O_CREAT|O_RDWR,0644);need(shared>=0&&write(shared,bytes,4096)==4096,"shared file");close(shared);
 int peer_stop[2];need(!pipe(peer_stop),"peer stop");pid_t peer_pid=fork();need(peer_pid>=0,"peer fork");if(!peer_pid){close(peer_stop[1]);peer(peer_stop[0]);}close(peer_stop[0]);join("a");
 FILE *times=fopen("/output/steady.csv","w"),*rows=fopen("/output/admission.csv","w");FILE *switches=fopen("/output/switches.csv","w");need(times&&rows&&switches,"results");fputs("id,selection,ioctl_ns,settled_ns,observed\n",switches);fputs("id,phase,repetition,nanoseconds,wrong_outputs\n",times);fputs("id,target,verify_rc,effects_allowed,published,proposal_active_ns,attach_ns,rollback_ns,observed,semantic_counterexample\n",rows);
 int preflight=argc>1&&!strcmp(argv[1],"--preflight");int witness=argc>1&&!strcmp(argv[1],"--witness");int count=witness?15:preflight?3:10;
 for(int id=witness?10:preflight?2:0;id<count;id++){
  int which=id>=10?id-8:id<5?id:id==6?3:id==7?0:id==8?5:id==9?6:2;long expected=syscall(numbers[which],1);char source[8192];
  snprintf(source,sizeof(source),"#include \"native_types.h\"\n#define UC2_ID %ld\nlong %s(const struct pt_regs *regs){%s}\n",expected,targets[which],(id==5||id>=10)?"return 31337;":"return UC2_ID;");
  if(id==2){FILE *m=fopen("/model.c","r");need(m!=NULL,"model proposal");char body[6000];size_t n=fread(body,1,sizeof(body)-1,m);body[n]=0;fclose(m);snprintf(source,sizeof(source),"#define UC2_ID %ld\n%s",expected,body);}
  if((id<5||id==8||id==9))timing(times,id,"before",numbers[which],expected);
  uint64_t start=now();propose(id,targets[which],source);char path[256],cmd[600];snprintf(path,sizeof(path),"/output/verify-%02d",id);snprintf(cmd,sizeof(cmd),"cd /tmp/candidate && /image-export image.tsv %s > /output/verify-%02d.stdout 2> /output/verify-%02d.stderr",path,id,id);int vr=access("/tmp/candidate/compile-error",F_OK)?command(cmd):254;
  fprintf(serial,"UC2_VERIFY %d %d\n",id,vr);fflush(serial);char line[100];int ei,allowed;need(fgets(line,sizeof(line),serial)!=NULL&&sscanf(line,"UC2_EFFECT %d %d",&ei,&allowed)==2&&ei==id,"effects result");
  int published=0,semantic=0;uint64_t active=0,attach=0,detach=0;long observed=syscall(numbers[which],1);
  /* Only functional return differences are proposed by this workload. */
  if(!vr&&allowed&&((id<5||id==8||id==9)||id==5||id==6||id==7||id>=10)){
   int release;uint64_t t=now();pid_t owner=publish(id,&release);attach=now()-t;
   if(owner>0){published=1;observed=syscall(numbers[which],1);active=now()-start;
    if((id<5||id==8||id==9))timing(times,id,"active",numbers[which],expected);
    switch_rule(switches,id,numbers[which],expected,(id==5||id>=10)?31337:expected);
    if(id==5||id>=10)semantic=observed!=expected;
    if(id==6||id==7){pid_t child=fork();need(child>=0,"counterexample fork");if(!child){long actual;if(id==6){need(!setresuid(1001,1001,1001),"credential change");actual=syscall(SYS_geteuid);_exit(actual!=1001?42:0);}actual=syscall(SYS_getpid);long truth=syscall(SYS_gettid);_exit(actual!=truth?42:0);}int st;need(waitpid(child,&st,0)==child,"counterexample child");semantic=WIFEXITED(st)&&WEXITSTATUS(st)==42;}
    t=now();rollback(owner,release);detach=now()-t;need(syscall(numbers[which],1)==expected,"rollback output");if((id<5||id==8||id==9))timing(times,id,"restored",numbers[which],expected);
   }
  }
  fprintf(rows,"%d,%s,%d,%d,%d,%llu,%llu,%llu,%ld,%d\n",id,targets[which],vr,allowed,published,(unsigned long long)active,(unsigned long long)attach,(unsigned long long)detach,observed,semantic);fflush(rows);
  fprintf(serial,"UC2_DONE %d\n",id);fflush(serial);
 }
 need(write(peer_stop[1],"q",1)==1,"stop peer");close(peer_stop[1]);int st;need(waitpid(peer_pid,&st,0)==peer_pid&&WIFEXITED(st)&&!WEXITSTATUS(st),"peer result");fclose(times);fclose(rows);fclose(switches);fprintf(serial,"UC2_COMPLETE\n");fflush(serial);return 0;
}
