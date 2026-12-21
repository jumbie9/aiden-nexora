import unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import weather,engine,preferences
PLACE={"name":"Concord, North Carolina, United States","lat":35.40875,"lon":-80.57951,"country_code":"US","timezone":"America/New_York"}
GEO={"results":[{"name":"Concord","admin1":"North Carolina","country":"United States","country_code":"US","latitude":35.40875,"longitude":-80.57951,"timezone":"America/New_York"}]}
RAW={"current":{"time":"2026-12-16T15:00","interval":900,"temperature_2m":52.2,"apparent_temperature":49.1,"relative_humidity_2m":62,"precipitation":0.01,"wind_speed_10m":8.5,"wind_direction_10m":170,"weather_code":3},"daily":{"time":["2026-12-16","2026-12-17"],"temperature_2m_max":[55,60],"temperature_2m_min":[38,42],"weather_code":[3,61],"precipitation_probability_max":[10,70]}}
class WeatherTests(unittest.TestCase):
    def setUp(self):weather.CACHE.clear()
    def test_intent(self):
        for q in ("Weather in Concord, NC","what is the weazther in Concord, NC?","show me the live weather map for Concord, NC","What is the forecast for Concord, NC tomorrow?"):
            self.assertEqual(weather.intent(q),"Concord, NC",q)
        self.assertIsNone(weather.intent("How does weather radar work?"))
        self.assertIsNone(weather.intent("explain gravity"))
        self.assertEqual(weather.intent("what's the weather?"),"")
        self.assertEqual(weather.intent("weather near me"),"")
    def test_geo_and_regional_forecast(self):
        with patch.object(preferences,"get",return_value={"refresh_weather":False}),patch.object(weather.config,"ONLINE",True),patch.object(weather,"get",side_effect=[GEO,[RAW]*9]) as get:
            r=weather.report("Concord, NC")
            self.assertEqual(r["location"],PLACE)
            self.assertEqual(len(r["points"]),9);self.assertEqual(r["current"]["temperature"],52.2)
            self.assertEqual(r["daily"][1]["rain_chance"],70)
            self.assertEqual(get.call_args_list[0].args[1]["name"],"Concord, NC")
            self.assertEqual(len(get.call_args_list[1].args[1]["latitude"].split(",")),9)
            self.assertEqual(weather.report("Concord, NC"),r);self.assertEqual(get.call_count,2)
    def test_ambiguity(self):
        other={**GEO["results"][0],"admin1":"California"}
        with patch.object(weather,"get",return_value={"results":[GEO["results"][0],other]}):
            with self.assertRaisesRegex(weather.WeatherError,"Did you mean"):weather.locate("Concord")
    def test_missing_data(self):
        with patch.object(weather,"get",return_value=[{}]*9):
            with self.assertRaisesRegex(weather.WeatherError,"unavailable"):weather.forecast(PLACE)
    def test_chat_routes_weather_without_model(self):
        with TestClient(app) as c,patch.object(weather.config,"ONLINE",True),patch.object(weather,"get",side_effect=[GEO,[RAW]*9]),patch.object(engine,"infer") as model,patch.object(engine.research,"research") as research:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"weather in Concord, NC"})
            self.assertEqual(r.status_code,200,r.text);self.assertIn("52 degrees Fahrenheit",r.json()["answer"])
            self.assertEqual(len(r.json()["weather"]["points"]),9)
            model.assert_not_called();research.assert_not_called()
    def test_route_auth_and_offline(self):
        with TestClient(app) as c,patch.object(weather.config,"ONLINE",False):
            self.assertEqual(c.post("/api/weather",json={"location":"Concord, NC"}).status_code,401)
            self.assertEqual(c.post("/api/weather",auth=AUTH,json={"location":"Concord, NC"}).status_code,403)
            r=c.post("/api/weather",auth=AUTH,headers=HEAD,json={"location":"Concord, NC"})
            self.assertEqual(r.status_code,503);self.assertIn("disabled",r.json()["detail"])
    def test_live_failure_is_not_fabricated(self):
        with TestClient(app) as c,patch.object(weather,"report",side_effect=weather.WeatherError("Live weather service is unavailable.")):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"weather in Concord, NC"}).json()
            self.assertNotIn("weather",r);self.assertEqual(r["answer"],"Live weather service is unavailable.")
