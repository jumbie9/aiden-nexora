import asyncio, unittest
from unittest.mock import patch, AsyncMock
import httpx
from test_nexora import app, TestClient, AUTH, HEAD
from nexora import engine, research, store
class ResponsivenessTests(unittest.TestCase):
    def test_greeting_without_external_calls(self):
        with TestClient(app) as c, patch.object(engine,"infer") as infer, patch.object(research,"research") as live:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Hello!"})
            self.assertEqual(r.status_code,200)
            self.assertIn("How's your day going",r.json()["answer"])
            self.assertEqual(r.json()["sources"],[])
            infer.assert_not_called();live.assert_not_called()
    def test_cloud_provider_errors_and_empty_response(self):
        for code,expected in [(401,"API key"),(429,"rate limited"),(404,"endpoint"),(402,"credits")]:
            response=httpx.Response(code,request=httpx.Request("POST","https://openrouter.ai/api/v1/chat/completions"))
            with patch.object(engine.config,"PROVIDER","openrouter"),patch.object(engine.config,"MODEL","openrouter/free"),patch.dict(engine.os.environ,{"OPENROUTER_API_KEY":"fake"}),patch.object(engine,"cloud_request",AsyncMock(return_value=response)):
                with self.assertRaisesRegex(engine.InferenceError,expected):engine.infer([])
        response=httpx.Response(200,json={"choices":[{"message":{"content":""}}]},request=httpx.Request("POST","https://openrouter.ai/api/v1/chat/completions"))
        with patch.object(engine.config,"PROVIDER","openrouter"),patch.object(engine.config,"MODEL","openrouter/free"),patch.dict(engine.os.environ,{"OPENROUTER_API_KEY":"fake"}),patch.object(engine,"cloud_request",AsyncMock(return_value=response)):
            with self.assertRaisesRegex(engine.InferenceError,"empty answer"):engine.infer([])
    def test_provider_timeout(self):
        with patch.object(engine.config,"PROVIDER","openrouter"),patch.object(engine.config,"MODEL","openrouter/free"),patch.dict(engine.os.environ,{"OPENROUTER_API_KEY":"fake"}),patch.object(engine,"cloud_request",AsyncMock(side_effect=httpx.ReadTimeout("private upstream detail"))):
            with self.assertRaisesRegex(engine.InferenceError,"time limit"):engine.infer([])
    def test_safe_error_display(self):
        with TestClient(app) as c,patch.object(engine,"infer",side_effect=engine.InferenceError("OpenRouter is rate limited.")):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Explain gravity"})
            self.assertEqual(r.status_code,503)
            self.assertEqual(r.json()["detail"],"OpenRouter is rate limited.")
    def test_research_deadline_keeps_successful_source(self):
        from concurrent.futures import Future
        good=Future();good.set_result([{"url":"https://en.wikipedia.org/wiki/Test","title":"Test","body":"Test result","publisher":"Wikipedia"}])
        pending=Future()
        store.set_setting("paused",False)
        with patch.object(research,"ONLINE",True),patch.object(research.concurrent.futures,"ThreadPoolExecutor") as pool,patch.object(research.concurrent.futures,"wait",return_value=({good},{pending})) as wait:
            pool.return_value.submit.side_effect=[good,pending]
            items,errors=research.research("test")
            self.assertEqual(len(items),1);self.assertIn("deadline",errors[0]);self.assertTrue(pending.cancelled())
            wait.assert_called_once();pool.return_value.shutdown.assert_called_with(wait=False,cancel_futures=True)
