import concurrent.futures, datetime as dt, gzip, hashlib, json, pathlib, requests
p=pathlib.Path(__file__).resolve().parent; root=p.parents[2]; sealed_dir=root/'tools/cfb/current_season_20261220'; issue=sealed_dir/'current_forecasts.json'; original=issue.read_bytes(); games=json.loads(original)['games']; events={e['id']:e for e in json.load(gzip.open(sealed_dir/'sources/slate.json.gz','rt'))['events']}; coords=json.load(open(root/'tools/nfl/week16_2026/weather_coords.json')); start=dt.datetime.now(dt.timezone.utc); ts=lambda x:dt.datetime.fromisoformat(x.replace('Z','+00:00')); games=[g for g in games if ts(g["date"])>start]; assert games; receipt={}
def get(key,url,params):
 sent=dt.datetime.now(dt.timezone.utc).isoformat(); r=requests.get(url,params=params,timeout=12); b=r.content; (p/'raw'/f'{key}.json').write_bytes(b); receipt[key]=dict(url=r.url,http=r.status_code,requested_at=sent,received_at=dt.datetime.now(dt.timezone.utc).isoformat(),sha256=hashlib.sha256(b).hexdigest());r.raise_for_status();return r.json(),r.url
def run(g):
 eid=g['event_id']; c,=events[eid]['competitions']; assert ts(g['date'])==ts(c['date']); v=c['venue']; a=v.get('address',{}); when=ts(g['date']); row=dict(event_id=eid,sport='cfb',date=g['date'],venue=v['fullName'],checked_at=start.isoformat(),weather_label='WX UNPROVEN',failed_validation=True,adjustment=None,indoor=v.get('indoor'),source_urls=[])
 if row['indoor']: return dict(row,status='indoor_venue')
 if when>=start+dt.timedelta(days=9):return dict(row,status='outside_forecast_horizon')
 if v.get('indoor') is None:return dict(row,status='roof_status_unverified')
 try:
  loc=coords.get(str(v['id'])); country=a.get('country'); city=a.get('city'); state=a.get('state')
  if loc and loc.get('name','').lower()!=str(city).lower():loc=None
  if not loc:
   country={'USA':'US','United States':'US','Bahamas':'BS'}.get(country,country)
   j,url=get(eid+'_geo','https://geocoding-api.open-meteo.com/v1/search',dict(name=city,countryCode=country,count=25,language='en')); row['source_urls'].append(url)
   picks=[x for x in j.get('results',[]) if x.get('name','').casefold()==str(city).casefold() and (not country or x.get('country_code')==country)]
   if state and country=='US':
    from zoneinfo import ZoneInfo
    states={'AL':'Alabama','FL':'Florida','LA':'Louisiana','TX':'Texas','NC':'North Carolina','AZ':'Arizona','GA':'Georgia','CA':'California','NY':'New York','NM':'New Mexico','ID':'Idaho','HI':'Hawaii','TN':'Tennessee','NV':'Nevada','SC':'South Carolina','MA':'Massachusetts','WA':'Washington'}
    if state in states:picks=[x for x in picks if x.get('admin1')==states[state]]
   if len(picks)!=1:return dict(row,status='verified_city_coordinates_unavailable')
   loc=picks[0]
  j,url=get(eid+'_forecast','https://api.open-meteo.com/v1/forecast',dict(latitude=loc['latitude'],longitude=loc['longitude'],hourly='temperature_2m,precipitation_probability,precipitation,wind_speed_10m,wind_gusts_10m',temperature_unit='fahrenheit',wind_speed_unit='mph',precipitation_unit='inch',timezone='UTC',forecast_days=10));row['source_urls'].append(url)
  h=j['hourly']; hour=when.strftime('%Y-%m-%dT%H:00');i=h['time'].index(hour); names=dict(temperature_f='temperature_2m',wind_mph='wind_speed_10m',gust_mph='wind_gusts_10m',precip_in='precipitation',precip_probability='precipitation_probability'); fields={k:h[n][i] for k,n in names.items()}; assert all(x is not None for x in fields.values());return dict(row,status='context_only_no_adjustment',hour_utc=hour,city=city,**fields)
 except (requests.RequestException,ValueError,KeyError,AssertionError):return dict(row,status='weather_unavailable')
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as x: rows=list(x.map(run,games))
assert issue.read_bytes()==original and dt.datetime.now(dt.timezone.utc)<min(ts(g['date']) for g in games)
from collections import Counter
coverage=dict(Counter(r['status'] for r in rows)); out=dict(checked_at=start.isoformat(),first_kickoff=min(g['date'] for g in games),sealed_forecast_sha256=hashlib.sha256(original).hexdigest(),coverage=coverage,numeric_adjustments=False,note='WX UNPROVEN. Previous adjustment failed validation; these are city-level forecasts, not stadium conditions or a model correction.',games=rows); (p/'weather_context.json').write_text(json.dumps(out,indent=2)+'\n');(p/'source_manifest.json').write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n'); print(coverage,rows[0]['status'],rows[0].get('temperature_f'))
