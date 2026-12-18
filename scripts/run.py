"""One run per worktree; no archived runs or cross-branch data."""
import fcntl
import hashlib
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
if __package__:
    from . import fe
else:
    import fe
from tools import ol

ROOT=fe.ROOT
BUILD=ROOT/"build"

def git(*args):
    p=subprocess.run(["git",*args],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    return p.stdout.strip() if p.returncode==0 else ""

def fingerprint():
    paths=[ROOT/"Makefile"]
    for directory in ("rtl","dv","sva","formal","flist","constraints","openlane","scripts","syn","tools","spec"):
        paths.extend(p for p in (ROOT/directory).rglob("*") if p.is_file()
                     and not {"__pycache__","runs"}.intersection(p.relative_to(ROOT/directory).parts)
                     and p.suffix not in (".pyc",))
    return hashlib.sha256(b"".join(str(p.relative_to(ROOT)).encode()+b"\0"+
                          ol.sha(p).encode()+b"\n" for p in sorted(paths))).hexdigest()

def identity():
    return (git("symbolic-ref","--short","HEAD") or "(detached/no git)",
            git("rev-parse","HEAD") or "(source ZIP)",fingerprint())

def clean():
    if git("ls-files","--","build","openlane/runs"):
        raise ValueError("Generated output contains tracked files; review git status first")
    if (BUILD/"pd").exists():
        raise ValueError("Previous backend output in build/pd awaits review; refusing to delete it")
    if BUILD.is_symlink():
        raise ValueError("Unexpected build symlink; inspect before cleaning")
    legacy=BUILD/"pdk"/ol.PDK
    if legacy.exists():
        ol.migrate_legacy()
    pdk_env=os.getenv("SKY130_PDK_ROOT")
    if pdk_env and Path(pdk_env).expanduser().resolve().is_relative_to(BUILD.resolve()):
        old=Path(pdk_env).expanduser().resolve()
        if old==legacy.resolve() and ol.cache_root().is_dir():
            os.environ["SKY130_PDK_ROOT"]=str(ol.cache_root())
        else:
            raise ValueError("Move external PDK outside build/ before cleaning")
    for p in (BUILD,ROOT/"openlane/runs"):
        if p.is_symlink():
            raise ValueError(f"Unexpected output symlink: {p}")
        if p.exists():
            if os.path.ismount(p):
                raise ValueError(f"Refuse to remove mounted output: {p}")
            for parent, dirs, files in os.walk(p, followlinks=False):
                for name in dirs:
                    child=Path(parent)/name
                    if os.path.ismount(child):
                        raise ValueError(f"Refuse to remove mounted output: {child}")
            shutil.rmtree(p)
    print("CLEAN: build/ removed; PDK and Docker image retained.")

def main(mode, version=None):
    # Per-worktree advisory lock; no extra result directories or history.
    key=hashlib.sha256(str(ROOT).encode()).hexdigest()[:24]
    lockdir=Path(tempfile.gettempdir())/f"rv8bit-{os.getuid()}"
    lockdir.mkdir(mode=0o700,exist_ok=True)
    with (lockdir/f"{key}.lock").open("a") as lock:
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Another run/clean is active in this worktree.")
        if mode=="clean":
            clean()
            return
        if mode not in ("test","fe","ppa","wave","coverage","lec","verify-fe","release"):
            raise ValueError("Unknown run mode")
        if mode=="release":
            import release
            release.preflight(version)
        clean()
        BUILD.mkdir()
        initial=identity()
        runlog=BUILD/"run.log"
        def say(msg):
            print(msg,flush=True)
            with runlog.open("a") as f:
                f.write(msg+"\n")
        def now():
            return datetime.now(timezone.utc).isoformat()
        def same():
            if identity()!=initial:
                raise ValueError("Source or Git branch changed during run. Re-run make "+mode)
        def phase(name,argv,log,append=False,env=None):
            same()
            say(f"[{name}] RUNNING — {log.relative_to(ROOT)}")
            log.parent.mkdir(parents=True,exist_ok=True)
            with log.open("a" if append else "w") as f:
                f.write("$ "+shlex.join(map(str,argv))+"\n"); f.flush()
                subprocess.run(argv,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,env=env)
            same()
            say(f"[{name}] DONE")
        say(f"RV8bit | {mode} | {now()}")
        say(f"Branch: {initial[0]}\nCommit: {initial[1]}\nSource SHA256: {initial[2]}")
        say(f"Dirty: {bool(git('status','--porcelain'))}\nPolicy SHA256: {ol.sha(ROOT/'spec/release_policy.json')}")
        say(f"Profile: 10 ns, SKY130 HD, AREA 0, FE12\nImage: {ol.IMAGE}\nPDK: {ol.PDK}")
        say("STATUS: RUNNING")
        dv=BUILD/"dv"
        try:
            phase("LOCK",[sys.executable,"scripts/fe.py","check"],BUILD/"check.log")
            phase("SCRIPT_TESTS",[sys.executable,"-m","unittest","discover","-s","syn","-p","test_*.py"],BUILD/"check.log",True)
            if mode in ("test","ppa","wave","verify-fe","coverage","release"):
                phase("LINT",["verilator","--lint-only","-Wall","--top-module","riscv_mini","-f","flist/rtl_synth.f"],dv/"lint.log")
                phase("COMPILE",["bash","scripts/compile_dv.sh"],dv/"compile.log",
                      env={**os.environ,"RV8_COVERAGE":"1"} if mode=="coverage" else None)
                if mode=="wave":
                    phase("WAVE",[dv/"obj/Vtb","smoke","random","42",dv/"wave"],dv/"wave.log",
                          env={**os.environ,"WAVES":"1"})
                elif mode!="coverage":
                    for name,tb,files in [
                        ("alu","alu_tb",["rtl/alu.sv","dv/tests/alu_tb.sv"]),
                        ("memory","registered_mem_tb",["-f","flist/rtl_synth.f","dv/models/registered_mem_tb.sv"])]:
                        exe=dv/f"{name}.vvp"; log=dv/f"{name}.log"
                        phase(name.upper()+"_COMPILE",["iverilog","-g2012","-s",tb,"-o",exe,*files],log)
                        phase(name.upper(),["vvp",exe],log,True)
                    phase("DV",[sys.executable,"scripts/regress.py"],dv/"regress.log")
                    phase("FORMAL",["bash","scripts/formal.sh"],BUILD/"formal/runner.log")
            if mode in ("fe","ppa","lec","verify-fe","release"):
                phase("FE12",[sys.executable,"scripts/fe.py","run"],BUILD/"fe.log")
                status=(fe.BUILD/"criteria.rpt").read_text().splitlines()[0]
                if status not in ("FE12 criteria: PASS","FE12 criteria: FAIL"):
                    raise ValueError("Missing FE12 criteria status")
                passed=status.endswith(": PASS")
                say("FE12 timing/electrical: "+("PASS" if passed else "FAIL"))
                if mode in ("ppa","verify-fe","release"):
                    # Report power for a valid mapped netlist even if timing missed.
                    phase("POWER",[sys.executable,"scripts/activity.py"],BUILD/"power.log")
                if not passed:
                    raise ValueError("FE12 timing/electrical criteria failed; inspect build/fe/criteria.rpt")
            if mode in ("verify-fe","release"):
                phase("STA_AUDIT",[sys.executable,"scripts/sta_audit.py"],BUILD/"sta_audit.log")
            if mode in ("coverage","verify-fe","release"):
                if mode in ("verify-fe","release"):
                    phase("COV_COMPILE",["bash","scripts/compile_dv.sh"],BUILD/"coverage/compile.log",
                          env={**os.environ,"RV8_COVERAGE":"1"})
                phase("COV_DV",[sys.executable,"scripts/regress.py"],BUILD/"coverage/regress.log",
                      env={**os.environ,"RV8_COVERAGE":"1","RV8_CASE_DIR":"build/coverage/cases",
                           "RV8_DV_EXE":"build/coverage/obj/Vtb"})
                phase("COVERAGE",[sys.executable,"scripts/coverage.py"],BUILD/"coverage/runner.log")
            if mode in ("lec","verify-fe","release"):
                phase("LEC",[sys.executable,"scripts/lec.py"],BUILD/"lec/runner.log")
            if mode in ("verify-fe","release"):
                phase("ACCEPTANCE",[sys.executable,"scripts/acceptance.py"],BUILD/"acceptance.log")
            if mode=="release":
                same()
                say("RELEASE manifest SHA256: "+release.publish(version, same))
            same()
            if mode=="lec":
                raise ValueError("LEC full proof incomplete; inspect build/lec/summary.rpt")
            if mode=="release":
                say(f"STATUS: FE_RELEASE_ACCEPTED — READY_FOR_PD | {now()}")
            else:
                say(f"STATUS: PASS ({mode}) | {now()}")
        except (ValueError, OSError, KeyError, subprocess.CalledProcessError, KeyboardInterrupt) as e:
            report=BUILD/"acceptance.rpt"
            blocked=(mode in ("lec","verify-fe","release") and
                     ((report.is_file() and report.read_text().startswith("FE acceptance: BLOCKED"))
                      or (mode=="lec" and (BUILD/"lec/summary.rpt").is_file())))
            say(f"STATUS: {'BLOCKED' if blocked else 'FAIL'} ({mode}) | {now()} | {e}")
            raise SystemExit(1) from e

if __name__=="__main__":
    try:
        main(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None)
    except (ValueError,OSError,KeyError) as e:
        raise SystemExit(str(e))
