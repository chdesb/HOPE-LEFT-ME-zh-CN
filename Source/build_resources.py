"""Staging-only exact Unity v22 resource builder for HLM build 2268470.
Reads only metadata and typed Font/Material/empty font texture objects.
"""
import struct as S, pathlib as P, hashlib, argparse, json
p32=lambda x:S.pack("<I",x)
ptr=lambda f,p:S.pack("<iq",f,p)
u32=lambda b,p:S.unpack_from("<I",b,p)[0]
align=lambda n,a=4:(n+a-1)&-a
digest=lambda b:hashlib.sha256(b).hexdigest()
def pad(b,a=4):return b+b"\0"*(align(len(b),a)-len(b))
def string(s):b=s.encode("utf8");return pad(p32(len(b))+b)
def getstr(b,p):n=u32(b,p);return b[p+4:p+4+n].decode("utf8"),align(p+4+n)
class Asset:
 def __init__(self,path):
  self.path=P.Path(path);self.f=self.path.open("rb");self.h=self.f.read(48);assert S.unpack_from(">I",self.h,8)[0]==22
  ms,fs,self.off=S.unpack_from(">IQQ",self.h,20);assert fs==self.path.stat().st_size
  self.m=self.f.read(ms);m=self.m;p=m.index(0)+6;self.prefix=m[:p];assert m[:p]==b"2020.3.36f1\0\x13\0\0\0\0"
  n=u32(m,p);p+=4;self.types=[]
  for _ in range(n):
   c=S.unpack_from("<i",m,p)[0];q=p+23+16*(c==114);self.types.append((c,m[p:q]));p=q
  n=u32(m,p);p+=4;self.obj={}
  for _ in range(n):
   p=align(p);oid,o,z,i=S.unpack_from("<qqIi",m,p);self.obj[oid]=(self.types[i][0],o,z,i,p);p+=24
  n=u32(m,p);p+=4+n*12;self.extpos=p
  n=u32(m,p);p+=4;self.ext=[]
  for _ in range(n):
   q=m.index(0,p);r=q+21;t=m.index(0,r);self.ext.append((m[r:t].decode("ascii"),m[p:t+1]));p=t+1
  self.tail=m[p:];assert self.tail==b"\0"*5
 def read(self,oid,classes):
  c,o,z,_,_=self.obj[oid];assert c in classes;self.f.seek(self.off+o);b=self.f.read(z);assert len(b)==z;return b
def header(h,m,off,data):
 assert off>=len(m)+48
 out=bytearray(h);S.pack_into(">IQQ",out,20,len(m),off+len(data),off);return bytes(out)+m+b"\0"*(off-len(m)-48)+data
def clonefont(src,oid,ttf):
 b=src.read(oid,{128});name,p=getstr(b,0);assert b[p+4:p+16] in [ptr(0,2),ptr(0,3),ptr(0,5)]
 pos=p+64;n=u32(b,pos);a=pos+4
 assert b[a:a+4]==b"\0\1\0\0" and a+n<=len(b)
 assert ttf[:4]==b"\0\1\0\0"
 # Unity original font payload aligned to 4, trailing serialized metrics unchanged.
 end=align(a+n);assert b[a+n:end]==b"\0"*(end-a-n)
 return b[:pos]+p32(len(ttf))+pad(ttf)+b[end:],name
def resource(b):
 p=4;items=[]
 for i in range(u32(b,0)):
  s,p=getstr(b,p);items.append((s,S.unpack_from("<iq",b,p)));p+=12
 n=u32(b,p);p+=4;deps=[]
 for i in range(n):
  k=S.unpack_from("<iq",b,p);n2=u32(b,p+12);p+=16;v=[S.unpack_from("<iq",b,p+12*j) for j in range(n2)];p+=12*n2;deps.append((k,v))
 assert p==len(b)
 return items,deps
def packresource(items,deps):
 return p32(len(items))+b"".join(string(k)+ptr(*v) for k,v in items)+p32(len(deps))+b"".join(ptr(*k)+p32(len(v))+b"".join(ptr(*x) for x in v) for k,v in deps)
def build(d,dialogue,narration,ui,out,original_ggm):
 src=Asset(d/"sharedassets1.assets");uisrc=Asset(d/"sharedassets0.assets");g=Asset(original_ggm);assert digest(g.path.read_bytes())=="3d8fee6df04f17c51d72fbc75af31c61378c0444900f3fd43fe916c0f6da3b8f"
 assert [x[0] for x in src.ext][2]=="Library/unity default resources"
 assert all(c!=83 for c,_,_,_,_ in g.obj.values())
 objects={}; fonts=[]
 for source,oid,ttf in [(src,393,dialogue),(src,396,narration),(uisrc,68,ui)]:
  if ttf is None:continue
  b,name=clonefont(source,oid,ttf.read_bytes());objects[oid]=(128,b)
  _,p=getstr(b,0);material=S.unpack_from("<iq",b,p+4)[1];tex=S.unpack_from("<iq",b,p+20)[1]
  m=source.read(material,{21});assert m[20:32]==ptr(3,10101) and ptr(0,tex) in m
  objects[material]=(21,m[:20]+ptr(1,10101)+m[32:])
  t=source.read(tex,{28});assert len(t)==120 and getstr(t,0)[0]=="Font Texture";objects[tex]=(28,t)
  fonts.append((oid,material,tex,name))
 cls=sorted({x[0] for x in objects.values()});types=dict(src.types)
 m=src.prefix+p32(len(cls))+b"".join(types[x] for x in cls)+p32(len(objects));data=b""
 for oid,(c,b) in sorted(objects.items()):
  m=pad(m);data=pad(data,8);m+=S.pack("<qqIi",oid,len(data),len(b),cls.index(c));data+=b
 m+=p32(0)+p32(1)+src.ext[2][1]+src.tail
 fontfile=header(src.h,m,4096,data)
 items,deps=resource(g.read(13,{147}));assert len(items)==52 and len(deps)==53
 assert not any(k.startswith("hlmzh/") for k,v in items)
 items_new=items+[("hlmzh/dialogue",(7,393)),("hlmzh/narration",(7,396) if narration else (3,396))]
 if ui:items_new.append(("hlmzh/ui",(7,68)))
 items_new=sorted(items_new,key=lambda item:item[0])
 deps_new=deps+[((7,oid),[(7,material),(7,tex),(2,10101)]) for oid,material,tex,_ in fonts]
 r=packresource(items_new,deps_new);assert resource(r)==(items_new,deps_new)
 g.f.seek(g.off);old=g.f.read();data=pad(old,8);offset=len(data);data+=r
 _,_,_,ti,op=g.obj[13];gm=bytearray(g.m[:g.extpos]);S.pack_into("<qqIi",gm,op,13,offset,len(r),ti)
 gm+=p32(len(g.ext)+1)+b"".join(x[1] for x in g.ext)+b"\0"*21+b"hlmzh-fonts.assets\0"+g.tail
 gfile=header(g.h,gm,g.off,data)
 out.mkdir(exist_ok=True,parents=True);(out/"hlmzh-fonts.assets").write_bytes(fontfile);(out/"globalgamemanagers").write_bytes(gfile)
 ff=Asset(out/"hlmzh-fonts.assets");gg=Asset(out/"globalgamemanagers")
 assert set(ff.obj)==set(objects) and all(ff.read(oid,{c})==b for oid,(c,b) in objects.items())
 assert gg.ext[-1][0]=="hlmzh-fonts.assets" and resource(gg.read(13,{147}))==(items_new,deps_new)
 for oid,(c,*_) in g.obj.items():
  if oid!=13:assert gg.read(oid,{c})==g.read(oid,{c})
 manifest={"targets":{"hlmzh-fonts.assets":{"sha256":digest(fontfile),"objects":fonts},"globalgamemanagers":{"sha256":digest(gfile),"original_sha256":digest(g.path.read_bytes()),"original_objects_unchanged":len(g.obj)-1,"original_container":len(items),"patched_container":len(items_new),"original_dependencies":len(deps),"patched_dependencies":len(deps_new)}},"scope":"staging only; font/material/empty texture assets only"}
 (out/"manifest.json").write_text(json.dumps(manifest,indent=2),encoding="utf8");print(json.dumps(manifest,indent=2))
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("--data",required=True,type=P.Path);a.add_argument("--dialogue-font",required=True,type=P.Path);a.add_argument("--narration-font",type=P.Path);a.add_argument("--ui-font",type=P.Path);a.add_argument("--out",required=True,type=P.Path);a.add_argument("--original-ggm",required=True,type=P.Path);v=a.parse_args();build(v.data,v.dialogue_font,v.narration_font,v.ui_font,v.out,v.original_ggm)



