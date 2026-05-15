 Basic Insights (10)

- Top 10 run-scorers overall — Total runs per player from player_career_stats grouped by player_id, filtered by format (T20Is / ODIs)
- Top 10 wicket-takers — Sum of wickets from player_career_stats bowling side (you'll need to JOIN with match_bowling_stats since career stats are batting-focused)
- Best batting averages — runs / (innings - not_outs) from player_career_stats, filter min 10 innings to avoid outliers
- Best strike rates (batting) — strike_rate from player_career_stats grouped by format, min innings filter
- Players with most centuries & fifties — hundreds and fifties columns from player_career_stats, ranked per format
- Best economy rates (bowling) — From match_bowling_stats, avg economy per player across all matches, min overs bowled filter
- Most sixes hit — sixes column from player_career_stats across formats — good crowd-pleaser stat
- Dismissal type breakdown — From match_batting_stats, count of bowled / caught / run out / not out per player — shows vulnerability patterns
- Dot ball percentage by bowler — dot_balls / (overs_bowled * 6) from match_bowling_stats — who builds pressure
- Players with most wides & no-balls — From match_bowling_stats — quick discipline flag for bowler selection


🔴 Advanced Insights (10)

- Best XI Dream Team selection — Composite score combining batting avg, strike rate, economy, wickets across formats → pick optimal 11 with role balance (batters, all-rounders, bowlers, WK)
- Best captain candidate — Player with highest all-round impact: runs + wickets contribution + consistency score + appearance in player_records (proven performer)
- All-rounder index — Players who rank in top 40% in BOTH batting strike rate AND bowling economy simultaneously — true all-rounders
- Recent form vs career average — Parse batting_score and bowling_figures from player_recent_matches, compare last 5–10 matches vs career stats → "in-form" vs "out-of-form" players
- Record-holder analysis — From player_records, which players hold the most records and in which competitions (ODIs vs T20Is) — elite performer flag
- Pressure bowler identification — Combine high dot ball % + low economy + wickets in match_bowling_stats → bowlers who dominate in death/powerplay situations
- Format specialization — Compare same player's stats across formats in player_career_stats (T20s vs ODIs vs T20Is) → who is purely a T20 specialist vs format-agnostic performer
- Consistency score (batting) — Use player_recent_matches batting scores to compute standard deviation of runs — low std dev + good average = most consistent batter
- Wicket-at-what-cost analysis — From match_bowling_stats, runs conceded per wicket per match per bowler → who takes cheap wickets vs expensive ones
- Role-based player clustering — Combine playing_role from player_data with career stats to validate: do the labeled "batting all-rounders" actually bowl? Do "bowlers" contribute runs? Spot mislabeled or underutilized players