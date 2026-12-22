"""Optional real Chromium integration test; requires playwright and a Chromium binary.
Mocks only the image-generation job; uses real authenticated app/image routes.
Run from project root: python tests/browser_image_viewer.py
"""
import os, tempfile, subprocess, sys, time, urllib.request, socket, io, shutil
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as data:
    s=socket.socket();s.bind(('127.0.0.1',0));port=s.getsockname()[1];s.close()
    base=f'http://127.0.0.1:{port}'
    env={k:v for k,v in os.environ.items() if not k.startswith(('NEXORA_','AETHER_'))}
    env.update(AETHER_DATA=data,AETHER_PASSWORD='image-viewer-test-only',AETHER_PROFILE='cloud',AETHER_WEB='0',AETHER_BACKGROUND_RESEARCH='0')
    proc=subprocess.Popen([sys.executable,'-m','uvicorn','main:app','--host','127.0.0.1','--port',str(port)],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                with urllib.request.urlopen(base+'/healthz',timeout=1):break
            except OSError:time.sleep(.1)
        else:raise RuntimeError('Server did not start')
        fixture=io.BytesIO();Image.new('RGB',(1800,1200),'#37666b').save(fixture,'PNG')
        with sync_playwright() as p:
            binary=os.getenv('CHROMIUM_BIN') or shutil.which('chromium')
            browser=p.chromium.launch(executable_path=binary or None,args=['--no-sandbox'])
            context=browser.new_context(http_credentials={'username':'admin','password':'image-viewer-test-only'},accept_downloads=True,viewport={'width':1200,'height':800})
            api=context.request
            res=api.post(base+'/api/gallery/upload?name=viewer-test.png',headers={'X-Nexora-Request':'1','Content-Type':'application/octet-stream'},data=fixture.getvalue())
            assert res.ok,res.text()
            path=res.json()['url'];original=api.get(base+path).body()
            page=context.new_page()
            page.on('dialog',lambda d:d.accept())
            page.route('**/api/chat',lambda r:r.fulfill(json={'mode':'image_request','image_prompt':'tree','image_backend':{'provider':'cloudflare','available':True}}))
            page.route('**/api/image',lambda r:r.fulfill(json={'id':'test'}))
            page.route('**/api/studio/job/test',lambda r:r.fulfill(json={'status':'done','result':{'url':path}}))
            page.goto(base+'/')
            page.evaluate("state.preferences={voice:false,reveal:'instant'}")
            page.locator('#question').fill('generate a tree');page.locator('#send').click()
            trigger=page.locator('#messages .aiden-image-trigger')
            trigger.wait_for();trigger.click()
            dialog=page.locator('.aiden-image-dialog')
            assert dialog.is_visible()
            page.get_by_text('1800 × 1200 pixels · PNG').wait_for()
            assert dialog.locator('.image-view-full').evaluate('(x)=>x.naturalWidth===1800')
            assert page.locator('.image-view-stage').evaluate('(e)=>e.scrollHeight<=e.clientHeight+2 && e.scrollWidth<=e.clientWidth+2'), 'fit image overflow'
            with page.expect_download() as event:dialog.get_by_text('Download PNG',exact=True).click()
            dl=event.value;assert dl.suggested_filename.endswith('.png')
            target=Path(data)/'download.png';dl.save_as(target);assert target.read_bytes()==original
            dialog.get_by_text('Actual size',exact=True).click()
            assert dialog.locator('.image-view-full').evaluate('(x)=>x.getBoundingClientRect().width===1800')
            dialog.get_by_text('Fit to window',exact=True).click()
            page.keyboard.press('Escape');assert not dialog.is_visible();assert trigger.evaluate('(x)=>document.activeElement===x')
            with page.expect_download() as event:page.locator('#messages').get_by_text('Download PNG',exact=True).click()
            assert event.value.suggested_filename.endswith('.png')
            # Saved images use the same viewer, including a mobile viewport.
            page.set_viewport_size({'width':390,'height':844})
            page.goto(base+'/gallery');page.locator('.aiden-image-trigger').first.click()
            assert dialog.is_visible();page.get_by_text('1800 × 1200 pixels · PNG').wait_for()
            assert page.locator('.image-view-stage').evaluate('(e)=>e.scrollHeight<=e.clientHeight+2 && e.scrollWidth<=e.clientWidth+2'), 'mobile fit overflow'
            assert dialog.get_by_text('Download PNG',exact=True).is_visible()
            dialog.get_by_role('button',name='Close image viewer').click()
            assert not dialog.is_visible()
            assert page.evaluate("!AidenImages.show('https://example.org/api/images/"+'a'*32+".png') && !document.querySelector('.aiden-image-dialog').open")
            browser.close()
        print('PASS: real Chromium chat click, fit/actual zoom, original PNG byte-identical download, inline download, Escape and focus restoration, mobile gallery and external URL rejection.')
    finally:
        proc.terminate();proc.wait(timeout=10)
