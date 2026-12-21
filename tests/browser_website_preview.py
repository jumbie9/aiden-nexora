"""Optional real Chromium test, no external provider or public web calls."""
import os,socket,subprocess,sys,tempfile,time,urllib.request,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
QUESTION="write a simple html hello world website and display it here"

with tempfile.TemporaryDirectory() as data, tempfile.TemporaryFile(mode="w+t") as log:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
    base=f"http://127.0.0.1:{port}"
    env={k:v for k,v in os.environ.items() if not k.startswith(("NEXORA_","AETHER_")) and k!="OPENROUTER_API_KEY"}
    env.update(AETHER_DATA=data,AETHER_PASSWORD="website-test-only",AETHER_PROFILE="cloud",AETHER_WEB="0",AETHER_BACKGROUND_RESEARCH="0")
    proc=subprocess.Popen([sys.executable,"-m","uvicorn","main:app","--host","127.0.0.1","--port",str(port)],cwd=ROOT,env=env,stdout=log,stderr=log)
    try:
        for _ in range(100):
            if proc.poll() is not None:raise RuntimeError("Server exited")
            try:
                with urllib.request.urlopen(base+"/healthz",timeout=1) as resp:
                    assert b'"version":"4.16"' in resp.read()
                    break
            except OSError:time.sleep(.1)
        else:raise RuntimeError("Server did not start")
        with sync_playwright() as p:
            binary=os.getenv("CHROMIUM_BIN") or shutil.which("chromium")
            browser=p.chromium.launch(executable_path=binary or None,args=["--no-sandbox"])
            context=browser.new_context(http_credentials={"username":"admin","password":"website-test-only"},accept_downloads=True,viewport={"width":1200,"height":850})
            page=context.new_page()
            external=[]
            page.route("**/*",lambda route:route.continue_() if route.request.url.startswith(base+"/") else (external.append(route.request.url),route.abort()))
            page.goto(base+"/")
            page.wait_for_function("state.preferences!==undefined")
            page.evaluate("state.preferences={...state.preferences,voice:false,reveal:'instant'}")
            page.locator("#question").fill(QUESTION)
            page.locator("#send").click()
            panel=page.locator(".web-preview").last
            panel.wait_for(timeout=12000)
            frame=panel.locator("iframe")
            assert frame.get_attribute("sandbox")==""
            heading=panel.frame_locator("iframe").get_by_role("heading",name="Hello World!",exact=True)
            heading.wait_for(timeout=12000)
            assert heading.is_visible()
            assert frame.evaluate("(x)=>x.contentDocument===null"),"Iframe unexpectedly shares app origin"
            assert heading.evaluate("(e)=>getComputedStyle(e).fontSize")!="16px","CSS did not render"
            panel.get_by_text("View HTML source",exact=True).click()
            panel.locator("pre").get_by_text("Hello World!",exact=False).wait_for()
            text=panel.locator("pre").inner_text()
            assert "<h1>Hello World!</h1>" in text
            with page.expect_download() as download:panel.get_by_text("Download HTML",exact=True).click()
            file=download.value
            assert file.suggested_filename=="Aiden-website.html"
            saved=Path(data)/"download.html";file.save_as(saved)
            assert saved.read_text(encoding="utf-8")==text
            panel.get_by_text("View HTML source",exact=True).click()
            page.locator("#messages").evaluate("(e)=>e.scrollTop=e.scrollHeight")
            screenshot=os.getenv("WEBSITE_PREVIEW_SCREENSHOT")
            if screenshot:page.screenshot(path=screenshot)
            page.reload()
            restored=page.locator(".web-preview").last
            restored.wait_for()
            restored.frame_locator("iframe").get_by_role("heading",name="Hello World!",exact=True).wait_for(timeout=12000)
            page.set_viewport_size({"width":390,"height":844})
            assert restored.evaluate("(e)=>e.scrollWidth<=e.clientWidth+2"),"Mobile preview overflows"
            assert not external,external
            browser.close()
        print("PASS: real Chromium generated Hello World without API key; sandboxed iframe rendered CSS, code view and byte-identical download, history restoration, mobile width and no external network requests.")
    finally:
        proc.terminate()
        try:proc.wait(timeout=10)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
        if proc.returncode not in (0,-15):log.seek(0);print(log.read())
