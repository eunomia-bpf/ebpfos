// SPDX-License-Identifier: GPL-2.0
// Native diagnostic: pending signal notifications after POSIX timer removal.
#include <signal.h>
#include <time.h>
#include <sys/signalfd.h>
#include <poll.h>
#include <unistd.h>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <stdexcept>

static unsigned live_timers=0,deleted_timers=0,live_fds=0;
static void require(bool ok,const char *why) { if(!ok) throw std::runtime_error(why); }
static uint64_t now_ns() {
    timespec t{}; require(clock_gettime(CLOCK_MONOTONIC,&t)==0,"clock failed");
    return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;
}
static sigset_t one_signal(int signal) {
    sigset_t set{}; require(sigemptyset(&set)==0 && sigaddset(&set,signal)==0,"signal set failed");
    return set;
}
static bool pending(int signal) {
    sigset_t set{}; require(sigpending(&set)==0,"sigpending failed");
    return sigismember(&set,signal)==1;
}
struct Timer {
    timer_t id{}; bool alive=false;
    Timer(int signal,int tag) {
        sigevent event{}; event.sigev_notify=SIGEV_SIGNAL;
        event.sigev_signo=signal; event.sigev_value.sival_int=tag;
        require(timer_create(CLOCK_MONOTONIC,&event,&id)==0,"timer_create failed");
        alive=true; ++live_timers;
    }
    void arm() {
        itimerspec setting{}; setting.it_value.tv_nsec=1000000; // One-shot, 1 ms.
        require(timer_settime(id,0,&setting,nullptr)==0,"timer arm failed");
    }
    void disarm() {
        itimerspec setting{};
        require(timer_settime(id,0,&setting,nullptr)==0,"timer disarm failed");
    }
    void remove() {
        require(alive && timer_delete(id)==0,"timer delete failed");
        alive=false; --live_timers; ++deleted_timers;
    }
    ~Timer() { if(alive && timer_delete(id)==0) { --live_timers; ++deleted_timers; } }
};
struct SignalFd {
    int fd=-1;
    explicit SignalFd(int signal) {
        sigset_t set=one_signal(signal);
        fd=signalfd(-1,&set,SFD_NONBLOCK|SFD_CLOEXEC);
        require(fd>=0,"signalfd failed"); ++live_fds;
    }
    bool ready() {
        pollfd p{fd,POLLIN,0};
        int result=poll(&p,1,0); require(result>=0 && !(p.revents&(POLLERR|POLLHUP|POLLNVAL)),"poll failed");
        return result==1 && (p.revents&POLLIN);
    }
    ~SignalFd() { if(fd>=0) { close(fd); --live_fds; } }
};
struct Event { bool received=false; int tag=0,code=0,overrun=0,error=0; };
static Event take(int signal,SignalFd &fd,bool use_fd,long timeout_ns=0) {
    Event result;
    errno=0;
    if(use_fd) {
        signalfd_siginfo info{};
        ssize_t bytes=read(fd.fd,&info,sizeof(info));
        if(bytes<0) { result.error=errno; require(errno==EAGAIN,"signalfd read failed"); return result; }
        require(bytes==ssize_t(sizeof(info)) && int(info.ssi_signo)==signal,"signalfd record differs");
        result={true,int(info.ssi_int),int(info.ssi_code),int(info.ssi_overrun),0};
    } else {
        sigset_t set=one_signal(signal); siginfo_t info{};
        const timespec timeout{timeout_ns/1000000000,timeout_ns%1000000000};
        int got=sigtimedwait(&set,&info,&timeout);
        if(got<0) { result.error=errno; require(errno==EAGAIN,"signal wait failed"); return result; }
        require(got==signal && info.si_signo==signal,"signal wait record differs");
        result={true,info.si_value.sival_int,info.si_code,info.si_code==SI_TIMER ? info.si_overrun : 0,0};
    }
    return result;
}
static void observe_both_pending(int signal,int reference) {
    const uint64_t deadline=now_ns()+200000000;
    while(now_ns()<deadline) {
        if(pending(signal) && pending(reference)) return;
        timespec delay{0,100000};
        while(nanosleep(&delay,&delay)<0) require(errno==EINTR,"pause failed");
    }
    throw std::runtime_error("both expirations not observed pending");
}
static void run_case(unsigned index,unsigned policy,int signal,int ref_signal) {
    const int old_tag=0x12340000+int(index),new_tag=0x23450000+int(index);
    const int ref_tag=0x34560000+int(index);
    const bool use_fd=policy==3;
    unsigned old_delivered=0,new_delivered=0;
    int first_tag=0,first_code=0,first_error=0;
    uint64_t action_ns=0,new_setup_ns=0,read_ns=0,reference_read_ns=0;
    const unsigned deleted_before=deleted_timers;
    bool after_action_pending=false,after_action_ready=false;
    {
        SignalFd candidate_fd(signal),reference_fd(ref_signal);
        require(!pending(signal) && !pending(ref_signal) && !candidate_fd.ready() && !reference_fd.ready(),
                "signal state leaked from previous case");
        Timer candidate(signal,old_tag),reference(ref_signal,ref_tag);
        candidate.arm(); reference.arm(); observe_both_pending(signal,ref_signal);
        require(candidate_fd.ready() && reference_fd.ready(),"pending timer not poll-ready");
        if(policy!=0) {
            uint64_t start=now_ns();
            if(policy==2) candidate.disarm(); else candidate.remove();
            action_ns=now_ns()-start;
        }
        after_action_pending=pending(signal); after_action_ready=candidate_fd.ready();
        // Deletion outcomes are observations: don't assume the existing image's policy.
        auto record=[&](Event event) {
            if(!event.received) return;
            if(event.tag==old_tag && event.code==SI_TIMER) ++old_delivered;
            else if((policy==4 || policy==5) && event.tag==new_tag &&
                    event.code==(policy==4 ? SI_QUEUE : SI_TIMER)) ++new_delivered;
            else throw std::runtime_error("notification payload or origin changed");
            if(event.code==SI_TIMER) require(event.overrun==0,"one-shot overrun differs");
        };
        auto first_read=[&](long timeout_ns) {
            uint64_t start=now_ns();
            Event event=take(signal,candidate_fd,use_fd,timeout_ns);
            read_ns=now_ns()-start;
            first_tag=event.tag; first_code=event.code; first_error=event.error;
            record(event); return event;
        };
        if(policy==4) {
            const uint64_t start=now_ns(); sigval value{}; value.sival_int=new_tag;
            require(sigqueue(getpid(),signal,value)==0,"unrelated signal queue failed");
            new_setup_ns=now_ns()-start;
            Event first=first_read(0);
            if(!new_delivered) { require(first.received,"queued signal vanished"); record(take(signal,candidate_fd,false)); }
            require(new_delivered==1,"unrelated queued signal was not retained");
        } else if(policy==5) {
            const uint64_t start=now_ns(); Timer replacement(signal,new_tag); replacement.arm();
            new_setup_ns=now_ns()-start;
            Event first=first_read(200000000);
            if(!new_delivered) { require(first.received,"replacement notification timed out"); record(take(signal,candidate_fd,false,200000000)); }
            require(new_delivered==1,"replacement timer notification missing");
            replacement.remove();
        } else first_read(0);
        require(old_delivered<=1 && (policy!=0 || old_delivered==1),"original notification count differs");
        require(!take(signal,candidate_fd,use_fd).received && !pending(signal) && !candidate_fd.ready(),
                "candidate notification survived drain");
        const uint64_t start=now_ns(); Event native=take(ref_signal,reference_fd,use_fd);
        reference_read_ns=now_ns()-start;
        require(native.received && native.code==SI_TIMER && native.tag==ref_tag && native.overrun==0,
                "untouched reference notification differs");
        require(!take(ref_signal,reference_fd,use_fd).received && !pending(ref_signal) && !reference_fd.ready(),
                "reference notification survived drain");
        if(candidate.alive) candidate.remove();
        reference.remove();
        require(live_timers==0,"live timer after removal");
    }
    require(live_fds==0,"live signal fd after close");
    std::printf("PX1_POSIX index=%u policy=%u signal=%d old_tag=%d new_tag=%d pending_before=1 ready_before=1 pending_after_action=%u ready_after_action=%u old_delivered=%u new_delivered=%u first_tag=%d first_code=%d first_error=%d action_ns=%llu new_setup_ns=%llu read_ns=%llu reference_read_ns=%llu reference_delivered=1 timers_deleted=%u live_timers=%u live_fds=%u pending_after_drain=0 ready_after_drain=0 error=0\n",
                index,policy,signal,old_tag,new_tag,unsigned(after_action_pending),unsigned(after_action_ready),
                old_delivered,new_delivered,first_tag,first_code,first_error,
                (unsigned long long)action_ns,(unsigned long long)new_setup_ns,(unsigned long long)read_ns,
                (unsigned long long)reference_read_ns,deleted_timers-deleted_before,live_timers,live_fds);
    std::fflush(stdout);
}
int main() {
    unsigned cases=0;
    const int signal=SIGRTMIN+4,reference=SIGRTMIN+5;
    sigset_t mask=one_signal(signal); sigaddset(&mask,reference);
    try {
        require(reference<=SIGRTMAX && sigprocmask(SIG_BLOCK,&mask,nullptr)==0,"signal block failed");
        for(unsigned i=0;i<36;++i) { run_case(i,i/6,signal,reference); ++cases; }
        std::printf("PX1_RESULT cases=%u expected_cases=36 timers_deleted=%u live_timers=%u live_fds=%u error=0\n",
                    cases,deleted_timers,live_timers,live_fds); return 0;
    } catch(const std::exception &e) {
        std::printf("PX1_FAILURE message=%s\n",e.what());
        std::printf("PX1_RESULT cases=%u expected_cases=36 timers_deleted=%u live_timers=%u live_fds=%u error=1\n",
                    cases,deleted_timers,live_timers,live_fds); return 1;
    }
}
