"""Compare an independent v1.0 reference ZIP to the finished build, after compilation."""
import argparse
import json
from pathlib import Path
from zipfile import ZipFile
from build import LOCK, check, digest

def compare(reference, output):
    check(reference, LOCK['zip'])
    rows=[]
    with ZipFile(reference) as a, ZipFile(output) as b:
        if a.testzip() or b.testzip() or a.namelist()!=b.namelist():
            raise ValueError('CRC, order or inventory mismatch')
        for name in a.namelist():
            first,second=a.read(name),b.read(name)
            if first!=second:
                raise ValueError('Different entry: '+name)
            rows.append(dict(path=name,bytes=len(first),sha256=digest(first),equal=True))
    if reference.read_bytes()!=output.read_bytes():
        raise ValueError('ZIP bytes differ despite entry equivalence')
    return dict(entries=rows,bytes=output.stat().st_size,sha256=digest(output.read_bytes()),equal=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reference',type=Path)
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    if args.reference.samefile(args.output):
        parser.error('Use distinct files')
    print(json.dumps(compare(args.reference,args.output),indent=2))
