"""Measure functional gate-level activity of this run's current netlist only."""
from collections import Counter
import json
import math
from pathlib import Path
import re
import subprocess
import fe
from tools import ol
from regress import FIELDS

CASES = [("alu",1),("smoke",1),("mixed",1),("mixed",42),("mixed",72953)]
TT = "tt_025C_1v80"
BUILD = fe.ROOT/"build"
OUT = BUILD/"power"
CASEDIR = BUILD/"dv/cases"
NET = fe.BUILD/fe.STEPS[5]/"riscv_mini.nl.v"

def invoke(cmd, log, cwd=fe.ROOT):
    with log.open("w") as out:
        subprocess.run(cmd,cwd=cwd,check=True,stdout=out,stderr=subprocess.STDOUT)
    raw=log.read_text()
    fe.require(not re.search(r"(?im)^(error|fatal|warning):",raw),str(log))
    return raw

def main():
    fe.check()
    rows,_=fe.read_run(fe.BUILD)
    fe.require(not any(r["structural_errors"] for r in rows),"Invalid mapped structure")
    fe.verify_ports(rows)
    root,_=ol.prepare()
    lib=root/"sky130A/libs.ref"/ol.SCL
    exceptions=root/"sky130A/libs.tech/openlane"/ol.SCL
    banned=set((exceptions/"no_synth.cells").read_text().split())
    banned.update((exceptions/"drc_exclude.cells").read_text().split())
    text=(lib/"lib"/(ol.SCL+"__"+TT+".lib")).read_text()
    sizes={}
    for block in text.split('    cell ("')[1:]:
        area=re.search(r"(?m)^ +area\s*:\s*([\d.]+)",block)
        if area:
            sizes[block.split('"',1)[0]]=float(area[1])
    net=NET.read_text()
    inst=Counter(re.findall(r"(?m)^  (sky130_fd_sc_hd__\w+)\s+",net))
    fe.require(sum(inst.values())==rows[0]["cells"],"cell count mismatch")
    fe.require(not(inst.keys()&banned),f"excluded cells: {inst.keys()&banned}")
    total_area=sum(sizes[cell]*count for cell,count in inst.items())
    fe.require(abs(total_area-rows[0]["area_um2"])<0.0001,"incomplete cell area")
    expected_pins=55+len(re.findall(r"(?m)^    \.\w+\(",net))
    OUT.mkdir(exist_ok=False)
    obj=OUT/"obj"
    obj.mkdir()
    models=[lib/"verilog"/name for name in ("primitives.v","sky130_fd_sc_hd.v")]
    compile_cmd=["iverilog","-g2012","-DFUNCTIONAL","-DUNIT_DELAY=",*models,NET]
    for tb,path in [("registered_mem_tb","registered_mem_tb.sv"),("gate_replay","gate_replay.sv")]:
        invoke(compile_cmd+["-s",tb,"-o",obj/tb,fe.ROOT/"dv/models"/path],OUT/(tb+".compile.log"))
    raw=invoke(["vvp",obj/"registered_mem_tb"],OUT/"memory.log")
    fe.require("PASS registered slave" in raw,"gate memory replay failed")
    results=[]
    with fe.snapshot() as design:
        (design/"openlane/runs").mkdir()
        init=OUT/"query.tcl"
        for test,seed in CASES:
            prefix=f"hs-{test}-zero-{seed}"
            case=CASEDIR/prefix
            line,=[l for l in case.with_suffix(".log").read_text().splitlines() if l.startswith("RESULT ")]
            row=dict(zip(FIELDS,map(int,line.split()[1:]),strict=True))
            n,cycles=row["instructions"],row["cycles"]
            vec=case.with_suffix(".vec")
            fe.require(n>0 and cycles>0 and len(case.with_suffix(".retire").read_bytes().splitlines())==n,"bad retire trace")
            fe.require(len(vec.read_bytes().splitlines())==cycles,"vector length mismatch")
            vcd=OUT/f"{test}-{seed}.vcd"
            stem=f"{test}-{seed}"
            raw=invoke(["vvp",obj/"gate_replay","+vectors="+str(vec),"+vcd="+str(vcd)],OUT/(stem+".gate.log"))
            fe.require(f"PASS replay cycles={cycles}\n" in raw,"short replay")
            init.write_text(f"set argv {{/work/openlane/runs/power/{vcd.name}}}\nsource syn/activity.tcl\n")
            raw=invoke(ol.command(design,"sta")+["-no_init","-exit","openlane/runs/power/query.tcl"],OUT/(stem+".rpt"))
            pins=int(re.search(r"Annotated (\d+) pin activities",raw)[1])
            fe.require(pins==expected_pins,f"VCD annotation {pins}/{expected_pins}")
            line,=[l for l in raw.splitlines() if l.startswith("Total ")]
            internal,switch,leak,total=map(float,line.split()[1:5])
            fe.require(all(math.isfinite(x) and x>=0 for x in (internal,switch,leak,total)) and
                       total>0 and abs(internal+switch+leak-total)<1e-9,"invalid power")
            energy=total*cycles*10*1000/n
            results.append((stem,cycles,n,total,energy,internal,switch,leak,pins))
            print(f"{stem}: {cycles} cycles, {total*1000:.6f} mW, {energy:.6f} pJ/inst")
        init.unlink()
    lines=["Current RTL functional netlist activity — TT 25 C / 1.80 V / 10 ns",
           "Zero-wait memory; ideal clock; no SDF or extracted RC.",
           f"Cells: {rows[0]['cells']} Area (um^2): {total_area:.4f}",
           "Workload           cycles     inst      CPI   internal(mW) switching(mW) leakage(mW)    total(mW)   pJ/inst   pins"]
    for stem,cy,n,p,e,i,s,l,a in results:
        lines.append(f"{stem:16} {cy:7} {n:8} {cy/n:8.6f} {i*1000:14.8f} {s*1000:14.8f} {l*1000:11.8f} {p*1000:12.8f} {e:10.6f} {a}/{expected_pins}")
    mixed=[r for r in results if r[0].startswith("mixed-")]
    cy=sum(r[1] for r in mixed); n=sum(r[2] for r in mixed)
    lines.append(f"Mixed total: {cy} cycles / {n} inst / CPI={cy/n:.6f}")
    lines.append(f"Mixed weighted power (mW): {1000*sum(r[1]*r[3] for r in mixed)/cy:.8f}")
    lines.append(f"Mixed energy (pJ/inst): {sum(r[2]*r[4] for r in mixed)/n:.6f}")
    (OUT/"summary.json").write_text(json.dumps({
        "clock_ns": 10, "corner": TT, "mixed_cycles": cy, "mixed_instructions": n,
        "mixed_cpi": cy/n,
        "weighted_power_mw": 1000*sum(r[1]*r[3] for r in mixed)/cy,
        "energy_pj_instruction": 10*1000*sum(r[1]*r[3] for r in mixed)/n,
        "cases": [{"name": r[0], "cycles": r[1], "instructions": r[2],
                   "power_w": r[3], "energy_pj_instruction": r[4],
                   "annotated_pins": r[8]} for r in results],
    }, indent=2) + "\n")
    lines.append("PASS gate replay and pin annotation; power is an estimate, not a budget gate.")
    (OUT/"summary.rpt").write_text("\n".join(lines)+"\n")
    print("\n".join(lines))

if __name__=="__main__":
    main()
