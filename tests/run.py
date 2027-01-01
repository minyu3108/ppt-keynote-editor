"""功能檢查：開啟、改講稿、改文字、上一步／下一步、手機分頁、表格、下載、批量轉 PDF。用法：python3 tests/run.py"""
import asyncio, io, zipfile
from pathlib import Path
from playwright.async_api import async_playwright
T=Path(__file__).resolve().parent; URL=(T.parent/'index.html').as_uri(); smp=lambda n:str(T/'samples'/n)
bad=[]
def ok(name,cond,info=''):
    print('  通過' if cond else '✗ 失敗',name,'' if cond else info)
    if not cond: bad.append(name)
async def page(b,errs,**kw):
    pg=await (await b.new_context(**kw)).new_page(); pg.on('pageerror',lambda e:errs.append(str(e))); pg.on('console',lambda m:errs.append(m.text) if m.type=='error' else None); await pg.goto(URL); return pg
async def main():
    errs=[]
    async with async_playwright() as pw:
        b=await pw.chromium.launch(); pg=await page(b,errs,viewport={'width':1180,'height':820},accept_downloads=True)
        await pg.set_input_files('#file',smp('sample6.pptx')); await pg.wait_for_timeout(1500)
        ok('開啟簡報（6 頁）',await pg.evaluate('S.slides.length')==6)
        ok('縮圖數量',await pg.evaluate("document.querySelectorAll('#thumbs .thumb').length")==6)
        await pg.click('#tNotes'); await pg.fill('#notesEdit','測試講稿 A'); await pg.wait_for_timeout(800)
        await pg.click('#tText'); await pg.wait_for_timeout(300); ta='#pText textarea'; o=await pg.input_value(ta)
        await pg.fill(ta,'測試標題 B'); await pg.wait_for_timeout(600)
        await pg.click('#btnUndo'); await pg.wait_for_timeout(700); ok('上一步',await pg.input_value(ta)==o)
        await pg.click('#btnRedo'); await pg.wait_for_timeout(700); ok('下一步',await pg.input_value(ta)=='測試標題 B')
        async with pg.expect_download() as d: await pg.click('#btnSave')
        z=zipfile.ZipFile(io.BytesIO(Path(await (await d.value).path()).read_bytes())); x=''.join(z.read(n).decode('utf-8','ignore') for n in z.namelist() if n.endswith('.xml'))
        ok('下載的 .pptx 有新講稿','測試講稿 A' in x); ok('下載的 .pptx 有新標題','測試標題 B' in x)
        async with pg.expect_download(timeout=90000) as d: await pg.set_input_files('#batchFile',[smp('sample3.pptx'),smp('sample.pptx')])
        z=zipfile.ZipFile(io.BytesIO(Path(await (await d.value).path()).read_bytes())); ok('批量轉 PDF',sum(n.endswith('.pdf') and z.read(n)[:4]==b'%PDF' for n in z.namelist())==2,z.namelist())
        ph=await page(b,errs,viewport={'width':390,'height':844},has_touch=True,is_mobile=True)
        await ph.set_input_files('#file',smp('long.pptx')); await ph.wait_for_timeout(1500)
        for t in ('tText','tTable','tShape','tNotes'): await ph.tap('#'+t); await ph.wait_for_timeout(250)
        ok('手機沒有橫向捲動',await ph.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
        tb=await page(b,errs,viewport={'width':1180,'height':820}); await tb.set_input_files('#file',smp('table.pptx')); await tb.wait_for_timeout(1500)
        t=await tb.evaluate("""()=>{const t=document.querySelector('#preview .slide table'),S=[...t.querySelectorAll('span')];return [S.some(e=>/underline/.test(getComputedStyle(e).textDecoration)),S.filter(e=>e.style.verticalAlign.endsWith('em')).length,/•/.test(t.textContent)&&/2\\./.test(t.textContent),/∇α≤β/.test(t.textContent),S.some(e=>e.style.backgroundColor)]}""")
        ok('表格文字：底線、上下標、符號與編號、Symbol、螢光筆',t==[True,2,True,True,True],t)
        C="()=>[...document.querySelectorAll('#preview .slide,#preview .slide *')].map(e=>getComputedStyle(e).color).join()"
        await tb.evaluate('applyDark(false)'); c0=await tb.evaluate(C); await tb.evaluate('applyDark(true)'); ok('深色模式不影響投影片的文字顏色',await tb.evaluate(C)==c0 and await tb.evaluate("getComputedStyle(document.querySelector('#preview .slide')).color")=='rgb(0, 0, 0)')
        await ph.set_viewport_size({'width':390,'height':360}); await ph.tap('#btnMore'); await ph.wait_for_timeout(200)
        ok('分屏時「⋯」選單可以捲動',await ph.evaluate("()=>{const m=document.querySelector('#moreMenu');m.scrollTop=9999;return m.getBoundingClientRect().bottom<=innerHeight&&document.querySelector('#mmInfo').getBoundingClientRect().bottom<=innerHeight}"))
        await ph.evaluate("document.querySelector('#moreMenu').classList.remove('open')"); await ph.set_viewport_size({'width':390,'height':844}); await ph.wait_for_timeout(300)
        await ph.set_input_files('#file',smp('sample6.pptx')); await ph.wait_for_timeout(1500)
        cdp=await ph.context.new_cdp_session(ph)
        async def swipe(sel,dx,dy):
            await ph.evaluate('goto(1)'); await ph.wait_for_timeout(400); x,y=await ph.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.left+r.width*.45,r.top+Math.min(r.height/2,250)]}",sel); x-=dx/2; y-=dy/2
            for k in range(9): await cdp.send('Input.dispatchTouchEvent',{'type':'touchMove' if k else 'touchStart','touchPoints':[{'x':x+dx*k/8,'y':y+dy*k/8}]}); await ph.wait_for_timeout(14)
            await cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]}); await ph.wait_for_timeout(500); return await ph.evaluate('S.cur')-1
        q=[await swipe('#pvWrap',*d) for d in ((-150,0),(150,0),(0,-120),(0,120))]; ok('滑動翻頁：左右、上下各翻一頁',q==[1,-1,1,-1],q)
        await ph.evaluate("document.querySelector('#mmSwipe .u').click()"); q=await swipe('#pvWrap',0,-120); ok('關掉上下滑後不會翻頁',q==0,q)
        await ph.evaluate("document.querySelector('#mmSwipe .u').click();setMode('read')"); await ph.wait_for_timeout(500); q=[await swipe('#rBody',-150,0),await swipe('#rBody',0,-120)]; ok('講稿區只能左右滑，而且一次一頁',q==[1,0],q)
        await tb.keyboard.press('Control+f'); await tb.keyboard.type('ＵＮＤＥＲline'); await tb.wait_for_timeout(500)
        q=await tb.evaluate("[FD.hits.map(h=>h.wh).join(),[...CSS.highlights.get('find')].map(r=>r.toString()).join()]"); ok('搜尋：表格，不分大小寫和全形半形',q==['表格','underline'],q)
        await tb.keyboard.press('Escape'); ok('搜尋：關閉後標示消失',await tb.evaluate("CSS.highlights.size===0"))
        await pg.evaluate("document.activeElement.blur();goto(0)"); await pg.wait_for_timeout(400); await pg.keyboard.press('Control+f'); await pg.keyboard.type('測試'); await pg.wait_for_timeout(500); q=[]
        for _ in range(2): await pg.keyboard.press('Enter'); await pg.wait_for_timeout(500); q.append(await pg.evaluate("[FD.hits[FD.cur].wh,CSS.highlights.get('findcur').size,document.querySelectorAll('#notesHl .cur').length]"))
        ok('搜尋：Enter 依序跳到投影片和講稿',q==[['投影片',1,0],['講稿',0,1]],q)
        J="S.slides.map(s=>ser(s.doc)+s.notes.join('|')).join()"; j0=await pg.evaluate(J); await pg.click('#findT'); await pg.fill('#findW','甲乙'); await pg.click('#findAll'); await pg.wait_for_timeout(1500)
        q=await pg.evaluate("[FD.hits.length,S.slides[0].doc.documentElement.textContent.includes('甲乙標題'),S.slides[0].notes.join()]"); ok('全部取代：投影片和講稿',q==[0,True,'甲乙講稿 A'],q)
        await pg.click('#btnUndo'); await pg.wait_for_timeout(1500); ok('全部取代後，按一次上一步就完全還原',await pg.evaluate(J)==j0)
        q=await pg.evaluate("(()=>{const f=(t,q)=>fdFind(t,fdNorm(q).s).length;FD.word=true;const r=[f('The other, there (the) THE.','the'),f('conv2 conv 2 conv','conv'),f('使用the卷積','the'),f('卷積層','卷積')];FD.word=false;r.push(f('The other, there (the) THE.','the'));return r})()"); ok('全字相符：the 不會找到 other，中文不受影響',q==[3,2,1,1,5],q)
        await pg.keyboard.press('Escape'); await pg.set_viewport_size({'width':1180,'height':400}); await pg.wait_for_timeout(400); await pg.evaluate("document.querySelector('#thumbs').scrollTop=0"); await pg.wait_for_timeout(200)
        x,y=await pg.evaluate("(()=>{const r=document.querySelector('#thBar i').getBoundingClientRect();return [r.left+4,r.top+10]})()"); await pg.mouse.move(x,y); await pg.mouse.down(); await pg.mouse.move(x+700,y+60,steps=5); q1=await pg.evaluate("document.querySelector('#thumbs').scrollTop"); await pg.mouse.move(x+900,y+2000,steps=5); q2=await pg.evaluate("(()=>{const b=document.querySelector('#thumbs');return b.scrollHeight-b.clientHeight-b.scrollTop})()"); await pg.mouse.up()
        ok('縮圖卷軸：滑鼠拉遠也不會斷開',q1>20 and q2<2,[q1,q2])
        await pg.set_viewport_size({'width':480,'height':700}); await pg.wait_for_timeout(400); await pg.evaluate("document.querySelector('#thumbs').scrollLeft=0"); await pg.wait_for_timeout(200)
        x,y=await pg.evaluate("(()=>{const r=document.querySelector('#thBar i').getBoundingClientRect();return [r.left+10,r.top+2]})()"); await pg.mouse.move(x,y); await pg.mouse.down(); await pg.mouse.move(x+60,y+500,steps=5); q=await pg.evaluate("document.querySelector('#thumbs').scrollLeft"); await pg.mouse.up(); ok('縮圖在上側時，橫向卷軸也不會斷開',q>20,q)
        for q in (pg,ph,tb): errs+=await q.evaluate("ELOG.map(x=>x.w+' '+x.m)")
        ok('沒有錯誤訊息',not errs,errs); await b.close()
    print('\n全部通過' if not bad else f'\n{len(bad)} 項失敗'); raise SystemExit(bool(bad))
asyncio.run(main())
