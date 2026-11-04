/* Real ext4 metadata scanner and experiment controller. Product linking remains shared. */
#define _GNU_SOURCE
#include <sys/ioctl.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/stat.h>
#include <linux/fs.h>
#include <bpf/libbpf.h>
#include <bpf/bpf.h>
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

static int candidate_fd=-1;
struct code_range {uint64_t lo,hi;};
static struct code_range ranges[64];static unsigned nranges;
static void program_ranges(void){
 union bpf_attr a={};FILE *f=fopen("/output/jit-ranges.csv","w");need(f!=NULL,"range log");
 fputs("program_id,name,start,end\n",f);
 while(!syscall(SYS_bpf,BPF_PROG_GET_NEXT_ID,&a,sizeof(a))){
  unsigned id=a.next_id;union bpf_attr b={.prog_id=id};int fd=syscall(SYS_bpf,BPF_PROG_GET_FD_BY_ID,&b,sizeof(b));need(fd>=0,"prog fd");
  struct bpf_prog_info info={};b=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof(info),.info=(uintptr_t)&info}};
  need(!syscall(SYS_bpf,BPF_OBJ_GET_INFO_BY_FD,&b,sizeof(b)),"prog info");
  if(!strncmp(info.name,getenv("E7_TARGET"),15)){
   uint64_t ips[64]={};uint32_t lens[64]={};char name[16];memcpy(name,info.name,sizeof(name));info=(struct bpf_prog_info){};info.nr_jited_ksyms=64;info.nr_jited_func_lens=64;info.jited_ksyms=(uintptr_t)ips;info.jited_func_lens=(uintptr_t)lens;
   b=(union bpf_attr){.info={.bpf_fd=fd,.info_len=sizeof(info),.info=(uintptr_t)&info}};
   need(!syscall(SYS_bpf,BPF_OBJ_GET_INFO_BY_FD,&b,sizeof(b)),"prog ranges");
   for(unsigned j=0;j<info.nr_jited_ksyms&&j<64;j++){need(nranges<64,"range count");ranges[nranges++]=(struct code_range){ips[j],ips[j]+lens[j]};fprintf(f,"%u,%s,%llu,%llu\n",id,name,(unsigned long long)ips[j],(unsigned long long)(ips[j]+lens[j]));}
  }
  if(!strncmp(info.name,getenv("E7_TARGET"),15)){if(candidate_fd>=0)close(candidate_fd);candidate_fd=fd;}else close(fd);a=(union bpf_attr){.start_id=id};
 }
 fclose(f);need(nranges>0,"candidate JIT range");
}
struct shared {volatile int stop,phase;uint64_t address;volatile int proof;uint64_t batches[6],calls[6];};
static void peer(struct shared *v){
 join("b");FILE *f=fopen("/output/peer.csv","w");need(f!=NULL,"peer log");
 fputs("phase,batches,ioctls,wrong_outputs,digest\n",f);
 uint64_t sums[6]={};

 while(!v->stop){if(v->proof==1){scan(1024);v->proof=2;}int p=v->phase;if(p<0||p>5)p=0;sums[p]+=scan(1024);application(0,1);v->batches[p]++;v->calls[p]+=2048;}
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

static void trace_proof(int rule,int programs[2],pid_t peer_pid,struct shared *v){
 struct bpf_object *object=bpf_object__open_file("/trace.o",NULL);need(!libbpf_get_error(object),"open tracer");
 struct bpf_program *program=bpf_object__find_program_by_name(object,"trace_entry");need(program!=NULL,"tracer program");
 need(!bpf_program__set_attach_target(program,candidate_fd,getenv("E7_TARGET")),"trace target");
 need(!bpf_object__load(object),"tracer load");int map=bpf_object__find_map_fd_by_name(object,"counts");need(map>=0,"tracer map");
 uint32_t pids[2]={(uint32_t)getpid(),(uint32_t)peer_pid};uint64_t zero=0;
 for(int i=0;i<2;i++)need(!bpf_map_update_elem(map,&pids[i],&zero,BPF_ANY),"trace key");
 struct bpf_link *link=bpf_program__attach_trace(program);need(!libbpf_get_error(link),"attach tracer");
 FILE *f=fopen("/output/execution.csv","w");need(f!=NULL,"trace result");fputs("selected,selected_pid,peer_pid,selected_hits,peer_hits\n",f);
 for(int c=0;c<2;c++){
  need(!rt_kernel_rule_update(rule,programs[c],-1),"trace rule");
  for(int i=0;i<2;i++)need(!bpf_map_update_elem(map,&pids[i],&zero,BPF_ANY),"clear trace");
  scan(1024);v->proof=1;while(v->proof!=2)usleep(1000);
  uint64_t hits[2]={};for(int i=0;i<2;i++)need(!bpf_map_lookup_elem(map,&pids[i],&hits[i]),"trace count");
  fprintf(f,"%d,%u,%u,%llu,%llu\n",c,pids[0],pids[1],(unsigned long long)hits[0],(unsigned long long)hits[1]);fflush(f);
 }
 fclose(f);bpf_link__destroy(link);bpf_object__close(object);close(candidate_fd);
}
int main(int argc,char **argv){
 if(argc==4&&!strcmp(argv[1],"--hold")){char c='r';need(write(atoi(argv[2]),&c,1)==1,"ready");close(atoi(argv[2]));need(read(atoi(argv[3]),&c,1)==1,"hold");return 0;}
 need(!syscall(SYS_mount,"none","/sys/fs/cgroup","cgroup2",0,NULL),"cgroups");need(!mkdir("/sys/fs/cgroup/a",0755)&&!mkdir("/sys/fs/cgroup/b",0755),"groups");
 need(!mkdir("/data/e7-tree",0755),"tree");setup();application(1,0);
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
 program_ranges();trace_proof(fd,programs,pp,v);
 for(int rep=0;rep<9;rep++)for(int step=0;step<2;step++){
  int chosen=(rep+step)%2;start=now();need(!rt_kernel_rule_update(fd,programs[chosen],-1),"switch");
  fprintf(t,"switch_%d,%llu\n",chosen,(unsigned long long)(now()-start));fflush(t);v->phase=chosen?1:2;
  uint64_t app_ns=0;for(int a=0;a<20;a++)app_ns+=application(0,0);fprintf(app,"%d,%d,20,64,%llu,0\n",rep,chosen,(unsigned long long)app_ns);fflush(app);
  start=now();d=scan(131072);fprintf(f,"%d,%d,262144,%llu,%llu,0\n",rep,chosen,(unsigned long long)(now()-start),(unsigned long long)d);fflush(f);
 }
 close(programs[0]);close(programs[1]);close(fd);close(group);
 start=now();rollback(owner,release);fprintf(t,"rollback,%llu\n",(unsigned long long)(now()-start));
 v->phase=3;start=now();d=scan(32768);fprintf(f,"-2,0,65536,%llu,%llu,0\n",(unsigned long long)(now()-start),(unsigned long long)d);fflush(f);
 v->stop=1;int status;need(waitpid(pp,&status,0)==pp&&WIFEXITED(status)&&!WEXITSTATUS(status),"peer exit");
 fclose(f);fclose(t);fclose(app);return 0;
}
