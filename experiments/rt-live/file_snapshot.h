/* SPDX-License-Identifier: GPL-2.0-only */
#ifndef RT_FILE_SNAPSHOT_H
#define RT_FILE_SNAPSHOT_H
#include <cerrno>
#include <climits>
#include <fcntl.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <vector>
/* Cold, caller-owned byte/length inverse for one regular file. The caller
 * quiesces ALL aliases and writers before capture and during each restore,
 * keeps the journal alive, and serializes capture/restore. Once restoration
 * starts, its completed byte prefix must stay unchanged until recovery succeeds.
 * This is not a
 * filesystem transaction: metadata, sparse allocation, PTE residency and
 * irreversible external effects are outside its contract. No process-death
 * recovery. Pair with task_view_effects.h for code/effect trial ownership.
 * A duplicate pins the actual open-file description despite descriptor reuse.
 * pread/pwrite preserve its shared cursor. Linux pwrite on O_APPEND appends;
 * every attempt refuses that mode before changing length or bytes. Serialize
 * flag writers with each capture/restore; flags may change between attempts.
 * A failed restore retains both the descriptor and its completed byte prefix.
 * Capture, restore and descriptor release belong to the capturing task. A
 * fork-copied journal refuses EXDEV before restore/recapture and its destructor
 * leaves the parent's shared descriptor untouched. A child may capture a fresh
 * journal. In a private FD table an inherited pin remains until exec/exit;
 * there is no ownership transfer. Keep the creator alive in its PID namespace.
 * Rebuild clients and use fresh objects; this changes the private class representation.
 */
class rt_file_snapshot {
 int descriptor_=-1;
 int task_id_=0;
 std::vector<unsigned char> bytes_;
 size_t restored_=0;
public:
 rt_file_snapshot()=default;
 rt_file_snapshot(const rt_file_snapshot&)=delete;
 rt_file_snapshot&operator=(const rt_file_snapshot&)=delete;
 ~rt_file_snapshot(){if(descriptor_>=0&&syscall(SYS_gettid)==task_id_)::close(descriptor_);}
 int capture(int descriptor,size_t maximum){
  long task=syscall(SYS_gettid);if(task<0)return -errno;
  if(descriptor_>=0)return task_id_==task?-EBUSY:-EXDEV;
  int fd=fcntl(descriptor,F_DUPFD_CLOEXEC,0);if(fd<0)return -errno;
  auto refuse=[&](int rc){::close(fd);bytes_.clear();return rc;};
  int flags=fcntl(fd,F_GETFL);if(flags<0)return refuse(-errno);
  if(flags&O_APPEND)return refuse(-EOPNOTSUPP);
  if((flags&O_ACCMODE)!=O_RDWR)return refuse(-EBADF);
  struct stat st{};if(fstat(fd,&st))return refuse(-errno);
  if(!S_ISREG(st.st_mode))return refuse(-EINVAL);
  if(st.st_size<0||static_cast<unsigned long long>(st.st_size)>maximum)return refuse(-EFBIG);
  try{bytes_.resize(st.st_size);}catch(...){return refuse(-ENOMEM);}
  size_t cursor=0;while(cursor<bytes_.size()){
   size_t count=bytes_.size()-cursor;if(count>SSIZE_MAX)count=SSIZE_MAX;
   ssize_t n=pread(fd,bytes_.data()+cursor,count,cursor);
   if(n<0){if(errno==EINTR)continue;return refuse(-errno);}
   if(!n)return refuse(-EIO);cursor+=n;
  }
  descriptor_=fd;task_id_=task;restored_=0;return 0;
 }
 int restore(){
  if(descriptor_<0)return -EINVAL;
  long task=syscall(SYS_gettid);if(task<0)return -errno;
  if(task_id_!=task)return -EXDEV;
  int flags=fcntl(descriptor_,F_GETFL);if(flags<0)return -errno;
  if(flags&O_APPEND)return -EOPNOTSUPP;
  struct stat st{};if(fstat(descriptor_,&st))return -errno;
  if(st.st_size!=static_cast<off_t>(bytes_.size())&&ftruncate(descriptor_,bytes_.size()))return -errno;
  while(restored_<bytes_.size()){
   size_t count=bytes_.size()-restored_;if(count>SSIZE_MAX)count=SSIZE_MAX;
   ssize_t n=pwrite(descriptor_,bytes_.data()+restored_,count,restored_);
   if(n<0){if(errno==EINTR)continue;return -errno;}
   if(!n)return -EIO;restored_+=n;
  }
  return 0;
 }
 size_t restored()const{return restored_;}
 size_t size()const{return bytes_.size();}
 static int undo(void *argument){return static_cast<rt_file_snapshot*>(argument)->restore();}
};
#endif
