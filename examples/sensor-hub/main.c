/* Sensor hub: periodic timer pulse + client messages on QNX 8.0. */
#include <stdio.h>
#include <stdlib.h>
#include <errno.h>
#include <sys/neutrino.h>
#include <sys/siginfo.h>
#include <pthread.h>
#define PULSE_TICK (_PULSE_CODE_MINAVAIL + 1)
static pthread_mutex_t lock;
int main(void) {
    pthread_mutexattr_t attr; pthread_mutexattr_init(&attr);
    pthread_mutexattr_setprotocol(&attr, PTHREAD_PRIO_INHERIT);
    pthread_mutex_init(&lock, &attr);
    if (ThreadCtl(_NTO_TCTL_IO, 0) == -1) { perror("ThreadCtl"); return 1; }
    int chid = ChannelCreate(0);
    int coid = ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    struct sigevent ev; SIGEV_PULSE_INIT(&ev, coid, SIGEV_PULSE_PRIO_INHERIT, PULSE_TICK, 0);
    timer_t t; TimerCreate(CLOCK_REALTIME, &ev, &t);
    struct itimerspec spec = {{0,100000000},{0,100000000}};
    TimerSettime(t, 0, &spec, NULL);
    for (;;) {
        struct _pulse pulse;
        int rcvid = MsgReceive(chid, &pulse, sizeof(pulse), NULL);
        if (rcvid == -1) { if (errno==EINTR) continue; break; }
        if (rcvid == 0 && pulse.code == PULSE_TICK) { /* sample sensors */ }
        else if (rcvid > 0) { int r = MsgReply(rcvid, EOK, NULL, 0); (void)r; }
    }
    return 0;
}
