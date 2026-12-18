"""Attempt pinned-image EQY and record the exact proof scope; fail closed."""
import hashlib
import os
from pathlib import Path
import subprocess
import uuid
import fe
from tools import ol

ROOT = fe.ROOT
OUT = ROOT/"build/lec"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    netlist = ROOT/"build/fe/06-yosys-synthesis/riscv_mini.nl.v"
    if not netlist.is_file():
        raise ValueError("missing current FE12 mapped netlist")
    pdk, bundle = ol.prepare()
    if bundle:
        (OUT/"summary.rpt").write_text("Full LEC: BLOCKED\nEQY Docker harness not available for OL_BUNDLE; no proof claimed.\n")
        return
    lib = pdk/"sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib"
    names = fe.names()
    config = """[options]
splitnets off

[gold]
read -sv """ + " ".join("/work/"+n for n in names) + """
prep -top riscv_mini

[gate]
read_liberty -ignore_miss_func /sky-pdk/sky130A/libs.ref/sky130_fd_sc_hd/lib/sky130_fd_sc_hd__tt_025C_1v80.lib
read -sv /work/build/fe/06-yosys-synthesis/riscv_mini.nl.v
prep -top riscv_mini

[strategy bounded]
use sat
depth 12
"""
    (OUT/"proof.eqy").write_text(config)
    name = "rv8-lec-"+uuid.uuid4().hex[:12]
    cmd = ["docker", "run", "--rm", "--name", name, "--pull=never", "--network=none",
           "--platform=linux/amd64", "--user", f"{os.getuid()}:{os.getgid()}",
           "-e", "HOME=/tmp", "-v", f"{ROOT}:/work:ro", "-v", f"{OUT}:/out:rw",
           "-v", f"{pdk}:/sky-pdk:ro", "-v", "/usr/bin/make:/usr/bin/make:ro",
           "-v", "/lib/x86_64-linux-gnu:/lib/x86_64-linux-gnu:ro",
           "-v", "/lib64:/lib64:ro", "--entrypoint", "sh", ol.IMAGE,
           "-lc", "PATH=/usr/bin:$PATH exec eqy -j ${JOBS:-4} -d /out/proof /out/proof.eqy"]
    result = "NOT_RUN"
    with (OUT/"proof.log").open("w") as log:
        try:
            p = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT,
                               env=os.environ, timeout=90, check=False)
            result = f"EQY exit {p.returncode}"
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "stop", name], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=10, check=False)
            result = "EQY timeout (90 s)"
    log = OUT/"proof/logfile.txt"
    raw = log.read_text() if log.is_file() else ""
    proven = raw.count("Proved equivalence of partition")
    unproven = raw.count("Failed to prove equivalence of partition")
    (OUT/"summary.rpt").write_text(
        "Full LEC: BLOCKED\n" + result + "\n"
        f"EQY partitions reported proven={proven}, failed={unproven}; see witness before calling mismatch.\n"
        "Scope: EQY SAT depth 12, partitioned with internal cutpoints; no full-design proof.\n"
        "Negative functional mutation: NOT_RUN (positive full proof unavailable).\n"
        f"RTL files: {len(names)}; mapped netlist SHA256: {ol.sha(netlist)}\n"
        f"Cell Liberty SHA256: {ol.sha(lib)}\n"
        "Evidence: build/lec/proof.eqy, build/lec/proof.log, build/lec/proof/\n")
    print((OUT/"summary.rpt").read_text())


if __name__ == "__main__":
    main()
