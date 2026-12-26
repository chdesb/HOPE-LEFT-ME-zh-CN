from pathlib import Path
import json,sys
from fontTools.ttLib import TTFont,newTable
from fontTools.merge import Merger
from fontTools import subset

inputs,out=map(Path,sys.argv[1:])
recipe=json.loads(Path(__file__).with_name('glyphs.json').read_text(encoding='utf8'))
# Preserve shard order and the release timestamps (Mac epoch).
ttfs=[]
for name,cps in recipe['parts'].items():
 f=Path(__file__).resolve().parent/'ThirdParty/MaruMonica/subsets'/name
 ft=TTFont(f)
 assert set(cps)<=set(ft.getBestCmap())
 opt=subset.Options();opt.layout_features=[];opt.name_IDs=['*'];opt.name_legacy=True;opt.name_languages=['*'];opt.drop_tables+=['GSUB','GPOS','GDEF','DSIG']
 s=subset.Subsetter(options=opt);s.populate(unicodes=cps);s.subset(ft)
 ft.flavor=None;t=out/(f.stem+'.ttf');ft.save(t);ttfs.append(str(t))
m=Merger().merge(ttfs)
m['name']=newTable('name')
for key,value in recipe['names'].items():
 m['name'].setName(value,int(key),3,1,1033)
m.recalcTimestamp=False
m['head'].created=m['head'].modified=3881098337
m.save(out/'dialogue.ttf')
cmap=set(TTFont(out/'dialogue.ttf').getBestCmap())
assert len(cmap)==961 and 0x9521 in cmap and set(range(32,127))<=cmap

ui=TTFont(inputs/'noto-sans-sc.woff2',recalcTimestamp=False)
ui.flavor=None
ui['head'].modified=3881062621
ui.save(out/'ui.ttf')
