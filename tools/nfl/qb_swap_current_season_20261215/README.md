# Week 15 experimental QB passing scenarios (Dec 15)

The primary current-season forecasts are unchanged. The extra display is conditional on the named starter and unchanged opponent QB production, not an official Week 15 starter or game designation, a full injury adjustment, or an estimate of causal injury effect.

Two separately labeled scenarios, Jacoby Brissett and Kirk Cousins, met the existing same-season data-weight gate. Nine other corroborated prior starters were too prior-dominated. Arizona and New Orleans have conflicting evidence between the prior start and secondary depth chart. No numerical effect was used for those cases. No stacking, QB rushing, non-QB or CFB injury effects.

Run `build_cs.py`, `deploy_cs.py --cutoff 2026-12-15 --season 2026`, `apply_scenarios.py` and `../week15_2026/verify_release.py` from a checkout. The historical statistical training sources are the exact prior issue inputs. Week 15 core and completed player input paths are versioned. `prepare_roles.py` consumes the inspected Dec 15 readable source capture; canonical sources and dated conclusions are in the role input, gap and availability files.
