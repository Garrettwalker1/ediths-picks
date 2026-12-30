import json,hashlib,pathlib,gzip
F=pathlib.Path('/tmp/edith/tools/cfb/current_season_20261230')
fc=json.load(open(F/'current_forecasts.json')); cc=json.load(open(F/'correctness_checks.json')); inj=json.load(open(F/'injury_designations.json')); au=json.load(open(F.parent/'week_daily_20261230/fetch_audit.json'))
fc['metadata']['refresh_coverage'].update(participant_roster_gaps=cc['season_participant_current_roster_gap_count'],forecast_feature_cutoff_at=au['feature_cutoff_at'],historical_training_chronology='unchanged strict UTC date; previous 2175 rows exact',official_availability_teams=inj['coverage']['primary_teams'],listed_availability_designations=inj['coverage']['listed_designations'])
(F/'current_forecasts.json').write_text(json.dumps(fc,indent=2)+'\n')
(F/'forecast_seal.sha256').write_text(hashlib.sha256((F/'current_forecasts.json').read_bytes()).hexdigest()+'  current_forecasts.json\n')
