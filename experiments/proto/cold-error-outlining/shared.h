#ifndef PROTO_COLD_ERROR_OUTLINING_SHARED_H
#define PROTO_COLD_ERROR_OUTLINING_SHARED_H
struct Data {
  volatile unsigned long inputs[256];
  unsigned long result;
};
extern struct Data data;
#endif
