import json,re,pathlib,hashlib,gzip,datetime
R=pathlib.Path('/tmp/edith'); T=R/'tools/cfb'; F=T/'current_season_20261230'; W=T/'week_daily_20261230'; P=T/'current_season_20261229'
now=datetime.datetime.now(datetime.timezone.utc).isoformat()
rank=json.load(open(W/'power_ratings.json')); fc=json.load(open(F/'current_forecasts.json')); inj=json.load(open(F/'injury_designations.json'))
# grade prior sealed issue on the two new finals
post={e['id']:e for e in json.load(gzip.open(W/'sources/postseason-week1.json.gz'))['events']}
old=json.load(open(P/'current_forecasts.json')); rows=[]
for g in old['games']:
    if g['event_id'] not in ('401874424','401874425','401874426'): continue
    s={x['homeAway']:int(x['score']) for x in post[g['event_id']]['competitions'][0]['competitors']}; m=s['home']-s['away']
    rows.append(dict(event_id=g['event_id'],home=g['home'],away=g['away'],home_score=s['home'],away_score=s['away'],actual_home_margin=m,original_raw_home_margin=g['raw_margin_home'],original_display_home_margin=g['display_margin_home'],absolute_error=abs(g['raw_margin_home']-m),winner_correct=(g['raw_margin_home']>0)==(m>0)))
assert len(rows)==3
grade=dict(scope='Descriptive original-issue outcomes only; no post-start recomputation or closing line.',original_sha256=hashlib.sha256((P/'current_forecasts.json').read_bytes()).hexdigest(),games=rows,winners=sum(r['winner_correct'] for r in rows),mae=sum(r['absolute_error'] for r in rows)/3,graded_at=now)
assert grade['original_sha256']==(P/'forecast_seal.sha256').read_text().split()[0]
(W/'prior_sealed_dec29_grade_dec30.json').write_text(json.dumps(grade,indent=2)+'\n')
cutoff='932 verified 2026 FBS-involving finals through the Dec 30 check; East Carolina at South Carolina, Oklahoma State at Clemson and Houston at Oregon added. 14 named future FBS-vs-FBS matchups; three unresolved slots not forecast.'
sec=inj['coverage']['secondary_only_teams']; pend=inj['coverage']['pending_CFP_entries']; prim=inj['coverage']['primary_teams']; un=inj['coverage']['unmatched_teams']
limits=f'Official CFP reports cover {prim} teams in four games; secondary reports cover {sec} teams, with no official game-day designations for them; {un} teams have no matched report. Unlisted is not healthy; no numerical injury adjustment.'
md=fc['metadata']; md.update(version='CFB-current-season-SOS-record-player-20261230-owner-requested',source_cutoff=cutoff,previous_forecast_path='tools/cfb/current_season_20261229/current_forecasts.json',injury_designations_file='tools/cfb/current_season_20261230/injury_designations.json',refresh_coverage=dict(completed_fbs_involving_finals=932,new_final_summaries=3,roster_teams=28))
(F/'current_forecasts.json').write_text(json.dumps(fc,indent=2)+'\n')
(F/'forecast_seal.sha256').write_text(hashlib.sha256((F/'current_forecasts.json').read_bytes()).hexdigest()+'  current_forecasts.json\n')
rel=json.load(open(R/'cfb_current_release.json'))
rel.update(generated_at=md['generated_at'],forecast_path='tools/cfb/current_season_20261230/current_forecasts.json',injury_designations_path='tools/cfb/current_season_20261230/injury_designations.json',rankings_path='tools/cfb/week_daily_20261230/power_ratings.json',stats_cutoff=cutoff,previous_forecast_path='tools/cfb/current_season_20261230/current_forecasts.json',limits=limits,forecast_generated_at=md['generated_at'],roster_manifest_path='tools/cfb/current_season_20261230/current_roster_manifest.json',context_audit_path='tools/cfb/week_daily_20261230/fetch_audit.json')
(R/'cfb_current_release.json').write_text(json.dumps(rel,indent=2)+'\n')
h=(R/'index.html').read_text()
def sub(a,b,n=1):
    global h
    assert h.count(a)==n,(a,h.count(a)); h=h.replace(a,b)
i=h.index('id="cfb-power-data"'); s=h.index('>',i)+1; e=h.index('</script>',s)
h=h[:s]+'\n'+json.dumps(rank,indent=2)+'\n'+h[e:]
sub('929 completed 2026 FBS-involving games, checked Dec 29','932 completed 2026 FBS-involving games, checked Dec 30')
sub('Checked Dec 29: 929 completed 2026 games, two new finals.','Checked Dec 30: 932 completed 2026 games, three new finals.')
sub('929 completed summaries, checked December 29','932 completed summaries, checked December 30')
sub('through Dec 29 (929 games)','through Dec 30 (932 games)')
sub('week_daily_20261229/power_ratings.json','week_daily_20261230/power_ratings.json')
sub('No. 1 · Season resume, Dec 29','No. 1 · Season resume, Dec 30')
a=h.index('<p class="cfb-intro">Postseason checked Dec 29'); b=h.index('</p>',a)
h=h[:a]+'<p class="cfb-intro">Postseason checked Dec 30: 14 remaining FBS-vs-FBS matchups; three slots await confirmed teams. Three Dec 29 finals added. Availability cards separate official CFP reports for four games from secondary reporting. Schedule strength, record strength and current-season player production. No preseason talent profiles or prior-season stats. Accuracy unvalidated.'+h[b:]
(R/'index.html').write_text(h)
print(grade['winners'],grade['mae'],limits)
