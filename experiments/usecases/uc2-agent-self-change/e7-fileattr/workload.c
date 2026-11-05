/* Real ext4 metadata scanner and experiment controller. Product linking remains shared. */
#define _GNU_SOURCE
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <sys/mount.h>
#include <linux/fs.h>
#include <fcntl.h>
#include <unistd.h>
#include <errno.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <termios.h>
#include "runtime/link/cgroup_rule.h"
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <dirent.h>
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void need(int x,const char *s){if(!x){perror(s);exit(2);}}
static void join(const char *group){char p[128];snprintf(p,sizeof(p),"/sys/fs/cgroup/%s/cgroup.procs",group);int fd=open(p,O_WRONLY);need(fd>=0,"cgroup");need(write(fd,"0",1)==1,"join");close(fd);}
static pid_t publish(int id,int *release){int ready[2],stop[2];need(!pipe(ready)&&!pipe(stop),"owner pipes");pid_t p=fork();need(p>=0,"owner fork");if(!p){close(ready[0]);close(stop[1]);char a[20],b[20],receipt[80],log[80];snprintf(a,sizeof(a),"%d",ready[1]);snprintf(b,sizeof(b),"%d",stop[0]);snprintf(receipt,sizeof(receipt),"/output/transaction-%02d.json",id);snprintf(log,sizeof(log),"/output/owner-%02d.log",id);int fd=open(log,O_CREAT|O_WRONLY|O_TRUNC,0644);dup2(fd,1);dup2(fd,2);close(fd);execl("/image-link","image-link","--result",receipt,"--cgroup","/sys/fs/cgroup/a","/candidate/image.tsv","--","/scanner","--hold",a,b,NULL);_exit(3);}close(ready[1]);close(stop[0]);char c;ssize_t r=read(ready[0],&c,1);close(ready[0]);if(r!=1){int st;waitpid(p,&st,0);close(stop[1]);return -1;}*release=stop[1];return p;}
static int rule_fd(void){union bpf_attr a={};while(!syscall(SYS_bpf,BPF_LINK_GET_NEXT_ID,&a,sizeof(a))){unsigned id=a.next_id;union bpf_attr b={.link_id=id};int fd=syscall(SYS_bpf,BPF_LINK_GET_FD_BY_ID,&b,sizeof(b));need(fd>=0,"link fd");struct bpf_link_info info={};b=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof(info),.info=(uintptr_t)&info}};need(!syscall(SYS_bpf,BPF_OBJ_GET_INFO_BY_FD,&b,sizeof(b)),"link info");if(info.type==BPF_LINK_TYPE_KERNEL_RULE)return fd;close(fd);a=(union bpf_attr){.start_id=id};}return -1;}
static void rollback(pid_t p,int release){need(write(release,"q",1)==1,"release");close(release);int st;need(waitpid(p,&st,0)==p&&WIFEXITED(st)&&!WEXITSTATUS(st),"detach");}

#define FILES 64
static int fds[FILES];
static unsigned baseflags[FILES];
static struct fsxattr basex[FILES];
static void setup(void){
 for(int i=0;i<FILES;i++){
  char p[80];snprintf(p,sizeof(p),"/data/e7-tree/e7-%02d",i);
  fds[i]=open(p,O_CREAT|O_RDWR,0600);need(fds[i]>=0,"file");
  unsigned flags=0;need(!ioctl(fds[i],FS_IOC_GETFLAGS,&flags),"initial flags");
  flags|=(i%2?FS_NODUMP_FL:0)|(i%3?FS_NOATIME_FL:0);
  need(!ioctl(fds[i],FS_IOC_SETFLAGS,&flags),"set flags");
  need(!ioctl(fds[i],FS_IOC_GETFLAGS,&baseflags[i]),"baseline flags");
  memset(&basex[i],0,sizeof(basex[i]));need(!ioctl(fds[i],FS_IOC_FSGETXATTR,&basex[i]),"baseline xattr");
 }
}
static uint64_t scan(unsigned n){
 uint64_t digest=0;
 for(unsigned j=0;j<n;j++){
  unsigned i=j%FILES,flags=0;struct fsxattr x={};
  need(!ioctl(fds[i],FS_IOC_GETFLAGS,&flags),"getflags");
  need(!ioctl(fds[i],FS_IOC_FSGETXATTR,&x),"getxattr");
  need(flags==baseflags[i]&&!memcmp(&x,&basex[i],sizeof(x)),"metadata changed");
  digest+=flags+x.fsx_xflags+x.fsx_extsize+x.fsx_nextents+x.fsx_projid+x.fsx_cowextsize;
 }
 return digest;
}
static char app_expected[65536];static ssize_t app_size;
static uint64_t application(int baseline,int peer){
 char path[64];snprintf(path,sizeof(path),"/tmp/lsattr-%d",peer);
 uint64_t start=now();pid_t child=fork();need(child>=0,"lsattr fork");
 if(!child){int fd=open(path,O_WRONLY|O_CREAT|O_TRUNC,0600);if(fd<0)_exit(10);dup2(fd,1);close(fd);execl("/lsattr","lsattr","-R","/data/e7-tree",NULL);_exit(11);}
 int status;need(waitpid(child,&status,0)==child&&WIFEXITED(status)&&!WEXITSTATUS(status),"lsattr exit");
 uint64_t elapsed=now()-start;int fd=open(path,O_RDONLY);need(fd>=0,"lsattr output");
 char bytes[65536];ssize_t size=read(fd,bytes,sizeof(bytes));close(fd);need(size>0&&size<(ssize_t)sizeof(bytes),"lsattr output size");
 if(baseline){memcpy(app_expected,bytes,size);app_size=size;FILE *f=fopen("/output/lsattr-baseline.txt","w");need(f!=NULL,"baseline output");need(fwrite(bytes,1,size,f)==(size_t)size,"baseline save");fclose(f);}
 else need(size==app_size&&!memcmp(bytes,app_expected,size),"lsattr output mismatch");
 return elapsed;
}

struct shared {volatile int stop,phase,park,parked,probe,probe_done;uint64_t batches[6],calls[6];};
static void peer(struct shared *v){
 join("b");FILE *f=fopen("/output/peer.csv","w");need(f!=NULL,"peer log");
 fputs("phase,batches,ioctls,wrong_outputs,digest\n",f);
 uint64_t sums[6]={};

 while(!v->stop){
  if(v->park){
   v->parked=1;
   if(v->probe>v->probe_done){application(0,1);v->probe_done=v->probe;}
   else usleep(1000);
   continue;
  }
  v->parked=0;
  int p=v->phase;if(p<0||p>5)p=0;
  sums[p]+=scan(1024);application(0,1);v->batches[p]++;v->calls[p]+=2048;
 }
 for(int p=0;p<6;p++)fprintf(f,"%d,%llu,%llu,0,%llu\n",p,(unsigned long long)v->batches[p],(unsigned long long)v->calls[p],(unsigned long long)sums[p]);
 fclose(f);_exit(0);
}
static int submit(void){
 int tty=open("/dev/ttyS0",O_RDWR|O_NOCTTY);need(tty>=0,"serial");struct termios mode;need(!tcgetattr(tty,&mode),"termios");cfmakeraw(&mode);need(!tcsetattr(tty,TCSANOW,&mode),"raw serial");FILE *serial=fdopen(tty,"r+");need(serial!=NULL,"serial stream");setvbuf(serial,NULL,_IONBF,0);
 FILE *source=fopen("/model-proposal.c","rb");need(source!=NULL,"source");need(!fseek(source,0,SEEK_END),"source size");long size=ftell(source);need(size>0,"source length");rewind(source);unsigned char *bytes=malloc(size);need(bytes!=NULL&&fread(bytes,1,size,source)==(size_t)size,"source read");fclose(source);
 const char *target=getenv("E7_TARGET");need(target!=NULL,"target");fprintf(serial,"\nUC2_SOURCE 2 %s ",target);for(long i=0;i<size;i++)fprintf(serial,"%02x",bytes[i]);fputc('\n',serial);fflush(serial);free(bytes);
 char line[128];size_t length=0;need(fgets(line,sizeof(line),serial)!=NULL&&sscanf(line,"WK_OBJECT %zu",&length)==1,"package frame");FILE *out=fopen("/tmp/candidate.tar","wb");need(out!=NULL,"package");for(size_t i=0;i<length;i++){unsigned x;need(fscanf(serial,"%2x",&x)==1,"package byte");fputc(x,out);}fclose(out);need(fgets(line,sizeof(line),serial)!=NULL,"package tail");
 int status=system("/bin/busybox mkdir -p /candidate; /bin/busybox tar -xf /tmp/candidate.tar -C /candidate");need(WIFEXITED(status)&&!WEXITSTATUS(status),"package unpack");
 int rc=254;
 if(access("/candidate/compile-error",F_OK)){status=system("cd /candidate && /image-export image.tsv /output/verify > /output/verify.stdout 2> /output/verify.stderr");rc=WIFEXITED(status)?WEXITSTATUS(status):255;}
 fprintf(serial,"UC2_VERIFY 2 %d\n",rc);fflush(serial);int id=-1,allowed=0;need(fgets(line,sizeof(line),serial)!=NULL&&sscanf(line,"UC2_ADMIT %d %d",&id,&allowed)==2&&id==2,"admission result");
 FILE *f=fopen("/output/admission.csv","w");need(f!=NULL,"admission result");fprintf(f,"proposal,verifier_rc,normal_admitted\n2,%d,%d\n",rc,allowed);fclose(f);
 return rc||!allowed?4:0;
}

/* Untimed observations only; normal admission and publication precede this. */
struct live_jit {uint32_t id,length;uint64_t address;const char *identity;};
static void publisher_fds(pid_t owner){
 char path[512];snprintf(path,sizeof(path),"/proc/%d/fdinfo",owner);
 DIR *directory=opendir(path);need(directory!=NULL,"publisher fdinfo");
 FILE *out=fopen("/output/publisher-fdinfo.txt","w");need(out!=NULL,"publisher fdinfo output");
 fprintf(out,"owner_pid %d\n",owner);struct dirent *entry;
 while((entry=readdir(directory))){
  if(entry->d_name[0]=='.')continue;
  snprintf(path,sizeof(path),"/proc/%d/fdinfo/%s",owner,entry->d_name);
  fprintf(out,"\nfd %s\n",entry->d_name);FILE *in=fopen(path,"r");
  if(!in){fprintf(out,"open_errno %d\n",errno);continue;}
  char bytes[4096];size_t n;while((n=fread(bytes,1,sizeof(bytes),in)))fwrite(bytes,1,n,out);fclose(in);
 }
 fclose(out);closedir(directory);
}
static struct live_jit live_jit(void){
 const char *target=getenv("E7_TARGET");uint32_t cursor=0,id;
 FILE *catalog=fopen("/output/live-programs.csv","w");need(catalog!=NULL,"program catalog");
 fputs("program_id,program_type,name,btf_id,jit_functions,jit_length\n",catalog);
 struct live_jit result={};
 while(!bpf_prog_get_next_id(cursor,&id)){
  cursor=id;int fd=bpf_prog_get_fd_by_id(id);if(fd<0)continue;
  struct bpf_prog_info info={};uint32_t bytes=sizeof(info);
  if(bpf_obj_get_info_by_fd(fd,&info,&bytes)){close(fd);continue;}
  fprintf(catalog,"%u,%u,%s,%u,%u,%u\n",info.id,info.type,info.name,info.btf_id,info.nr_jited_ksyms,info.jited_prog_len);
  if(strncmp(info.name,target,sizeof(info.name)-1)||!info.nr_jited_ksyms){close(fd);continue;}
  uint32_t nk=info.nr_jited_ksyms,nl=info.nr_jited_func_lens,nf=info.nr_func_info;
  uint64_t *addresses=calloc(nk,sizeof(*addresses));uint32_t *lengths=calloc(nl?nl:1,sizeof(*lengths));
  struct bpf_func_info *functions=calloc(nf?nf:1,sizeof(*functions));need(addresses&&lengths&&functions,"program info buffers");
  struct bpf_prog_info detail={.nr_jited_ksyms=nk,.jited_ksyms=(uintptr_t)addresses,
   .nr_jited_func_lens=nl,.jited_func_lens=(uintptr_t)lengths,
   .nr_func_info=nf,.func_info_rec_size=sizeof(*functions),.func_info=(uintptr_t)functions};
  bytes=sizeof(detail);int rc=bpf_obj_get_info_by_fd(fd,&detail,&bytes);
  if(!rc){
   unsigned index=0;const char *identity="program_name";
   struct btf *btf=info.btf_id?btf__load_from_kernel_by_id(info.btf_id):NULL;if(libbpf_get_error(btf))btf=NULL;
   if(btf)for(unsigned i=0;i<nf&&i<nk;i++){
    const struct btf_type *type=btf__type_by_id(btf,functions[i].type_id);
    const char *name=type?btf__name_by_offset(btf,type->name_off):NULL;
    if(name&&!strcmp(name,target)){index=i;identity="btf_function";break;}
   }
   result=(struct live_jit){.id=info.id,.address=addresses[index],.length=index<nl?lengths[index]:info.jited_prog_len,.identity=identity};
   btf__free(btf);
  }
  free(addresses);free(lengths);free(functions);close(fd);
 }
 fclose(catalog);need(result.address&&result.length,"live JIT metadata");return result;
}
static FILE *witness_serial(void){
 int fd=open("/dev/ttyS0",O_RDWR|O_NOCTTY);need(fd>=0,"witness serial");
 struct termios mode;need(!tcgetattr(fd,&mode),"witness termios");cfmakeraw(&mode);need(!tcsetattr(fd,TCSANOW,&mode),"witness raw serial");
 FILE *stream=fdopen(fd,"r+");need(stream!=NULL,"witness stream");setvbuf(stream,NULL,_IONBF,0);return stream;
}
static void witness(struct shared *v,int rule,int programs[2],pid_t owner){
 publisher_fds(owner);
 struct live_jit jit=live_jit();FILE *serial=witness_serial();FILE *log=fopen("/output/witness.csv","w");need(log!=NULL,"witness log");
 fputs("phase,participant,selected_rule,controller_pid,application_ns,output_errors\n",log);
 v->park=1;while(!v->parked)usleep(1000);
 for(int phase=1;phase<=4;phase++){
  int peer_phase=phase==2,selected=phase!=3;const char *participant=peer_phase?"B":"A";
  need(!rt_kernel_rule_update(rule,programs[selected],-1),"witness rule update");v->phase=selected?1:2;
  fprintf(serial,"\nUC2_WITNESS_BEGIN %d %s %u %llx %u %s %d\n",phase,participant,jit.id,(unsigned long long)jit.address,jit.length,jit.identity,getpid());
  char reply[128];need(fgets(reply,sizeof(reply),serial)!=NULL,"witness go");uint64_t elapsed;
  if(peer_phase){int command=v->probe+1;uint64_t start=now();v->probe=command;while(v->probe_done<command)usleep(1000);elapsed=now()-start;}
  else elapsed=application(0,0);
  fprintf(serial,"UC2_WITNESS_DONE %d\n",phase);need(fgets(reply,sizeof(reply),serial)!=NULL,"witness release");
  fprintf(log,"%d,%s,%d,%d,%llu,0\n",phase,participant,selected,getpid(),(unsigned long long)elapsed);fflush(log);
 }
 fputs("UC2_WITNESS_CLOSE\n",serial);char reply[128];need(fgets(reply,sizeof(reply),serial)!=NULL,"witness close");
 fclose(serial);fclose(log);v->park=0;while(v->parked)usleep(1000);
}

static void trace_setting(const char *name, const char *value)
{
 char *path=NULL;need(asprintf(&path,"/sys/kernel/tracing/%s",name)>=0,"trace path");
 FILE *f=fopen(path,"w");need(f!=NULL,"trace setting");
 need(fputs(value,f)>=0&&!fclose(f),"trace write");free(path);
}
static int trace_name_compare(const void *a,const void *b)
{
 return strcmp(*(char *const *)a,*(char *const *)b);
}
static void trace_workload(unsigned audits)
{
 if(mount("tracefs","/sys/kernel/tracing","tracefs",0,NULL)&&errno!=EBUSY)need(0,"tracefs");
 trace_setting("tracing_on","0");trace_setting("current_tracer","function");
 FILE *f=fopen("/verified.names","r");need(f!=NULL,"verified names");
 char **names=NULL,*line=NULL;size_t count=0,capacity=0;ssize_t length;
 while((length=getline(&line,&capacity,f))>=0){
  line[strcspn(line,"\r\n")]=0;if(!*line)continue;
  char **next=realloc(names,(count+1)*sizeof(*names));need(next!=NULL,"trace names");
  names=next;names[count]=strdup(line);need(names[count]!=NULL,"trace name");count++;
 }
 fclose(f);qsort(names,count,sizeof(*names),trace_name_compare);
 FILE *available=fopen("/sys/kernel/tracing/available_filter_functions","r");
 FILE *filter=fopen("/sys/kernel/tracing/set_ftrace_filter","w");
 FILE *selected=fopen("/output/reachability-filter.txt","w");
 need(available&&filter&&selected,"trace filter");
 while((length=getline(&line,&capacity,available))>=0){
  line[strcspn(line," \t\r\n")]=0;char *key=line;
  if(bsearch(&key,names,count,sizeof(*names),trace_name_compare)){
   fprintf(filter,"%s\n",line);fprintf(selected,"%s\n",line);
  }
 }
 fclose(available);need(!fclose(filter),"filter write");fclose(selected);
 for(size_t i=0;i<count;i++)free(names[i]);free(names);free(line);
 char pid[32];snprintf(pid,sizeof(pid),"%d",getpid());
 trace_setting("set_ftrace_pid",pid);trace_setting("options/function-fork","1");
 trace_setting("buffer_size_kb","8192");trace_setting("trace","");
 trace_setting("tracing_on","1");
 for(unsigned i=0;i<audits;i++)application(0,0);
 trace_setting("tracing_on","0");
 f=fopen("/sys/kernel/tracing/trace","r");
 FILE *out=fopen("/output/reachability.trace","w");need(f&&out,"trace output");
 char bytes[4096];size_t n;while((n=fread(bytes,1,sizeof(bytes),f)))fwrite(bytes,1,n,out);
 fclose(f);fclose(out);
 trace_setting("current_tracer","nop");trace_setting("set_ftrace_pid","");
 trace_setting("options/function-fork","0");
 printf("application_audits,%u\n",audits);
}


int main(int argc,char **argv){
 if(argc==4&&!strcmp(argv[1],"--hold")){char c='r';need(write(atoi(argv[2]),&c,1)==1,"ready");close(atoi(argv[2]));need(read(atoi(argv[3]),&c,1)==1,"hold");return 0;}
 need(!syscall(SYS_mount,"none","/sys/fs/cgroup","cgroup2",0,NULL),"cgroups");need(!mkdir("/sys/fs/cgroup/a",0755)&&!mkdir("/sys/fs/cgroup/b",0755),"groups");
 need(!mkdir("/data/e7-tree",0755),"tree");setup();application(1,0);
 if(argc==3&&!strcmp(argv[1],"--trace")){join("a");trace_workload(strtoul(argv[2],NULL,10));return 0;}
 struct shared *v=mmap(NULL,sizeof(*v),PROT_READ|PROT_WRITE,MAP_SHARED|MAP_ANONYMOUS,-1,0);need(v!=MAP_FAILED,"shared");memset(v,0,sizeof(*v));
 pid_t pp=fork();need(pp>=0,"peer fork");if(!pp)peer(v);join("a");
 FILE *f=fopen("/output/selected.csv","w"),*t=fopen("/output/times.csv","w"),*app=fopen("/output/application.csv","w");need(f&&t&&app,"logs");
 fputs("repetition,selected,ioctls,nanoseconds,digest,wrong_outputs\n",f);fputs("operation,nanoseconds\n",t);fputs("repetition,selected,audits,files_per_audit,nanoseconds,output_errors\n",app);
 uint64_t d=scan(32768);fprintf(f,"-1,0,65536,0,%llu,0\n",(unsigned long long)d);fflush(f);
 uint64_t proposal_start=now();pid_t proposer=fork();need(proposer>=0,"proposer fork");if(!proposer)_exit(submit());int proposal_status=0;uint64_t during=0;
 while(waitpid(proposer,&proposal_status,WNOHANG)==0){scan(1024);application(0,0);during++;}
 fprintf(t,"working_during_admission_batches,%llu\n",(unsigned long long)during);fflush(t);
 if(!WIFEXITED(proposal_status)||WEXITSTATUS(proposal_status)){v->stop=1;waitpid(pp,NULL,0);return 6;}
 uint64_t start=now();int release;pid_t owner=publish(0,&release);uint64_t attach=now()-start;fprintf(t,"publish_ready,%llu\n",(unsigned long long)attach);fflush(t);
 if(owner<0){v->stop=1;waitpid(pp,NULL,0);fclose(f);fclose(t);fclose(app);return 5;}
 v->phase=1;d=scan(1024);fprintf(t,"proposal_to_active,%llu\n",(unsigned long long)(now()-proposal_start));fprintf(t,"publish_first_result,%llu\n",(unsigned long long)(now()-start));fflush(t);
 int fd=rule_fd(),group=open("/sys/fs/cgroup/a",O_RDONLY|O_DIRECTORY);need(fd>=0&&group>=0,"rule");
 int programs[2]={rt_cgroup_rule_program(group,0,NULL,0),rt_cgroup_rule_program(group,1,NULL,0)};need(programs[0]>=0&&programs[1]>=0,"predicates");
 if(getenv("E7_WITNESS"))witness(v,fd,programs,owner);
 for(int rep=0;rep<9;rep++)for(int step=0;step<2;step++){
  int chosen=(rep+step)%2;start=now();need(!rt_kernel_rule_update(fd,programs[chosen],-1),"switch");
  fprintf(t,"switch_%d,%llu\n",chosen,(unsigned long long)(now()-start));fflush(t);v->phase=chosen?1:2;
  uint64_t app_ns=0;for(int a=0;a<20;a++)app_ns+=application(0,0);fprintf(app,"%d,%d,20,64,%llu,0\n",rep,chosen,(unsigned long long)app_ns);fflush(app);
  start=now();d=scan(131072);fprintf(f,"%d,%d,262144,%llu,%llu,0\n",rep,chosen,(unsigned long long)(now()-start),(unsigned long long)d);fflush(f);
 }
 close(programs[0]);close(programs[1]);close(fd);close(group);
 start=now();rollback(owner,release);fprintf(t,"rollback,%llu\n",(unsigned long long)(now()-start));
 v->phase=3;start=now();d=scan(32768);fprintf(f,"-2,0,65536,%llu,%llu,0\n",(unsigned long long)(now()-start),(unsigned long long)d);fflush(f);
 application(0,0);
 v->stop=1;int status;need(waitpid(pp,&status,0)==pp&&WIFEXITED(status)&&!WEXITSTATUS(status),"peer exit");
 fclose(f);fclose(t);fclose(app);return 0;
}
