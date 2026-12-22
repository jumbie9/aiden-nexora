import json, os, unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from test_weather import GEO,RAW
from nexora import preferences,freshness,engine,live_tools,assistant_tools,store,weather

class PreferencesFreshnessTests(unittest.TestCase):
    def setUp(self):
        store.init()
        self.original=preferences.get()
        preferences.save(preferences.Preferences())
    def tearDown(self):
        preferences.save(self.original)

    def test_settings_api_and_validation(self):
        with TestClient(app) as c:
            self.assertEqual(c.get('/api/settings').status_code,401)
            self.assertEqual(c.post('/api/settings',auth=AUTH,json={}).status_code,403)
            r=c.get('/api/settings',auth=AUTH).json()
            self.assertEqual(r['preferences']['search_policy'],'auto')
            p={**r['preferences'],'voice':False,'quote_feed':'realtime'}
            self.assertEqual(c.post('/api/settings',auth=AUTH,headers=HEAD,json=p).status_code,200)
            self.assertEqual(preferences.get(),p)
            self.assertEqual(c.get('/api/settings',auth=AUTH).json()['preferences'],p)
            self.assertEqual(c.get('/static/settings.js',auth=AUTH).status_code,200)
            for update in ({'quote_feed':'unknown'},{'voice':'false'},{'api_key':'secret'}):
                self.assertEqual(c.post('/api/settings',auth=AUTH,headers=HEAD,json={**p,**update}).status_code,422)
            self.assertEqual(preferences.get(),p)

    def test_routing(self):
        p=preferences.get()
        self.assertTrue(freshness.requested('What are the latest election results?',p))
        self.assertTrue(freshness.requested('Latest headlines',p))
        self.assertFalse(freshness.requested('Tell me about gravity',p))
        self.assertFalse(freshness.requested('How can I help my son today?',p))
        self.assertFalse(freshness.requested('Hello',p))
        self.assertTrue(freshness.requested('Tell me about gravity',{**p,'search_policy':'always'}))
        self.assertFalse(freshness.requested('What is the current stock price?',{**p,'search_policy':'offline'}))
        self.assertFalse(freshness.requested('What is the latest news?',{**p,'search_policy':'on_request'}))
        self.assertTrue(freshness.requested('Search online for gravity',{**p,'search_policy':'on_request'}))

    def test_strict_current_missing_source(self):
        with patch.object(engine.research,'research',return_value=([],[])),patch.object(live_tools,'web_search_configured',return_value=False),patch.object(engine,'infer') as model:
            result=engine.chat('What are the latest election results?')
            self.assertEqual(result['freshness'],'unavailable');model.assert_not_called()

    def test_current_sources(self):
        row={'url':'https://example.com/current','publisher':'Public web · example.com','title':'Evidence','body':'Example news'}
        with patch.object(engine.research,'research',return_value=([],[])),patch.object(live_tools,'web_search_configured',return_value=True),patch.object(live_tools,'allowed',return_value=True),patch.object(live_tools,'web_search',return_value=[row]) as search,patch.object(engine,'infer',return_value='Example response') as model:
            r=engine.chat('What are the latest election results?')
            search.assert_called_once()
            self.assertEqual(r['freshness'],'retrieved_now_not_verified')
            self.assertEqual(r['sources'][0]['url'],row['url'])
            self.assertIn('do not invent dates',model.call_args.args[0][0]['content'])

    def test_entitlements_no_fallback(self):
        payload={'Global Quote':{'01. symbol':'NVDA','05. price':'141.22','07. latest trading day':'2026-12-18'}}
        with patch.dict(os.environ,{'ALPHA_VANTAGE_API_KEY':'test-key'}),patch.object(live_tools,'allowed',return_value=True),patch.object(live_tools.research,'get',return_value=json.dumps(payload).encode()) as request:
            for feed in ('latest','delayed','realtime'):
                preferences.save({**preferences.get(),'quote_feed':feed})
                r=live_tools.quote('NVDA')
                self.assertEqual(request.call_args.args[1].get('entitlement'),None if feed=='latest' else feed)
                self.assertEqual(r['requested_feed'],feed)
                self.assertIn('retrieved_at',r)
            request.reset_mock();request.return_value=b'{"Information":"No entitlement"}'
            with self.assertRaises(live_tools.ToolError):live_tools.quote('NVDA')
            request.assert_called_once()

    def test_explicit_realtime_no_daily(self):
        with patch.object(live_tools,'quote') as quote:
            r=assistant_tools.handle('Real-time stock price NVDA')
            self.assertIn('No daily or delayed price',r[0]);quote.assert_not_called()

    def test_weather_refresh(self):
        weather.CACHE.clear()
        with patch.object(weather.config,'ONLINE',True),patch.object(weather,'get',side_effect=[GEO,[RAW]*9,GEO,[RAW]*9]) as get:
            weather.report('Concord, NC');weather.report('Concord, NC')
            self.assertEqual(get.call_count,4)
        weather.CACHE.clear()

    def test_no_automatic_context(self):
        preferences.save({**preferences.get(),'remember_context':False})
        with patch.object(engine.store,'history') as hist,patch.object(engine.store,'recall') as recall,patch.object(engine.personal_memory,'relevant') as notes,patch.object(engine,'infer',return_value='Example'):
            engine.chat('Explain gravity')
            hist.assert_not_called();recall.assert_not_called();notes.assert_not_called()
