"""Playwright smoke: loopback receiver + Chromium mobile two-pointer input."""
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import wave
from playwright.sync_api import sync_playwright

def main():
    with tempfile.TemporaryDirectory() as tmp:
        wav, log = Path(tmp,'test.wav'), Path(tmp,'out.jsonl')
        with wave.open(str(wav), 'wb') as f:
            f.setparams((1,2,8000,0,'NONE','not compressed'))
            f.writeframes(b'\x00\x00'*8000*12)
        with socket.socket() as s:
            s.bind(('127.0.0.1',0))
            port = s.getsockname()[1]
        base = f'http://127.0.0.1:{port}'
        runner = subprocess.Popen([sys.executable,'bridge.py','--port',str(port),'--out',str(log)],stdout=subprocess.PIPE,text=True)
        try:
            assert 'ready' in runner.stdout.readline()
            def post(body, origin, token, code):
                req = urllib.request.Request(base+'/events',data=json.dumps(body).encode(),
                    headers={'Origin':origin,'X-Feel-Token':token,'Content-Type':'application/json'})
                try:
                    with urllib.request.urlopen(req) as r:
                        status = r.status
                except urllib.error.HTTPError as e:
                    status = e.code
                assert status == code, (status,code)
            with sync_playwright() as p:
                executable = os.environ.get('CHROMIUM_EXECUTABLE')
                browser = p.chromium.launch(executable_path=executable, args=['--no-sandbox'])
                ctx = browser.new_context(viewport={'width':533,'height':711},has_touch=True,is_mobile=True)
                page = ctx.new_page()
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(base+'/')
                page.locator('#file').set_input_files(str(wav))
                page.wait_for_function("document.querySelector('audio').readyState > 0")
                assert page.evaluate("document.documentElement.scrollWidth === innerWidth")
                page.locator('#audio').evaluate("(el)=>el.play()")
                page.evaluate("window.seenPointers=[]; document.querySelector('#pad').addEventListener('pointerdown',e=>window.seenPointers.push(e.pointerId));")
                box = page.locator('#pad').bounding_box()
                def point(x,y,i):
                    return {'x':box['x']+box['width']*x,'y':box['y']+box['height']*y,'id':i}
                cdp=ctx.new_cdp_session(page)
                def touch(name, *points):
                    cdp.send('Input.dispatchTouchEvent', {'type':name,'touchPoints':list(points)})
                fst, second = point(.78,.23,1), point(.45,.51,2)
                touch('touchStart',fst)
                page.wait_for_timeout(250)
                touch('touchEnd')
                assert log.stat().st_size == 0
                page.locator('#record').tap()
                touch('touchStart',fst)
                page.wait_for_timeout(150)
                touch('touchStart',fst,second)
                page.wait_for_timeout(160)
                touch('touchMove',fst,point(.69,.27,2))
                page.wait_for_timeout(180)
                page.locator('#pad').evaluate("e=>e.dispatchEvent(new PointerEvent('pointerup',{pointerId:window.seenPointers.at(-1)}))")
                page.wait_for_timeout(100)
                touch('touchEnd')
                page.locator('#pulse').tap()
                page.get_by_role('button',name='Beat’s back').tap()
                page.locator('#audio').evaluate("(el)=>{el.pause();el.currentTime=7;}")
                page.wait_for_timeout(300)
                touch('touchStart',fst)
                touch('touchEnd')
                page.locator('#record').tap()
                page.wait_for_timeout(350)
                rows=[json.loads(line) for line in log.read_text().splitlines()]
                assert [r['seq'] for r in rows]==list(range(1,len(rows)+1))
                assert sum(r['type']=='begin' for r in rows)==1, rows
                assert [r['reason'] for r in rows if r['type']=='end']==['lift']
                assert sum(r['type']=='pulse' for r in rows)==1
                assert [r['tag'] for r in rows if r['type']=='marker']==['return']
                one=[r for r in rows if r.get('contacts')==1]
                two=[r for r in rows if r.get('contacts')==2]
                assert one and two and one[-1]['seq']>two[-1]['seq'], rows
                assert all(abs(r['groove']-.78)<.02 and abs(r['enjoyment']-.77)<.02 for r in one+two)
                assert all(r['impact'] is None for r in one)
                assert all(0<r['impact']<=1 for r in two)
                assert max(r['impact'] for r in two)-min(r['impact'] for r in two)>.2
                assert any(r['t_ms']>100 for r in one+two)
                token=re.search(r"TOKEN='([^']+)'",page.content())[1]
                post(rows[:1], 'http://example.test',token,403)
                post(rows[:1], base,'bad',403)
                post([{'bad':True}],base,token,400)
                post(rows[:1],base,token,204)
                assert len(log.read_text().splitlines())==len(rows)
                assert not errors, errors
                browser.close()
                print('PASS: disarm, audio clock, mobile two-touch/release, marker, local capture, request rejection and replay deduplication')
        finally:
            runner.terminate()
            runner.wait(timeout=5)

if __name__=='__main__':
    main()
