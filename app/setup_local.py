"""Install only this app's private runtime, checking the digest before use."""
import json, hashlib, shutil, subprocess, os, zipfile, sys, importlib, importlib.util, traceback
from pathlib import Path
APP=Path(__file__).resolve().parent
ROOT=APP.parent
R=ROOT/'runtime'
PKG=R/'packages'
MARK=R/'packages-v3.txt'
MODEL=dict(file='speech.onnx',sha='0c84da19d6ac1400252beac5cb9f0359c6c8145d094500b11eabfb9011ffbd0c',
 url='https://huggingface.co/spaces/13fragments/xls-r-300m-forced-aligner-demo/resolve/03d22bfb7bc5d22697003c4320c7281b2cb045a0/model/onnx/model_quantized.onnx')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def obtain(item):
    p=R/item['file']
    if p.exists() and digest(p)==item['sha']:return p
    part=p.with_suffix(p.suffix+'.part')
    print('Downloading',p.name,flush=True)
    cmd=['curl.exe','--location','--fail','--retry','3','--connect-timeout','40','--output',str(part),item['url']]
    subprocess.run(cmd,check=True)
    if digest(part)!=item['sha']:raise ValueError('File verification failed for '+p.name)
    part.replace(p);return p
REQUIRED=('numpy','onnxruntime','PIL','imageio_ffmpeg','packaging','flatbuffers','google.protobuf')
def refresh():
    # Embedded Python searches this path at startup, before it is created.
    # A missing path is cached as None and remains invisible until invalidated.
    if str(PKG) not in sys.path:sys.path.insert(0,str(PKG))
    sys.path_importer_cache.pop(str(PKG),None)
    importlib.invalidate_caches()

def missing():
    refresh()
    absent=[]
    for name in REQUIRED:
        try:spec=importlib.util.find_spec(name)
        except ModuleNotFoundError:spec=None
        if spec is None or not spec.origin or not Path(spec.origin).is_relative_to(PKG):
            absent.append(name)
    return absent

def prepare():
    R.mkdir(exist_ok=True)
    PKG.mkdir(exist_ok=True)
    spec=APP/'packages.json'
    need=not MARK.exists() or MARK.read_text()!=digest(spec) or bool(missing())
    if need:
        if shutil.disk_usage(R).free<1250*1024**2:raise ValueError('Free at least 1.3 GB for setup plus space for videos.')
        print('Checking and setting up video and speech libraries...',flush=True)
        for item in json.loads(spec.read_text()):
            wheel=obtain(item)
            with zipfile.ZipFile(wheel) as data:data.extractall(PKG)
    absent=missing()
    if absent:raise ModuleNotFoundError('Missing in runtime/packages after extraction: '+', '.join(absent))
    if need:
        import numpy,onnxruntime,imageio_ffmpeg
        from PIL import ImageFont
        imageio_ffmpeg.get_ffmpeg_exe()
        print('Python packages ready. NumPy',numpy.__version__,flush=True)
        MARK.write_text(digest(spec))
        for item in json.loads(spec.read_text()):(R/item['file']).unlink(missing_ok=True)
    if not (R/MODEL['file']).exists():
        print('Speech model, about 358 MB. This download is only needed once.',flush=True)
    obtain(MODEL)
if __name__=='__main__':
    try:prepare()
    except Exception as e:
        print('Setup could not finish.',e)
        if isinstance(e,ModuleNotFoundError):
            print('A package is missing from the private Python folder. Do not install it system-wide.')
            MARK.unlink(missing_ok=True)
        elif isinstance(e,ImportError) and 'DLL load failed' in str(e):
            print('A native DLL could not load. Check the Microsoft Visual C++ x64 runtime.')
        elif isinstance(e,subprocess.CalledProcessError):
            print('The download stopped. Reopen Start.cmd in this folder to retry.')
        try:
            (R/'setup-error.txt').write_text(traceback.format_exc(), encoding='utf8')
            print('Details saved in runtime/setup-error.txt.')
        except OSError:pass
        sys.exit(1)
