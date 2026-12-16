import unittest
from unittest.mock import patch
from test_nexora import app,TestClient,AUTH,HEAD
from nexora import weather
GEO={"results":[{"name":"Salisbury","admin1":"North Carolina","country":"United States","country_code":"US","latitude":35.67,"longitude":-80.47,"timezone":"America/New_York"}]}
CENSUS={"features":[{"attributes":{"BASENAME":"Salisbury","STATE":"37","CENTLAT":"35.67","CENTLON":"-80.47"}}]}
POINTS={"properties":{"forecastHourly":"https://api.weather.gov/gridpoints/GSP/110,75/forecast/hourly","forecast":"https://api.weather.gov/gridpoints/GSP/110,75/forecast","timeZone":"America/New_York"}}
HOUR={"properties":{"periods":[{"startTime":"2026-12-16T16:00:00-05:00","temperature":51,"temperatureUnit":"F","windSpeed":"8 mph","shortForecast":"Mostly Sunny","relativeHumidity":{"value":50},"probabilityOfPrecipitation":{"value":5}}]}}
DAY={"properties":{"periods":[{"startTime":"2026-12-16T06:00:00-05:00","isDaytime":True,"temperature":55,"temperatureUnit":"F","shortForecast":"Sunny","probabilityOfPrecipitation":{"value":5}},{"startTime":"2026-12-16T18:00:00-05:00","isDaytime":False,"temperature":38,"temperatureUnit":"F","shortForecast":"Clear","probabilityOfPrecipitation":{"value":2}}]}}
class FailoverTests(unittest.TestCase):
    def setUp(self):weather.CACHE.clear()
    def test_salisbury_both_open_meteo_endpoints_fail(self):
        def call(url,params):
            if "open-meteo" in url:raise weather.ProviderError("Open-Meteo returned HTTP 503.")
            if "tigerweb" in url:
                self.assertIn("STATE='37'",params["where"]);self.assertIn("SALISBURY",params["where"]);return CENSUS
            if url.endswith("/forecast/hourly"):return HOUR
            if url.endswith("/forecast"):return DAY
            if "/points/" in url:return POINTS
            raise AssertionError(url)
        with TestClient(app) as c,patch.object(weather.config,"ONLINE",True),patch.object(weather,"get",side_effect=call):
            r=c.post("/api/chat",auth=AUTH,headers=HEAD,json={"question":"what is the weather in Salisbury, NC"}).json()
            self.assertIn("Salisbury, North Carolina",r["answer"]);self.assertIn("current-hour forecast",r["answer"])
            d=r["weather"];self.assertTrue(d["source"].startswith("NOAA"));self.assertEqual(d["current"]["temperature"],51);self.assertEqual(len(d["points"]),1);self.assertEqual(d["daily"][0]["low"],38);self.assertEqual(d["precipitation_mode"],"probability");self.assertTrue(d["diagnostics"])
    def test_forecast_only_failure_uses_noaa(self):
        def call(url,params):
            if url==weather.GEO:return GEO
            if url==weather.FORECAST:raise weather.ProviderError("Open-Meteo returned HTTP 429.")
            if url.endswith("/forecast/hourly"):return HOUR
            if url.endswith("/forecast"):return DAY
            if "/points/" in url:return POINTS
            raise AssertionError(url)
        with patch.object(weather.config,"ONLINE",True),patch.object(weather,"get",side_effect=call):
            r=weather.report("Salisbury, NC");self.assertTrue(r["source"].startswith("NOAA"));self.assertIn("429",r["diagnostics"][0])
    def test_refuses_untrusted_nws_link(self):
        with self.assertRaises(weather.ProviderError):weather.nws_path("https://evil.invalid/gridpoints/GSP/1,2/forecast",r"/gridpoints/.*")
    def test_non_us_no_us_fallback(self):
        with patch.object(weather.config,"ONLINE",True),patch.object(weather,"locate",side_effect=weather.ProviderError("geocoder unavailable")),patch.object(weather,"census_locate") as us:
            with self.assertRaisesRegex(weather.WeatherError,"geocoder unavailable"):weather.report("Paris, France")
            us.assert_not_called()
    def test_single_point_retry_if_multi_bad(self):
        from test_weather import RAW,PLACE
        with patch.object(weather,"get",side_effect=[weather.ProviderError("Open-Meteo forecast returned HTTP 400."),RAW]) as get:
            r=weather.forecast(PLACE);self.assertEqual(len(r["points"]),1);self.assertNotIn(",",get.call_args.args[1]["latitude"])
    def test_all_providers_fail_is_explicit(self):
        with patch.object(weather.config,"ONLINE",True),patch.object(weather,"get",side_effect=weather.ProviderError("provider HTTP 503")):
            with self.assertRaisesRegex(weather.WeatherError,"provider HTTP 503"):weather.report("Salisbury, NC")
