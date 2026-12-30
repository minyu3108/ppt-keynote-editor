"""跑板比對：把每個字的位置和 PowerPoint 匯出的 PDF 比較。
準備：tests/decks/ 放同檔名的 名稱.pptx 和 名稱.pdf（PowerPoint「另存 PDF」）。需要 poppler 的 pdftotext。
用法：python3 tests/compare.py          比較，變差就報告是哪幾頁
      python3 tests/compare.py --save   把目前結果存成新的基準"""
import asyncio, collections, html, json, re, statistics as st, subprocess, sys
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; D=T/'decks'; BASE=D/'baseline.json'
JS=r"""()=>{const sl=document.querySelector('#preview .slide'),R=sl.getBoundingClientRect(),k=1000/R.width,w=[];const tw=document.createTreeWalker(sl,NodeFilter.SHOW_TEXT);
for(let n;n=tw.nextNode();){if(n.parentNode.closest('style,script'))continue;const re=/[^\s\u200B]{3,}/g;let m;while(m=re.exec(n.nodeValue)){const r=document.createRange();r.setStart(n,m.index);r.setEnd(n,m.index+1);const q=r.getClientRects()[0];if(q&&q.width)w.push([m[0],(q.left-R.left)*k,(q.top-R.top)*k])}}return w}"""
async def deck(b,f):
    t=subprocess.run(['pdftotext','-bbox',str(f.with_suffix('.pdf')),'-'],capture_output=True,check=True).stdout.decode('utf-8','ignore'); P=re.split(r'<page ',t)[1:]
    pg=await b.new_page(viewport={'width':1500,'height':900}); await pg.goto((T.parent/'index.html').as_uri()); await pg.set_input_files('#file',str(f)); await pg.wait_for_timeout(3500); raw={}
    n=await pg.evaluate('S.slides.length')
    if n!=len(P): print(f'  注意：{f.stem} 簡報 {n} 頁、PDF {len(P)} 頁，只比前 {min(n,len(P))} 頁')
    for i in range(min(n,len(P))):
        await pg.evaluate('i=>goto(i)',i); await pg.wait_for_timeout(330); s=1000/float(re.search(r'width="([\d.]+)"',P[i])[1]); od=collections.defaultdict(list); q=[]
        for w,x,y in await pg.evaluate(JS): od[w].append((x,y))
        for x,y,w in re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)"[^>]*>([^<]*)</word>',P[i]):
            w=html.unescape(w); x,y=float(x)*s,float(y)*s; c=od.get(w)
            if len(w)<3 or not c or len(c)>2: continue
            a=min(c,key=lambda p:abs(p[1]-y)+abs(p[0]-x)/5); q.append((a[0]-x,a[1]-y))
        raw[i+1]=q
    await pg.close(); al=[p for q in raw.values() for p in q]
    if not al: return {}
    md=st.median(p[1] for p in al)  # 兩邊量字頂的方式不同，扣掉固定差
    return {str(k):[len(q),sum(abs(dx)>10 or abs(dy-md)>12 for dx,dy in q)] for k,q in raw.items()}
async def main():
    fs=[f for f in sorted(D.glob('*.pptx')) if f.with_suffix('.pdf').exists()]
    if not fs: print('tests/decks/ 裡沒有成對的 .pptx 和 .pdf'); return
    old=json.loads(BASE.read_text('utf-8')) if BASE.exists() else {}; new={}; worse=0
    async with async_playwright() as pw:
        b=await pw.chromium.launch()
        for f in fs:
            r=new[f.stem]=await deck(b,f); print(f"{f.stem}：比對 {sum(v[0] for v in r.values())} 個字，位置差太多的 {sum(v[1] for v in r.values())} 個")
            for p,(n,k) in r.items():
                o=old.get(f.stem,{}).get(p)
                if o and k>o[1]: worse+=1; print(f'  ✗ 第 {p} 頁變差：{o[1]} → {k} 個')
                elif o and k<o[1]: print(f'    第 {p} 頁變好：{o[1]} → {k} 個')
        await b.close()
    if '--save' in sys.argv or not old: BASE.write_text(json.dumps(new,ensure_ascii=False),'utf-8'); print('已存成基準')
    else: print(f'{worse} 頁變差' if worse else '沒有頁面變差'); raise SystemExit(bool(worse))
asyncio.run(main())
