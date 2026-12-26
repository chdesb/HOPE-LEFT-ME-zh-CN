"""Offline Windows rebuild of HOPE LEFT ME zh-CN v1.0. Only the new output directory is writable."""
import argparse, hashlib, json, os, shutil, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOCK = json.loads((ROOT / 'v1.json').read_text(encoding='utf8'))
ARCHIVE = 'HOPE-LEFT-ME-zh-CN-v1.0.zip'
DATA = 'Hope Left Me_Data/'
RUNTIME = 'HLMZh.Runtime.dll'
ASSEMBLY = 'Assembly-CSharp.dll'

def digest(data):
    return hashlib.sha256(data).hexdigest()

def check(path, expected):
    actual = digest(path.read_bytes())
    if actual != expected:
        raise ValueError(f'{path.name}: {actual} != {expected}')

def verify(folder, files):
    for name, expected in files.items():
        check(folder / name, expected)

def package(inputs, stage, out):
    files = {}
    for name in LOCK['entries']:
        if name.startswith(DATA):
            files[name] = (stage / name[len(DATA):]).read_bytes()
        elif name == 'SHA256.txt':
            files[name] = ''.join(f'{digest(b)}  {n}\n' for n,b in files.items()
                                  if n.startswith(DATA)).rstrip('\n').encode()
        elif name == 'README-zh-CN.txt':
            intro = ('HOPE LEFT ME 简体中文汉化 v1.0\n本汉化全部翻译与审校均由 AI 完成。\n'
                     '请用记事本打开随附的 .md 文件。版权与联系删除见 COPYRIGHT.md，字体署名见 CREDITS.md。\n\n')
            files[name] = (intro + files['INSTALL.md'].decode()).replace('\n','\r\n').encode('utf-8-sig')
        else:
            files[name] = (inputs / name).read_bytes()
        if digest(files[name]) != LOCK['entries'][name]:
            raise ValueError(f'{name}: {digest(files[name])}')
    dest = out / ARCHIVE
    with zipfile.ZipFile(dest, 'x') as z:
        for name, data in files.items():
            item = zipfile.ZipInfo(name, (2026,12,26,0,0,0))
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            z.writestr(item, data, zipfile.ZIP_DEFLATED, compresslevel=9)
    with zipfile.ZipFile(dest) as z:
        if z.testzip() is not None or z.namelist() != list(files):
            raise ValueError('ZIP integrity')
    check(dest, LOCK['zip'])
    print('PASS',len(files),'entries',LOCK['zip'])

def main():
    if not __debug__:
        raise RuntimeError('Use Python without -O or PYTHONOPTIMIZE')
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('data','inputs','out'):
        parser.add_argument('--'+name, required=True, type=Path)
    parser.add_argument('--reuse-fonts', action='store_true', help='Use three verified TTF inputs; skip WOFF2 rebuild')
    args = parser.parse_args()
    game, inputs, out = (x.resolve() for x in (args.data,args.inputs,args.out))
    if any(out.is_relative_to(x) for x in (game,inputs,ROOT)):
        raise ValueError('Choose a separate, non-existing build folder')
    verify(game, LOCK['game'])
    required = LOCK['inputs']
    if args.reuse_fonts:
        required = {k:v for k,v in required.items() if not k.endswith('.woff2')}
        required.update(LOCK['fonts'])
    else:
        parts = json.loads((ROOT/'glyphs.json').read_text(encoding='utf8'))['parts']
        if len(parts) != 11:
            raise ValueError('Expected 11 Maru shards')
        verify(ROOT/'ThirdParty/MaruMonica/subsets', {k:required[k] for k in parts})
        required = {k:v for k,v in required.items() if k not in parts}
    verify(inputs, required)
    cecil = inputs / 'mono.cecil.0.11.6.nupkg'
    csc = Path(os.environ['ProgramFiles']) / 'dotnet/sdk/10.0.302/Roslyn/bincore/csc.dll'
    if not csc.is_file():
        raise FileNotFoundError(csc)
    out.mkdir(parents=True, exist_ok=False)
    stage = out / 'files'
    managed = stage / 'Managed'
    managed.mkdir(parents=True)
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT='1', DOTNET_NOLOGO='1',
               DOTNET_CLI_HOME=str(out/'home'), NUGET_PACKAGES=str(out/'packages'),
               DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE='true')
    def run(*cmd):
        subprocess.run(cmd, cwd=out, env=env, check=True)
    def script(name,*args):
        run(sys.executable,'-B',ROOT/name,*args)

    script('export.py','--mapping',ROOT/'markup.json','--translation',inputs/'translation.json',
           '--out',stage/'StreamingAssets/Translations/chinese.tra')
    script('draw.py',out)
    verify(out,LOCK['art'])
    refs = ['/r:'+str(game/'Managed'/f) for f in LOCK['refs']]
    art = [f'/resource:{out / n},HLMZh.LanguageLabel.{i}.png'
           for i,n in enumerate(sorted(LOCK['art']))]
    run('dotnet',csc,'/nologo','/target:library','/nostdlib+','/optimize+','/deterministic+',
        '/out:'+str(managed/RUNTIME),*refs,*art,ROOT/'Runtime.cs')
    check(managed/RUNTIME,LOCK['entries'][DATA+'Managed/'+RUNTIME])

    (out/'PatchTool').mkdir()
    for name in ('PatchTool.csproj','Program.cs'):
        shutil.copyfile(ROOT/'PatchTool'/name,out/'PatchTool'/name)
    (out/'global.json').write_text('{"sdk":{"version":"10.0.302","rollForward":"disable"}}')
    feed = out/'feed'
    feed.mkdir()
    shutil.copyfile(cecil, feed/cecil.name)
    (out/'NuGet.Config').write_text('<configuration><packageSources><clear/>'
        '<add key="offline" value="./feed"/></packageSources></configuration>')
    run('dotnet','build','PatchTool','-c','Release','-p:NuGetAudit=false',
        '-p:UseSharedCompilation=false','--configfile',out/'NuGet.Config')
    run('dotnet',out/'PatchTool/bin/Release/net10.0/PatchTool.dll',
        game/'Managed'/ASSEMBLY,managed/RUNTIME,managed/ASSEMBLY)
    check(managed/ASSEMBLY,LOCK['entries'][DATA+'Managed/'+ASSEMBLY])
    if args.reuse_fonts:
        print('Using verified TTFs. Font subsetting was NOT tested in this run.')
        for name in LOCK['fonts']:
            shutil.copyfile(inputs/name,out/name)
    else:
        script('fonts.py',inputs,out)
    verify(out,LOCK['fonts'])
    script('build_resources.py','--data',game,'--dialogue-font',out/'dialogue.ttf',
           '--narration-font',inputs/'Silver-official.ttf','--ui-font',out/'ui.ttf',
           '--original-ggm',game/'globalgamemanagers','--out',stage)
    (stage/'manifest.json').rename(out/'resource-report.json')
    package(inputs,stage,out)

if __name__ == '__main__':
    main()
