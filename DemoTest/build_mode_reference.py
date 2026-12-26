import os,tempfile,shutil,subprocess,hashlib,json
from pathlib import Path
from resolve_reference import resolve_reference
from prepare_reference import prepare_reference

def build_mode_reference():
    root=Path(__file__).resolve().parents[1];ref=root/'Doc/参考文献';work=Path(tempfile.mkdtemp(prefix='starlink_mode_reference_'))
    archives=['C++基准参考源码.zip','Starlink整模式源码基线.zip','模式级C++测试驱动.zip']
    for name in archives:shutil.copytree(prepare_reference(resolve_reference(name)),work,dirs_exist_ok=True)
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    units=['satmisc/satdetect_live.cpp','satmisc/satdetect_systems.cpp','satmisc/line_tracker.cpp','satmisc/sat_id.cpp','geo/passes.cpp','geo/doppler_fit.cpp','dsp/dsp_compat.cpp']
    command=['C:/msys64/ucrt64/bin/g++.exe','-std=c++17','-O2','-flto','-D_USE_MATH_DEFINES','-DDECT2_PORTABLE','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(work/'upstream/core/include'),str(work/'main_mode.cpp')]+[str(work/'upstream/core/src'/v) for v in units]+['-o',str(work/'starlink_mode_test.exe')]
    result=subprocess.run(command,cwd=work,env=env,capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stderr)
    target=root/'DemoTest/cpp-reference/starlink_mode_test.exe';shutil.copy2(work/'starlink_mode_test.exe',target)
    record=dict(archives={name:hashlib.sha256(resolve_reference(name).read_bytes()).hexdigest() for name in archives},executable_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),algorithm_modified=False)
    (root/'DemoTest/mode_reference_build.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print('MODE_REFERENCE_BUILT',flush=True)
    return target

if __name__=='__main__':build_mode_reference()
