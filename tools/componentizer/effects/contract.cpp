// SPDX-License-Identifier: GPL-2.0-only
#include "contract.h"
#include "scalar_certificate.h"
#include "field_certificate.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
int main(int argc,char **argv) {
  if(argc==6 && llvm::StringRef(argv[1])=="--lean-store")
    return ebpfos::effects::fieldCertificate(argv[2],argv[3],argv[4],argv[5],true);
  if(argc==6 && llvm::StringRef(argv[1])=="--lean-field")
    return ebpfos::effects::fieldCertificate(argv[2],argv[3],argv[4],argv[5]);
  if(argc==6 && llvm::StringRef(argv[1])=="--lean-scalar")
    return ebpfos::effects::scalarCertificate(argv[2],argv[3],argv[4],argv[5]);
  if(argc==5 && llvm::StringRef(argv[1])=="--self-image" && llvm::StringRef(argv[3])=="--names") {
    llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
    auto module=llvm::parseIRFile(argv[2],diagnostic,context);
    auto names=llvm::MemoryBuffer::getFile(argv[4]);if(!module || !names)return 2;
    auto parsed=llvm::json::parse((*names)->getBuffer());if(!parsed)return 2;
    auto *groups=parsed->getAsObject();if(!groups)return 2;llvm::json::Array rows;
    for(auto &group:*groups) {
      auto *items=group.second.getAsArray();if(!items)return 2;
      for(auto &item:*items) {
        auto name=item.getAsString();if(!name)return 2;
        auto result=ebpfos::effects::differential::identicalUnit(*module,*name);
        result["function"]=*name;result["set"]=group.first.str();rows.push_back(std::move(result));
      }
    }
    llvm::outs()<<llvm::json::Value(std::move(rows))<<'\n';return 0;
  }
  auto input=llvm::MemoryBuffer::getSTDIN();if(!input)return 2;
  auto value=llvm::json::parse((*input)->getBuffer());
  if(!value){llvm::consumeError(value.takeError());return 2;}
  auto *object=value->getAsObject();if(!object)return 2;
  auto *old=object->get("old"),*candidate=object->get("new");if(!old || !candidate)return 2;
  auto *extensions=object->get("extensions");
  llvm::outs()<<llvm::json::Value(ebpfos::effects::compare(*old,*candidate,extensions ? *extensions : llvm::json::Value(nullptr)))<<'\n';
}
