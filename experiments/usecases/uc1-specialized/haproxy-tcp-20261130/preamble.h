/* SPDX-License-Identifier: GPL-2.0-only */
#include <net/tcp.h>
#include <linux/bpf.h>
#include <linux/skmsg.h>
#include <linux/sock_diag.h>
#include <linux/workqueue.h>
#define PX_SLOTS 4096
struct px_control { u32 enabled, next_slot; u64 captured, promoted, refused;
 u64 eof[2], pending_eof[2], residual_eof[2], first_cookie[2], first_pending[2]; };
struct px_front { u32 slot, active; };
struct px_key { u64 process, address; };
struct px_read { u64 cookie; u32 slot, bytes, end_seq, pad; };
struct px_route { u32 slot, direction; };
#define PX_MAP(name,kind,keytype,valtype,count) struct { \
 int (*type)[kind]; int (*max_entries)[count]; keytype *key; valtype *value; \
 int (*pinning)[1]; } name __attribute__((weak,visibility("default"),section(".maps"),used))
PX_MAP(uc_px_ctrl,BPF_MAP_TYPE_ARRAY,u32,struct px_control,1);
PX_MAP(uc_px_hold,BPF_MAP_TYPE_SOCKMAP,u32,u64,PX_SLOTS);
PX_MAP(uc_px_sock,BPF_MAP_TYPE_SOCKMAP,u32,u64,2*PX_SLOTS);
PX_MAP(uc_px_front,BPF_MAP_TYPE_HASH,u64,struct px_front,PX_SLOTS);
PX_MAP(uc_px_read,BPF_MAP_TYPE_HASH,struct px_key,struct px_read,PX_SLOTS);
PX_MAP(uc_px_route,BPF_MAP_TYPE_HASH,u64,struct px_route,2*PX_SLOTS);
extern long sock_map_update_elem(struct bpf_map *,void *,void *,u64);
extern void *sock_map_lookup(struct bpf_map *,void *);
extern long sock_map_delete_elem(struct bpf_map *,void *);
extern void sk_psock_verdict_data_ready(struct sock *);
#define px_lookup(map,key) ((void *(*)(const void *,const void *))(unsigned long)BPF_FUNC_map_lookup_elem)(&(map),(key))
#define px_update(map,key,value,flags) ((long (*)(const void *,const void *,const void *,u64))(unsigned long)BPF_FUNC_map_update_elem)(&(map),(key),(value),(flags))
#define px_delete(map,key) ((long (*)(const void *,const void *))(unsigned long)BPF_FUNC_map_delete_elem)(&(map),(key))
/* The map-delete helper is refused on sockmaps in this program type; call the map's own delete. */
#define px_sock_delete(map,key) sock_map_delete_elem((struct bpf_map *)&(map),(key))
static __always_inline struct px_key px_key(void *address)
{
 struct px_key key={.process=task_tgid_nr(current),.address=(unsigned long)address};return key;
}
static __always_inline void *px_iter_address(struct iov_iter *iter)
{
 return iter_is_ubuf(iter)?iter->ubuf+iter->iov_offset:NULL;
}
static __always_inline bool px_front_socket(struct sock *sk)
{
 return sk->sk_family==AF_INET && inet_sk(sk)->inet_sport==htons(8080);
}
static __always_inline bool px_unread(struct sock *sk)
{
 struct tcp_sock *tp=tcp_sk(sk);
 return tp->bytes_received<=U32_MAX && tp->copied_seq==tp->rcv_nxt-(u32)tp->bytes_received;
}
static __always_inline bool px_unsent(struct sock *sk)
{
 struct tcp_sock *tp=tcp_sk(sk);return !tp->bytes_sent && tp->write_seq==tp->snd_una;
}
static __always_inline void px_forget_read(struct sock *sk,void *address)
{
 if(address && px_front_socket(sk)){struct px_key key=px_key(address);rcu_read_lock();px_delete(uc_px_read,&key);rcu_read_unlock();}
}
static __always_inline void px_record(struct sock *sk,void *address,int bytes,int flags,bool first)
{
 u32 zero=0;u64 cookie;struct px_control *ctrl;struct px_front *front,created;
 struct px_key key;struct px_read read={};
 if(!address || bytes<=0 || !(flags&MSG_DONTWAIT) || flags&(MSG_PEEK|MSG_TRUNC|MSG_ERRQUEUE) || !px_front_socket(sk)) return;
 ctrl=px_lookup(uc_px_ctrl,&zero);if(!ctrl || !READ_ONCE(ctrl->enabled))return;
 cookie=__sock_gen_cookie(sk);key=px_key(address);rcu_read_lock();
 front=px_lookup(uc_px_front,&cookie);
 if(front){if(!READ_ONCE(front->active))WRITE_ONCE(front->active,2);goto out;}
 if(!first)goto out;
 created.slot=__sync_fetch_and_add(&ctrl->next_slot,1);created.active=0;
 if(created.slot>=PX_SLOTS)goto refused;
 if(sock_map_update_elem((void *)&uc_px_hold,&created.slot,sk,BPF_NOEXIST))goto refused;
 if(px_update(uc_px_front,&cookie,&created,BPF_NOEXIST)){
  px_sock_delete(uc_px_hold,&created.slot);goto refused;
 }
 __sync_fetch_and_add(&ctrl->captured,1);
 read.cookie=cookie;read.slot=created.slot;read.bytes=bytes;read.end_seq=tcp_sk(sk)->copied_seq;
 if(px_update(uc_px_read,&key,&read,BPF_ANY))goto refused;
out:
 rcu_read_unlock();return;
refused:
 __sync_fetch_and_add(&ctrl->refused,1);rcu_read_unlock();
}
static __always_inline bool px_whole_head(struct sock *sk)
{
 struct sk_buff *head=skb_peek(&sk->sk_receive_queue);
 return !head || TCP_SKB_CB(head)->seq==tcp_sk(sk)->copied_seq;
}
static __always_inline void px_kick(struct sock *sk)
{
 local_bh_disable();bh_lock_sock(sk);sk_psock_verdict_data_ready(sk);
 bh_unlock_sock(sk);local_bh_enable();
}
static __always_inline void px_sent(struct sock *back,void *address,size_t size,int bytes,bool first)
{
 u32 zero=0,left,right;u64 back_cookie;struct px_control *ctrl;
 struct px_key key;struct px_read *found,read;struct px_front *state;
 struct px_route to_back,to_front;struct sock *front=NULL;
 bool promoted=false,front_first;int error=0;
 if(!address || back->sk_family!=AF_INET || inet_sk(back)->inet_dport!=htons(18080))return;
 key=px_key(address);rcu_read_lock();found=px_lookup(uc_px_read,&key);
 if(!found){rcu_read_unlock();return;}read=*found;px_delete(uc_px_read,&key);
 ctrl=px_lookup(uc_px_ctrl,&zero);
 if(!ctrl || !READ_ONCE(ctrl->enabled) || !first || bytes<=0 || size!=read.bytes || bytes!=read.bytes)goto out;
 front=sock_map_lookup((void *)&uc_px_hold,&read.slot);
 rcu_read_unlock();if(!front)return;
 /* No RCU section spans these potentially sleeping process locks. */
 front_first=(unsigned long)front<(unsigned long)back;
 if(front_first){lock_sock(front);lock_sock(back);}else{lock_sock(back);lock_sock(front);}
 rcu_read_lock();state=px_lookup(uc_px_front,&read.cookie);
 if(!state || READ_ONCE(state->active) || __sock_gen_cookie(front)!=read.cookie ||
    front->sk_state!=TCP_ESTABLISHED || back->sk_state!=TCP_ESTABLISHED ||
    front->sk_shutdown || back->sk_shutdown || tcp_sk(front)->urg_data || tcp_sk(back)->urg_data ||
    tcp_sk(front)->copied_seq!=read.end_seq || !px_unsent(front) || !px_unread(back) ||
    !px_whole_head(front) || !px_whole_head(back))goto unlock;
 left=2*read.slot;right=left+1;back_cookie=__sock_gen_cookie(back);
 to_back.slot=right;to_back.direction=0;to_front.slot=left;to_front.direction=1;
 error=px_update(uc_px_route,&read.cookie,&to_back,BPF_NOEXIST);
 if(!error)error=px_update(uc_px_route,&back_cookie,&to_front,BPF_NOEXIST);
 if(!error)error=sock_map_update_elem((void *)&uc_px_sock,&right,back,BPF_NOEXIST);
 if(!error)error=sock_map_update_elem((void *)&uc_px_sock,&left,front,BPF_NOEXIST);
 if(error){
  px_sock_delete(uc_px_sock,&left);px_sock_delete(uc_px_sock,&right);
  px_delete(uc_px_route,&read.cookie);px_delete(uc_px_route,&back_cookie);
  __sync_fetch_and_add(&ctrl->refused,1);
 }else{
  WRITE_ONCE(state->active,1);__sync_fetch_and_add(&ctrl->promoted,1);promoted=true;
 }
unlock:
 rcu_read_unlock();
 if(promoted){px_kick(front);px_kick(back);}
 if(front_first){release_sock(back);release_sock(front);}else{release_sock(front);release_sock(back);}
 sock_put(front);return;
out:
 rcu_read_unlock();
}
static __always_inline void px_close(struct sock *sk)
{
 u64 cookie=__sock_gen_cookie(sk);struct px_front *front;
 rcu_read_lock();front=px_lookup(uc_px_front,&cookie);
 if(front){u32 slot=front->slot;px_sock_delete(uc_px_hold,&slot);px_delete(uc_px_front,&cookie);}
 px_delete(uc_px_route,&cookie);rcu_read_unlock();
}

/* Complete already-accepted relay payload before exposing EOF to HAProxy.
 * tcp_close is too late: sock_map_close stops/cancels the psock first. */
static __always_inline void px_eof(struct sock *sk)
{
 u32 zero=0,slot,direction,pending;u64 cookie=__sock_gen_cookie(sk);
 struct px_route *route;struct px_control *ctrl;struct sock *target;
 struct sk_psock *psock;
 rcu_read_lock();route=px_lookup(uc_px_route,&cookie);
 if(!route){rcu_read_unlock();return;}
 slot=route->slot;direction=route->direction&1;
 target=sock_map_lookup((void *)&uc_px_sock,&slot);
 if(!target){rcu_read_unlock();return;}
 psock=sk_psock_get(target);
 ctrl=px_lookup(uc_px_ctrl,&zero);
 if(ctrl){
  __sync_fetch_and_add(&ctrl->eof[direction],1);
  pending=psock?skb_queue_len(&psock->ingress_skb):0;
  if(pending){
   __sync_fetch_and_add(&ctrl->pending_eof[direction],1);
   if(!__sync_val_compare_and_swap(&ctrl->first_cookie[direction],0,cookie))
    WRITE_ONCE(ctrl->first_pending[direction],pending);
  }
 }
 rcu_read_unlock();
 if(psock){
  /* No socket/process lock or RCU read section spans this native wait. */
  while(!skb_queue_empty(&psock->ingress_skb) &&
        sk_psock_test_state(psock,SK_PSOCK_TX_ENABLED) &&
        !sock_flag(target,SOCK_DEAD) && !signal_pending(current)){
   flush_delayed_work(&psock->work);
   if(!skb_queue_empty(&psock->ingress_skb))schedule_timeout_interruptible(1);
  }
  rcu_read_lock();ctrl=px_lookup(uc_px_ctrl,&zero);
  if(ctrl && !skb_queue_empty(&psock->ingress_skb))
   __sync_fetch_and_add(&ctrl->residual_eof[direction],1);
  rcu_read_unlock();sk_psock_put(target,psock);
 }
 sock_put(target);
}

/* The kernel's is_next_msg_fin assumes the ingress queue is non-empty; the check keeps that
 * assumption explicit so the queue head and its element index are bounded where they are read. */
static __always_inline bool px_next_msg_fin(struct sk_psock *psock)
{
 struct sk_msg *rx=sk_psock_peek_msg(psock);
 struct scatterlist *sge;int i;
 if(!rx)return false;
 i=rx->sg.start;
 if(i<0 || i>=NR_MSG_FRAG_IDS)return false;
 sge=sk_msg_elem(rx,i);
 if(!sge->length){struct sk_buff *skb=rx->skb;
  if(skb && TCP_SKB_CB(skb)->tcp_flags & TCPHDR_FIN)return true;}
 return false;
}

/* tcp_msg_wait_data with the wait-queue flag updates guarded: sk_wq_raw is non-NULL while a socket
 * is attached, and the check states that where the pointer is read. */
static __always_inline void px_wq_bit(struct sock *sk,int nr,bool set)
{
 struct socket_wq *wq;
 if(!sock_flag(sk,SOCK_FASYNC))return;
 wq=sk->sk_wq_raw;if(!wq)return;
 if(set)set_bit(nr,&wq->flags);else clear_bit(nr,&wq->flags);
}
static __always_inline int px_msg_wait_data(struct sock *sk,struct sk_psock *psock,long timeo)
{
 DEFINE_WAIT_FUNC(wait,woken_wake_function);
 int ret=0;
 if(sk->sk_shutdown & RCV_SHUTDOWN)return 1;
 if(!timeo)return ret;
 add_wait_queue(sk_sleep(sk),&wait);
 px_wq_bit(sk,SOCKWQ_ASYNC_WAITDATA,true);
 ret=sk_wait_event(sk,&timeo,!list_empty(&psock->ingress_msg)||!skb_queue_empty_lockless(&sk->sk_receive_queue),&wait);
 px_wq_bit(sk,SOCKWQ_ASYNC_WAITDATA,false);
 remove_wait_queue(sk_sleep(sk),&wait);
 return ret;
}
