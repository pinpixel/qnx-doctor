"""Validator for QNX IFS (Image Filesystem) buildfiles used by mkifs."""
from .rules import Finding

def validate_buildfile(path, text):
    findings=[]; lines=text.splitlines()
    joined="\n".join(lines)
    if "procnto" not in joined:
        findings.append(Finding("IFS001","error",path,1,
            "No procnto microkernel in buildfile: the image cannot boot.",
            "Add e.g. [virtual=aarch64le,elf +compress] boot = { startup-... procnto-smp-instr }"))
    if "startup-" not in joined:
        findings.append(Finding("IFS002","error",path,1,
            "No startup-* board startup program: hardware will not be initialised.",
            "Add the startup for your board/QEMU target inside the boot block."))
    if "/proc/boot" not in joined:
        findings.append(Finding("IFS003","warning",path,1,
            "PATH does not include /proc/boot; boot-image binaries will not be found by name.",
            "Set PATH=/proc/boot:/bin:/usr/bin in the buildfile environment."))
    if "LD_LIBRARY_PATH" not in joined:
        findings.append(Finding("IFS004","info",path,1,
            "LD_LIBRARY_PATH not set; shared libraries in the IFS may not resolve.",
            "Set LD_LIBRARY_PATH=/proc/boot:/lib:/usr/lib."))
    for i,l in enumerate(lines):
        if l.strip().startswith("[type=link]") and "=" not in l:
            findings.append(Finding("IFS005","warning",path,i+1,
                "Malformed [type=link] entry without a target.",
                "Use: [type=link] /bin/sh=/proc/boot/sh"))
    return findings
