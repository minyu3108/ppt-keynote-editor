"""把 src/ 組成單一檔案 index.html。用法：python3 build.py（只需要 Python）"""
import base64, datetime
from pathlib import Path
R=Path(__file__).resolve().parent; S=R/'src'
rd=lambda p:(S/p).read_text(encoding='utf-8'); safe=lambda t:t.replace('</script','<\\/script')
utif=safe(rd('vendor/UTIF.js')); a='arr = new Uint8Array(data.buffer, o0, num-1);'
assert a in utif, 'UTIF.js 版本不同，修補的位置找不到'
utif=utif.replace(a,'arr = new Uint8Array(data.buffer, o0, Math.max(0,num-1));')  # 修正：長度 0 的欄位會出錯
stamp=(datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=8)).strftime('%Y-%m-%d %H:%M')
out=rd('index.template.html')
for k,v in {'/*BUILD*/':stamp,'/*UTIF*/':utif,'/*BLANKPPTX*/':base64.b64encode((S/'blank.pptx').read_bytes()).decode(),
            '/*FONTS*/':''.join(rd(f'fonts/{f}') for f in ('fonts.css','fonts2.css','fonts3.css','fonts4.css')),'/*JSZIP*/':safe(rd('vendor/jszip.min.js')),'/*WMFJS*/':rd('vendor/wmfjs.min.js')}.items():
    assert k in out, f'範本裡找不到 {k}'; out=out.replace(k,v)
(R/'index.html').write_text(out,encoding='utf-8',newline='\n'); print('index.html',len(out.encode())//1024,'KB')
