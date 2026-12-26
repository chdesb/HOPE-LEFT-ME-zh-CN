"""Recover text, notices and optionally embedded TTFs from a verified user-supplied v1.0 ZIP."""
import argparse
import json
import zipfile
from pathlib import Path
from build import LOCK, DATA, check, digest

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive',type=Path)
    parser.add_argument('output',type=Path)
    parser.add_argument('--reuse-fonts',action='store_true')
    args=parser.parse_args()
    check(args.archive, LOCK['zip'])
    with zipfile.ZipFile(args.archive) as z:
        entries={name:z.read(name) for name in LOCK['inputs']
                 if name.startswith('licenses/') or name.endswith('.md')}
        text=z.read(DATA+'StreamingAssets/Translations/chinese.tra').decode('utf8')
        rows={f'L{i:03}':s for i,s in enumerate(text.split('\r\n'),1)}
        entries['translation.json']=(json.dumps(rows,ensure_ascii=False,indent=2)+'\n').replace('\n','\r\n').encode()
        if args.reuse_fonts:
            from build_resources import Asset, getstr, u32
            from tempfile import TemporaryDirectory
            with TemporaryDirectory() as folder:
                asset=Path(folder)/'fonts.assets'
                asset.write_bytes(z.read(DATA+'hlmzh-fonts.assets'))
                original=Asset(asset)
                try:
                    for oid,name in [(393,'dialogue.ttf'),(396,'Silver-official.ttf'),(68,'ui.ttf')]:
                        obj=original.read(oid,{128})
                        offset=getstr(obj,0)[1]+64
                        entries[name]=obj[offset+4:offset+4+u32(obj,offset)]
                finally:
                    original.f.close()
    args.output.mkdir(parents=True,exist_ok=False)
    for name,data in entries.items():
        if digest(data)!={**LOCK['inputs'],**LOCK['fonts']}[name]:
            raise ValueError(name)
        dest=args.output/name
        dest.parent.mkdir(exist_ok=True)
        dest.write_bytes(data)
    print('Inputs prepared. See BUILD.md for remaining dependencies.')

if __name__=='__main__':
    main()
