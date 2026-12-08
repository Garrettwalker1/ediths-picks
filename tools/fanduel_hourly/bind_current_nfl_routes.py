"""Current NFL route binding from metadata only. Quotes remain unread until binding.
Unique current team pair and same UTC calendar date required. Use the earlier
book/schedule kickoff as cutoff; never extend pregame eligibility by book clock.
Record both times explicitly, including mismatch. No old capture is revised.
"""
import datetime,json,pathlib
from update import match
D=lambda s:datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
def bind(repo,metadata):
 r=pathlib.Path(repo);j=json.loads((r/'tools/nfl/current_season_20261208/sources/week14.json').read_text());games=[]
 for e in j['events']:
  c=e['competitions'][0]['competitors'];a=next(x for x in c if x['homeAway']=='away');h=next(x for x in c if x['homeAway']=='home');games.append(dict(away=a['team']['displayName'],home=h['team']['displayName'],event_id=e['id'],kickoff=e['date']))
 active=json.loads((r/'tools/nfl/current_season_20261208/current_forecasts.json').read_text())['games'];assert {str(g['event_id'])for g in active}=={str(g['event_id'])for g in games}
 accepted=[];rejected=[]
 for q in metadata['items']:
  found=[g for g in games if match(q['away'],g['away'])and match(q['home'],g['home'])]
  if len(found)!=1:rejected.append(dict(q,reason='unmatched or ambiguous current pair'));continue
  g=found[0];book=D(q['kickoff']);schedule=D(g['kickoff']);cutoff=min(book,schedule)
  if book.date()!=schedule.date():rejected.append(dict(q,reason='book/schedule date conflict'));continue
  if cutoff<=D(metadata['at']):rejected.append(dict(q,reason='started under earlier cutoff'));continue
  accepted.append(dict(q,event_id=str(g['event_id']),kickoff=cutoff.isoformat(),book_kickoff=q['kickoff'],schedule_kickoff=g['kickoff'],clock_difference_seconds=(book-schedule).total_seconds()))
 return dict(observed_at=metadata['at'],accepted=accepted,rejected=rejected,rule='unique current team pair, sameUTCdate, earlier book/schedule cutoff; both source clocks retained')
