# 用法：python3 src/fonts/mksym.py（需要 fonttools、brotli），之後再跑 build.py
# 由 Foxit Symbol（BSD，寬度與 Symbol 相同）產生內嵌字型 SymEmb：用一般 Unicode 編碼，上下高度設成和 TinosEmb 相同
import re,base64,io
from fontTools.cffLib import CFFFontSet
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.recordingPen import RecordingPen
from pathlib import Path
H=Path(__file__).resolve().parent
SRC=H/'FoxitSymbol.pfb'
cff=CFFFontSet(); cff.decompile(open(SRC,'rb'),None); td=cff[0]; cs=td.CharStrings
class G:
    def __init__(s,n): s.c=cs[n]; r=RecordingPen(); s.c.draw(r); s.r=r; s.width=s.c.width
    def draw(s,p): s.r.replay(p)
gs={n:G(n) for n in cs.keys()}
code2name={}; W={}
for l in open(H/'psyr.afm'):
    m=re.match(r'C (-?\d+) ; WX (\d+) ; N (\w+)',l)
    if m and int(m[1])>=0: code2name[int(m[1])]=m[3]; W[m[3]]=int(m[2])
t=open(H.parent/'index.template.html',encoding='utf-8').read()
def table(src): return {int(a,16):b for a,b in re.findall(r'0x([0-9A-F]{2}):"((?:\\.|[^"\\])+)"',src)}
sym=table(re.search(r'"symbol":\{(.*?)\}\s*[,}]?\n|"symbol":\{(.*)',t)[0])
cmap={}; miss=[]
for c,u in sym.items():
    n=code2name.get(c)
    if n in gs and len(u)==1 and ord(u)>0x7F and True: cmap[ord(u)]=n
    elif n not in gs: miss.append((hex(c),u,n))
for extra,n in {0x27E8:'angleleft',0x27E9:'angleright',0x2212:'minus',0x3C6:'phi',0x3D5:'phi1',0x2126:'Omega',0x2206:'Delta',0xB5:'mu'}.items():
    if n in gs: cmap.setdefault(extra,n)
names=['.notdef','space']+sorted(set(cmap.values())-{'space'})
g={}; adv={}; bad=[]
for n in names:
    pen=TTGlyphPen(None)
    if n in gs and n!='space': gs[n].draw(Cu2QuPen(pen,1.0,reverse_direction=True))
    g[n]=pen.glyph(); w=gs[n].width if n in gs else 250
    if n in W and abs(w-W[n])>2: bad.append((n,w,W[n]))
    adv[n]=W.get(n,round(w))
fb=FontBuilder(1000,isTTF=True); fb.setupGlyphOrder(names); cmap[32]='space'; fb.setupCharacterMap(cmap); fb.setupGlyf(g)
fb.setupHorizontalMetrics({n:(adv[n],g[n].xMin if hasattr(g[n],'xMin') else 0) for n in names})
fb.setupHorizontalHeader(ascent=891,descent=-216); fb.setupNameTable({'familyName':'SymEmb','styleName':'Regular'})
fb.setupOS2(sTypoAscender=891,sTypoDescender=-216,sTypoLineGap=0,usWinAscent=891,usWinDescent=216); fb.setupPost()
b=io.BytesIO(); fb.font.flavor='woff2'; fb.save(b)
lic=re.sub(r'(?m)^// ?','',open(H/'LICENSE_FOXIT.txt').read()).replace('*/','* /')
open(H/'fonts3.css','w').write("/* SymEmb: derived from Foxit Symbol (PDFium)\n"+lic+"*/\n@font-face{font-family:'SymEmb';font-style:normal;font-weight:400;font-display:block;unicode-range:U+80-FFFF;src:url(data:font/woff2;base64,%s) format('woff2')}\n"%base64.b64encode(b.getvalue()).decode())
print('字數',len(cmap),'大小',len(b.getvalue()),'缺',miss,'寬度不符',bad)
