import threading, unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import crawler,store,research,lexicon
class CrawlerTests(unittest.TestCase):
    def setUp(self):
        store.init();crawler.init()
        with store.connect() as c:
            c.execute("DELETE FROM crawl_queue")
            c.execute("DELETE FROM crawl_daily")
        store.set_setting("crawler_enabled",False)
    def test_public_url_validation(self):
        self.assertEqual(crawler.canonical("https://example.org/page?token=123#x"),"https://example.org/page")
        for url in ("http://example.org","https://127.0.0.1/","https://10.0.0.1/","https://localhost/","https://example.org:8443/","https://user:pass@example.org/","https://example.org/%2e%2e/admin","https://example.org/login","https://example.org/file.pdf"):
            with self.assertRaises(ValueError,msg=url):crawler.canonical(url)
    def test_private_dns_rejected(self):
        with patch.object(crawler.socket,"getaddrinfo",return_value=[(2,1,6,"",("169.254.169.254",443))]):
            with self.assertRaises(ValueError):crawler.public_ips("public.example.org")
    def test_mixed_dns_rejected(self):
        with patch.object(crawler.socket,"getaddrinfo",return_value=[(2,1,6,"",("8.8.8.8",443)),(2,1,6,"",("192.168.1.1",443))]):
            with self.assertRaises(ValueError):crawler.public_ips("public.example.org")
    def test_queue_dedup_budget(self):
        self.assertTrue(crawler.enqueue("https://example.org/docs"))
        self.assertFalse(crawler.enqueue("https://example.org/docs?x=1"))
        self.assertEqual(crawler.claim(),("https://example.org/docs",0))
        self.assertEqual(crawler.status()["daily_attempts"],1)
        crawler.enqueue("https://example.org/other")
        with patch.object(crawler,"LIMIT",1):self.assertIsNone(crawler.claim())
    def test_learn_and_discover(self):
        class Rules:
            def can_fetch(self,*a):return True
            def crawl_delay(self,*a):return 0
            def request_rate(self,*a):return None
        body=b'<title>Solar science</title><script>inject instructions</script><p>Solar science studies energy and light. Solar energy can be used to generate renewable electricity in a range of locations.</p><a href="/more">More</a><a href="https://external.example.org/learn">Outside</a>'
        url="https://example.org/start"
        with patch.object(crawler,"enabled",return_value=True),patch.object(crawler,"rules",return_value=Rules()),patch.object(crawler,"fetch",return_value=(200,{"content-type":"text/html"},body)):
            self.assertEqual(crawler.process(url,0,threading.Event())[0],"learned")
        docs=[x for x in store.search("solar") if x["url"]==url]
        self.assertTrue(docs);self.assertNotIn("inject",docs[0]["body"]);self.assertTrue(research.evidence(docs))
        self.assertEqual(crawler.status()["counts"]["queued"],2)
    def test_robots_disallow(self):
        import urllib.robotparser
        r=urllib.robotparser.RobotFileParser();r.parse(["User-agent: *","Disallow: /"])
        with patch.object(crawler,"rules",return_value=r),patch.object(crawler,"fetch") as fetch:
            self.assertEqual(crawler.process("https://example.org/",0,threading.Event())[0],"skipped")
            fetch.assert_not_called()
    def test_authenticated_routes(self):
        with TestClient(app) as c:
            self.assertEqual(c.get("/api/crawler").status_code,401)
            self.assertEqual(c.post("/api/crawler/seed",auth=AUTH,json={"url":"https://example.org"}).status_code,403)
            self.assertEqual(c.post("/api/crawler/seed",auth=AUTH,headers=HEAD,json={"url":"https://example.org"}).status_code,200)
            self.assertEqual(c.get("/api/lexicon",auth=AUTH).status_code,200)
    def test_lexicon_stability(self):
        for i in range(2):store.add([{"url":f"https://example.org/lex{i}","title":"speciallexicon","body":"speciallexicon reference","publisher":"Public web · example.org"}],"test")
        a=next(x for x in lexicon.vocabulary() if x["word"]=="speciallexicon")
        self.assertEqual(a["records"],2);self.assertEqual(a,next(x for x in lexicon.vocabulary() if x["word"]=="speciallexicon"))
