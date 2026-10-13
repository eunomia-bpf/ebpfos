// SPDX-License-Identifier: GPL-2.0-only
// Test fixture layout, taken from the selected Linux definition itself.
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DerivedTypes.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 3;}
  auto *zone=StructType::getTypeByName(context,"struct.zone");
  auto *area=StructType::getTypeByName(context,"struct.free_area");
  if(!zone || !area || zone->getNumElements()!=32 || area->getNumElements()!=2)return 4;
  const DataLayout &layout=module->getDataLayout();
  auto *z=layout.getStructLayout(zone),*a=layout.getStructLayout(area);
  outs()<<"#define ZONE_BYTES "<<z->getSizeInBytes()<<"\n"
        <<"#define ZONE_HIGHATOMIC "<<z->getElementOffset(3)<<"\n"
        <<"#define ZONE_RESERVE "<<z->getElementOffset(4)<<"\n"
        <<"#define ZONE_AREAS "<<z->getElementOffset(19)<<"\n"
        <<"#define AREA_BYTES "<<a->getSizeInBytes()<<"\n"
        <<"#define AREA_COUNT "<<a->getElementOffset(1)<<"\n";
}
