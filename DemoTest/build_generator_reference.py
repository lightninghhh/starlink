import os,tempfile,shutil,subprocess,hashlib,json,difflib
from pathlib import Path
from resolve_reference import resolve_reference
from prepare_reference import prepare_reference

def build_generator_reference():
    root=Path(__file__).resolve().parents[1];ref=root/'Doc/参考文献';work=Path(tempfile.mkdtemp(prefix='starlink_generator_reference_'))
    archives=['C++基准参考源码.zip','Starlink整模式源码基线.zip','内置源C++测试驱动.zip']
    for name in archives:shutil.copytree(prepare_reference(resolve_reference(name)),work,dirs_exist_ok=True)
    env=os.environ.copy();env['PATH']='C:/msys64/ucrt64/bin;'+env.get('PATH','')
    units=['satmisc/satdetect_live.cpp','satmisc/satdetect_systems.cpp','satmisc/satdetect_gen.cpp','satmisc/line_tracker.cpp','satmisc/sat_id.cpp','geo/passes.cpp','geo/doppler_fit.cpp','dsp/dsp_compat.cpp']
    command=['C:/msys64/ucrt64/bin/g++.exe','-std=c++17','-O2','-flto','-D_USE_MATH_DEFINES','-DDECT2_PORTABLE','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(work/'upstream/core/include'),str(work/'main_generator.cpp')]+[str(work/'upstream/core/src'/v) for v in units]
    result=subprocess.run(command+['-o',str(work/'original.exe')],cwd=work,env=env,capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stderr)
    source=work/'upstream/core/src/satmisc/satdetect_gen.cpp';original=source.read_text(encoding='utf-8');text=original.replace('#include <cmath>','#include <cmath>\n#include <fstream>')
    text=text.replace('class SatDetectSynth :', 'size_t traceSymbols=0,tracePositions=0;\nstd::ofstream traceCoefficients("native_coefficients.cf32",std::ios::binary),traceOutput("native_symbols.cf32",std::ios::binary),traceGuards("native_guards.u8",std::ios::binary);\nclass SatDetectSynth :')
    target='            const double re = u_(g_) < 0.5 ? 1 : -1, im = u_(g_) < 0.5 ? 1 : -1;'
    assert target in text;text=text.replace(target,target+'\n            if(traceSymbols<64){cf32 c((float)re,(float)im);traceCoefficients.write((char*)&c,8);}')
    target='        for (auto& v : sym_) v *= sc;';assert target in text;text=text.replace(target,target+'\n        if(traceSymbols<64){traceOutput.write((char*)sym_.data(),sym_.size()*8);traceSymbols++;}')
    target='        if (pos >= frame_ * (302.0 * 1056.0 / 320000.0)) return cf32(0, 0);';assert target in text;text=text.replace(target,'        if(tracePositions++<2000000){unsigned char g=pos>=frame_*(302.0*1056.0/320000.0);traceGuards.write((char*)&g,1);}\n'+target)
    source.write_text(text,encoding='utf-8')
    result=subprocess.run(command+['-o',str(work/'trace.exe')],cwd=work,env=env,capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stderr)
    destination=root/'DemoTest/cpp-reference';shutil.copy2(work/'original.exe',destination/'starlink_generator_test.exe');shutil.copy2(work/'trace.exe',destination/'starlink_generator_trace.exe')
    (root/'DemoTest/内置源验证/内置源中间量插桩.patch').write_text(''.join(difflib.unified_diff(original.splitlines(True),text.splitlines(True),fromfile='original',tofile='observability')),encoding='utf-8')
    record=dict(source_hash_normalization='UTF-8 source text with LF; archive and executable hashes use raw bytes',archives={name:hashlib.sha256(resolve_reference(name).read_bytes()).hexdigest() for name in archives},original_source_sha256=hashlib.sha256(original.encode()).hexdigest(),trace_source_sha256=hashlib.sha256(text.encode()).hexdigest(),executables={name:hashlib.sha256((destination/name).read_bytes()).hexdigest() for name in ['starlink_generator_test.exe','starlink_generator_trace.exe']})
    (root/'DemoTest/generator_reference_build.json').write_text(json.dumps(record,indent=2),encoding='utf-8');print('GENERATOR_REFERENCES_BUILT',flush=True)
    return destination/'starlink_generator_test.exe'

if __name__=='__main__':build_generator_reference()
