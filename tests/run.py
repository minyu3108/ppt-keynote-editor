"""功能檢查：開啟、改講稿、改文字、上一步／下一步、手機分頁、下載、批量轉 PDF。用法：python3 tests/run.py"""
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
        ok('沒有錯誤訊息',not errs,errs); await b.close()
    print('\n全部通過' if not bad else f'\n{len(bad)} 項失敗'); raise SystemExit(bool(bad))
asyncio.run(main())
