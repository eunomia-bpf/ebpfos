// SPDX-License-Identifier: GPL-2.0-only
// Recover omitted static VAR descriptions from actual native IR and encoded
// complete type graphs. This describes types, not storage or write authority.
#include "../btf_image_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/Support/SourceMgr.h"
#include <cstdio>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc<5){errs()<<"usage: append-variable-types NATIVE_UNIT_IR TYPE_BTF OUTPUT_BTF VARIABLE...\n";return 2;}
 LLVMContext c;SMDiagnostic error;auto module=parseIRFile(argv[1],error,c);
 if(!module){error.print(argv[0],errs());return 1;}
 ebpfos::ImageTypes types(argv[2],module->getDataLayout());if(!types.image.data)return 3;
 struct Variable{std::string name;unsigned type,linkage;};std::vector<Variable> selected;std::set<std::string> names;
 for(int i=4;i<argc;i++) {
  auto *g=module->getNamedGlobal(argv[i]);
  if(!g || g->isDeclaration() || g->isThreadLocal() || g->getAddressSpace() || !names.insert(argv[i]).second ||
      !types.image.find(BTF_KIND_VAR,argv[i]).empty())return 4;
  SmallVector<DIGlobalVariableExpression *> info;g->getDebugInfo(info);
  if(info.size()!=1 || info[0]->getExpression()->getNumElements() ||
      info[0]->getVariable()->getName()!=argv[i] || info[0]->getVariable()->getAnnotations().size())return 4;
  auto *description=info[0]->getVariable()->getType();unsigned id=types.fromDebug(description);
  if(!id || !types.describes(id,description))return 4;
  auto bytes=module->getDataLayout().getTypeAllocSize(g->getValueType());
  if(bytes.isScalable() || int64_t(bytes.getFixedValue())!=btf__resolve_size(types.image.data,id))return 4;
  selected.push_back({argv[i],id,g->hasLocalLinkage()?BTF_VAR_STATIC:BTF_VAR_GLOBAL_ALLOCATED});
 }
 for(auto &v:selected)if(btf__add_var(types.image.data,v.name.c_str(),v.linkage,v.type)<0)return 5;
 unsigned size;const void *raw=btf__raw_data(types.image.data,&size);FILE *out=fopen(argv[3],"wb");
 if(!out || fwrite(raw,1,size,out)!=size || fclose(out))return 6;
 outs()<<"actual_native_variable_types="<<selected.size()<<'\n';
}
