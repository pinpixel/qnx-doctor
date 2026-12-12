"""Real-time lint rules for QNX Neutrino C/C++ source.

Each rule is a documented, explainable heuristic grounded in QNX Neutrino
programming practice (interrupt handlers must not block, priority inversion,
pulse vs message semantics, privilege via ThreadCtl). Heuristics are
deliberately conservative: they flag code for human review, they do not
prove a bug.
"""
from dataclasses import dataclass
import re

@dataclass
class Finding:
    rule: str; severity: str; file: str; line: int; message: str; fix: str
    def to_dict(self): return self.__dict__.copy()

QNX_HEADERS = ["sys/neutrino.h","hw/inout.h","sys/dispatch.h","sys/iofunc.h",
               "sys/resmgr.h","sys/siginfo.h","hw/i2c.h","sys/mman.h"]
QNX_APIS = ["ChannelCreate","ConnectAttach","MsgSend","MsgReceive","MsgReply",
            "InterruptAttach","InterruptWait","ThreadCtl","procmgr_ability",
            "name_attach","dispatch_create","pulse","TimerCreate","sigevent",
            "ClockPeriod","mmap_device_io","in32","out32"]

def _in_isr_context(lines, idx):
    """Heuristic: enclosing function name mentions isr/interrupt/handler."""
    for j in range(idx, max(-1, idx-60), -1):
        m = re.match(r"\s*(?:static\s+)?[\w\s\*]+?\b(\w+)\s*\([^;]*\)\s*\{?\s*$", lines[j])
        if m:
            name = m.group(1).lower()
            return any(k in name for k in ("isr","interrupt","handler","irq"))
    return False

RULES = []
def rule(fn): RULES.append(fn); return fn

@rule
def r_isr_blocking(path, lines):
    bad = ["printf","malloc","free","MsgSend","pthread_mutex_lock","sleep","usleep","fopen"]
    for i,l in enumerate(lines):
        if _in_isr_context(lines,i):
            for b in bad:
                if re.search(r"\b"+b+r"\s*\(", l):
                    yield Finding("QNX001","error",path,i+1,
                        f"Blocking/non-reentrant call '{b}()' inside an interrupt handler context. QNX ISRs must only do minimal work and return a sigevent.",
                        "Move the work to a thread: return a pulse sigevent from the ISR and handle it in a MsgReceive loop.")

@rule
def r_missing_threadctl(path, lines):
    text="\n".join(lines)
    uses_io = re.search(r"\b(in8|in16|in32|out8|out16|out32|mmap_device_io|InterruptAttach)\s*\(", text)
    if uses_io and "ThreadCtl" not in text and "_NTO_TCTL_IO" not in text:
        yield Finding("QNX002","warning",path,1,
            "Hardware I/O or interrupt APIs used without ThreadCtl(_NTO_TCTL_IO, 0); the process will likely fail with EPERM on QNX 8.0.",
            "Call ThreadCtl(_NTO_TCTL_IO, 0) early in main() (requires root / procmgr ability).")

@rule
def r_mutex_no_prio_inherit(path, lines):
    text="\n".join(lines)
    if "pthread_mutex_init" in text and "PTHREAD_PRIO_INHERIT" not in text and "pthread_mutexattr_setprotocol" not in text:
        for i,l in enumerate(lines):
            if "pthread_mutex_init" in l:
                yield Finding("QNX003","warning",path,i+1,
                    "Mutex created without priority-inheritance protocol: classic priority-inversion risk on a real-time OS.",
                    "Set pthread_mutexattr_setprotocol(&attr, PTHREAD_PRIO_INHERIT) before pthread_mutex_init.")

@rule
def r_busy_wait(path, lines):
    for i,l in enumerate(lines):
        if re.search(r"while\s*\(\s*1\s*\)\s*;|for\s*\(\s*;\s*;\s*\)\s*;", l):
            yield Finding("QNX004","error",path,i+1,
                "Empty busy-wait loop starves lower-priority threads on QNX's priority-driven scheduler.",
                "Block instead: MsgReceive(), InterruptWait(), condvar, or nanosleep().")

@rule
def r_msgreceive_no_pulse_check(path, lines):
    text="\n".join(lines)
    if "MsgReceive" in text and "_PULSE_CODE" not in text and "rcvid == 0" not in text:
        for i,l in enumerate(lines):
            if "MsgReceive" in l:
                yield Finding("QNX005","info",path,i+1,
                    "MsgReceive loop does not appear to distinguish pulses (rcvid == 0 / _PULSE_CODE) from client messages; timer/interrupt pulses may be mishandled.",
                    "Check rcvid: 0 = pulse, >0 = client message (reply with MsgReply), -1 = error.")

@rule
def r_sleep_in_realtime(path, lines):
    for i,l in enumerate(lines):
        if re.search(r"\b(sleep|usleep)\s*\(", l) and "TimerCreate" not in "\n".join(lines):
            yield Finding("QNX006","info",path,i+1,
                "sleep()/usleep() used for periodic work; jitter accumulates and wakeups are not aligned to a clock.",
                "Prefer a periodic timer: TimerCreate() + sigevent pulse + MsgReceive() (see scaffold).")
            break

@rule
def r_unchecked_msg(path, lines):
    for i,l in enumerate(lines):
        if re.search(r"^\s*Msg(Send|Receive|Reply)\s*\(", l):
            yield Finding("QNX007","warning",path,i+1,
                "Return value of QNX messaging call is ignored; EFAULT/ETIMEDOUT/ESRCH failures become silent.",
                "Capture and check the return value; log errno on failure.")

def lint_source(path, text):
    lines = text.splitlines()
    out=[]
    for r in RULES: out.extend(r(path, lines))
    return out

def qnx_evidence(text):
    ev=[]
    for h in QNX_HEADERS:
        if h in text: ev.append(f"header <{h}>")
    for a in QNX_APIS:
        if re.search(r"\b"+re.escape(a)+r"\b", text): ev.append(f"API {a}")
    return ev
