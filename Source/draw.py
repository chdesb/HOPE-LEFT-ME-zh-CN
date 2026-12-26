from pathlib import Path
import random,hashlib,json
import sys,math
P=Path(sys.argv[1])
# Original hand-drawn 4-character paths on a small grid; no source game imagery.
# Each entry: independent handwritten glyph stroke, width in native texture pixels.
glyphs=[
 # 简
 [
 ([(5,3),(4,6),(1,11)],1), ([(4,7),(12,7)],1), ([(7,7),(9,11)],1),
 ([(16,2),(14,6),(12,10)],1), ([(15,6),(24,5)],1), ([(18,6),(20,10)],1),
 ([(3,14),(3,22),(2,29)],1), ([(5,11),(8,13)],1),
 ([(10,12),(18,12),(23,11),(24,19),(23,29),(20,30)],1),
 ([(9,16),(9,25)],1), ([(10,16),(18,15),(18,25),(9,25)],1),
 ([(9,20),(18,19)],1)
 ],
 # 体
 [
 ([(8,3),(6,7),(3,11),(1,13)],1), ([(6,10),(5,19),(5,29)],1),
 ([(10,10),(17,10),(25,9)],1), ([(17,3),(17,16),(16,29)],1),
 ([(17,11),(14,17),(11,22),(8,25)],1), ([(18,13),(20,18),(23,23),(26,25)],1),
 ([(11,23),(16,23),(22,22)],1)
 ],
 # 中
 [
 ([(2,9),(3,15),(3,23)],1),
 ([(3,10),(15,9),(24,10),(23,22)],1),
 ([(3,21),(13,22),(23,21)],1),
 ([(13,2),(13,11),(12,21),(12,30)],1)
 ],
 # 文
 [
 ([(11,2),(13,5),(14,7)],1), ([(1,10),(10,9),(18,10),(25,9)],1),
 ([(18,10),(17,15),(14,20),(9,25),(2,29)],1),
 ([(7,11),(9,15),(14,20),(19,24),(26,29)],1)
 ]
]
# Pure standard-library RGBA PNG writer and integer pixel drawing.
import zlib,struct
def line_points(a,b):
 x,y=a;tx,ty=b;dx=abs(tx-x);dy=-abs(ty-y);sx=1 if x<tx else -1;sy=1 if y<ty else -1;e=dx+dy
 while True:
  yield x,y
  if x==tx and y==ty:break
  e2=2*e
  if e2>=dy:e+=dy;x+=sx
  if e2<=dx:e+=dx;y+=sy
def png(path,w,h,rows):
 def chunk(tag,d):return struct.pack(">I",len(d))+tag+d+struct.pack(">I",zlib.crc32(tag+d)&0xffffffff)
 raw=b"".join(b"\0"+bytes(row) for row in rows)
 b=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,6,0,0,0))+chunk(b"IDAT",zlib.compress(raw,9))+chunk(b"IEND",b"")
 path.write_bytes(b)
w,h=124,34
manifest=[]
# Each glyph is slightly variable in scale and baseline, with spacing left by brush.
# The artwork is 104-107 source pixels wide and 27-29 pixels high.
for frame in range(4):
    rng=random.Random(7381+frame*317)
    alpha=[[0]*w for _ in range(h)]
    def ink(x,y):
        if 0<=x<w and 0<=y<h: alpha[y][x]=255
    for gid,(g,x) in enumerate(zip(glyphs,[10,36,63,90])):
        gx=rng.choice([-1,0,0,1]); gy=rng.choice([-1,0,0,1])
        for k,(pts,sw) in enumerate(g):
            dx,dy=rng.choice([-1,0,0,0,0,0,1]),rng.choice([-1,0,0,0,0,0,1])
            path=[]
            for j,(a,b) in enumerate(pts):
                ex,ey=(rng.choice([-1,0,0,0,0,1]),rng.choice([-1,0,0,0,0,1])) if gid!=0 and j in (0,len(pts)-1) else (0,0)
                path.append((round(a*.83)+x+gx+dx+ex,round(b*.90)+2+gy+dy+ey))
            # More continuous double-pixel brush widths, thinner ends and joins.
            for a,b in zip(path,path[1:]):
                horizontal=abs(b[0]-a[0])>=abs(b[1]-a[1])
                points=list(line_points(a,b))
                side=1 if (k+gid)%3 else -1
                for i,(xx,yy) in enumerate(points):
                    ink(xx,yy)
                    thick=(k+gid)%5!=2 and not (gid==0 and k in (0,2,3,5,7,9,11))
                    if thick and (len(points)<5 or 0<i<len(points)-1) and (i+k+frame)%7!=0:
                        ink(xx+(0 if horizontal else side),yy+(side if horizontal else 0))
                    # Uneven brush texture but no detached pixels.
                    if thick and (i+2*k+frame)%17==0 and 1<i<len(points)-2:
                        ink(xx+(0 if horizontal else -side),yy+(-side if horizontal else 0))
    # Preserve all white pixels; original source is binary and bilinear filtering creates grey.
    pixels=[[v for a in row for v in (255,255,255,a)] for row in alpha]
    p=P/f'language-label-{frame}.png';png(p,w,h,pixels)
