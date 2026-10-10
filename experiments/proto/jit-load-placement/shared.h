#ifndef PROTO_JIT_LOAD_PLACEMENT_SHARED_H
#define PROTO_JIT_LOAD_PLACEMENT_SHARED_H
struct Data {
  volatile unsigned long inputs[256];
  unsigned long result;
};
extern struct Data data;
#endif
