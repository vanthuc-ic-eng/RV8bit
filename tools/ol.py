"""Launch the pinned linux/amd64 image. Only mount a disposable design snapshot."""
import hashlib, json, os, shutil, subprocess
from pathlib import Path
PDK = '0fe599b2afb6708d281543108caf8310912f54af'
SCL = 'sky130_fd_sc_hd'
IMAGE = 'ghcr.io/efabless/openlane2@sha256:1c85892f7e745780c4c6bf634205f53761e34e1eab124b057889975cc5908000'
IMAGE_ID = '4af990095a902dab922d66d8fbc69e4b7f46cd243bb9f745ef480c4f27060f6e'
CORNERS = {
    'tt_025C_1v80':'8e78e14442062dba34d414fca6490b2f6b96038d4510d1438ca44fee31487135',
    'ss_100C_1v60':'9b24f0db3967ac67b4cae1f74bb480fd47922d18d0ed577e3c121739b412c361',
    'ff_n40C_1v95':'fb61d91c55a7f85b1989e8149d040b13ba5e7f5478f5bf0c3c16c5da30720139'}
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"

def cache_root():
    return (Path(os.getenv("XDG_CACHE_HOME") or "~/.cache").expanduser()
            / "rv8bit" / "pdk" / PDK).resolve()

def validate_pdk(root):
    p = root / 'sky130A'
    meta = p/'.config/nodeinfo.json'
    if meta.is_file():
        revision = json.loads(meta.read_text())['commit']['open_pdks']
    elif (p/'SOURCES').exists():
        revision = dict(x.split()[:2] for x in (p/'SOURCES').read_text().splitlines()
                        if x.startswith('open_pdks ')).get('open_pdks')
    else:
        raise ValueError(f'Missing PDK at {p}. See README.md, set SKY130_PDK_ROOT.')
    if revision != PDK:
        raise ValueError('Wrong open_pdks revision')
    if not (p/'libs.ref/sky130_fd_io/lef/sky130_ef_io.lef').exists():
        raise ValueError('Missing SKY130 IO library in PDK')
    for c,h in CORNERS.items():
        if sha(p/'libs.ref'/SCL/'lib'/f'{SCL}__{c}.lib')!=h:
            raise ValueError('Liberty hash mismatch: '+c)
    return root

def migrate_legacy():
    """One-time migration; make clean must never need to fetch the PDK again."""
    if BUILD.is_symlink():
        raise ValueError("Unexpected build symlink")
    legacy = BUILD / "pdk" / PDK
    if not legacy.is_dir():
        return
    dest = cache_root()
    if dest.is_relative_to(BUILD.resolve()):
        raise ValueError("PDK cache must be outside build/")
    validate_pdk(legacy)
    if dest.exists():
        validate_pdk(dest)
        print(f"PDK already cached: {dest}")
    else:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(legacy), str(dest))
        print(f"Moved PDK to {dest}")
    if os.getenv("SKY130_PDK_ROOT") and Path(os.environ["SKY130_PDK_ROOT"]).expanduser().resolve() == legacy.resolve():
        os.environ["SKY130_PDK_ROOT"] = str(dest)

def prepare():
    fallback = Path(f"~/.volare/volare/sky130/versions/{PDK}").expanduser()
    root = Path(os.getenv("SKY130_PDK_ROOT") or
                (cache_root() if cache_root().is_dir() else fallback)).expanduser().resolve()
    legacy = BUILD / "pdk" / PDK
    if root == legacy.resolve() and not root.exists() and cache_root().is_dir():
        root = cache_root()
    if root.is_relative_to(BUILD.resolve()):
        raise ValueError("PDK must be outside build/. Run make setup-fe to migrate.")
    validate_pdk(root)
    if os.getenv('OL_BUNDLE'):
        bundle = Path(os.environ['OL_BUNDLE']).resolve()
        cfg = bundle/'layers'/IMAGE_ID
        if not shutil.which('bwrap') or sha(cfg)!=IMAGE_ID or not (bundle/'image/nix/store').is_dir():
            raise ValueError('Invalid local image bundle')
        return root, bundle
    if not shutil.which('docker'):
        raise ValueError('Docker missing. See README.md')
    image = json.loads(subprocess.check_output(
        ['docker', 'image', 'inspect', '--format', '{{json .}}', IMAGE], text=True))
    validate_image(image)
    return root, None

def validate_image(image):
    # Docker's classic image store returns the config ID; its containerd
    # image store can return the pinned manifest ID. Both are fixed here.
    if image.get("Id") not in ("sha256:"+IMAGE_ID, IMAGE.split("@",1)[1]):
        raise ValueError("Different image ID")
    if image.get("Architecture") != "amd64" or image.get("Os") != "linux":
        raise ValueError("Expected linux/amd64 image")
    if IMAGE not in (image.get("RepoDigests") or ()):
        raise ValueError("Pinned repository manifest digest not present")

def command(design, executable, runs=BUILD):
    root,bundle = prepare()
    design = design.resolve()
    runs = Path(runs).resolve()
    mounts = [(design,'/work',True),(runs,'/work/openlane/runs',False),(root,'/sky-pdk',True)]
    if bundle:
        cmd=['bwrap','--die-with-parent','--ro-bind',str(bundle/'image'),'/',
             '--proc','/proc','--dev','/dev','--tmpfs','/tmp','--clearenv']
        for setting in json.loads((bundle/'layers'/IMAGE_ID).read_text())['config']['Env']:
            cmd+=['--setenv',*setting.split('=',1)]
        for host,guest,ro in mounts:
            cmd+=['--ro-bind' if ro else '--bind',str(host),guest]
        cmd+=['--chdir','/work','--setenv','HOME','/tmp','--',executable]
    else:
        cmd=['docker','run','--rm','--pull=never','--network=none','--platform=linux/amd64',
             '--user',f'{os.getuid()}:{os.getgid()}','-e','HOME=/tmp']
        for host,guest,ro in mounts:
            cmd+=['--mount',f'type=bind,src={host},dst={guest}'+(',readonly' if ro else '')]
        cmd+=['-w','/work','--entrypoint',executable,IMAGE]
    return cmd

def run(design, jobs):
    (design/'openlane/runs').mkdir(exist_ok=False)
    cmd=command(design,'openlane')
    cmd+=['--condensed','--manual-pdk','--pdk-root','/sky-pdk','--pdk','sky130A',
          '--scl',SCL,'--flow','Classic','--run-tag','fe','-j',str(jobs),
          '--to','OpenROAD.STAPrePNR','openlane/config.json']
    logfile = BUILD/'openlane.log'
    with logfile.open('w') as log:
        rc=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT).returncode
    if (BUILD/'fe').is_dir():
        logfile = logfile.rename(BUILD/'fe'/'openlane.log')
    if rc:
        raise ValueError(f'OpenLane failed ({rc}). Inspect {logfile}')

def probe(design):
    ports=BUILD/'fe'/'ports'
    ports.mkdir(exist_ok=False)
    for corner in CORNERS:
        init=ports/f'query-{corner}.tcl'
        init.write_text(f'set argv {{{corner}}}\nsource syn/ports.tcl\n')
        cmd=command(design,'sta')+['-no_init','-exit','openlane/runs/fe/ports/'+init.name]
        with (ports/(corner+'.log')).open('w') as f:
            subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
        init.unlink()
