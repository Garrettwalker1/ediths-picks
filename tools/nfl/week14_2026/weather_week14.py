"""Week14 outdoor kickoff-hour forecast context from Open-Meteo. Context only, no numeric adjustment."""
import json,pathlib,datetime,requests,urllib.parse
P=pathlib.Path(__file__).parent;R=P.parents[2];out=P/'weather_sources_20261208';out.mkdir(exist_ok=True)
ev=json.load(open(R/'tools/nfl/current_season_20261208/sources/week14.json'))['events']
old=json.load(open(P.parent/'week13_2026/weather_coords.json'));coords=dict(old);now=datetime.datetime.now(datetime.timezone.utc).isoformat();rows=[];reqs={}
STATE={'Foxborough':'Massachusetts'}
for e in ev:
 c=e['competitions'][0];v=c['venue'];vid=str(v['id']);base=dict(event_id=e['id'],sport='nfl',date=c['date'],venue=v['fullName'],checked_at=now)
 if v.get('indoor'):rows.append(dict(base,indoor=True,status='context_only_no_adjustment',reason=None,adjustment=None));continue
 if vid not in coords:
  city=v['address']['city'];st=v['address'].get('state');g=requests.get('https://geocoding-api.open-meteo.com/v1/search',params=dict(name=city,count=20,language='en',format='json'),timeout=60).json().get('results',[])
  us=[x for x in g if x.get('country_code')=='US'];m=[x for x in us if st and x.get('admin1_id') is not None and x.get('admin1','')[:2]]or us
  ab={'MA':'Massachusetts','OH':'Ohio','FL':'Florida','NJ':'New Jersey','PA':'Pennsylvania','MD':'Maryland','NC':'North Carolina','CA':'California','WA':'Washington','WI':'Wisconsin','FL ':'Florida'}
  m=[x for x in us if x.get('admin1')==ab.get(st)] or us
  x=m[0];coords[vid]=dict(latitude=x['latitude'],longitude=x['longitude'],name=x['name'],admin1=x.get('admin1'),resolution='city forecast, not stadium microclimate',geocoding_source='Open-Meteo geocoding')
 k=coords[vid];url='https://api.open-meteo.com/v1/forecast?'+urllib.parse.urlencode(dict(latitude=k['latitude'],longitude=k['longitude'],hourly='temperature_2m,precipitation_probability,precipitation,wind_speed_10m,wind_gusts_10m',temperature_unit='fahrenheit',wind_speed_unit='mph',precipitation_unit='inch',timezone='UTC',forecast_days=10))
 r=requests.get(url,timeout=60);r.raise_for_status();j=r.json();(out/f"{e['id']}_forecast.json").write_bytes(r.content)
 kick=datetime.datetime.fromisoformat(c['date'].replace('Z','+00:00')).replace(minute=0,second=0,microsecond=0).strftime('%Y-%m-%dT%H:00');h=j['hourly'];i=h['time'].index(kick)
 rows.append(dict(base,indoor=False,status='context_only_no_adjustment',adjustment=None,city=k['name'],admin1=k['admin1'],latitude=k['latitude'],longitude=k['longitude'],forecast_hour_utc=kick,temperature_f=h['temperature_2m'][i],wind_mph=h['wind_speed_10m'][i],gust_mph=h['wind_gusts_10m'][i],precip_in=h['precipitation'][i],precip_probability=h['precipitation_probability'][i],source_url=url,raw_source_path=f"tools/nfl/week14_2026/weather_sources_20261208/{e['id']}_forecast.json",note='City-resolution forecast near kickoff. Not stadium microclimate, roof confirmation or model correction.'));reqs[e['id']]=dict(url=url,coords=k)
(P/'weather_coords.json').write_text(json.dumps(coords,indent=1)+'\n');(P/'weather_forecast_requests.json').write_text(json.dumps(reqs,indent=1)+'\n')
cov=dict(rows=len(rows),weather_forecasts=sum(1 for r in rows if 'temperature_f' in r),indoor_no_forecast=sum(1 for r in rows if r.get('indoor')),roof_unverified=0,missing=0)
(P/'weather_context.json').write_text(json.dumps(dict(checked_at=now,coverage=cov,games=rows,numeric_adjustments=False),indent=1)+'\n');print(cov)
