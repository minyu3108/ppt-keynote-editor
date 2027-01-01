# 產生 fonts4.css：字形用授權自由的替代字型（OFL），每個字的寬度改成和 Windows 真字型一樣，沒有真字型的手機、平板換行位置才會和 PowerPoint 一致。
# font-widths.json 只有字寬和字距調整的數字（千分之一 em），鍵是「新名稱|粗細|樣式|來源字型|來源粗細」。用法：python3 mkwidth.py，之後再跑 build.py
import re,base64,io,json
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.transformPen import TransformPen
H=Path(__file__).resolve().parent; css=''.join((H/f).read_text('utf-8') for f in('fonts.css','fonts2.css')); src={}
for m in re.finditer(r'@font-face\{(.*?)\}',css,re.S):
    b=m[1]; g=lambda p:re.search(p,b)[1]; src[g(r"font-family:'?([^';]+)"),g(r'font-weight:(\w+)'),g(r'font-style:(\w+)')]=g(r'base64,([A-Za-z0-9+/=]+)')
out=''; J=json.loads((H/'font-widths.json').read_text('utf-8'))
for key,W in J['widths'].items():
    name,wt,st,sf,sw=key.split('|'); f=TTFont(io.BytesIO(base64.b64decode(src[sf,sw,st]))); f.flavor=None
    o=subset.Options(); o.layout_features=[]; o.hinting=False; s=subset.Subsetter(o); s.populate(unicodes=[ord(c) for c in W]); s.subset(f)
    u=f['head'].unitsPerEm; c=f.getBestCmap(); gs=f.getGlyphSet(); new={}
    for ch,w in W.items():
        g=c.get(ord(ch))
        if not g or g in new: continue
        old=f['hmtx'][g][0]; nw=round(w*u/1000)
        if not old: continue
        k=nw/old; tf=(k,0,0,1,0,0) if .9<k<1.12 else (1,0,0,1,(nw-old)/2,0)  # 差一點就橫向縮放；差很多只改兩邊的空白，字形不變
        r=DecomposingRecordingPen(gs); gs[g].draw(r); p=TTGlyphPen(None); r.replay(TransformPen(p,tf)); new[g]=(p.glyph(),nw)
    for g,(gl,nw) in new.items(): f['glyf'][g]=gl; gl.recalcBounds(f['glyf']); f['hmtx'][g]=(nw,getattr(gl,'xMin',0) or 0)
    for t in('kern','GPOS','GSUB'):
        if t in f: del f[t]
    K=J['kern']['|'.join((name,wt,st))]; u1=u/1000  # 字距調整（PA、Tr 這類靠近一點的組合）也和真字型一樣
    addOpenTypeFeaturesFromString(f,'languagesystem DFLT dflt;languagesystem latn dflt;feature kern {\n'+'\n'.join(f'pos {c[ord(k[0])]} {c[ord(k[1])]} {round(v*u1)};' for k,v in K.items())+'\n} kern;')
    b=io.BytesIO(); f.flavor='woff2'; f.save(b); print(name,wt,st,len(new),'字',len(b.getvalue()),'bytes')
    out+="@font-face{font-family:'%s';font-style:%s;font-weight:%s;font-display:block;src:url(data:font/woff2;base64,%s) format('woff2')}\n"%(name,st,wt,base64.b64encode(b.getvalue()).decode())
(H/'fonts4.css').write_text(out,'utf-8')
