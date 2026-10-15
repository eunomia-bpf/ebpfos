// SPDX-License-Identifier: GPL-2.0-only
// Guest diagnostic. Linux creates and removes the actual eventfs objects.
#include <elf.h>
struct TracefsLifecycle {
 int directory=-1,file=-1;struct stat original_dir={},original_file={};
 std::ofstream cases{"/output/tracefs-lifecycle.csv"};
 std::ofstream times{"/output/tracefs-lifecycle-times.csv"};
 TracefsLifecycle(){
  cases<<"trial,retained_directory,retained_file,deleted_child_errno,deleted_path_errno,recreated_directory,old_directory_errno,new_enable,removed_again_errno\n";
  times<<"trial,remove_ns,recreate_ns\n";
 }
 static void command(bool create){
  std::string text="-:rt_runtime/lifetime\n";
  if(create){
   // Use the executable's real entry offset, without enabling the probe.
   // No instruction is patched and no event callback is executed by this test.
   int fd=open("/bin/busybox",O_RDONLY|O_CLOEXEC);need(fd>=0,"open BusyBox ELF");
   Elf64_Ehdr eh={};need(pread(fd,&eh,sizeof(eh),0)==sizeof(eh)&&!memcmp(eh.e_ident,ELFMAG,SELFMAG)&&eh.e_ident[EI_CLASS]==ELFCLASS64&&eh.e_phentsize==sizeof(Elf64_Phdr),"BusyBox ELF header");
   unsigned long long offset=0;bool found=false;
   for(unsigned i=0;i<eh.e_phnum;++i){Elf64_Phdr ph={};need(pread(fd,&ph,sizeof(ph),eh.e_phoff+i*sizeof(ph))==sizeof(ph),"BusyBox ELF segment");if(ph.p_type==PT_LOAD&&(ph.p_flags&PF_X)&&eh.e_entry>=ph.p_vaddr&&eh.e_entry-ph.p_vaddr<ph.p_filesz){offset=ph.p_offset+eh.e_entry-ph.p_vaddr;found=true;break;}}
   close(fd);need(found,"BusyBox entry has executable file bytes");char value[32];snprintf(value,sizeof(value),"0x%llx",offset);text="p:rt_runtime/lifetime /bin/busybox:"+std::string(value)+"\n";
  }
  int fd=open("/tmp/rt-trace/uprobe_events",O_WRONLY|O_APPEND|O_CLOEXEC);need(fd>=0,"open dynamic event registration");need(::write(fd,text.data(),text.size())==(ssize_t)text.size(),create?"create actual dynamic event":"remove actual dynamic event");need(!close(fd),"close dynamic event registration");
 }
 void retain(unsigned trial){
  (void)trial;command(true);
  directory=open("/tmp/rt-trace/events/rt_runtime/lifetime",O_PATH|O_DIRECTORY|O_CLOEXEC);need(directory>=0&&!fstat(directory,&original_dir),"retain actual eventfs directory");
  file=openat(directory,"enable",O_PATH|O_CLOEXEC);need(file>=0&&!fstat(file,&original_file),"retain actual eventfs file");
  struct stat st={};need(!fstatat(directory,"enable",&st,0),"warm cached eventfs child");
 }
 static int missing(int fd,const char *path){struct stat st={};errno=0;int result=fstatat(fd,path,&st,0);int error=errno;need(result==-1&&error==ENOENT,"removed eventfs path is absent");return error;}
 void remove_and_recreate(unsigned trial){
  // The same real objects stayed open across the completed version switch.
  struct stat before_dir={},before_file={};need(!fstat(directory,&before_dir)&&!fstat(file,&before_file),"retained eventfs objects after switch");
  bool same_dir=before_dir.st_dev==original_dir.st_dev&&before_dir.st_ino==original_dir.st_ino;
  bool same_file=before_file.st_dev==original_file.st_dev&&before_file.st_ino==original_file.st_ino;
  need(same_dir&&same_file,"eventfs object identity survives switch");
  auto start=Clock::now();command(false);auto remove_ns=ns(start);
  // O_PATH retains the old dentry. Its cached child must be revalidated using
  // the original is_freed bit, and rejected before a new lookup can succeed.
  int child_error=missing(directory,"enable");int path_error=missing(AT_FDCWD,"/tmp/rt-trace/events/rt_runtime/lifetime/enable");
  struct stat deleted_dir={},deleted_file={};need(!fstat(directory,&deleted_dir)&&!fstat(file,&deleted_file),"retained deleted objects remain valid");
  same_dir=same_dir&&deleted_dir.st_dev==original_dir.st_dev&&deleted_dir.st_ino==original_dir.st_ino;
  same_file=same_file&&deleted_file.st_dev==original_file.st_dev&&deleted_file.st_ino==original_file.st_ino;
  start=Clock::now();command(true);auto recreate_ns=ns(start);
  int next=open("/tmp/rt-trace/events/rt_runtime/lifetime",O_PATH|O_DIRECTORY|O_CLOEXEC);struct stat next_dir={},enabled={};
  need(next>=0&&!fstat(next,&next_dir)&&!fstatat(next,"enable",&enabled,0),"recreated eventfs path is usable");
  bool different=next_dir.st_dev==original_dir.st_dev&&next_dir.st_ino!=original_dir.st_ino;need(different,"recreation has a distinct directory identity");
  int old_error=missing(directory,"enable");need(S_ISREG(enabled.st_mode),"new event enable is a regular file");
  command(false);int second_error=missing(next,"enable");
  close(next);close(file);close(directory);file=directory=-1;
  cases<<trial<<','<<same_dir<<','<<same_file<<','<<child_error<<','<<path_error<<','<<different<<','<<old_error<<','<<S_ISREG(enabled.st_mode)<<','<<second_error<<'\n';cases.flush();
  times<<trial<<','<<remove_ns<<','<<recreate_ns<<'\n';times.flush();
 }
};
