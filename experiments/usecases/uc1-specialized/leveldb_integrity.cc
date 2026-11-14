// Verify real LevelDB data with its own manifest/recovery and block checksums.
// Independent SSTs are inspected in parallel after the database has closed.
#include <leveldb/db.h>
#include <leveldb/env.h>
#include <leveldb/iterator.h>
#include <leveldb/table.h>
#include <atomic>
#include <filesystem>
#include <iostream>
#include <memory>
#include <thread>
#include <vector>

int main(int argc, char **argv) {
 if (argc != 2) return 2;
 leveldb::Options options; options.paranoid_checks=true;
 leveldb::DB *database=nullptr;
 auto status=leveldb::DB::Open(options,argv[1],&database);
 if (!status.ok()) {std::cerr<<status.ToString()<<'\n';return 1;}
 delete database;
 std::vector<std::filesystem::path> tables;
 for (auto &file:std::filesystem::directory_iterator(argv[1]))
  if(file.path().extension()==".ldb" || file.path().extension()==".sst")tables.push_back(file.path());
 std::vector<leveldb::Status> results(tables.size());std::atomic<size_t> next{0};
 auto inspect=[&] {
  for(size_t i;(i=next.fetch_add(1))<tables.size();) {
   leveldb::RandomAccessFile *raw=nullptr;uint64_t size=0;
   auto &s=results[i];s=options.env->GetFileSize(tables[i].string(),&size);
   if(!s.ok())continue;
   s=options.env->NewRandomAccessFile(tables[i].string(),&raw);
   if(!s.ok())continue;
   std::unique_ptr<leveldb::RandomAccessFile> file(raw);
   leveldb::Table *value=nullptr;s=leveldb::Table::Open(options,raw,size,&value);
   if(!s.ok())continue;
   std::unique_ptr<leveldb::Table> table(value);
   leveldb::ReadOptions reads;reads.verify_checksums=true;reads.fill_cache=false;
   std::unique_ptr<leveldb::Iterator> iterator(table->NewIterator(reads));
   for(iterator->SeekToFirst();iterator->Valid();iterator->Next()){}
   s=iterator->status();
  }
 };
 std::vector<std::thread> workers;
 for(unsigned i=0;i<4;++i)workers.emplace_back(inspect);
 for(auto &worker:workers)worker.join();
 unsigned failed=0;
 for(size_t i=0;i<results.size();++i)if(!results[i].ok()) {
  ++failed;std::cerr<<tables[i]<<": "<<results[i].ToString()<<'\n';
 }
 std::cout<<"tables,"<<tables.size()<<"\nfailed,"<<failed<<'\n';
 return failed ? 1 : 0;
}
