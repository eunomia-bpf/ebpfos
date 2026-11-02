// SPDX-License-Identifier: GPL-2.0-only
// Apply stock context/reference contracts to linked registration metadata.
// Release requires and consumes an already-owned pointer; it creates no new
// reference. Acquire/nullable results come from the recorded stock contract.
// Native instructions, prototypes, existing flags and IDs retain.
#include "../btf_image.h"
#include "declarations.h"
#include "llvm/Object/ObjectFile.h"
#include "llvm/Support/Endian.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include <fstream>
using namespace llvm;using namespace llvm::object;
int main(int argc,char **argv) {
 if(argc!=4){errs()<<"usage: apply-context-flags LINKED_ELF SOURCE_CONTRACTS REPORT\n";return 2;}
 auto input=MemoryBuffer::getFile(argv[2]);if(!input)return 3;
 auto parsed=json::parse((*input)->getBuffer());auto *request=parsed?parsed->getAsObject():nullptr;
 auto *functions=request?request->getArray("required_contexts"):nullptr;
 bool complete=functions;
 if(!functions)functions=request?request->getArray("functions"):nullptr;
 if(!functions)return 3;
 ebpfos::BTF btf(argv[1]);if(!btf.data)return 3;
 struct Requirement{std::string name;unsigned flags;};
 std::map<unsigned,Requirement> requested;
 for(auto &value:*functions) {
  auto *o=value.getAsObject();auto name=o?o->getString("function"):std::nullopt;
  if(!name)return 3;
  unsigned flags=0;
  if(o->getBoolean(complete?"require_sleepable":"add_sleepable")==true)flags|=ebpfos::native_set::KfuncSleepable;
  if(o->getBoolean(complete?"require_rcu_protected":"add_rcu_protected")==true)flags|=ebpfos::native_set::KfuncRcuProtected;
  if(o->getBoolean(complete?"require_release":"add_release")==true)flags|=1u<<1;
  if(o->getBoolean(complete?"require_acquire":"add_acquire")==true)flags|=1u;
  if(o->getBoolean(complete?"require_ret_null":"add_ret_null")==true)flags|=1u<<2;
  if(!flags)return 3;
  auto ids=btf.find(BTF_KIND_FUNC,*name);if(ids.size()!=1)return 3;
  auto [found,inserted]=requested.emplace(ids[0],Requirement{name->str(),flags});
  if(!inserted)found->second.flags|=flags;
 }
 auto file=ObjectFile::createObjectFile(argv[1]);if(!file){logAllUnhandledErrors(file.takeError(),errs());return 3;}
 auto &object=*file->getBinary();if(!object.isELF() || !object.isLittleEndian() || object.getBytesInAddress()!=8)return 3;
 uint64_t offset=0,available=0;bool found=false;
 for(auto symbol:object.symbols()) {
  auto name=symbol.getName();if(!name){consumeError(name.takeError());return 3;}
  if(*name!="ebpfos_native_ids")continue;
  if(found)return 3;found=true;
  auto address=symbol.getAddress();auto section=symbol.getSection();
  if(!address || !section || *section==object.section_end())return 3;
  auto bytes=(**section).getContents();if(!bytes)return 3;
  if((**section).getName().get()!=StringRef(".BTF_ids") || *address<(**section).getAddress())return 3;
  uint64_t within=*address-(**section).getAddress();if(within>bytes->size())return 3;
  offset=bytes->data()-object.getMemoryBufferRef().getBufferStart()+within;
  available=bytes->size()-within;
 }
 if(!found || available<8)return 3;
 StringRef data=object.getMemoryBufferRef().getBuffer();auto *base=reinterpret_cast<const uint8_t *>(data.data()+offset);
 unsigned count=support::endian::read32le(base);
 if(count>(available-8)/8)return 3;
 struct Patch{uint64_t offset;unsigned flags;};SmallVector<Patch,16> patches;json::Array rows;
 for(unsigned i=0;i<count;++i) {
  auto *pair=base+8+i*8;unsigned id=support::endian::read32le(pair),flags=support::endian::read32le(pair+4);
  auto selected=requested.find(id);if(selected==requested.end())continue;
  // These are stock kfunc checks (include/linux/btf.h). In particular
  // KF_RCU accepts additional pointer kinds and is never inferred here.
  unsigned required=selected->second.flags;
  rows.push_back(json::Object{{"function",selected->second.name},{"native_btf_id",id},
      {"before_flags",flags},{"after_flags",flags|required}});
  if((flags|required)!=flags)patches.push_back({offset+8+i*8+4,flags|required});
  requested.erase(selected);
 }
 if(!requested.empty()){errs()<<"source context function absent from registered native set\n";return 4;}
 // Complete validation precedes the first write. Only flags in this derived
 // image's registration data are touched; code and type bytes stay intact.
 std::fstream output(argv[1],std::ios::binary|std::ios::in|std::ios::out);if(!output)return 4;
 for(auto patch:patches){char bytes[4];support::endian::write32le(bytes,patch.flags);output.seekp(patch.offset);output.write(bytes,4);}
 output.close();if(!output)return 4;
 std::error_code error;raw_fd_ostream report(argv[3],error);if(error)return 4;
 report<<json::Value(json::Object{{"changed",unsigned(patches.size())},{"functions",std::move(rows)}})<<'\n';
 outs()<<"changed="<<patches.size()<<'\n';
}
