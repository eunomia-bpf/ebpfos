// SPDX-License-Identifier: GPL-2.0-only
// Fixtures and full post-state only; the iterator and decoder are original IR.
#include "types.h"
#ifdef NATIVE_ORACLE
#include <stdio.h>
#endif
#define SEC(name) __attribute__((section(name), used))
struct request { unsigned int function, seed; unsigned long long state[40]; };
extern struct ring_buffer_event *rb_iter_head_event(struct ring_buffer_iter *);
struct record_storage {
  struct buffer_data_page page;
  unsigned long long tail[12];
};
struct event_storage {
  struct ring_buffer_event event;
  unsigned int tail[15];
};
// The returned event has persistent fixture storage, not a returned stack view.
static struct event_storage output __attribute__((aligned(8)));
_Static_assert(sizeof(struct buffer_data_page) == 16, "source page header");
_Static_assert(__builtin_offsetof(struct record_storage, tail) == 16,
               "source page tail");
_Static_assert(sizeof(struct event_storage) == 64, "output backing extent");
_Static_assert(sizeof(struct buffer_page) == 64, "source page descriptor");
_Static_assert(sizeof(struct ring_buffer_iter) == 96, "source iterator");

static __attribute__((noinline)) unsigned int iterator_fixture(
    struct request *request) {
  unsigned int seed = request->seed & 1023;
  struct record_storage storage = {};
  struct buffer_page page = {};
  struct ring_buffer_iter iter = {};
  unsigned long head = ((seed >> 6) & 3) * 8;
  unsigned int profile = (seed >> 8) & 3;
  storage.page.time_stamp = 0x1234567800000000ULL + seed;
  storage.page.commit.a.counter = head + 32;
  for (unsigned int i = 0; i < 12; ++i) {
    struct ring_buffer_event *event = (void *)&storage.tail[i];
    event->type_len = seed & 31;
    event->time_delta = (seed >> 5) & 1;
    event->array[0] = seed & 32 ? 4 : 0;
  }
  page.page = &storage.page;
  page.list.next = page.list.prev = &page.list;
  page.real_end = sizeof(storage.tail);
  page.id = seed;
  page.range = 1;
  iter.head = head;
  iter.next_event = profile == 1 ? head + 8 : head;
  iter.head_page = iter.cache_reader_page = &page;
  iter.cache_read = 123;
  iter.cache_pages_removed = 456;
  iter.read_stamp = 0x9876543210000000ULL + seed;
  iter.page_stamp = storage.page.time_stamp + (profile == 3);
  iter.event = &output.event;
  iter.event_size = profile == 2 ? 4 : sizeof(output);
  iter.missed_events = 7;
  __builtin_memset(&output, 0x55, sizeof(output));
  struct ring_buffer_event *result = rb_iter_head_event(&iter);
  request->state[0] = iter.head;
  request->state[1] = iter.next_event;
  request->state[2] = iter.read_stamp;
  request->state[3] = iter.page_stamp;
  request->state[4] = iter.event_size;
  request->state[5] = (unsigned int)iter.missed_events;
  request->state[6] = iter.cache_read;
  request->state[7] = iter.cache_pages_removed;
  request->state[8] = iter.cpu_buffer == 0;
  request->state[9] = iter.head_page == &page;
  request->state[10] = iter.cache_reader_page == &page;
  request->state[11] = iter.event == &output.event;
  request->state[12] = page.page == &storage.page;
  request->state[13] = storage.page.time_stamp;
  request->state[14] = storage.page.commit.a.counter;
  __builtin_memcpy(request->state + 15, storage.tail, sizeof(storage.tail));
  __builtin_memcpy(request->state + 27, &output, sizeof(output));
  request->state[35] = page.list.next == &page.list;
  request->state[36] = page.list.prev == &page.list;
  request->state[37] = page.id;
  request->state[38] = page.range;
  request->state[39] = page.real_end;
  return result == 0 ? 0 : result == &output.event ? 1 : 2;
}
SEC("syscall") int record_iterator_driver(struct request *request) {
  for (unsigned int i = 0; i < 40; ++i) request->state[i] = 0;
  return iterator_fixture(request);
}
#ifndef NATIVE_ORACLE
char closure_license[] SEC("license") = "GPL";
#else
int main(void) {
  for (unsigned int seed = 0; seed < 1024; ++seed) {
    struct request request = {.seed = seed};
    unsigned int result = record_iterator_driver(&request);
    printf("CASE 0 %u %u\n", seed, result);
    printf("STATE 0 %u", seed);
    for (unsigned int word = 0; word < 40; ++word)
      printf(" %016llx", request.state[word]);
    putchar('\n');
  }
  return 0;
}
#endif
