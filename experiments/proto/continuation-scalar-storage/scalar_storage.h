// SPDX-License-Identifier: GPL-2.0-only
// Natural scalar widths in private saved fields; source objects stay separate.
static unsigned layoutCarriedValues(Module &m,Function &f,unsigned oldSlots,unsigned prefix,bool compact){
 auto widths=carriedWidths.lookup(&f);if(prefix+widths.size()!=oldSlots)report_fatal_error("Carried field layout mismatch");
 SmallVector<StoredField,64> layout;unsigned extent=0;
 for(unsigned n=0;n<oldSlots;n++){
  unsigned sourceBits=n<prefix?64:widths[n-prefix].first;bool pointer=n<prefix?false:widths[n-prefix].second;
  unsigned bits=64;if(compact && n>=prefix && !pointer){bits=8;while(bits<sourceBits)bits*=2;}
  unsigned bytes=bits/8;extent=alignTo(extent,bytes);layout.push_back({extent,bits,sourceBits,pointer});extent+=bytes;
 }
 unsigned size=alignTo(extent,8);
 SmallVector<std::pair<GetElementPtrInst*,unsigned>,64> addresses;SmallVector<std::pair<Instruction*,unsigned>,128> accesses;
 // Record the old offsets before any address is changed.
 for(auto &bb:f)for(auto &i:bb){
  int64_t offset=0;
  if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && recordOffset(g,f.getArg(0),m.getDataLayout(),offset)){
   if(offset<0 || offset%8 || unsigned(offset/8)>=oldSlots)report_fatal_error("Unsupported saved address");addresses.push_back({g,unsigned(offset/8)});
  }
  Value *pointer=nullptr;if(auto *load=dyn_cast<LoadInst>(&i))pointer=load->getPointerOperand();if(auto *store=dyn_cast<StoreInst>(&i))pointer=store->getPointerOperand();
  if(pointer && recordOffset(pointer,f.getArg(0),m.getDataLayout(),offset)){
   if(offset<0 || offset%8 || unsigned(offset/8)>=oldSlots)report_fatal_error("Unsupported saved access");accesses.push_back({&i,unsigned(offset/8)});
  }
 }
 for(auto [i,n]:accesses){auto field=layout[n];IRBuilder<> b(i);auto *type=b.getIntNTy(field.bits);
  if(auto *load=dyn_cast<LoadInst>(i);load && field.bits<64){if(!load->getType()->isIntegerTy(64) || load->isVolatile() || load->isAtomic())report_fatal_error("Unsupported carried load");auto *value=b.CreateLoad(type,load->getPointerOperand());load->replaceAllUsesWith(b.CreateZExt(value,b.getInt64Ty()));load->eraseFromParent();}
  else if(auto *store=dyn_cast<StoreInst>(i);store && field.bits<64){if(!store->getValueOperand()->getType()->isIntegerTy(64) || store->isVolatile() || store->isAtomic())report_fatal_error("Unsupported carried store");b.CreateStore(b.CreateTrunc(store->getValueOperand(),type),store->getPointerOperand());store->eraseFromParent();}
 }
 for(auto [old,n]:addresses){IRBuilder<> b(old);auto *address=b.CreateConstGEP1_64(b.getInt8Ty(),f.getArg(0),layout[n].offset,"saved.field");old->replaceAllUsesWith(address);old->eraseFromParent();}
 storedLayouts[&f]=layout;clearDebug(f);describe(m,f,size/8);
 unsigned narrow=0;for(unsigned n=0;n<layout.size();n++){auto field=layout[n];narrow+=field.bits<64;outs()<<"scalar_storage_field,"<<f.getName()<<","<<n<<","<<n*8<<","<<field.offset<<","<<field.sourceBits<<","<<field.bits<<","<<field.pointer<<"\n";}
 outs()<<"scalar_storage_layout,"<<f.getName()<<","<<compact<<","<<oldSlots*8<<","<<size<<","<<prefix<<","<<widths.size()<<","<<narrow<<"\n";
 return size/8;
}
