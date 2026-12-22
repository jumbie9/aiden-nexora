"""Dedicated live weather data. Fixed public API endpoints; never send entire chat to the provider."""
import math, re, time, threading, concurrent.futures, os
from urllib.parse import urlsplit
from datetime import datetime, timezone
import httpx
from . import config, typing

GEO="https://geocoding-api.open-meteo.com/v1/search"
FORECAST="https://api.open-meteo.com/v1/forecast"
CURRENT="temperature_2m,apparent_temperature,relative_humidity_2m,precipitation,weather_code,wind_speed_10m,wind_direction_10m"
DAILY="weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max"
CACHE={};LOCK=threading.Lock()
class WeatherError(RuntimeError):pass
class ProviderError(WeatherError):pass
class LocationError(WeatherError):pass
class AmbiguousLocation(LocationError):pass
CENSUS="https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/Places_CouSub_ConCity_SubMCD/MapServer"
NWS="https://api.weather.gov"
# US postal abbreviation, Census state FIPS code, state name.
STATES=dict((a,(b,c)) for a,b,c in [("AL","01","Alabama"),("AK","02","Alaska"),("AZ","04","Arizona"),("AR","05","Arkansas"),("CA","06","California"),("CO","08","Colorado"),("CT","09","Connecticut"),("DE","10","Delaware"),("DC","11","District of Columbia"),("FL","12","Florida"),("GA","13","Georgia"),("HI","15","Hawaii"),("ID","16","Idaho"),("IL","17","Illinois"),("IN","18","Indiana"),("IA","19","Iowa"),("KS","20","Kansas"),("KY","21","Kentucky"),("LA","22","Louisiana"),("ME","23","Maine"),("MD","24","Maryland"),("MA","25","Massachusetts"),("MI","26","Michigan"),("MN","27","Minnesota"),("MS","28","Mississippi"),("MO","29","Missouri"),("MT","30","Montana"),("NE","31","Nebraska"),("NV","32","Nevada"),("NH","33","New Hampshire"),("NJ","34","New Jersey"),("NM","35","New Mexico"),("NY","36","New York"),("NC","37","North Carolina"),("ND","38","North Dakota"),("OH","39","Ohio"),("OK","40","Oklahoma"),("OR","41","Oregon"),("PA","42","Pennsylvania"),("RI","44","Rhode Island"),("SC","45","South Carolina"),("SD","46","South Dakota"),("TN","47","Tennessee"),("TX","48","Texas"),("UT","49","Utah"),("VT","50","Vermont"),("VA","51","Virginia"),("WA","53","Washington"),("WV","54","West Virginia"),("WI","55","Wisconsin"),("WY","56","Wyoming")])
def us_location(location):
    parts=[x.strip() for x in location.split(",")]
    if len(parts)>=2:
        city,qual=parts[0],parts[1]
    else:
        match=re.match(r"^(.+?)\s+([A-Za-z]{2})$",location.strip())
        if match:city,qual=match.groups()
        else:
            for abbr,(fips,name) in sorted(STATES.items(),key=lambda x:-len(x[1][1])):
                if location.casefold().endswith(" "+name.casefold()):
                    city=location[:-len(name)].strip()
                    if city:return city,abbr,fips,name
            return None
    for abbr,(fips,name) in STATES.items():
        if qual.upper()==abbr or qual.casefold()==name.casefold():return city,abbr,fips,name
    return None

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
                if re.search(r"\b(weather|forecast|temperature|radar)\b",q,re.I) and re.search(r"^(?:what(?:'s| is)|show|check|give)",q,re.I):
                    tail=re.split(r"\b(?:weather|forecast|temperature|radar)\b",q,maxsplit=1,flags=re.I)[-1].strip()
                    tail=re.sub(r"^(?:(?:like|map|today|tomorrow|for|in|at|near)\s+)*","",tail,flags=re.I)
                    return tail.strip(" ?!.,") if tail.strip(" ?!.,").lower() not in {"","like","today","tomorrow","right now","here","near me"} else ""
                return None
            loc=m.group(1)
        loc=re.sub(r"\s+(?:right now|today|tomorrow|this week|this weekend|next week|please|and (?:show|display).*)\s*[?!.]*$","",loc,flags=re.I).strip(" ?!.,")
        return loc if loc.lower() not in {"","here","me","my location","my area","near me"} else ""
def get(url,params):
    host=urlsplit(url).hostname
    provider={"geocoding-api.open-meteo.com":"Open-Meteo geocoding","api.open-meteo.com":"Open-Meteo forecast","tigerweb.geo.census.gov":"US Census geocoding","api.weather.gov":"NOAA/NWS"}.get(host,"Weather provider")
    headers={"User-Agent":"AidenAether/3.0 personal weather assistant","Accept":"application/geo+json, application/json" if host=="api.weather.gov" else "application/json"}
    contact=os.getenv("AETHER_WEATHER_CONTACT","").strip()
    if contact and "\r" not in contact and "\n" not in contact:headers["User-Agent"]+=" ("+contact[:160]+")"
    try:
        with httpx.Client(timeout=httpx.Timeout(7,connect=4),follow_redirects=False,headers=headers) as c:
            r=c.get(url,params=params);r.raise_for_status();data=r.json()
        if isinstance(data,dict) and data.get("error"):raise ProviderError(provider+" returned an API error.")
        return data
    except httpx.HTTPStatusError as e:raise ProviderError(provider+" returned HTTP "+str(e.response.status_code)+".") from None
    except httpx.TimeoutException:raise ProviderError(provider+" timed out.") from None
    except httpx.HTTPError:raise ProviderError(provider+" connection failed.") from None
    except (ValueError,TypeError):raise ProviderError(provider+" returned invalid JSON.") from None
def label(p):
    return ", ".join(dict.fromkeys(str(p[k]) for k in ("name","admin1","country") if p.get(k)))
def choose_candidate(query,results):
    names=[str(r.get("name","")) for r in results if r.get("name")]
    ranked=typing.rank_names(query,names)
    if not ranked:return None
    best=ranked[0][0]
    contenders=[name for dist,name in ranked if dist==best]
    matches=[r for r in results if r.get("name") in contenders]
    distinct=list(dict.fromkeys(label(x) for x in matches))
    if len(distinct)>1:raise AmbiguousLocation("Did you mean "+ " or ".join(distinct[:4])+"? Please confirm the city and state or country.")
    return matches[0] if matches else None
def locate(location):
    if len(location)>120 or not location.strip():raise WeatherError("Please enter a city and state or country (for example, Concord, NC).")
    us=us_location(location)
    if us:
        city,abbr,fips,state=us
        location=f"{city}, {abbr}"
    else:city=location.split(",",1)[0].strip()
    data=get(GEO,{"name":location.strip(),"count":10,"format":"json","language":"en"})
    results=data.get("results",[]) if isinstance(data,dict) else []
    def candidates(rows):
        if us:return [r for r in rows if str(r.get("admin1","")).casefold()==state.casefold() and r.get("country_code")=="US"]
        if "," in location:
            qual=location.split(",",1)[1].strip().casefold()
            return [r for r in rows if qual in {str(r.get("country","")).casefold(),str(r.get("country_code","")).casefold(),str(r.get("admin1","")).casefold()}]
        return rows
    p=choose_candidate(city,candidates(results))
    if p is None and us:
        data=get(GEO,{"name":city,"countryCode":"US","count":100,"format":"json","language":"en"})
        p=choose_candidate(city,candidates(data.get("results",[]) if isinstance(data,dict) else []))
    if p is None:raise LocationError("I couldn't confidently find that location. Try the city and state or country, for example Salisbury, NC.")
    try:
        lat,lon=float(p["latitude"]),float(p["longitude"])
        if not (-90<=lat<=90 and -180<=lon<=180):raise ValueError()
    except (KeyError,TypeError,ValueError):raise WeatherError("Weather location coordinates are unavailable.") from None
    return {"name":label(p),"lat":lat,"lon":lon,"country_code":p.get("country_code",""),"timezone":p.get("timezone","auto"),**({"corrected_from":city} if city.casefold()!=str(p.get("name","")).casefold() else {})}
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
    try:raw=get(FORECAST,params)
    except ProviderError as e:
        if "HTTP 400" not in str(e):raise
        raw=None
    if not isinstance(raw,list) or len(raw)!=len(coords) or not all(isinstance(x,dict) for x in raw):
        one={**params,"latitude":f"{lat:.5f}","longitude":f"{lon:.5f}"}
        single=get(FORECAST,one)
        if not isinstance(single,dict):raise WeatherError("Weather provider returned incomplete regional data.")
        raw=[single];coords=[(lat,lon)]
    c=current(raw[0])
    if c["temperature"] is None or not c["time"]:raise WeatherError("Current temperature or timestamp is unavailable for this location.")
    d=raw[0].get("daily") or {}; days=[]
    def val(key,i):
        v=d.get(key,[]);return v[i] if isinstance(v,list) and len(v)>i else None
    for i,x in enumerate(d.get("time",[])[:7]):
        days.append({"date":str(x),"high":num(val("temperature_2m_max",i)),"low":num(val("temperature_2m_min",i)),"rain_chance":num(val("precipitation_probability_max",i)),"condition":describe(val("weather_code",i))})
    points=[{"lat":a,"lon":b,**current(x)} for (a,b),x in zip(coords,raw)]
    return {"location":place,"current":c,"daily":days,"points":points,"source":"Open-Meteo","source_url":"https://open-meteo.com/","data_kind":"Current model estimate","fetched_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),"map_type":"Current weather-model estimates, not radar observations" if len(points)>1 else "Current model estimate at the selected city; regional readings unavailable"}
def census_locate(location):
    us=us_location(location)
    if not us:raise LocationError("US backup requires a city and state, for example Salisbury, NC.")
    city,abbr,fips,state=us
    if len(city)>80 or not re.fullmatch(r"[A-Za-z0-9 .’'\-]+",city):raise LocationError("Please enter a valid US city and state.")
    # Parameterized transport; escape string literal within ArcGIS where expression.
    city_literal=city.upper().replace("'","''")
    params={"where":f"STATE='{fips}' AND UPPER(BASENAME)='{city_literal}'","outFields":"BASENAME,STATE,CENTLAT,CENTLON","returnGeometry":"false","f":"json","resultRecordCount":5}
    for layer in (4,5):
        data=get(f"{CENSUS}/{layer}/query",params)
        for f in data.get("features",[]) if isinstance(data,dict) else []:
            a=f.get("attributes",{})
            try:
                if str(a.get("STATE"))!=fips or str(a.get("BASENAME","")).casefold()!=city.casefold():continue
                lat,lon=float(a["CENTLAT"]),float(a["CENTLON"])
                if not (-90<=lat<=90 and -180<=lon<=180):continue
                return {"name":f"{a['BASENAME']}, {state}, United States","lat":lat,"lon":lon,"country_code":"US","timezone":"local time","geocoder":"US Census"}
            except (KeyError,ValueError,TypeError):continue
    # Bounded state-local candidate search; cannot silently switch states.
    if len(city)>=4:
        prefix=re.sub(r"[^A-Za-z0-9]","",city[:2]).upper()
        if len(prefix)==2:
            found=[]
            for layer in (4,5):
                q={**params,"where":f"STATE='{fips}' AND UPPER(BASENAME) LIKE '{prefix}%'","resultRecordCount":200}
                data=get(f"{CENSUS}/{layer}/query",q)
                if data.get("exceededTransferLimit"):continue
                for feature in data.get("features",[]):
                    row=feature.get("attributes",{})
                    if str(row.get("STATE"))==fips and row.get("BASENAME"):found.append(row)
            ranked=typing.rank_names(city,[str(x["BASENAME"]) for x in found])
            if ranked:
                best=ranked[0][0];matches=[name for dist,name in ranked if dist==best]
                if len(matches)>1:raise AmbiguousLocation("Did you mean "+" or ".join(matches[:4])+", "+state+"? Please confirm.")
                for row in found:
                    if row["BASENAME"]!=matches[0]:continue
                    try:
                        lat,lon=float(row["CENTLAT"]),float(row["CENTLON"])
                        if not (-90<=lat<=90 and -180<=lon<=180):continue
                        return {"name":f"{row['BASENAME']}, {state}, United States","lat":lat,"lon":lon,"country_code":"US","timezone":"local time","geocoder":"US Census","corrected_from":city}
                    except (ValueError,TypeError,KeyError):continue
    raise LocationError("US Census could not locate the requested city in that state.")
def nws_path(url,pattern):
    p=urlsplit(str(url))
    if p.scheme!="https" or p.netloc!="api.weather.gov" or p.query or p.fragment or not re.fullmatch(pattern,p.path):raise ProviderError("NOAA/NWS returned an unexpected endpoint.")
    return str(url)
def deg_f(value,unit):
    v=num(value)
    if v is None:return None
    return v*9/5+32 if str(unit).lower().endswith(("degc",":celsius")) or unit=="C" else v if str(unit).lower().endswith(("degf",":fahrenheit")) or unit=="F" else None
def nws_daily(periods):
    days={}
    for p in periods:
        if not isinstance(p,dict):continue
        date=str(p.get("startTime",""))[:10]
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",date):continue
        d=days.setdefault(date,{"date":date,"high":None,"low":None,"rain_chance":None,"condition":str(p.get("shortForecast","Unavailable"))})
        temp=deg_f(p.get("temperature"),p.get("temperatureUnit"))
        if p.get("isDaytime"):d["high"]=temp;d["condition"]=str(p.get("shortForecast","Unavailable"))
        else:d["low"]=temp
        chance=num((p.get("probabilityOfPrecipitation") or {}).get("value"))
        if chance is not None:d["rain_chance"]=max(chance,d["rain_chance"] or 0)
    return list(days.values())[:7]
def nws_forecast(place):
    lat,lon=place["lat"],place["lon"]
    raw=get(f"{NWS}/points/{lat:.4f},{lon:.4f}",{})
    props=raw.get("properties",{}) if isinstance(raw,dict) else {}
    hourly_url=nws_path(props.get("forecastHourly"),r"/gridpoints/[A-Z]{3}/-?\d+,-?\d+/forecast/hourly")
    daily_url=nws_path(props.get("forecast"),r"/gridpoints/[A-Z]{3}/-?\d+,-?\d+/forecast")
    # Required hourly data and optional daily forecast requests run together.
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        h=pool.submit(get,hourly_url,{})
        d=pool.submit(get,daily_url,{})
        hourly=h.result()
        try:daily=d.result()
        except WeatherError:daily={}
    periods=hourly.get("properties",{}).get("periods",[])
    if not periods:raise ProviderError("NOAA/NWS returned no hourly forecast periods.")
    p=periods[0];temp=deg_f(p.get("temperature"),p.get("temperatureUnit"))
    if temp is None or not p.get("startTime"):raise ProviderError("NOAA/NWS returned no valid forecast temperature.")
    m=re.search(r"\d+(?:\.\d+)?",str(p.get("windSpeed","")))
    c={"temperature":temp,"time":str(p["startTime"]),"interval_seconds":3600,"feels_like":None,"humidity":num((p.get("relativeHumidity") or {}).get("value")),"wind":float(m.group()) if m else None,"wind_direction":None,"precipitation":None,"rain_chance":num((p.get("probabilityOfPrecipitation") or {}).get("value")),"condition":str(p.get("shortForecast","Conditions unavailable"))}
    # The backup is an hourly forecast, not an observed station reading.
    kind="Current-hour forecast estimate";point={"lat":lat,"lon":lon,**c}
    if props.get("timeZone"):place={**place,"timezone":props["timeZone"]}
    return {"location":place,"current":c,"daily":nws_daily(daily.get("properties",{}).get("periods",[])),"points":[point],"source":"NOAA / National Weather Service","source_url":"https://www.weather.gov/","data_kind":kind,"fetched_at":datetime.now(timezone.utc).isoformat(timespec="seconds"),"map_type":"Current-hour forecast at the selected city; regional readings unavailable","precipitation_mode":"probability"}
def report(location):
    from . import preferences
    if not config.ONLINE:raise WeatherError("Live weather is disabled because network research is off. Set AETHER_WEB=1 or NEXORA_WEB=1.")
    key=location.casefold().strip()
    with LOCK:
        cached=CACHE.get(key)
        if cached and not preferences.get()["refresh_weather"] and time.monotonic()-cached[0]<180:return cached[1]
    diagnostics=[];place=None
    try:place=locate(location)
    except AmbiguousLocation:raise
    except LocationError as e:
        if not us_location(location):raise
        diagnostics.append(str(e))
    except WeatherError as e:diagnostics.append(str(e))
    if place is None and us_location(location):
        try:place=census_locate(location)
        except AmbiguousLocation:raise
        except WeatherError as e:diagnostics.append(str(e))
    if not place:raise WeatherError("Weather location lookup failed: "+" ".join(diagnostics)+" Try again with city and state/country.")
    data=None
    # Census location timezone is initially unknown; Open-Meteo can resolve it automatically.
    if place.get("timezone")=="local time":place={**place,"timezone":"auto"}
    try:data=forecast(place)
    except WeatherError as e:diagnostics.append(str(e))
    if data is None and place.get("country_code")=="US":
        try:data=nws_forecast(place)
        except WeatherError as e:diagnostics.append(str(e))
    if data is None:raise WeatherError("Live weather could not be retrieved. "+" ".join(diagnostics)+" Check Render logs or try again later.")
    data["diagnostics"]=diagnostics
    with LOCK:
        if len(CACHE)>=32:CACHE.pop(next(iter(CACHE)))
        CACHE[key]=(time.monotonic(),data)
    return data
def answer(data):
    c=data["current"];name=data["location"]["name"]
    s=f"Here is the "+("current-hour forecast" if data.get("source","").startswith("NOAA") else "current weather estimate")+f" for {name}: {c['condition']}, {round(c['temperature'])} degrees Fahrenheit."
    if c["feels_like"] is not None:s+=f" Feels like {round(c['feels_like'])} degrees."
    if c["wind"] is not None:s+=f" Wind {round(c['wind'])} miles per hour."
    if c["humidity"] is not None:s+=f" Humidity {round(c['humidity'])} percent."
    if data["daily"]:
        day=data["daily"][0]
        if day["high"] is not None and day["low"] is not None:s+=f" Today's high is {round(day['high'])} and low is {round(day['low'])} degrees."
    return ("I matched "+data["location"]["corrected_from"]+" to "+name+". " if data["location"].get("corrected_from") else "")+s+" The available forecast and weather map are displayed below."
