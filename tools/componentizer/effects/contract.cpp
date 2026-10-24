// SPDX-License-Identifier: GPL-2.0-only
#include "contract.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
int main() {
  auto input=llvm::MemoryBuffer::getSTDIN();if(!input)return 2;
  auto value=llvm::json::parse((*input)->getBuffer());
  if(!value){llvm::consumeError(value.takeError());return 2;}
  auto *object=value->getAsObject();if(!object)return 2;
  auto *old=object->get("old"),*candidate=object->get("new");if(!old || !candidate)return 2;
  auto *extensions=object->get("extensions");
  llvm::outs()<<llvm::json::Value(ebpfos::effects::compare(*old,*candidate,extensions ? *extensions : llvm::json::Value(nullptr)))<<'\n';
}
