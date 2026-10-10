#ifndef PROTO_CALL_LIVE_VALUES_SHARED_H
#define PROTO_CALL_LIVE_VALUES_SHARED_H
struct Data {
  volatile unsigned long values[16];
  volatile unsigned long touched;
  unsigned long result;
};
extern struct Data data;
#endif
