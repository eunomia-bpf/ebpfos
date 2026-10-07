; A vector store intrinsic can overwrite callback slots despite being a call.
declare void @llvm.masked.store.v2i64.p0(<2 x i64>, ptr, i32 immarg, <2 x i1>)
define void @masked_storage(ptr %destination, <2 x i64> %values, <2 x i1> %mask) {
entry:
  call void @llvm.masked.store.v2i64.p0(<2 x i64> %values, ptr %destination,
                                    i32 8, <2 x i1> %mask)
  ret void
}
