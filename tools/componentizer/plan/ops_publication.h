// SPDX-License-Identifier: GPL-2.0-only
// Discover a constant record table published into a declared argument field.
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/DebugInfoMetadata.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Operator.h>
#include <llvm/IR/Module.h>
#include <llvm/BinaryFormat/Dwarf.h>
#include <llvm/Support/JSON.h>
namespace ops_publication {
using namespace llvm;
static DIType *ordinary(DIType *type) {
 while(auto *d=dyn_cast_or_null<DIDerivedType>(type)) {
  if(d->getTag()!=dwarf::DW_TAG_typedef&&d->getTag()!=dwarf::DW_TAG_const_type)break;
  type=d->getBaseType();
 }return type;
}
static DICompositeType *record(DIType *type) {
 auto *r=dyn_cast_or_null<DICompositeType>(ordinary(type));
 return r&&r->getTag()==dwarf::DW_TAG_structure_type?r:nullptr;
}
static DICompositeType *pointee(DIType *type) {
 auto *p=dyn_cast_or_null<DIDerivedType>(ordinary(type));
 return p&&p->getTag()==dwarf::DW_TAG_pointer_type?record(p->getBaseType()):nullptr;
}
struct Choice {Function *root=nullptr;GlobalVariable *table=nullptr;json::Array stores;};
static bool select(Module &module,StringRef function,StringRef tableName,Choice &out,std::string &error) {
 auto fail=[&](StringRef why){error=why.str();return false;};
 if(!function.empty())out.root=module.getFunction(function);
 else for(auto &f:module)if(!f.isDeclaration()) {
  if(out.root)return fail("constructor selection is ambiguous");out.root=&f;
 }
 auto *root=out.root;
 if(!root||root->isDeclaration()||root->isVarArg())return fail("missing ordinary constructor definition");
 if(!tableName.empty())out.table=module.getGlobalVariable(tableName,true);
 else for(auto &i:instructions(root))if(auto *store=dyn_cast<StoreInst>(&i)) {
  auto *g=dyn_cast<GlobalVariable>(store->getValueOperand()->stripPointerCastsAndAliases());
  if(!g||!g->isConstant()||!g->hasDefinitiveInitializer()||!isa<StructType>(g->getValueType()))continue;
  if(out.table&&out.table!=g)return fail("operations table selection is ambiguous");out.table=g;
 }
 auto *table=out.table;
 if(!table||!table->isConstant()||!table->hasDefinitiveInitializer()||!isa<StructType>(table->getValueType()))
  return fail("missing constant operations record definition");
 SmallVector<DIGlobalVariableExpression *,2> globals;table->getDebugInfo(globals);
 auto *target=globals.size()==1?record(globals[0]->getVariable()->getType()):nullptr;
 if(!target||target->getName().empty()||target->getSizeInBits()!=module.getDataLayout().getTypeAllocSize(table->getValueType())*8)
  return fail("table source record layout is required");
 auto *scope=root->getSubprogram();if(!scope)return fail("constructor source signature is required");
 auto signature=scope->getType()->getTypeArray();
 for(auto &i:instructions(root))if(auto *store=dyn_cast<StoreInst>(&i)) {
  if(store->getValueOperand()->stripPointerCastsAndAliases()!=table)continue;
  if(store->isVolatile()||store->isAtomic())return fail("atomic/volatile table publication is unsupported");
  Value *base=store->getPointerOperand();uint64_t offset=0;
  while(true) {
   base=base->stripPointerCasts();auto *gep=dyn_cast<GEPOperator>(base);if(!gep)break;
   APInt delta(module.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
   if(!gep->accumulateConstantOffset(module.getDataLayout(),delta)||delta.isNegative()||delta.getActiveBits()>64||
      UINT64_MAX-offset<delta.getZExtValue())return fail("table destination is not a constant field address");
   offset+=delta.getZExtValue();base=gep->getPointerOperand();
  }
  auto *arg=dyn_cast<Argument>(base);
  if(!arg||arg->getParent()!=root||signature.size()<=arg->getArgNo()+1)return fail("table store is not into a constructor argument");
  auto *container=pointee(dyn_cast_or_null<DIType>(signature[arg->getArgNo()+1]));
  if(!container||container->getName().empty())return fail("publication argument must point directly to a source record");
  DIDerivedType *member=nullptr;
  for(auto *element:container->getElements())if(auto *field=dyn_cast<DIDerivedType>(element))
   if(field->getTag()==dwarf::DW_TAG_member&&field->getOffsetInBits()/8==offset&&field->getOffsetInBits()%8==0) {
    if(member)return fail("publication field is ambiguous");member=field;
   }
  auto *declared=member?pointee(member->getBaseType()):nullptr;
  auto bits=module.getDataLayout().getPointerSizeInBits(store->getPointerAddressSpace());
  if(!member||member->isBitField()||member->getName().empty()||member->getSizeInBits()!=bits||
     offset>container->getSizeInBits()/8||bits/8>container->getSizeInBits()/8-offset||!declared||
     declared->getName()!=target->getName()||declared->getSizeInBits()!=target->getSizeInBits())
   return fail("publication destination is not a pointer field of the table's source record type");
  out.stores.push_back(json::Object{{"argument",arg->getArgNo()},{"record",container->getName()},
   {"member",member->getName()},{"byte_offset",int64_t(offset)}});
 }
 if(out.stores.empty())return fail("no direct operations store into an argument");
 return true;
}
} // namespace ops_publication
