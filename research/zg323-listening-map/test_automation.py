import array,math,wave,json,pathlib,csv,io,os,tempfile
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parent
fixture=tempfile.TemporaryDirectory(prefix='zaag-listening-fixture-')
tone=pathlib.Path(fixture.name)/'65-minute-synthetic-only.wav'
unit=array.array('h',(int(1300*math.sin(2*math.pi*220*i/8000)) for i in range(8000))).tobytes()
with wave.open(str(tone),'wb') as wav:
    wav.setparams((1,2,8000,0,'NONE','not compressed'))
    for _ in range(3900):wav.writeframesraw(unit)
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM_EXECUTABLE'),args=['--no-sandbox','--disable-dev-shm-usage','--disable-gpu','--no-zygote','--disable-setuid-sandbox','--single-process'])
 ctx=browser.new_context(viewport={'width':533,'height':711},has_touch=True,is_mobile=True,accept_downloads=True,offline=True)
 page=ctx.new_page();errors=[];ext=[]
 page.on('pageerror',lambda e:errors.append(str(e)))
 page.on('request',lambda r:ext.append(r.url) if r.url.startswith(('http:', 'https:')) else None)
 page.goto((root/'Zaaggenz-Listening-Map.html').as_uri())
 assert page.locator('#play').is_disabled()
 page.locator('#pick').set_input_files(tone)
 page.wait_for_function("!document.getElementById('play').disabled")
 assert abs(page.locator('audio').evaluate('(a)=>a.duration')-3900)<.01
 assert page.locator('#o0').text_content()=='Unrated'
 def advance(x):
  page.wait_for_function("(val)=>document.querySelector('audio').currentTime>val",arg=x)
 def jump(s):
  if page.locator('#jump').get_attribute('open') is None:page.locator('#jump summary').click()
  page.locator('#jumpTime').fill(str(s));page.locator('#jumpGo').click()
  page.wait_for_function("(val)=>!document.querySelector('audio').seeking&&Math.abs(document.querySelector('audio').currentTime-val)<.1",arg=s)
 def data():
  with page.expect_download() as f:page.locator('#json').click()
  return json.loads(pathlib.Path(f.value.path()).read_text())
 def mode(m):page.locator('[data-mode="'+m+'"]').click()
 def play():page.locator('#play').click()
 def pause():
  assert not page.locator('audio').evaluate('(a)=>a.paused')
  play()
 page.locator('#r0').press('Home'); page.locator('#r1').press('End')
 play();advance(7.05);pause()
 page.locator('#comment').fill('preserve this timestamp');page.locator('#addComment').click()
 d=data();assert d['resolved_seconds']['4'][:2]==[0,100],d['resolved_seconds']
 assert any(r[2]=='comment' and r[-1]=='preserve this timestamp' for r in d['rows'])
 mode('read');jump(4);assert page.locator('#r0').is_disabled()
 assert page.locator('#o0').text_content()=='0'
 # Touch writes only held region, then reads the untouched future.
 mode('touch');jump(1);play();advance(1.12)
 bb=page.locator('#r0').bounding_box();x=bb['x']+bb['width']*.92;y=bb['y']+bb['height']/2
 page.mouse.move(x,y);page.mouse.down();advance(2.18);page.mouse.up();advance(3.16);pause()
 q=data()
 assert q['resolved_seconds']['2'][0]>70,q['resolved_seconds']
 assert q['resolved_seconds']['3'][0]==0,q['resolved_seconds']
 assert q['resolved_seconds']['2'][1]==100
 assert any(r[2]=='touch_begin' for r in q['rows']) and any(r[2]=='touch_end' for r in q['rows'])
 # Latch persists after release but resets at a seek.
 mode('latch');jump(4);play()
 advance(4.15);page.locator('#r0').press('End')
 advance(5.18);pause();q=data()
 assert q['resolved_seconds']['4'][0]>45 and q['resolved_seconds']['5'][0]>45, (q['resolved_seconds'],q['rows'][-25:])
 assert q['resolved_seconds']['5'][1]==100
 jump(6);play();advance(7.16);pause();assert data()['resolved_seconds']['6'][0]==0
 # Manual overwrite changes only the armed lane.
 mode('overwrite');jump(4);page.locator('#a3').check();page.locator('#r3').press('End')
 assert data()['resolved_seconds']['4'][1:]==[100,None,100]
 with page.expect_download() as f:page.locator('#csv').click()
 cs=list(csv.reader(io.StringIO(pathlib.Path(f.value.path()).read_text())))
 assert any(r[1]=='comment' and r[-1]=='preserve this timestamp' for r in cs)
 assert any(r[1]=='rating' and r[2]!='' for r in cs)
 mode('read')
 page.reload();assert 'Reopen to resume' in page.locator('#track').text_content()
 page.locator('#pick').set_input_files(tone)
 page.wait_for_function("!document.getElementById('play').disabled && document.querySelector('audio').currentTime >3.8")
 page.locator('#map summary').click()
 if os.environ.get('LISTENING_TEST_SCREENSHOT'):page.screenshot(path=os.environ['LISTENING_TEST_SCREENSHOT'],full_page=True)
 assert page.evaluate('document.documentElement.scrollWidth === document.documentElement.clientWidth')
 assert not errors,errors
 assert not ext,ext
 print('PASS: 65-minute local audio while offline, fill/read/armed and latch/touch automation, scrub, protection after release/seek, timestamp comment, CSV/JSON exports, reload+resume, tablet layout, zero HTTP requests.')
