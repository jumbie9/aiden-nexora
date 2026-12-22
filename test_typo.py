import unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import typing,weather,engine
GEO={"results":[{"name":"Salisbury","admin1":"North Carolina","country":"United States","country_code":"US","latitude":35.67,"longitude":-80.47,"timezone":"America/New_York"},{"name":"Salisbury","admin1":"Maryland","country":"United States","country_code":"US","latitude":38.36,"longitude":-75.60,"timezone":"America/New_York"}]}
class TypoTests(unittest.TestCase):
    def test_routing_preserves_place_spelling_for_geocoder(self):
        self.assertEqual(typing.routing_text("waht is teh weahter in Salisburry nc"),"what is the weather in Salisburry nc")
        self.assertEqual(typing.distance("salisburry","salisbury"),1)
        self.assertEqual(typing.distance("sailsbury","salisbury"),1)
    def test_fuzzy_weather_location_with_state(self):
        with patch.object(weather,"get",return_value=GEO):
            x=weather.locate("Salisburry nc")
            self.assertEqual(x["name"],"Salisbury, North Carolina, United States")
            self.assertEqual(x["corrected_from"],"Salisburry")
    def test_ambiguous_fuzzy_location_not_guessed(self):
        with patch.object(weather,"get",return_value=GEO):
            with self.assertRaises(weather.AmbiguousLocation):weather.locate("Salisburry")
    def test_weather_typo_chat_routed(self):
        from test_weather import RAW,PLACE
        with TestClient(app) as c,patch.object(weather,"report",return_value={"location":PLACE,"current":{"temperature":52,"condition":"Cloudy","feels_like":None,"wind":None,"humidity":None},"daily":[]}) as lookup,patch.object(engine,"infer") as model:
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"waht is teh weahter in Salisburry nc"}).json()
            lookup.assert_called_once_with("Salisburry nc");model.assert_not_called();self.assertIn("weather",r)
    def test_original_general_message_preserved(self):
        with TestClient(app) as c,patch.object(engine,"infer",return_value="I understand.") as model,patch.object(engine.research,"research") as web:
            c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"waht do yuo thnik of my idea?"})
            self.assertIn("waht do yuo thnik of my idea?",model.call_args.args[0][1]["content"]);web.assert_not_called()
