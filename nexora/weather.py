"""Dedicated live weather data. Fixed public API endpoints; never send entire chat to the provider."""
import math, re, time, threading
from datetime import datetime, timezone
import httpx
from . import config

GEO="https://geocoding-api.open-meteo.com/v1/search"
FORECAST="https://api.open-meteo.com/v1/forecast"
CURRENT="temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m,wind_direction_10m"
DAILY="weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
CACHE={};LOCK=threading.Lock()
class WeatherError(RuntimeError):pass
def intent(question):
    q=question.strip().replace("weazther","weather").replace("Weazther","Weather")
    if not re.search(r"\b(weather|forecast|temperature|radar|rain|snow)\b",q,re.I):return None
    # General educational weather questions remain normal AI queries.
    if re.match(r"\s*(why|how (?:does|do|is|are)|what causes|explain|define)\b",q,re.I):return None
    if re.search(r"\b(weather|forecast|temperature|radar|rain|snow)\b",q,re.I):
        m=re.search(r"\b(?:in|for|at|near)\s+(.+)$",q,re.I)
        if m:loc=m.group(1)
        else:
            m=re.match(r"\s*(?:(?:show(?: me)?|give me|check|live|current|today'?s|the|local)\s+)*(?:weather|forecast|temperature|radar)(?:\s+(?:map|forecast|today|tomorrow))*[\s:,]*(.*)$",q,re.I)
            if not m:
                if re.search(r"\b(weather|forecast|temperature|radar)\b",q,re.I) and re.search(r"^(?:what(?:'s| is)|show|check|give)",q,re.I):return ""
                return None
            loc=m.group(1)
        loc=re.sub(r"\s+(?:right now|today|tomorrow|this week|this weekend|next week|please|and (?:show|display).*)\s*[?!.]*$","",loc,flags=re.I).strip(" ?!.,")
        return loc if loc.lower() not in {"","here","me","my location","my area","near me"} else ""
def get(url,params):
    try:
        with httpx.Client(timeout=httpx.Timeout(12,connect=5),follow_redirects=False) as c:
            r=c.get(url,params=params);r.raise_for_status();data=r.json()
        if isinstance(data,dict) and data.get("error"):raise WeatherError("Weather provider returned an error. Please try again.")
        return data
    except (httpx.HTTPError,ValueError) as e:raise WeatherError("Live weather service is unavailable right now. Please try again.") from None
def label(p):
    return ", ".join(dict.fromkeys(str(p[k]) for k in ("name","admin1","country") if p.get(k)))
def locate(location):
    if len(location)>120 or not location.strip():raise WeatherError("Please enter a city and state or country (for example, Concord, NC).")
    # Support common US city + state abbreviations even if comma is omitted.
    location=re.sub(r"^(.+?)\s+(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IN|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|WY|DC)$",r"\1, \2",location.strip()) if "," not in location else location
    data=get(GEO,{"name":location.strip(),"count":10,"format":"json","language":"en"})
    results=data.get("results",[]) if isinstance(data,dict) else []
    if not results:raise WeatherError("Location not found. Try the city with a comma and state or country, e.g. Concord, NC.")
    p=results[0]
    if "," not in location:
        exact=[x for x in results if str(x.get("name","")).casefold()==location.strip().casefold()]
        labels=list(dict.fromkeys(label(x) for x in exact))
        if len(labels)>1:raise WeatherError("Which location did you mean? "+ "; ".join(labels[:5])+". Please include the state or country.")
    try:
        lat,lon=float(p["latitude"]),float(p["longitude"])
        if not (-90<=lat<=90 and -180<=lon<=180):raise ValueError()
    except (KeyError,TypeError,ValueError):raise WeatherError("Weather location coordinates are unavailable.") from None
    return {"name":label(p),"lat":lat,"lon":lon,"country_code":p.get("country_code",""),"timezone":p.get("timezone","auto")}
def num(v):
    return v if isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) else None
def describe(code):
    c=num(code)
    if c is None:return "Conditions unavailable"
    return {0:"Clear",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",45:"Fog",48:"Freezing fog",51:"Light drizzle",53:"Drizzle",55:"Heavy drizzle",56:"Freezing drizzle",57:"Heavy freezing drizzle",61:"Light rain",63:"Rain",65:"Heavy rain",66:"Freezing rain",67:"Heavy freezing rain",71:"Light snow",73:"Snow",75:"Heavy snow",77:"Snow grains",80:"Light showers",81:"Showers",82:"Heavy showers",85:"Snow showers",86:"Heavy snow showers",95:"Thunderstorm",96:"Thunderstorm with hail",99:"Thunderstorm with heavy hail"}.get(c,"Conditions unavailable")
def current(data):
    c=data.get("current") or {}
    if not isinstance(c,dict):c={}
    return {"time":str(c.get("time","")),"interval_seconds":num(c.get("interval")),"temperature":num(c.get("temperature_2m")),"feels_like":num(c.get("apparent_temperature")),"humidity":num(c.get("relative_humidity_2m")),"precipitation":num(c.get("precipitation")),"wind":num(c.get("wind_speed_10m")),"wind_direction":num(c.get("wind_direction_10m")),"condition":describe(c.get("weather_code"))}
def forecast(place):
    lat,lon=place["lat"],place["lon"]
    # Center plus a 3x3 regional grid; longitude spacing adjusts for latitude.
    dlat=.50;dlon=min(2.8,.55/max(.22,math.cos(math.radians(lat))))
    coords=[(lat,lon)]
    for a in (-1,0,1):
        for b in (-1,0,1):
            if a or b:coords.append((max(-89.9,min(89.9,lat+a*dlat)),(lon+b*dlon+180)%360-180))
    params={"latitude":",".join(f"{a:.5f}" for a,b in coords),"longitude":",".join(f"{b:.5f}" for a,b in coords),"current":CURRENT,"daily":DAILY,"temperature_unit":"fahrenheit","wind_speed_unit":"mph","precipitation_unit":"inch","timezone":place["timezone"],"forecast_days":7}
    raw=get(FORECAST,params)
    if not isinstance(raw,list) or len(raw)!=len(coords) or not all(isinstance(x,dict) for x in raw):raise WeatherError("Weather provider returned incomplete regional data. Try again.")
    c=current(raw[0])
    if c["temperature"] is None or not c["time"]:raise WeatherError("Current temperature or timestamp is unavailable for this location.")
    d=raw[0].get("daily") or {}; days=[]
    def val(key,i):
        v=d.get(key,[]);return v[i] if isinstance(v,list) and len(v)>i else None
    for i,x in enumerate(d.get("time",[])[:7]):
        days.append({"date":str(x),"high":num(val("temperature_2m_max",i)),"low":num(val("temperature_2m_min",i)),"rain_chance":num(val("precipitation_probability_max",i)),"condition":describe(val("weather_code",i))})
    points=[{"lat":a,"lon":b,**current(x)} for (a,b),x in zip(coords,raw)]
    return {"location":place,"current":c,"daily":days,"points":points,"source":"Open-Meteo","fetched_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),"map_type":"Current weather-model estimates, not radar observations"}
def report(location):
    if not config.ONLINE:raise WeatherError("Live weather is disabled because network research is off. Set AETHER_WEB=1 or NEXORA_WEB=1.")
    key=location.casefold().strip()
    with LOCK:
        cached=CACHE.get(key)
        if cached and time.monotonic()-cached[0]<180:return cached[1]
    data=forecast(locate(location))
    with LOCK:
        if len(CACHE)>=32:CACHE.pop(next(iter(CACHE)))
        CACHE[key]=(time.monotonic(),data)
    return data
def answer(data):
    c=data["current"];name=data["location"]["name"]
    s=f"Here is the current weather for {name}: {c['condition']}, {round(c['temperature'])} degrees Fahrenheit."
    if c["feels_like"] is not None:s+=f" Feels like {round(c['feels_like'])} degrees."
    if c["wind"] is not None:s+=f" Wind {round(c['wind'])} miles per hour."
    if c["humidity"] is not None:s+=f" Humidity {round(c['humidity'])} percent."
    if data["daily"]:
        day=data["daily"][0]
        if day["high"] is not None and day["low"] is not None:s+=f" Today's high is {round(day['high'])} and low is {round(day['low'])} degrees."
    return s+" The forecast and regional weather map are displayed below."
