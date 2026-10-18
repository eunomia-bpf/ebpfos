// SPDX-License-Identifier: GPL-2.0-only
// Ordinary userspace file/pipe/memfd calls; no publication or BPF test entry.
#include <sys/mman.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <linux/memfd.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <cstdio>
#include <cstring>
static unsigned failures=0;
static void check(const char *kind,long got,long expected){printf("%s,%ld,%ld,%d\n",kind,got,expected,got==expected);failures+=got!=expected;}
int main(){
 alignas(4096) unsigned char data[8192];unsigned char readback[8192];for(unsigned i=0;i<sizeof(data);++i)data[i]=(i*37+11)&255;
 for(unsigned round=0;round<8;++round){
  int fd=open("/tmp/rt-arrival-file",O_CREAT|O_TRUNC|O_RDWR|O_CLOEXEC,0600);check("open-file",fd>=0,1);if(fd<0)return 2;
  int alias=dup(fd);check("dup-file",alias>=0,1);if(alias<0)return 3;
  check("file-write",write(fd,data,sizeof(data)),sizeof(data));check("seek-set",lseek(alias,512,SEEK_SET),512);
  check("alias-shared-cursor",lseek(fd,0,SEEK_CUR),512);check("file-read",read(fd,readback,32),32);check("read-content",memcmp(readback,data+512,32)==0,1);
  check("seek-end",lseek(alias,-16,SEEK_END),8176);check("alias-tail-cursor",lseek(fd,0,SEEK_CUR),8176);
  errno=0;check("negative-seek",lseek(fd,-1,SEEK_SET),-1);check("negative-seek-errno",errno,EINVAL);
  struct stat a{},b{};check("stat-fd",fstat(fd,&a),0);check("stat-alias",fstat(alias,&b),0);check("same-inode",a.st_ino==b.st_ino,1);
  check("truncate-file",ftruncate(fd,4096),0);check("seek-new-end",lseek(alias,0,SEEK_END),4096);
  auto *mapping=(unsigned char*)mmap(nullptr,4096,PROT_READ,MAP_SHARED,fd,0);check("shared-map",mapping!=MAP_FAILED,1);
  if(mapping==MAP_FAILED)return 4;check("mapped-file-data",memcmp(mapping,data,4096)==0,1);check("unmap-file",munmap(mapping,4096),0);
  int output=open("/tmp/rt-arrival-copy",O_CREAT|O_TRUNC|O_RDWR|O_CLOEXEC,0600);check("copy-output-open",output>=0,1);if(output<0)return 8;
  off_t source_offset=0,output_offset=0;
  check("copy-file-range",syscall(SYS_copy_file_range,fd,&source_offset,output,&output_offset,33,0),33);
  check("copy-source-offset",source_offset,33);check("copy-output-offset",output_offset,33);
  check("copy-preserves-shared-cursor",lseek(alias,0,SEEK_CUR),4096);check("copy-preserves-target-cursor",lseek(output,0,SEEK_CUR),0);
  check("copy-content-read",pread(output,readback,33,0),33);check("copy-content",memcmp(readback,data,33)==0,1);
  int readonly=open("/tmp/rt-arrival-copy",O_RDONLY|O_CLOEXEC);check("copy-readonly-open",readonly>=0,1);if(readonly<0)return 9;
  source_offset=0;output_offset=0;errno=0;
  check("copy-readonly-target",syscall(SYS_copy_file_range,fd,&source_offset,readonly,&output_offset,1,0),-1);check("copy-readonly-errno",errno,EBADF);
  check("copy-readonly-close",close(readonly),0);check("copy-output-close",close(output),0);check("copy-output-unlink",unlink("/tmp/rt-arrival-copy"),0);
  check("close-alias",close(alias),0);check("close-file",close(fd),0);check("unlink-file",unlink("/tmp/rt-arrival-file"),0);
  int pipes[2];check("pipe-create",pipe2(pipes,O_CLOEXEC),0);int writer=dup(pipes[1]);check("pipe-writer-alias",writer>=0,1);
  check("pipe-buffer-size",fcntl(pipes[0],F_GETPIPE_SZ)>=4096,1);check("pipe-set-size",fcntl(pipes[0],F_SETPIPE_SZ,4096),4096);
  check("pipe-write",write(writer,data,257),257);check("pipe-read",read(pipes[0],readback,257),257);check("pipe-content",memcmp(readback,data,257)==0,1);
  // A one-page pipe cannot take both pages in this crossing request.
  // Consume the completed prefix before submitting its remaining suffix.
  iovec vector{data+4096-128,257};long first=vmsplice(writer,&vector,1,0);check("vmsplice-first-prefix",first,128);
  if(first!=128)return 7;check("vmsplice-first-read",read(pipes[0],readback,128),128);check("vmsplice-first-content",memcmp(readback,data+4096-128,128)==0,1);
  vector={data+4096,129};check("vmsplice-suffix",vmsplice(writer,&vector,1,0),129);check("vmsplice-suffix-read",read(pipes[0],readback,129),129);check("vmsplice-suffix-content",memcmp(readback,data+4096,129)==0,1);
  errno=0;check("pipe-seek",lseek(pipes[0],0,SEEK_CUR),-1);check("pipe-seek-errno",errno,ESPIPE);
  check("pipe-close-alias",close(writer),0);check("pipe-close-writer",close(pipes[1]),0);check("pipe-eof",read(pipes[0],readback,1),0);check("pipe-close-reader",close(pipes[0]),0);
  int memfd=syscall(SYS_memfd_create,"rt-arrival-memfd",MFD_CLOEXEC|MFD_ALLOW_SEALING);check("memfd-create",memfd>=0,1);if(memfd<0)return 5;
  check("memfd-size",ftruncate(memfd,4096),0);check("memfd-initial-seals",fcntl(memfd,F_GET_SEALS),0);
  check("memfd-seal",fcntl(memfd,F_ADD_SEALS,F_SEAL_GROW|F_SEAL_SHRINK),0);check("memfd-read-seals",fcntl(memfd,F_GET_SEALS),F_SEAL_GROW|F_SEAL_SHRINK);
  errno=0;check("sealed-shrink",ftruncate(memfd,0),-1);check("sealed-shrink-errno",errno,EPERM);
  mapping=(unsigned char*)mmap(nullptr,4096,PROT_READ|PROT_WRITE,MAP_SHARED,memfd,0);check("memfd-map",mapping!=MAP_FAILED,1);if(mapping==MAP_FAILED)return 6;
  mapping[0]=round+1;check("memfd-pread",pread(memfd,readback,1,0),1);check("memfd-shared-byte",readback[0],round+1);
  check("memfd-unmap",munmap(mapping,4096),0);check("memfd-close",close(memfd),0);
 }
 return failures?1:0;
}
