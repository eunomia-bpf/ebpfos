/* SPDX-License-Identifier: GPL-2.0-only */
#pragma once
#include "source_compatibility.h"
#include <sys/stat.h>
#include <sys/mman.h>
#include <pthread.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>

struct RtSourceLease {std::string owner,name,kind;std::set<unsigned> ids;};

// One boot-local registry for this linker. Serialize check + publication;
// release the lock before running workloads, which may invoke another linker.
// Kernel program/module BTF IDs witness code lifetime without pinning code.
class RtSharedSourceRegistry {
 std::string directory;pthread_mutex_t *mutex=nullptr;bool locked=false;
public:
 explicit RtSharedSourceRegistry(std::string location="/run/rt-object-contracts"):directory(std::move(location)){
  if(mkdir(directory.c_str(),0700)&&errno!=EEXIST)throw std::runtime_error("create source registry directory");
  // Publish a fully initialized shared mutex inode atomically. This also
  // works on small kernels with CONFIG_FILE_LOCKING=n. Robust futex cleanup
  // lets the next controller recover after a lock owner's process dies.
  auto path=directory+"/lock";int descriptor=open(path.c_str(),O_RDWR|O_CLOEXEC);
  if(descriptor<0&&errno==ENOENT){
   std::string temporary=directory+"/lock-XXXXXX";int fd=mkstemp(temporary.data());
   if(fd<0)throw std::runtime_error("create source registry mutex");
   if(ftruncate(fd,sizeof(pthread_mutex_t))){close(fd);unlink(temporary.c_str());throw std::runtime_error("size source registry mutex");}
   auto *mapping=mmap(nullptr,sizeof(pthread_mutex_t),PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);
   if(mapping==MAP_FAILED){close(fd);unlink(temporary.c_str());throw std::runtime_error("initialize source registry mutex mapping");}
   pthread_mutexattr_t attributes;int error=pthread_mutexattr_init(&attributes);bool initialized=!error;
   if(!error)error=pthread_mutexattr_setpshared(&attributes,PTHREAD_PROCESS_SHARED);
   if(!error)error=pthread_mutexattr_setrobust(&attributes,PTHREAD_MUTEX_ROBUST);
   if(!error)error=pthread_mutex_init(static_cast<pthread_mutex_t *>(mapping),&attributes);
   if(initialized)pthread_mutexattr_destroy(&attributes);munmap(mapping,sizeof(pthread_mutex_t));close(fd);
   if(!error&&link(temporary.c_str(),path.c_str())&&errno!=EEXIST)error=errno;
   unlink(temporary.c_str());if(error)throw std::runtime_error("publish source registry mutex");
   descriptor=open(path.c_str(),O_RDWR|O_CLOEXEC);
  }
  if(descriptor<0)throw std::runtime_error("open source registry mutex");
  struct stat info{};if(fstat(descriptor,&info)||info.st_size!=sizeof(pthread_mutex_t)){close(descriptor);throw std::runtime_error("invalid source registry mutex");}
  auto *mapping=mmap(nullptr,sizeof(pthread_mutex_t),PROT_READ|PROT_WRITE,MAP_SHARED,descriptor,0);close(descriptor);
  if(mapping==MAP_FAILED)throw std::runtime_error("map source registry mutex");mutex=static_cast<pthread_mutex_t *>(mapping);
  lock();
 }
 void lock(){if(locked)return;int error=pthread_mutex_lock(mutex);if(error==EOWNERDEAD)error=pthread_mutex_consistent(mutex);if(error)throw std::runtime_error("lock source registry: "+std::to_string(error));locked=true;}
 void unlock(){if(locked&&pthread_mutex_unlock(mutex))throw std::runtime_error("unlock source registry");locked=false;}
 void load(RtSourceCompatibility &contracts,std::vector<RtSourceLease> &leases){
  if(!locked)throw std::runtime_error("source registry load without lock");
  auto path=directory+"/state.json";int fd=open(path.c_str(),O_RDONLY|O_CLOEXEC);
  if(fd<0){if(errno==ENOENT){contracts.restore(llvm::json::Array{});leases.clear();return;}throw std::runtime_error("open source registry state");}
  close(fd);
  // The locked file is authoritative. Release the previous cache before
  // parsing its replacement; an invalid file still aborts the controller.
  contracts.restore(llvm::json::Array{});
  auto value=RtSourceCompatibility::read(path);auto *state=value.getAsObject();
  if(!state || (state->getInteger("format")!=1 && state->getInteger("format")!=2) || !state->get("contracts") || !state->getArray("leases"))throw std::runtime_error("invalid source registry state");
  std::vector<RtSourceLease> restored;
  for(auto &row:*state->getArray("leases")){auto *entry=row.getAsObject();
   if(!entry || !entry->getString("owner") || !entry->getString("name") || !entry->getString("kind") || !entry->getArray("ids"))throw std::runtime_error("invalid source registry lease");
   RtSourceLease lease{entry->getString("owner")->str(),entry->getString("name")->str(),entry->getString("kind")->str(),{}};
   if(lease.owner.empty() || (lease.kind!="program"&&lease.kind!="module_btf"))throw std::runtime_error("invalid source registry code kind");
   for(auto &id:*entry->getArray("ids")){auto n=id.getAsInteger();if(!n||*n<=0||uint64_t(*n)>UINT32_MAX)throw std::runtime_error("invalid source registry code ID");lease.ids.insert(unsigned(*n));}
   if(lease.ids.empty())throw std::runtime_error("empty source registry code lease");
   restored.push_back(std::move(lease));
  }
  bool encoded=state->getInteger("format")==2;
  contracts.restore(std::move(*state->get("contracts")),encoded);leases=std::move(restored);
 }
 void save(const RtSourceCompatibility &contracts,const std::vector<RtSourceLease> &leases){
  if(!locked)throw std::runtime_error("source registry save without lock");
  llvm::json::Array rows;
  for(auto &lease:leases){llvm::json::Array ids;for(auto id:lease.ids)ids.push_back(int64_t(id));
   rows.push_back(llvm::json::Object{{"owner",lease.owner},{"name",lease.name},{"kind",lease.kind},{"ids",std::move(ids)}});
  }
  auto temporary=directory+"/state.new";int fd=open(temporary.c_str(),O_WRONLY|O_CREAT|O_TRUNC|O_CLOEXEC,0600);
  if(fd<0)throw std::runtime_error("create source registry state");
  int error;
  {
   llvm::raw_fd_ostream output(fd,false);
   output<<"{\"format\":2,\"contracts\":";contracts.writeEncodedSnapshot(output);
   output<<",\"leases\":"<<llvm::formatv("{0}",llvm::json::Value(std::move(rows)))<<'}';
   output.flush();error=output.has_error()?-1:0;
  }
  if(!error)error=fsync(fd);if(close(fd))error=-1;
  if(error || rename(temporary.c_str(),(directory+"/state.json").c_str()))throw std::runtime_error("publish source registry state");
 }
 ~RtSharedSourceRegistry(){if(mutex){if(locked)pthread_mutex_unlock(mutex);munmap(mutex,sizeof(pthread_mutex_t));}}
};
