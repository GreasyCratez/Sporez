"""Run from Sporez/ with SDK 1.2, Pillow, NumPy and Zig. The normal build uses stock tools/build.py.
Order: parameter contract -> engine probe -> native build (parameter list) -> skin drawn from code (skins/) ->
logo check -> tile -> native + arm32 + arm64 -> host_sim -> preset report -> Trace fixture -> previews -> zip."""
import os,sys,subprocess,shutil,json,wave,math,struct,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
os.chdir(root)
sdk=Path(os.environ.get('MPC_SDK',root.parents[1])).resolve()
hand=Path(os.environ.get('GC_HANDBOOK',sdk/'plugins/GreasyCratez-Handbook'))
py=sys.executable
def run(*args,log=None,env=None):
    print('>',*args,flush=True)
    r=subprocess.run(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,env=env)
    text=r.stdout.decode(errors='replace')
    print(text,flush=True)
    if log:Path('build/'+log).write_text(text,encoding='utf8')
    r.check_returncode()
    return text
def main():
    ext='.exe' if os.name=='nt' else ''
    dll='build/native/sporez.'+('dll' if ext else 'dylib' if sys.platform=='darwin' else 'so')
    sim=sdk/'.sdk-tools'/('host_sim'+ext)
    report=sdk/'.sdk-tools'/('preset_report_check'+ext)
    Path('build').mkdir(exist_ok=True)
    run(py,'tools/panel.py')
    # Optional local driver for environments that supply compiler front end and linker separately.
    driver=os.environ.get('SPOREZ_CC_DRIVER')
    builder=os.environ.get('SPOREZ_BUILD_DRIVER',str(sdk/'tools/build.py'))
    if driver:compiler=[py,driver]
    else:
        sys.path.insert(0,str(sdk/'tools'))
        from build import find_zig
        compiler=find_zig()+['c++']
    probe=root/'build'/('probe'+ext)
    run(*compiler,'-std=c++17','-O2','-I'+str(sdk/'framework'),'-o',probe,'tests/probe.cpp')
    run(probe,log='probe.log')
    shutil.rmtree('skins',ignore_errors=True)
    run(py,builder,root,'--target','native',log='native.log')
    run(py,'tools/make_skin.py','build/params.json','skins','--preview','docs/skin-preview',log='skin.log')
    if (hand/'tools/logo_check.py').exists():run(py,hand/'tools/logo_check.py',root)
    run(py,sdk/'tools/make_tile.py',root,'--background','build/tile_art.png','--dim','0.05','--blur','0','--preview','build/grid.png')
    run(py,builder,root,log='sdk.log')
    run(sim,dll,'test','--wav','build/test.wav',log='host.log')
    if report.exists():run(report,dll,log='preset.log')
    else: print('Preset reporting checker unavailable. Run before release.')
    fixture=root/'build/fixture/Content'
    fixture.mkdir(exist_ok=True,parents=True)
    with wave.open(str(fixture/'Reference.wav'),'wb') as f:
        f.setparams((1,2,44100,0,'NONE',''))
        f.writeframes(b''.join(struct.pack('<h',int(20000*math.exp(-i/14000)*math.sin(i*math.tau*220/44100))) for i in range(22050)))
    dump=run(sim,dll,'dump',env=dict(os.environ,MPC_PLUGIN_FOLDER=str(fixture.parent)),log='trace.json')
    assert 'Trace WAV' in dump,'optional program did not appear'
    run(py,sdk/'tools/preview_ui.py',root,log='preview.log')
    dest=root/'docs/skin-preview/sdk';dest.mkdir(exist_ok=True,parents=True)   # the SDK's own render of the skin files
    for path in Path('build/preview').glob('TUI*.png'):shutil.copy(path,dest)
    run(py,sdk/'tools/package.py',root)
    with zipfile.ZipFile('dist/sporez-'+json.loads(Path('plugin.json').read_text())['version']+'-mpc.zip') as z:
        assert z.testzip() is None
        for arch in ('arm32','arm64'):
            assert any(n.endswith('VST/sporez-'+arch+'.so') for n in z.namelist())
        assert not any(n.lower().endswith('.wav') for n in z.namelist())
    print("Sporez standalone build and tests complete")
if __name__=='__main__':main()
