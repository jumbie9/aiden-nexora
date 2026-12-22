"""Static website routing, artifact persistence, and isolation safeguards."""
import io,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
from test_nexora import app, TestClient, AUTH, HEAD
from nexora import web_studio, store, engine, research, config, workflow

QUESTION="write a simple html hello world website and display it here"
HOSTILE="""<!doctype html><html><head><meta http-equiv="refresh" content="1;url=https://bad.example">
<base href="https://bad.example"><link rel="stylesheet" href="https://bad.example/a">
<style>@import 'https://bad.example/x';</style><title>Safe test</title></head>
<body onload="fetch('/api/status')"><h1>Visible page</h1>
<script>window.parent.document.body.innerHTML='bad';fetch('/api/status')</script>
<iframe src="/api/status"></iframe><svg onload="alert(1)"><script>alert(1)</script></svg>
<img src="/api/status" onerror="alert(1)">
<a href="javascript:alert(1)" target="_top">Visible link text</a>
<form action="/api/pause"><input name="data"></form><button onclick="alert(1)">Button</button>
<div style="background:url(https://bad.example/x)" onmouseover="alert(1)">Content</div></body></html>"""

class WebStudioTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        folder=Path(tmp.name)
        patches=[patch.object(config,"DATA",folder),patch.object(store,"DB",folder/"test.sqlite3")]
        for p in patches:p.start();self.addCleanup(p.stop)
        store.init()

    def test_exact_prompt_without_provider_or_web(self):
        with TestClient(app) as c,patch.object(engine,"infer",side_effect=AssertionError("Provider called")) as infer,patch.object(research,"get",side_effect=AssertionError("Web called")) as web:
            response=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":QUESTION})
            self.assertEqual(response.status_code,200,response.text)
            result=response.json()
            self.assertEqual(result["mode"],"workflow")
            self.assertEqual(result["freshness"],"local")
            item=result["artifacts"][0];name=item["url"].split("/")[-1]
            self.assertEqual(item["format"],"html")
            self.assertEqual(c.get(item["url"]).status_code,401)
            preview="/api/website-preview/"+name
            self.assertEqual(c.get(preview).status_code,401)
            p=c.get(preview,auth=AUTH)
            self.assertEqual(p.status_code,200,p.text)
            self.assertIn("<h1>Hello World!</h1>",p.text)
            self.assertEqual(p.headers["X-Frame-Options"],"SAMEORIGIN")
            for directive in ("script-src 'none'","connect-src 'none'","form-action 'none'","frame-ancestors 'self'","sandbox"):
                self.assertIn(directive,p.headers["Content-Security-Policy"])
            d=c.get(item["url"],auth=AUTH)
            self.assertEqual(d.status_code,200)
            self.assertIn("attachment",d.headers["Content-Disposition"])
            self.assertEqual(d.text,p.text)
            self.assertIn(item["url"],c.get("/api/history",auth=AUTH).json()[-1]["artifacts"])
            root=c.get("/",auth=AUTH)
            self.assertEqual(root.headers["X-Frame-Options"],"DENY")
            self.assertIn("frame-ancestors 'none'",root.headers["Content-Security-Policy"])
            infer.assert_not_called();web.assert_not_called()

    def test_screenshot_site_synonyms_without_provider(self):
        prompts=(
            "write me a simple html hello world site and display here",
            "Make a Hello World site",
            "Make a site that says Hello World",
            "Could you please create a basic web site that displays “Hello, World!” and show it in this chat?",
            "Generate an HTML page that says Hello World, preview it here.",
            "I want you to build a Hello World website and render the site here",
            "Please write a basic HTML/CSS Hello World page and display it here",
        )
        with TestClient(app) as c,patch.object(engine,"infer",side_effect=AssertionError("Provider called")) as infer,patch.object(research,"get",side_effect=AssertionError("Web called")) as web:
            for q in prompts:
                with self.subTest(q=q):
                    self.assertTrue(web_studio.hello_request(q),q)
                    resp=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":q})
                    self.assertEqual(resp.status_code,200,resp.text)
                    result=resp.json()
                    self.assertEqual(result["freshness"],"local")
                    item=result["artifacts"][0]
                    self.assertEqual(item["format"],"html")
                    preview=c.get("/api/website-preview/"+item["url"].split("/")[-1],auth=AUTH)
                    self.assertEqual(preview.status_code,200,preview.text)
                    self.assertIn("<h1>Hello World!</h1>",preview.text)
                    self.assertIn("sandbox",preview.headers["Content-Security-Policy"])
                    self.assertEqual(c.get(item["url"],auth=AUTH).text,preview.text)
            infer.assert_not_called();web.assert_not_called()

    def test_site_variants_do_not_replace_custom_requests(self):
        for q in (
            "Build a site for my bakery",
            "Write an HTML hello world page with a blue background",
            "Create a website that says Hello World and includes weather data",
            "Create a Hello World site with a custom gallery",
            "Make a site that displays Hello World and a contact form",
        ):
            with self.subTest(q=q):
                self.assertTrue(web_studio.site_request(q))
                self.assertFalse(web_studio.hello_request(q))
        for q in ("Write Hello World", "Create a site map", "Build a site survey", "Do not create a Hello World site", "Explain how to build a Hello World site"):
            self.assertFalse(web_studio.site_request(q),q)
        with TestClient(app) as c,patch.object(engine,"infer",return_value="<h1>Custom fixture page</h1>") as infer:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Build a site for my bakery"})
            self.assertEqual(r.status_code,200,r.text)
            self.assertEqual(r.json()["freshness"],"unverified_or_offline")
            infer.assert_called_once()
            self.assertIn("Custom fixture page",c.get(r.json()["artifacts"][0]["url"],auth=AUTH).text)

    def test_custom_generation_only_selected_backend_and_sanitization(self):
        with TestClient(app) as c,patch.object(engine,"infer",return_value=HOSTILE) as infer:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Create a website for a restaurant."})
            self.assertEqual(r.status_code,200,r.text)
            infer.assert_called_once()
            messages=infer.call_args.args[0]
            self.assertEqual(messages[1]["content"],"Create a website for a restaurant.")
            item=r.json()["artifacts"][0]
            doc=c.get(item["url"],auth=AUTH).text
            self.assertIn("<h1>Visible page</h1>",doc)
            self.assertIn("Visible link text",doc)
            self.assertIn('disabled',doc)
            for forbidden in ("<script","<iframe","<svg","<img","<form","onload","onclick","onmouseover","javascript:","https://bad.example","/api/status","http-equiv=\"refresh\""):
                self.assertNotIn(forbidden,doc)

    def test_restore_imported_html_is_resanitized(self):
        directory=workflow.folder();directory.mkdir(exist_ok=True)
        name="a"*32+".html"
        (directory/name).write_text(HOSTILE,encoding="utf-8")
        with TestClient(app) as c:
            for route in ("/api/artifacts/","/api/website-preview/"):
                resp=c.get(route+name,auth=AUTH)
                self.assertEqual(resp.status_code,200)
                self.assertIn("Visible page",resp.text)
                self.assertNotIn("<script",resp.text)
                self.assertNotIn("https://bad.example",resp.text)
            self.assertEqual(c.get("/api/website-preview/"+("b"*32)+".html",auth=AUTH).status_code,404)
            self.assertEqual(c.get("/api/website-preview/"+("b"*32)+".pdf",auth=AUTH).status_code,404)
            self.assertEqual(c.get("/api/website-preview/../../main.py",auth=AUTH).status_code,404)
        self.assertEqual(web_studio.safe_html(web_studio.safe_html(HOSTILE)),web_studio.safe_html(HOSTILE))

    def test_reject_unusable_or_oversize_html(self):
        for content in ("Not HTML at all","<html><script>bad()</script></html>","<p>"+"x"*web_studio.MAX_HTML+"</p>"):
            with self.subTest(content=content[:30]),self.assertRaises(ValueError):web_studio.safe_html(content)
        self.assertIn("<h1>Hi</h1>",web_studio.safe_html("```html\n<h1>Hi</h1>\n```"))

    def test_invalid_model_output_and_timeout_not_fabricated(self):
        with TestClient(app) as c,patch.object(engine,"infer",return_value="No code"):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Create a website for a cafe."})
            self.assertEqual(r.status_code,400)
            self.assertIn("displayable HTML",r.json()["detail"])
            self.assertFalse(workflow.folder().exists())
        with TestClient(app) as c,patch.object(engine,"infer",side_effect=engine.InferenceError("OpenRouter timed out")):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Create a website for a cafe."})
            self.assertEqual(r.status_code,503)
            self.assertIn("custom designs need the selected model",r.json()["detail"])
            self.assertFalse(workflow.folder().exists())

    def test_routing_is_specific(self):
        for q in (QUESTION,"Create a Hello World website.","Make a basic website that says Hello World"):
            self.assertTrue(web_studio.hello_request(q),q)
        for q in ("Explain how to create an HTML website","Write a Python script that scrapes a website","What websites are popular?","Do not create a website","Write Hello World"):
            self.assertFalse(web_studio.site_request(q),q)
        self.assertTrue(web_studio.site_request("Create a website for my bakery"))
        self.assertFalse(web_studio.hello_request("Create a Hello World website with a custom gallery"))

    def test_html_in_export(self):
        # Existing export machinery includes the new HTML filename type.
        from nexora import deployment
        with TestClient(app) as c,patch.object(deployment.gallery,"files",return_value=[]):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":QUESTION}).json()
            filename=r["artifacts"][0]["url"].split("/")[-1]
            exported=c.get("/api/export",auth=AUTH)
            self.assertEqual(exported.status_code,200,exported.text[:300] if not exported.is_success else "")
            with zipfile.ZipFile(io.BytesIO(exported.content)) as archive:
                self.assertIn("data/artifacts/"+filename,archive.namelist())
                self.assertIn(b"Hello World",archive.read("data/artifacts/"+filename))
