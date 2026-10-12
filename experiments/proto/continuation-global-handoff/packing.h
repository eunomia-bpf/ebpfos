// SPDX-License-Identifier: GPL-2.0-only
#pragma once
struct RecordField {unsigned slot,observed,offset,width;};
struct RecordLayout {unsigned occupied,bytes;std::vector<RecordField> fields;};
static void describeLayout(Module &m,Function &f,const RecordLayout &layout) {
 clearDebug(f);DIBuilder d(m);auto *file=d.createFile("continuation-byte-storage", ".");
 d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM private record field widths",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 auto *u8=d.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);SmallVector<Metadata*,32> members;
 for(unsigned slot=0;slot<6;slot++)members.push_back(d.createMemberType(file,("header"+Twine(slot)).str(),file,1,64,64,slot*64,DINode::FlagZero,u64));
 for(auto field:layout.fields)members.push_back(d.createMemberType(file,("spill"+Twine(field.slot)).str(),file,1,field.width,field.width,field.offset*8,DINode::FlagZero,field.width==8?u8:u64));
 auto *record=d.createStructType(file,"parser_state",file,1,layout.bytes*8,64,DINode::FlagZero,nullptr,d.getOrCreateArray(members));
 auto *pointer=d.createPointerType(record,64);SmallVector<Metadata*,4> args={u64};for(unsigned n=0;n<f.arg_size();n++)args.push_back(pointer);auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray(args)),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
 f.setSubprogram(sp);for(unsigned n=0;n<f.arg_size();n++){auto name=("record"+Twine(n)).str();f.getArg(n)->setName(name);d.createParameterVariable(sp,name,n+1,file,1,pointer,true);}d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static RecordLayout packSpills(Module &m,Function &f,const std::map<unsigned,unsigned> &observed,bool pack) {
 std::map<unsigned,std::vector<GetElementPtrInst*>> cells;
 for(auto &bb:f)for(auto &i:bb)if(auto *g=dyn_cast<GetElementPtrInst>(&i);g && g->getPointerOperand()==f.getArg(0) && g->getNumIndices()==1)
  if(auto *index=dyn_cast<ConstantInt>(g->getOperand(1));index && index->getZExtValue()>=6)cells[index->getZExtValue()].push_back(g);
 RecordLayout layout={48,48,{}};
 for(auto &[slot,addresses]:cells) {
  unsigned bits=observed.at(slot),width=pack && bits==8?8:64;
  layout.fields.push_back({slot,bits,slot*8,width});
  for(auto *address:addresses)for(auto *user:address->users()) {
   if(auto *load=dyn_cast<LoadInst>(user);load && load->getPointerOperand()==address && load->isSimple() && load->getType()->isIntegerTy(64))continue;
   if(auto *store=dyn_cast<StoreInst>(user);store && store->getPointerOperand()==address && store->isSimple() && store->getValueOperand()->getType()->isIntegerTy(64))continue;
   report_fatal_error("Packing requires private ordinary word cells");
  }
 }
 if(pack)std::stable_sort(layout.fields.begin(),layout.fields.end(),[](auto a,auto b){return a.width>b.width;});
 outs()<<"packed_cell,old_slot,observed_bits,byte_offset,storage_bits\n";
 for(auto &field:layout.fields) {
  if(pack){unsigned alignment=field.width/8;layout.occupied=(layout.occupied+alignment-1)/alignment*alignment;field.offset=layout.occupied;}
  layout.occupied=field.offset+field.width/8;
  outs()<<"packed_cell,"<<field.slot<<","<<field.observed<<","<<field.offset<<","<<field.width<<"\n";
  if(!pack)continue;
  for(auto *address:cells.at(field.slot)) {
   IRBuilder<> at(address);auto *replacement=at.CreateConstGEP1_64(at.getInt8Ty(),f.getArg(0),field.offset);
   if(field.width==64)address->replaceAllUsesWith(replacement);
   else {
    SmallVector<User*,8> users(address->users());
    for(auto *user:users) {
     auto *instruction=cast<Instruction>(user);IRBuilder<> b(instruction);
     if(auto *load=dyn_cast<LoadInst>(instruction)) {
      auto *byte=b.CreateLoad(b.getInt8Ty(),replacement);byte->setAlignment(Align(1));load->replaceAllUsesWith(b.CreateZExt(byte,b.getInt64Ty()));load->eraseFromParent();
     }else {
      auto *store=cast<StoreInst>(instruction);auto *byte=b.CreateStore(b.CreateTrunc(store->getValueOperand(),b.getInt8Ty()),replacement);byte->setAlignment(Align(1));store->eraseFromParent();
     }
    }
   }
   address->eraseFromParent();
  }
 }
 layout.bytes=(layout.occupied+7)/8*8;
 describeLayout(m,f,layout);outs()<<"packing_summary,occupied_bytes,record_bytes,byte_cells,wide_cells\npacking_summary,"<<layout.occupied<<","<<layout.bytes<<","<<std::count_if(layout.fields.begin(),layout.fields.end(),[](auto field){return field.width==8;})<<","<<std::count_if(layout.fields.begin(),layout.fields.end(),[](auto field){return field.width==64;})<<"\n";
 return layout;
}
