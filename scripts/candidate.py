"""Freeze an explicitly unaccepted FE candidate for manual PD study."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import fe
import run
from tools import ol

ROOT=fe.ROOT
BUILD=ROOT/"build"
VERSION="fe-candidate-0.1.1"


def main():
    runlog=(BUILD/"run.log").read_text()
    source=re.search(r"(?m)^Source SHA256: ([0-9a-f]{64})$",runlog)
    if not source or source.group(1)!=run.fingerprint():
        raise ValueError("source changed since FE run; rerun make verify-fe")
    if not runlog.splitlines()[-1].startswith("STATUS: BLOCKED (verify-fe)"):
        raise ValueError("candidate requires a completed, blocked verify-fe run")
    fe.read_run(fe.BUILD)
    dest=ROOT/"release"/VERSION
    if dest.exists() or dest.is_symlink():
        raise ValueError("candidate version exists")
    pdk,_=ol.prepare()
    scl=pdk/"sky130A/libs.ref"/ol.SCL
    technology={
        "tech_lef":scl/"techlef"/(ol.SCL+"__nom.tlef"),
        "cell_lef":scl/"lef"/(ol.SCL+".lef"),
    }
    technology.update({"liberty_"+corner:scl/"lib"/(ol.SCL+"__"+corner+".lib") for corner in ol.CORNERS})
    if any(not p.is_file() for p in technology.values()):
        raise ValueError("PDK view missing")
    dest.parent.mkdir(exist_ok=True)
    stage=Path(tempfile.mkdtemp(prefix=".candidate-stage-",dir=dest.parent))
    try:
        files={name:ROOT/name for name in fe.names()}
        files.update({
            "flist/rtl_synth.f":ROOT/"flist/rtl_synth.f",
            "constraints/riscv_mini.sdc":ROOT/"constraints/riscv_mini.sdc",
            "spec/fe.lock.json":ROOT/"spec/fe.lock.json",
            "spec/isa.md":ROOT/"spec/isa.md",
            "spec/protocol.md":ROOT/"spec/protocol.md",
            "spec/release_policy.json":ROOT/"spec/release_policy.json",
            "config/openlane.json":ROOT/"openlane/config.json",
            "config/fe-resolved.json":BUILD/"fe/resolved.json",
            "netlist/riscv_mini.nl.v":BUILD/"fe/06-yosys-synthesis/riscv_mini.nl.v",
            "evidence/run.log":BUILD/"run.log",
            "evidence/acceptance.rpt":BUILD/"acceptance.rpt",
            "evidence/fe-criteria.rpt":BUILD/"fe/criteria.rpt",
            "evidence/power-summary.rpt":BUILD/"power/summary.rpt",
            "evidence/coverage-summary.rpt":BUILD/"coverage/summary.rpt",
            "evidence/coverage-holes.rpt":BUILD/"coverage/holes.rpt",
            "evidence/coverage-functional.rpt":BUILD/"coverage/functional.rpt",
            "evidence/lec-summary.rpt":BUILD/"lec/summary.rpt",
            "evidence/lec-proof.log":BUILD/"lec/proof.log",
            "evidence/sta-audit.rpt":BUILD/"fe/checks/summary.rpt",
            "evidence/dv-regress.log":BUILD/"dv/regress.log",
        })
        for name,src in sorted(files.items()):
            if src.is_symlink() or not src.is_file() or src.stat().st_size==0:
                raise ValueError("candidate input missing or unsafe: "+str(src))
            out=stage/name
            out.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(src,out)
        net=stage/"netlist/riscv_mini.nl.v"
        manifest={
            "schema":1,"status":"FE_RELEASE_CANDIDATE","ready_for_pd":False,
            "version":VERSION,"top":"riscv_mini",
            "branch":run.git("symbolic-ref","--short","HEAD"),
            "commit":run.git("rev-parse","HEAD"),
            "dirty_source":re.search(r"(?m)^Dirty: (True|False)$",runlog).group(1)=="True",
            "source_sha256":source.group(1),"netlist_sha256":ol.sha(net),
            "sdc_sha256":ol.sha(stage/"constraints/riscv_mini.sdc"),
            "fe_lock_sha256":ol.sha(stage/"spec/fe.lock.json"),
            "pdk_revision":ol.PDK,"docker_image":ol.IMAGE,
            "technology_views":{name:{"host_path":str(path),"sha256":ol.sha(path)} for name,path in technology.items()},
            "acceptance":"BLOCKED; see evidence/acceptance.rpt",
        }
        (stage/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
        (stage/"HANDOFF.md").write_text(
            "# FE_RELEASE_CANDIDATE — not accepted\n\n"
            "This package preserves the current mapped netlist, SDC, tool/PDK identity and FE evidence.\n"
            "It is for inspection only; acceptance is BLOCKED. See evidence/acceptance.rpt.\n"
            "Use the read-only OpenROAD GUI instructions in doc/openroad_gui_handoff.md.\n")
        (stage/"SHA256SUMS").write_text("".join(
            f"{ol.sha(p)}  {p.relative_to(stage)}\n" for p in sorted(stage.rglob("*")) if p.is_file()))
        subprocess.run(["sha256sum","--check","SHA256SUMS"],cwd=stage,
                       stdout=subprocess.DEVNULL,check=True)
        if run.fingerprint()!=source.group(1):
            raise ValueError("source changed during packaging")
        stage.rename(dest)
        print(dest)
        print("Manifest SHA256:",ol.sha(dest/"manifest.json"))
    finally:
        if stage.exists(): shutil.rmtree(stage)


if __name__=="__main__":
    main()
