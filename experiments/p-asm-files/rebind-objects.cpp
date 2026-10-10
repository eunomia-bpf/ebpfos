// SPDX-License-Identifier: GPL-2.0-only
// Reuse a census after temporary assembled objects have been removed.
// Each candidate is compared with its actual image extent, excluding only
// understood relocation fields. This performs no instruction replacement.
#include "../../tools/componentizer/plan/asm_object.h"
#include "llvm/Support/JSON.h"
using namespace llvm;using namespace asm_lifter;
int main(int argc,char**argv){
 if(argc!=6){errs()<<"usage: rebind-objects CATALOG.json IMAGE.elf OLD-BUILD NEW-BUILD OUT.json\n";return 2;}
 auto input=MemoryBuffer::getFile(argv[1]);if(!input)return 2;
 auto parsed=json::parse((*input)->getBuffer());if(!parsed)return 2;
 auto &root=*parsed->getAsObject();auto symbols=readLinkerSymbols(*root.getString("linker_map"));
 // The persisted vmlinux was rebuilt after the census. Compare against
 // the original linked image, which orchestration can stream from storage.
 auto imageBytes=MemoryBuffer::getFileOrSTDIN(argv[2]);if(!imageBytes)return 2;
 auto image=object::ObjectFile::createObjectFile((*imageBytes)->getMemBufferRef());if(!image)return 2;
 unsigned matched=0;
 for(auto &value:*root.getArray("functions")){
  auto &row=*value.getAsObject();auto name=*row.getString("function");
  auto native=symbols.find(name.str());if(native==symbols.end())continue;
  auto *candidates=row.getArray("source_candidates");if(!candidates)continue;
  auto actual=symbolBytes(**image,native->second);if(!actual){consumeError(actual.takeError());continue;}
  bool rowMatched=false;
  for(auto &value:*candidates){
   auto &candidate=*value.getAsObject();auto path=candidate.getString("object");if(!path)continue;
   StringRef relative=*path;if(!relative.consume_front(argv[3]) || !relative.starts_with("/"))continue;
   std::string target=(Twine(argv[4])+relative).str();candidate["object"]=target;
   candidate["nonrelocated_bytes_match"]=false;
   auto assembled=object::ObjectFile::createObjectFile(target);if(!assembled){consumeError(assembled.takeError());continue;}
   auto &object=*assembled->getBinary();
   for(auto symbol:object.symbols()){
    if(cantFail(symbol.getName())!=name || cantFail(symbol.getType())!=object::SymbolRef::ST_Function)continue;
    auto section=cantFail(symbol.getSection());if(section==object.section_end())continue;
    auto bytes=cantFail(section->getContents());auto size=object::ELFSymbolRef(symbol).getSize();
    auto offset=cantFail(symbol.getAddress())-section->getAddress();
    bool equal=size==actual->size() && offset<=bytes.size() && size<=bytes.size()-offset;
    std::set<uint64_t> relocated;
    for(auto relocSection:object.sections()){
     auto targetSection=relocSection.getRelocatedSection();if(!targetSection){consumeError(targetSection.takeError());continue;}
     if(*targetSection!=section)continue;
     for(auto relocation:relocSection.relocations()){
      unsigned width=0;
      switch(relocation.getType()){
      case ELF::R_X86_64_64:width=8;break;
      case ELF::R_X86_64_PC32:case ELF::R_X86_64_PLT32:case ELF::R_X86_64_32:case ELF::R_X86_64_32S:width=4;break;
      case ELF::R_X86_64_16:case ELF::R_X86_64_PC16:width=2;break;
      case ELF::R_X86_64_8:case ELF::R_X86_64_PC8:width=1;break;
      default:if(relocation.getOffset()<offset+size && relocation.getOffset()+16>offset)equal=false;break;
      }
      for(unsigned byte=0;byte<width;++byte)relocated.insert(relocation.getOffset()+byte);
     }
    }
    if(equal)for(uint64_t byte=0;byte<size;++byte)if(!relocated.count(offset+byte)&&uint8_t(bytes[offset+byte])!=(*actual)[byte]){equal=false;break;}
    candidate["nonrelocated_bytes_match"]=equal;rowMatched|=equal;break;
   }
  }
  matched+=rowMatched;
 }
 std::error_code error;raw_fd_ostream out(argv[5],error);if(error)return 2;out<<formatv("{0:2}\n",*parsed);errs()<<"matched-source-functions="<<matched<<"\n";
}
