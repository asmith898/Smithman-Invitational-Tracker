# Smithman Invitational V2

## Install
1. Back up your existing GitHub repository first.
2. Replace `index.html`, `style.css`, `app.js`, `update.py`, and `config.json` in your existing repository. Keep `.github/workflows/update.yml` or replace with this included version.
3. In **Actions → Update FPL dashboard**, choose **Run workflow**. Wait for green success. This populates `data/dashboard.json` with real FPL data.
4. Refresh your GitHub Pages site. The existing hourly schedule remains in place.

## Important rules
- The monthly gameweek grouping in `config.json` is an editable interpretation of the original spreadsheet, not verified against official FPL monthly boundaries. Review it before paying prizes.
- The cup winner cannot be inferred from classic league standings. Set `cup_winner_id` to the manager's FPL entry ID when known, or leave null.
- Weekly/monthly tie amounts are divided equally. A manager can receive several prize categories.
- Final season awards (1st, 2nd, second last, highest GW, highest month) are projections until the season ends.
- The FPL data API is unofficial and can change. The live gameweek panel is refreshed hourly, not real-time streaming.
- The position graph uses cumulative FPL gameweek totals from managers' current-season history. It assumes the same current league membership existed throughout the season. New entrants may make historical positions inaccurate.
- The captain and played count are estimates based on publicly available picks and recorded minutes; automatic substitutions can change final outcomes.
- No actual payment transactions are published. The prize tracker represents earned and projected awards, not paid balances.
