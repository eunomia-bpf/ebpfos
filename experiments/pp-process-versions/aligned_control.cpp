// SPDX-License-Identifier: GPL-2.0-only
#include <bpf/bpf.h>
#include <bpf/btf.h>
#include <bpf/libbpf.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <cstdio>
#include <cstring>
#include <fstream>
#include <string>
#include <vector>
#include "manager_client.h"
#include "channels.h"
#include "aligned.h"
#include "../rt-live/function_view_process.h"
#ifdef PP_LATE_VIEWS
#include <sys/mman.h>
#include "late_view.h"
#endif
#ifdef PP_DELEGATED_VIEWS
#include <sys/syscall.h>
#include <algorithm>
#include <climits>
static int courier(int view,int command,int ack)
{
 /* Forked libbpf descriptors must not retain any unrelated graph. */
 unsigned keep[]={1,2,(unsigned)view,(unsigned)command,(unsigned)ack};
 std::sort(keep,keep+5);unsigned start=0;
 for(unsigned descriptor:keep){
  if(start<descriptor&&syscall(SYS_close_range,start,descriptor-1,0))return 1;
  start=descriptor+1;
 }
 if(syscall(SYS_close_range,start,UINT_MAX,0)||fcntl(view,F_SETFD,0))return 2;
 char source[24],input[24],output[24];
 snprintf(source,sizeof(source),"%d",view);snprintf(input,sizeof(input),"%d",command);snprintf(output,sizeof(output),"%d",ack);
 execl("/view-courier","view-courier",source,input,output,(char*)nullptr);return 127;
}
#endif
static bpf_object *load(unsigned version)
{
 static char log[1<<20];memset(log,0,sizeof(log));
 LIBBPF_OPTS(bpf_object_open_opts,options,.kernel_log_buf=log,.kernel_log_size=sizeof(log),.kernel_log_level=2);
 auto *object=bpf_object__open_file(version==2?"/aligned.o":version?"/allow.o":"/deny.o",&options);
 int error=libbpf_get_error(object);if(!error)error=bpf_object__load(object);
 std::ofstream("/output/aligned-"+std::to_string(version)+".verifier")<<log;
 if(error)return nullptr;
 bpf_prog_info info{};unsigned bytes=sizeof(info);int fd=bpf_program__fd(bpf_object__next_program(object,nullptr));
 if(bpf_obj_get_info_by_fd(fd,&info,&bytes))return nullptr;
 printf("aligned-loaded,%u,%u,%u,%u\n",version,info.id,info.verified_insns,info.nr_func_info);
 std::vector<char> jit(info.jited_prog_len);info={};info.jited_prog_len=jit.size();info.jited_prog_insns=(__u64)jit.data();
 if(bpf_obj_get_info_by_fd(fd,&info,&bytes))return nullptr;
 std::ofstream("/output/aligned-"+std::to_string(version)+".jit",std::ios::binary).write(jit.data(),jit.size());return object;
}
static bool alive(unsigned id)
{int fd=bpf_prog_get_fd_by_id(id);if(fd<0)return false;close(fd);return true;}
#ifdef PP_EXPORT_VIEWS
#include "export_views.h"
#endif
static int receive(pp_channel channel,char expected)
{char actual;return read(channel.read,&actual,1)==1&&actual==expected?0:-1;}
static int send(pp_channel channel,char value)
{return write(channel.write,&value,1)==1?0:-1;}
int pp_aligned_control_main(int argc,char **argv)
{
 if(argc!=2)return 2;bool compiled=!strcmp(argv[1],"compiled");setvbuf(stdout,nullptr,_IOLBF,0);
 std::vector<unsigned char> bytes(PP_ALIGNED_LENGTH);
 int backing=open("/file-store/aligned-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 if(backing<0||write(backing,bytes.data(),bytes.size())!=(ssize_t)bytes.size())return 3;
#ifdef PP_DELEGATED_VIEWS
 if(fchown(backing,1000,1000))return 31;
#endif
 if(close(backing))return 3;
#ifdef PP_THREE_VIEWS
 int stress=open("/file-store/three-policy",O_CREAT|O_TRUNC|O_RDWR,0600);
 if(stress<0||ftruncate(stress,32UL*1024*1024)||fchown(stress,1000,1000)||close(stress))return 39;
#endif
 int device=open("/dev/pp-versions",O_RDWR);auto *types=btf__parse("/sys/kernel/btf/vmlinux",nullptr);
 if(device<0||libbpf_get_error(types))return 4;
 unsigned native=btf__find_by_name_kind(types,"special_mapping_split",BTF_KIND_FUNC);if(!native)return 5;
#ifdef PP_EXPORT_VIEWS
 if(compiled&&pp_export_initialize(types))return 42;
#endif
 int views[3]={-1,-1,-1};unsigned ids[3]={};bpf_object *objects[3]={};
#ifdef PP_LATE_VIEWS
 int progress_file=open("/file-store/late-progress",O_CREAT|O_TRUNC|O_RDWR,0600);
 if(progress_file<0||ftruncate(progress_file,4096))return 21;
#ifdef PP_DELEGATED_VIEWS
 if(fchown(progress_file,1000,1000))return 32;
#endif
 auto *progress=(pp_late_progress*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,progress_file,0);
 close(progress_file);if(progress==MAP_FAILED)return 22;
 unsigned initial_versions=2;
#else
 unsigned initial_versions=3;
#endif
 auto prepare=[&](unsigned version){
  pp_view_create request{};request.source={-1,native,0,version};
  if(compiled){
   objects[version]=load(version);if(!objects[version])return 6;
   request.source.program=bpf_program__fd(bpf_object__next_program(objects[version],nullptr));
   request.source.compiled_function=btf__find_by_name_kind(bpf_object__btf(objects[version]),"special_mapping_split",BTF_KIND_FUNC);
   bpf_prog_info info{};unsigned length=sizeof(info);if(bpf_obj_get_info_by_fd(request.source.program,&info,&length))return 7;
   ids[version]=info.id;
#ifdef PP_EXPORT_VIEWS
   views[version]=pp_export_publish(&request.source);
   if(version==2)pp_export_close();
#else
   views[version]=pp_manager_publish(&request.source,1);
#endif
   if(views[version]<0)return 8;
  }else{if(ioctl(device,PP_VIEW_CREATE,&request))return 8;views[version]=request.descriptor;}
  if(fcntl(views[version],F_SETFD,0))return 9;
  return 0;
 };
 for(unsigned version=0;version<initial_versions;version++){int error=prepare(version);if(error)return error;}
 pp_channel channels[2][2];pid_t children[2];
 for(unsigned group=0;group<2;group++)if(pp_channel_pair(channels[group]))return 10;
 for(unsigned group=0;group<2;group++){
  children[group]=fork();if(children[group]<0)return 11;
  if(!children[group]){
   if(setpgid(0,0)||rt_function_view_enter(views[pp_aligned_versions[group][0]],PP_PROCESS_VIEW_FD)<0)_exit(12);
   for(unsigned j=0;j<2;j++){pp_channel_close(channels[j][0]);if(j!=group)pp_channel_close(channels[j][1]);}
   for(auto *object:objects)if(object)bpf_object__close(object);
#ifdef PP_EXPORT_VIEWS
   pp_export_close();
#endif
   char command[220];snprintf(command,sizeof(command),"exec /aligned-worker %u %d %d %d %d %d %d",group,device,views[0],views[1],views[2],channels[group][1].read,channels[group][1].write);
   execl("/bin/busybox","busybox","sh","-c",command,(char*)nullptr);_exit(127);
  }
  setpgid(children[group],children[group]);
 }
 for(unsigned group=0;group<2;group++)pp_channel_close(channels[group][1]);
 for(unsigned version=0;version<initial_versions;version++){close(views[version]);if(objects[version])bpf_object__close(objects[version]);objects[version]=nullptr;}
#ifndef PP_LATE_VIEWS
 close(device);
#endif
 for(unsigned phase=0;phase<PP_ALIGNED_PHASES;phase++)for(char stage:std::string("rsd")){
  for(unsigned group=0;group<2;group++)if(receive(channels[group][0],stage))return 13;
  if(stage!='d')for(unsigned group=0;group<2;group++)if(send(channels[group][0],stage))return 14;
#ifdef PP_LATE_VIEWS
  if(!phase&&stage=='d'){
   unsigned long before[2],after[2];
   for(unsigned group=0;group<2;group++)before[group]=__atomic_load_n(&progress->batches[group],__ATOMIC_SEQ_CST);
   printf("late-publication-begin,0,2,%lu,%lu\n",before[0],before[1]);
   int error=prepare(2);if(error)return error;
   for(unsigned group=0;group<2;group++){
    after[group]=__atomic_load_n(&progress->batches[group],__ATOMIC_SEQ_CST);
    printf("late-publication-progress,%u,%lu,%lu,%lu,1024\n",group,before[group],after[group],after[group]-before[group]);
   }
   /* Keep the transfer source in a high slot. After closing it, do no new
    * descriptor allocation until both closed-source refusal checks finish. */
   int transfer=fcntl(views[2],F_DUPFD_CLOEXEC,512);if(transfer<0)return 23;
   close(views[2]);views[2]=transfer;
   pp_late_notice notice{getpid(),transfer,2};
#ifdef PP_DELEGATED_VIEWS
   int commands[2],acks[2];if(pipe(commands)||pipe(acks))return 33;
   pid_t owner=fork();if(owner<0)return 34;
   if(!owner)_exit(courier(transfer,commands[0],acks[1]));
   close(commands[0]);close(acks[1]);char ready;
   if(read(acks[0],&ready,1)!=1||ready!='r')return 35;
   notice.owner=owner;notice.supervisor=getpid();
   printf("delegated-owner,%d,%d,%u,%d\n",getpid(),owner,geteuid(),transfer);
#endif
   for(unsigned group=0;group<2;group++)if(pp_late_transfer(channels[group][0].write,&notice,sizeof(notice),1))return 24;
   for(unsigned group=0;group<2;group++)if(receive(channels[group][0],'i'))return 25;
   close(views[2]);if(objects[2]){bpf_object__close(objects[2]);objects[2]=nullptr;}
#ifdef PP_DELEGATED_VIEWS
   char close_source='c';if(write(commands[1],&close_source,1)!=1||read(acks[0],&ready,1)!=1||ready!='c')return 36;
#endif
   for(unsigned group=0;group<2;group++)if(send(channels[group][0],'i'))return 26;
   for(unsigned group=0;group<2;group++)if(receive(channels[group][0],'x'))return 27;
#ifdef PP_DELEGATED_VIEWS
   char finish='e';if(write(commands[1],&finish,1)!=1)return 37;
   close(commands[1]);close(acks[0]);int status;
   if(waitpid(owner,&status,0)!=owner||!WIFEXITED(status)||WEXITSTATUS(status))return 38;
   printf("delegated-owner-exit,%d,%d,0\n",getpid(),owner);
#endif
   if(compiled){if(!alive(ids[2]))return 28;printf("late-lifetime,%u,imported-tables,1\n",ids[2]);}
   for(unsigned group=0;group<2;group++)if(send(channels[group][0],'x'))return 29;
   close(device);if(munmap(progress,4096))return 30;
  }
#endif
 }
#ifdef PP_FIELD_POLICY
 for(unsigned step=0;step<3;step++)for(char stage:std::string("fg")){
  for(unsigned group=0;group<2;group++)if(receive(channels[group][0],stage))return 40;
  for(unsigned group=0;group<2;group++)if(send(channels[group][0],stage))return 41;
 }
#endif
 for(char stage:std::string("mk")){
  for(unsigned group=0;group<2;group++)if(receive(channels[group][0],stage))return 15;
  if(compiled)for(unsigned version=0;version<3;version++){
   bool expected=stage=='m'&&version!=0;unsigned attempt=0;
   while(alive(ids[version])!=expected&&attempt++<2000)usleep(1000);
   if(attempt>2000||(!expected&&errno!=ENOENT))return 16;
   printf("aligned-lifetime,%u,%u,%c,%u,1\n",version,ids[version],stage,expected);
  }
#ifdef PP_EXPORT_VIEWS
  if(compiled&&pp_export_lifetime(stage))return 43;
#endif
  for(unsigned group=0;group<2;group++)if(send(channels[group][0],stage))return 17;
 }
 for(unsigned group=0;group<2;group++){
  pp_channel_close(channels[group][0]);int status;if(waitpid(children[group],&status,0)!=children[group]||!WIFEXITED(status)||WEXITSTATUS(status))return 18;
 }
 backing=open("/file-store/aligned-policy",O_RDONLY);
 if(backing<0||read(backing,bytes.data(),bytes.size())!=(ssize_t)bytes.size()||close(backing))return 19;
 for(unsigned i=0;i<bytes.size();i++)if(bytes[i]!=((i==4096||i==4104)?0xa0+PP_ALIGNED_PHASES-1:0))return 20;
 printf("aligned-summary,%s,2,3,%u,%u,%lu,0\n",compiled?"compiled":"native",PP_ALIGNED_PHASES,4*PP_ALIGNED_PHASES+4,2*PP_ALIGNED_PHASES*PP_ALIGNED_LENGTH);
 btf__free(types);return 0;
}
