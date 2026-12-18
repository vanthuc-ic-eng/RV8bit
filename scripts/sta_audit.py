"""Audit the locked SDC and run extra OpenSTA queries outside FE12."""
import json
import re
import shutil
import subprocess
from pathlib import Path
import fe
from tools import ol

ROOT = fe.ROOT
OUT = ROOT/"build/fe/checks"
SDC = ROOT/"constraints/riscv_mini.sdc"
EXPECTED = {
    "clock_period_ns": r"set clock_period_ns 10\.0",
    "uncertainty_ns": r"set_clock_uncertainty 0\.25 ",
    "transition_ns": r"set_clock_transition 0\.15 ",
    "input_min_ns": r"set_input_delay -clock \$core_clock -min 2\.0 \$data_inputs",
    "input_max_ns": r"set_input_delay -clock \$core_clock -max 2\.0 \$data_inputs",
    "output_min_ns": r"set_output_delay -clock \$core_clock -min 2\.0 \$data_outputs",
    "output_max_ns": r"set_output_delay -clock \$core_clock -max 2\.0 \$data_outputs",
    "reset_min_ns": r"set_input_delay -clock \$core_clock -min 2\.0 \$reset_port",
    "reset_max_ns": r"set_input_delay -clock \$core_clock -max 2\.0 \$reset_port",
    "load_pf": r"set_load 0\.033442 \$data_outputs",
    "max_slew_ns": r"set_max_transition 0\.75 ",
    "max_cap_pf": r"set_max_capacitance 0\.20 ",
    "max_fanout": r"set_max_fanout 10 ",
}


def main():
    fe.check()
    rows, _ = fe.read_run(fe.BUILD)
    fe.verify_ports(rows)
    text = SDC.read_text()
    findings=[]
    for name, pattern in EXPECTED.items():
        findings.append((name, "MET" if re.search(pattern, text) else "MISSING"))
    for forbidden in ("set_false_path", "set_multicycle_path", "set_disable_timing"):
        findings.append((forbidden, "VIOLATED" if re.search(r"(?m)^\s*"+forbidden+r"\b", text) else "MET"))
    OUT.mkdir(parents=True, exist_ok=False)
    with fe.snapshot() as design:
        (design/"openlane/runs").mkdir()
        target=design/"syn/release_checks.tcl"
        shutil.copyfile(ROOT/"syn/release_checks.tcl",target)
        for pvt in ol.CORNERS:
            log=OUT/(pvt+".log")
            init=OUT/(pvt+".init.tcl")
            init.write_text(target.read_text().replace("set pvt [lindex $argv 0]",f"set pvt {pvt}"))
            cmd=ol.command(design,"sta")+["-no_init","-exit","openlane/runs/fe/checks/"+init.name]
            with log.open("w") as f:
                result=subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
            if result.returncode:
                findings.append((pvt+".tool","MISSING"))
                continue
            raw=log.read_text()
            for key, count in (("CLOCK_COUNT",1),("PORT_COUNT",55),("DATA_INPUT_COUNT",26),("DATA_OUTPUT_COUNT",27)):
                found=re.findall(r"(?m)^"+key+r" (\d+)$",raw)
                findings.append((pvt+"."+key,"MET" if found and int(found[-1])==count else "MISSING"))
            for mode in ("max","min"):
                report=OUT/pvt/("global."+mode+".rpt")
                findings.append((pvt+".global."+mode,"MET" if report.is_file() and "Startpoint:" in report.read_text() else "MISSING"))
                reset=OUT/pvt/("reset."+mode+".rpt")
                raw_reset=reset.read_text() if reset.is_file() else ""
                kind="recovery" if mode=="max" else "removal"
                slacks=[float(x) for x in re.findall(r"(?m)^\s*([+-]?[0-9.]+)\s+slack \(MET\)",raw_reset)]
                present=kind+" check" in raw_reset and bool(slacks) and min(slacks)>=0
                findings.append((pvt+".reset_"+kind,"MET" if present else "MISSING"))
            checks=(OUT/pvt/"check_setup.rpt")
            findings.append((pvt+".check_setup","MET" if checks.is_file() and not checks.read_text().strip() else "VIOLATED"))
    lines=["Extended FE STA/constraint audit", "Pre-PnR ideal clock; read-only OpenSTA queries; no extra OpenLane step."]
    lines += [f"{key}: {state}" for key,state in findings]
    lines += ["Empty check_setup.rpt means OpenSTA emitted no warnings; query executed in each tool log.",
              "Reset recovery/removal top paths measured; full async arc inventory and pulse width: BLOCKED.",
              "All bit-level unconstrained endpoints/path groups: BLOCKED — requires endpoint inventory review."]
    (OUT/"summary.rpt").write_text("\n".join(lines)+"\n")
    (OUT/"summary.json").write_text(json.dumps({"static_and_query_checks":findings,
        "complete":False,"reason":"full async arc/pulse-width and endpoint inventory incomplete"},indent=2)+"\n")
    print((OUT/"summary.rpt").read_text())


if __name__=="__main__":
    main()
