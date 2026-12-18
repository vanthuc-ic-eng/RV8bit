"""Locked handshake CPU OpenLane synthesis and STA. No backend step is accepted."""
from pathlib import Path
from contextlib import contextmanager
import tempfile
import json
import math
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import ol

BUILD = ROOT/'build/fe'
SDC = Path('constraints/riscv_mini.sdc')
CONFIG = Path('openlane/config.json')
FLIST = Path('flist/rtl_synth.f')
NAMES = ['verilator-lint','checker-linttimingconstructs','checker-linterrors',
         'checker-lintwarnings','yosys-jsonheader','yosys-synthesis',
         'checker-yosysunmappedcells','checker-yosyssynthchecks',
         'checker-netlistassignstatements','openroad-checksdcfiles',
         'openroad-checkmacroinstances','openroad-staprepnr']
STEPS = [f'{i:02}-{name}' for i,name in enumerate(NAMES,1)]
BASE_METRICS = ['design__lint_error__count','design__lint_warning__count',
                'design__lint_timing_construct__count','design__inferred_latch__count',
                'design__instance_unmapped__count','synthesis__check_error__count']
KEYS = {
    'setup_ws_ns':'timing__setup__ws','setup_tns_ns':'timing__setup__tns',
    'setup_vios':'timing__setup_vio__count','hold_ws_ns':'timing__hold__ws',
    'hold_tns_ns':'timing__hold__tns','hold_vios':'timing__hold_vio__count',
    'slew':'design__max_slew_violation__count','cap':'design__max_cap_violation__count',
    'fanout':'design__max_fanout_violation__count'}
def load(p):
    return json.loads(Path(p).read_text())
def save(p,obj):
    Path(p).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def require(ok,why):
    if not ok:
        raise ValueError(why)
def names():
    return (ROOT/FLIST).read_text().split()
def inputs(src):
    return {f:ol.sha(src/f) for f in names()+[str(SDC)]}
def check():
    for f,digest in load(ROOT/'spec/fe.lock.json').items():
        require(ol.sha(ROOT/f)==digest,'Locked file changed: '+f)
    c=load(ROOT/CONFIG)
    require(c['VERILOG_FILES']==['dir::../'+f for f in names()], 'File list mismatch')
    require(c['CLOCK_PERIOD']==load(ROOT/'spec/targets.json')['clock_ns']==10, 'Changed target')
    sdc=(ROOT/SDC).read_text()
    for group,direction in [('inputs','ready_i'),('outputs','valid_o')]:
        ports=next(x for x in sdc.splitlines() if x.startswith('set data_'+group+' '))
        for mem in ('imem','dmem'):
            require(mem+'_'+direction in ports, 'Handshake port missing in SDC')
    for f in names():
        require((ROOT/f).is_file(),f)
    print('Locked inputs OK | 10 ns | AREA 0 | SKY130 HD | FE12')
def get_number(metrics,k):
    x=metrics.get(k)
    require(type(x) in (int,float) and math.isfinite(x) and abs(x)<1e20,'Missing/invalid metric '+k)
    return x
def validate_steps(run):
    actual=sorted(d.name for d in run.iterdir() if d.is_dir() and re.match(r'^\d+-',d.name))
    require(actual==STEPS, 'Wrong step list: '+str(actual))
    for d in actual:
        require((run/d/'state_out.json').is_file(),'Incomplete: '+d)
def validate_resolved(c):
    spec=load(ROOT/CONFIG)
    for k in ('DESIGN_NAME','CLOCK_PERIOD','SYNTH_STRATEGY','SYNTH_SHARE_RESOURCES','RUN_LINTER'):
        require(c[k]==spec[k],f'Resolved mismatch: {k}')
    require(c['PDK']=='sky130A' and c['STD_CELL_LIBRARY']==ol.SCL,'Wrong library')
    require(c['VERILOG_FILES']==['/work/'+f for f in names()],'Wrong RTL sources')
    for k in ('PNR_SDC_FILE','SIGNOFF_SDC_FILE'):
        require(c[k]=='/work/'+str(SDC),'Unexpected SDC')
    require(set(c['STA_CORNERS'])=={i+'_'+p for i in ('min','nom','max') for p in ol.CORNERS},
            'Missing/changed configured corners')
def evaluate(row,t):
    bad=[]
    for kind in ('setup','hold'):
        if (row[kind+'_ws_ns']<t['worst_'+kind+'_min_ns'] or
            row[kind+'_tns_ns']!=t['tns_ns'] or row[kind+'_vios']!=t['max_timing_violations']):
            bad.append(kind)
    bad += [k for k in ('cap','slew','fanout') if row[k]>t['max_electrical_violations']]
    if row['check_warnings']: bad.append('check_setup')
    if row['structural_errors']: bad.append('structural')
    return bad
def read_run(run):
    validate_steps(run)
    c=load(run/'resolved.json')
    validate_resolved(c)
    step=run/STEPS[-1]
    m=load(step/'state_out.json')['metrics']
    base=load(run/STEPS[5]/'state_out.json')['metrics']
    cells=get_number(base,'design__instance__count')
    area=get_number(base,'design__instance__area')
    require(area>0 and cells>0, 'Empty design')
    structural=sum(get_number(m,k) for k in BASE_METRICS)
    rows=[]
    actual={k.split('__corner:')[1] for k in m if k.startswith('timing__setup__ws__corner:')}
    require(actual=={'nom_'+p for p in ol.CORNERS},'Unexpected analyzed PVT set: '+str(actual))
    for corner in sorted(actual):
        row=dict(corner=corner,cells=cells,area_um2=area,structural_errors=structural)
        for name,k in KEYS.items():
            row[name]=get_number(m,k+'__corner:'+corner)
        for report in ('max','min','checks'):
            file=step/corner/(report+'.rpt')
            content=file.read_text()
            if report=='checks':
                require('check_setup -verbose' in content,'Missing check_setup')
                tail=content.split('check_setup -verbose')[-1]
                row['check_warnings']=len(re.findall(r'(?im)^\s*(?:warning|error)[: ]',tail))
            else:
                for field in ('Startpoint','Endpoint'):
                    item=re.search('(?m)^'+field+r':\s*(\S+)',content)
                    require(item,'No timing path in '+str(file))
                    row[report+'_'+field.lower()]=item.group(1)
        row['issues']=','.join(evaluate(row,load(ROOT/'spec/targets.json'))) or 'none'
        rows.append(row)
    return rows,c
def verify_ports(rows):
    for row in rows:
        corner = row["corner"][4:]
        probe = BUILD/"ports"/corner
        for pin in ("global","imem_ready_i","dmem_ready_i","imem_valid_o","dmem_valid_o"):
            for mode in ("max","min"):
                raw = (probe/f"{pin}.{mode}.rpt").read_text()
                values = re.findall(r"(?m)^\s*(-?[0-9.]+)\s+slack \(", raw)
                require(values, f"Missing port timing: {corner} {pin} {mode}")
                if pin == "global":
                    key = "setup_ws_ns" if mode == "max" else "hold_ws_ns"
                    require(abs(min(map(float,values))-row[key]) < 0.00001,
                            "Independent STA query differs from FE12")

def criteria():
    rows,_=read_run(BUILD)
    verify_ports(rows)
    passed=all(row["issues"]=="none" for row in rows)
    lines=["FE12 criteria: "+("PASS" if passed else "FAIL"),
           "Pre-PnR, ideal clock, 10 ns. Area and power have no acceptance threshold.",
           f"Cells: {rows[0]['cells']}   Area (um^2): {rows[0]['area_um2']:.4f}",
           "Corner                        Setup WS     Hold WS    Setup TNS    Hold TNS  Setup/Hold violations    Slew/Cap/Fanout   Issues"]
    for r in rows:
        lines.append(f"{r['corner']:28} {r['setup_ws_ns']:11.6f} {r['hold_ws_ns']:11.6f} "
                     f"{r['setup_tns_ns']:12.6f} {r['hold_tns_ns']:11.6f} "
                     f"{r['setup_vios']:5}/{r['hold_vios']:<5}        "
                     f"{r['slew']:5}/{r['cap']:<5}/{r['fanout']:<5}   {r['issues']}")
    report="\n".join(lines)+"\n"
    (BUILD/"criteria.rpt").write_text(report)
    print(report,end="")
    return passed

@contextmanager
def snapshot():
    # Immutable tool input; delete this temporary source copy after the command.
    before=inputs(ROOT)
    with tempfile.TemporaryDirectory(prefix="rv8bit-fe-") as temp:
        design=Path(temp)
        for f in [*names(),SDC,FLIST,CONFIG,Path("syn/ports.tcl"),Path("syn/activity.tcl")]:
            dest=design/f
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/f,dest)
        require(inputs(design)==before,"Snapshot mismatch")
        yield design
        require(inputs(ROOT)==before,"RTL changed while running")
        check()

def main(mode):
    check()
    if mode=="check":
        return
    if mode=="doctor":
        print(ol.prepare()[0],ol.IMAGE)
        return
    require(mode=="run","Unknown operation")
    require(not BUILD.exists(),"Existing FE result. Use make fe/ppa for a clean run.")
    jobs=int(os.environ.get("JOBS","2"))
    require(1<=jobs<=128,"JOBS must be 1..128")
    ol.prepare()
    with snapshot() as design:
        ol.run(design,jobs)
        ol.probe(design)
    # Leave the raw reports available even for valid netlists with timing failures.
    criteria()

if __name__=="__main__":
    try:
        main(sys.argv[1])
    except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as e:
        raise SystemExit(f"FE ERROR: {e}")
