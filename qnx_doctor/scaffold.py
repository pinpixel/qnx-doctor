"""Generate a correct-by-construction QNX 8.0 application skeleton."""
import pathlib

MAIN_C = r"""/*
 * __NAME__ - QNX 8.0 periodic sensor-style application (scaffolded by qnx-doctor)
 * Pattern: periodic timer -> pulse sigevent -> MsgReceive loop.
 * No busy-waiting, no blocking calls in interrupt context, pulses
 * distinguished from client messages. Build with QNX SDP 8.0 (qcc).
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <errno.h>
#include <sys/neutrino.h>
#include <sys/siginfo.h>
#include <pthread.h>

#define PULSE_TICK (_PULSE_CODE_MINAVAIL + 1)

int main(void) {
    /* Required for hardware I/O / interrupt privileges on QNX. */
    if (ThreadCtl(_NTO_TCTL_IO, 0) == -1) {
        perror("ThreadCtl");
        return EXIT_FAILURE;
    }
    int chid = ChannelCreate(0);
    if (chid == -1) { perror("ChannelCreate"); return EXIT_FAILURE; }
    int coid = ConnectAttach(0, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) { perror("ConnectAttach"); return EXIT_FAILURE; }

    struct sigevent event;
    SIGEV_PULSE_INIT(&event, coid, SIGEV_PULSE_PRIO_INHERIT, PULSE_TICK, 0);
    timer_t timer;
    if (TimerCreate(CLOCK_REALTIME, &event, &timer) == -1) {
        perror("TimerCreate"); return EXIT_FAILURE;
    }
    struct itimerspec spec = { .it_value = {0, 100*1000*1000},
                               .it_interval = {0, 100*1000*1000} }; /* 10 Hz */
    if (TimerSettime(timer, 0, &spec, NULL) == -1) {
        perror("TimerSettime"); return EXIT_FAILURE;
    }
    printf("__NAME__: running at 10 Hz (Ctrl-C to stop)\n");
    for (;;) {
        struct _pulse pulse;
        int rcvid = MsgReceive(chid, &pulse, sizeof(pulse), NULL);
        if (rcvid == -1) { if (errno == EINTR) continue; perror("MsgReceive"); break; }
        if (rcvid == 0) {                 /* pulse */
            if (pulse.code == PULSE_TICK) {
                /* TODO: read sensor / run control step here (bounded work). */
            }
        } else {                          /* client message */
            MsgReply(rcvid, EOK, NULL, 0);
        }
    }
    return EXIT_SUCCESS;
}
"""

MAKEFILE = """# QNX SDP 8.0 build. Requires QNX Everywhere (free, non-commercial):
#   source ~/qnx800/qnxsdp-env.sh   (adjust to your install)
# Targets: aarch64le (Raspberry Pi 5 / QEMU virt) and x86_64 (QEMU).
CC = qcc
VARIANT ?= gcc_ntoaarch64le
CFLAGS = -V$(VARIANT) -Wall -Wextra -O2 -std=c11
all: __NAME__
__NAME__: main.c
\t$(CC) $(CFLAGS) -o $@ main.c
clean:
\trm -f __NAME__
"""

BUILDFILE = """# IFS buildfile sketch for mkifs (adapt startup-* to your board/QEMU).
[virtual=aarch64le,elf +compress] boot = {
    startup-qemu-virt
    PATH=/proc/boot:/bin:/usr/bin LD_LIBRARY_PATH=/proc/boot:/lib:/usr/lib procnto-smp-instr
}
[+script] startup-script = {
    display_msg __NAME__ starting...
    /proc/boot/__NAME__ &
}
[type=link] /bin/sh=/proc/boot/sh
[type=link] /tmp=/dev/shmem
"""

def scaffold(dest, name):
    dest = pathlib.Path(dest); dest.mkdir(parents=True, exist_ok=True)
    for fname, tmpl in [("main.c",MAIN_C),("Makefile",MAKEFILE),("buildfile",BUILDFILE)]:
        (dest/fname).write_text(tmpl.replace("__NAME__", name))
    (dest/"README.md").write_text(
        f"# {name}\n\nQNX 8.0 app scaffolded by qnx-doctor. "
        "Build: `source $QNX_SDP/qnxsdp-env.sh && make` then run on QEMU or Raspberry Pi 5.\n")
    return sorted(str(p) for p in dest.iterdir())
