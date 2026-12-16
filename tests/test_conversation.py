import json,unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import engine,conversation,store
ROW={"url":"https://en.wikipedia.org/wiki/Gravity","title":"Gravity","body":"Gravity and physical objects exhibit attraction.","publisher":"Wikipedia"}
class ConversationTests(unittest.TestCase):
    def test_natural_chat_does_not_research(self):
        phrases=["How are you today?","I feel worried about work.","What do you think of my idea?","Tell me about gravity.","Can we talk?","I feel under the weather.","I love rain in summer.","I don't want you to search online."]
        with TestClient(app) as c,patch.object(engine.research,"research") as live,patch.object(engine.weather,"report") as wx,patch.object(engine,"infer",return_value="Let's talk about it."):
            for q in phrases:
                r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":q}).json()
                self.assertEqual(r["mode"],"conversation",q);self.assertEqual(r["sources"],[]);self.assertEqual(r["research_errors"],[])
            live.assert_not_called();wx.assert_not_called()
    def test_explicit_search_and_origin(self):
        with TestClient(app) as c,patch.object(engine.research,"research",return_value=([ROW],[])) as live,patch.object(engine,"infer",return_value="Gravity attracts masses. [1]"):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Please search online for gravity"}).json()
            self.assertEqual(r["mode"],"research");self.assertEqual(r["sources"][0]["origin"],"live request")
            live.assert_called_once_with("gravity")
    def test_explicit_no_web_overrides(self):
        self.assertFalse(conversation.explicit_web("Please search online for gravity, but don't search online."))
        with TestClient(app) as c,patch.object(engine.research,"research") as live,patch.object(engine.weather,"report") as wx,patch.object(engine,"infer",return_value="I cannot check live weather offline."):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Weather in Salisbury, NC without browsing"}).json()
            self.assertEqual(r["mode"],"conversation");live.assert_not_called();wx.assert_not_called()
    def test_saved_knowledge_is_not_displayed_as_online_sources(self):
        with TestClient(app) as c,patch.object(store,"search",return_value=[ROW]),patch.object(engine,"infer",return_value="Gravity pulls objects together.") as model,patch.object(engine.research,"research") as live:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Explain gravity and physical objects"}).json()
            self.assertEqual(r["sources"],[]);live.assert_not_called()
            prompt=model.call_args.args[0][1]["content"];self.assertIn("Gravity and physical objects",prompt);self.assertIn('"live_public_research_performed": false',prompt)
    def test_persona_critical_reasoning_and_empathy(self):
        with TestClient(app) as c,patch.object(engine,"infer",return_value="That sounds difficult.") as model:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"I feel overwhelmed today."}).json()
            self.assertEqual(r["tone"],"supportive")
            system=model.call_args.args[0][0]["content"]
            self.assertIn("Think critically",system);self.assertIn("do not claim genuine subjective feelings",system)
            self.assertIn("possible distress",model.call_args.args[0][1]["content"])
    def test_memory_continuity(self):
        store.remember("My favorite hobby is painting","That sounds fun.",[])
        with TestClient(app) as c,patch.object(engine,"infer",return_value="You mentioned painting.") as model:
            c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"Do you remember what my hobby is?"})
            self.assertIn("My favorite hobby is painting",model.call_args.args[0][1]["content"])
    def test_only_clear_weather_intent(self):
        for q in ["What's the weather in Salisbury, NC?","Weather in Concord, NC","Can you tell me the weather in Chicago?","Will it rain in New York?"]:
            self.assertTrue(conversation.weather_requested(q),q)
        for q in ["I feel under the weather.","Weather is nice today.","I love rain in summer.","How does weather radar work?"]:
            self.assertFalse(conversation.weather_requested(q),q)
