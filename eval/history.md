# Qualifier eval history

Labels hand-assigned against the written ICP by a reviewer, n=43, demo data.
Predictions are the committed qualifier verdicts in `fixtures/verdicts.json` (prompt `v4-rubric`). `MOCK=true` runs of `qualify()` read that same file.
Figures below are exact counts. They are not rounded.

- date (UTC): 2026-12-09 08:25
- commit: f757a18b97e66d921688e3ac3b1f9ae56be90c87
- n: 43
- reviewer qualify (yes): 26
- reviewer reject (no): 17
- accuracy: 23/43
- precision: 6/6
- recall: 6/26

Confusion matrix. Rows are the reviewer's label. Columns are the committed verdict.

| | pred qualify | pred reject |
|---|---|---|
| label qualify | 6 | 20 |
| label reject | 0 | 17 |

True positives (both qualify): 6. False positives: 0. False negatives: 20. True negatives: 17.

## Misses

The committed verdict disagreed with the hand label. The label reason is the reviewer's, from the ICP and the snapshot only.

### Abnormal Security (`abnormalsecurity`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: computer and network security, so the company type fits B2B technology. 3 SDR/BDR roles and 22 sales roles (30.6% of 72) including a sales director. 72 openings is below the ICP reject for hundreds of open roles across many regions.
- verdict reasoning: Abnormal Security is a mature enterprise-scale security vendor (1,514 employees) executing a global land-grab expansion, not building a new outbound motion. Only 3 SDR/BDR roles among 22 sales hires signals backfill and regional AE scaling for existing motion, not GTM transformation. This is a 12-month procurement cycle enterprise buyer, not our ICP.

### Airlock Digital (`airlockdigital`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: 3 SDR/BDR roles, 18 sales roles (66.7% of 27), and 13 senior sales titles. That is a team build, not one backfill, and 27 openings is not the enterprise-scale bar. Industry is blank in the snapshot; the titles are quota sales, not merchant ops.
- verdict reasoning: Airlock Digital shows a massive, enterprise-scale hiring blitz (27 roles, 66.7% sales) with 13 senior director-level positions across fragmented regional territories—this is a classic land-grab expansion, not a new outbound team formation. Without confirmed B2B software classification and with the hiring pattern suggesting established enterprise sales infrastructure, this falls outside our ICP despite strong hiring velocity.

### Amplitude (`amplitude`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: 2 SDR/BDR roles and 8 sales roles (19.0% of 42), a team rather than one AE backfill. No senior sales hire. Industry is blank in the snapshot; titles are SDR and AE.
- verdict reasoning: While Amplitude is a solid B2B software company actively hiring sales (8 roles, 19% of headcount), the motion is enterprise-focused land-grab, not outbound team scaling. Only 2 SDR/BDR roles among 8 total sales hires, with zero senior sales leadership driving stack re-evaluation, and 5 roles posted in 30d suggests backfill velocity rather than urgent GTM acceleration.

### Carta (`carta`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 1 SDR/BDR role and 6 sales roles (10.2% of 59). No senior sales hire. The sales share is a GTM slice (the ICP's 5-of-20 example), not 5 of 600.
- verdict reasoning: Carta is a mature, large-scale enterprise (2,046 employees) running business-as-usual hiring across 59 roles. The 10.2% sales-to-total ratio and only 1 SDR/BDR opening signal portfolio maintenance rather than a new outbound motion being built. This is exactly the type of established org our ICP excludes.

### ClickUp (`clickup`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 1 SDR/BDR role, 15 sales roles (23.4% of 64), and 4 senior sales roles, including a new-business AE. Some titles are expansion AEs.
- verdict reasoning: ClickUp is a 340-person SaaS company actively hiring sales (15 roles, 23.4% of headcount), but the hiring pattern reveals an enterprise land-grab, not an emerging outbound motion. Only 1 SDR/BDR role against 14 AE positions spread across multiple regions and tiers (Enterprise, Mid-Market, SMB) signals an established GTM machine scaling accounts, not a team building phase where Vantage's outbound tooling would be mission-critical.

### Culture Amp (`cultureamp`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 1 SDR/BDR role, a new-business enterprise AE, and 2 senior sales roles. 4 sales roles are 14.8% of 27 openings.
- verdict reasoning: Culture Amp is an established HR-tech company (957 employees) hiring at baseline business-as-usual volumes, not scaling a new outbound motion. Only 1 SDR/BDR role against 4 total sales hires and 14.8% sales-to-total ratio signals maintenance hiring, not GTM acceleration. Recent activity (4 roles in 30d) is insufficient to overcome the low motion_fit.

### Delinea (`delinea`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 16 sales roles (25.4% of 63), an SDR-manager seat, and senior sales directors alongside individual contributors. 63 openings is under the hundreds bar. Several visible titles are account managers and channel roles.
- verdict reasoning: While Delinea is squarely in our industry and size band (68 headcount, 25.4% sales hiring ratio), the motion is enterprise-driven, not outbound-team-building. Only 1 SDR/BDR role against 13 senior sales roles and 16 AEs across multiple geographies signals a land-grab expansion of an existing enterprise sales org, not a nascent outbound motion that needs our tooling.

### Grafana Labs (`grafanalabs`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 3 SDR/BDR roles and 17 sales roles (12.0% of 142) plus senior sales roles. 142 openings across several countries is below the ICP's hundreds bar.
- verdict reasoning: Grafana Labs is enterprise-scale (1,824 employees) with 142 total open roles—this is a large, mature organization executing a broad GTM expansion, not a focused outbound motion being built. While they have 17 sales roles and 3 SDR/BDRs posted in the last 30 days, the 12% ratio and multi-region AE spread signal enterprise land-grab hiring rather than the outbound-team-scaling signal our ICP targets.

### Greenhouse (`greenhouse`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 7 SDR/BDR roles, 11 sales roles (52.4% of 21), and a senior sales manager. Strongest team-build pattern in the set.
- verdict reasoning: Greenhouse is a 915-person enterprise-scale organization with 52% of their open roles in sales (11/21), including 7 SDR/BDR roles and 3 senior sales leaders—all strong signals of a genuine outbound build. However, at this company size with this hiring velocity, they operate through enterprise procurement cycles with dedicated sales operations and vendor management teams; we are not a fit for their buying motion or decision-making process.

### Hightouch (`hightouch`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: 4 SDR/BDR roles, 28 sales roles (41.2% of 68), and 7 senior sales roles. 68 openings is not enterprise-scale. Industry is blank in the snapshot; titles are AE and SDR.
- verdict reasoning: Hightouch is scaling aggressively (68 open roles, 41% sales hiring), but the motion is enterprise land-grab, not outbound development. Only 4 SDR/BDR roles among 28 sales openings—the rest are regional Enterprise AE spreads and solutions engineering, indicating a top-down expansion with established reps, not a ground-up outbound team formation. Our sequencing and call-coaching tooling doesn't fit an enterprise deal-closing motion.

### Iterable (`iterable`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 1 SDR/BDR role, 10 sales roles (38.5% of 26), and senior sales roles.
- verdict reasoning: Iterable is a large, established company (861 employees) executing enterprise land-grab hiring across many regions, not building a new outbound motion. Only 1 SDR/BDR role among 10 sales openings, and just 4 sales roles posted in 30 days—insufficient velocity and structure for a scaling GTM motion. Motion doesn't fit our ICP despite strong industry and role mix.

### Kong (`kong`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 23 sales roles (24.7% of 93), one SDR/BDR role, and 7 senior sales roles. 93 openings does not meet the hundreds bar. Visible titles are mostly enterprise AEs across countries, so the outbound pod is thin.
- verdict reasoning: Kong is a large, mature enterprise sales org (962 employees, 93 total roles) executing a regional land-grab strategy rather than building a new outbound motion. Only 1 SDR/BDR role against 23 total sales hires signals backfill and geographic expansion of existing AE teams, not GTM acceleration. Recent activity is minimal (6 roles in 30d) for an org this size.

### Mercury (`mercury`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies on the role mix: 2 SDR/BDR roles, 5 sales roles (8.8% of 57), and a senior seat. 5 of 57 is a real GTM slice, not the ICP's 5-of-600 business-as-usual case. Snapshot industry is financial services, not software; the titles are SDR/AE, not merchant ops.
- verdict reasoning: Mercury is a financial-services company, not B2B software—our integrations and playbooks are built for SaaS sales cycles, not fintech ops. Despite solid outbound signals (2 SDR/BDR roles, 1 senior hire, 5 roles in 30 days), the industry mismatch is disqualifying.

### Outreach (`outreach`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: 1 SDR/BDR role, 10 sales roles (30.3% of 33), and senior sales titles, plus quota AE seats. Solutions-consultant titles are also open, but the board is not consultant-only. Industry is blank in the snapshot.
- verdict reasoning: Outreach is a direct competitor selling the same sales-engagement platform we do. Even setting that aside, the hiring mix (10/33 roles, only 1 SDR/BDR, heavy on Solutions Consultants and Customer Ops) suggests customer success / retention motion, not new outbound scaling. Only 4 sales roles posted in 30d signals mature, steady-state hiring rather than urgent GTM acceleration.

### Pigment (`pigment`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 27 sales roles (27.8% of 97) and 12 senior sales roles alongside AE seats. No SDR/BDR role is open. The senior-hire and 2+ sales-role bullets still apply, and 97 openings is not hundreds.
- verdict reasoning: Pigment is a 686-person enterprise software company executing a global expansion and backfill strategy, not building a new outbound motion. Zero SDR/BDR roles, AE-only hiring across 7+ regions, and 12 sales managers signal mature org re-staffing—not the scaling GTM team we target.

### Plaid (`plaid`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 2 SDR/BDR roles, 27 sales roles (23.9% of 113), and 11 senior sales roles. 113 openings is below the hundreds bar.
- verdict reasoning: Plaid is a mature, enterprise-scale organization (1,405 employees) with 113 total open roles—well outside our ICP band. While they have 27 sales roles (23.9% of hiring), the structure is clearly a large-org maintenance cycle: mostly AEs and AMs across named/territorial accounts and geographies, with only 2 SDR/BDR roles and minimal recent activity (10 posted in 30d). This is procurement-driven enterprise hiring, not an outbound motion we can serve.

### Pleo (`pleo`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies on the role mix: 5 SDR/BDR roles, 13 sales roles (31.0% of 42), and 4 senior sales roles. Snapshot industry is financial services, not software. Titles are SDR/AE, not merchant ops, so the non-B2B reject example does not fit.
- verdict reasoning: Pleo is a 952-person financial-services company, not B2B software—our playbooks and integrations don't apply to their stack or sales cycle. Despite strong hiring signals (13 sales roles, 5 SDR/BDRs, 31% sales-to-total ratio), they fall outside the ICP on both industry and scale.

### Postman (`postman`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: 17 sales roles (15.0% of 113), including AEs, a regional sales director, and a head of GTM. No SDR/BDR role, and industry is blank in the snapshot. 113 openings is below the hundreds bar.
- verdict reasoning: Postman is a large, mature B2B SaaS company with strong timing (17 sales roles posted in 30d, 5 senior hires), but the motion_fit is weak: zero SDR/BDR roles and a geographically dispersed AE-only hiring pattern (Pune, Korea, Delhi, Germany, Japan) signals enterprise land-grab and regional backfill, not an outbound team being built from scratch. Their sales stack is already settled at scale.

### Profound (`profound`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 16 sales roles (19.0% of 84) with AE seats and senior GTM titles. No SDR/BDR role. The 2+ sales-role and senior-hire bullets apply; 84 openings is not the enterprise reject.
- verdict reasoning: Profound shows strong size and industry fit (225 employees, software), but motion_fit is too low: zero SDR/BDR roles and zero sales hires in the last 30 days signal a mature, stable sales org conducting routine backfills rather than building outbound. The 16 sales roles are spread across AE tiers, account management, and GTM ops—classic enterprise scaling pattern, not early-stage motion building.

### Vanta (`vanta`)

- label: qualify
- committed verdict: reject
- label reason: Qualifies: software development, 6 SDR/BDR roles, 22 sales roles (22.0% of 100), and 6 senior sales roles. 100 openings is not hundreds.
- verdict reasoning: Vanta is a 1,843-person enterprise-scale sales org that falls outside our ICP. The 22% sales hiring ratio and 100 total open roles signal a company-wide expansion, not a focused outbound motion build. While they have 6 SDR/BDR roles, they're hiring at enterprise velocity with procurement-driven buying cycles.

## Boundary calls

These labels are the reviewer's call. A second pass could flip them. They are included so the accuracy number is not cleaner than the ICP.

- AlphaSense, Fivetran, and Remote are rejected because their boards have 200 or more open roles across multiple countries (the ICP's "hundreds of open roles across many regions"). AlphaSense is 210 with 5 SDR/BDR roles, Fivetran is exactly 200 with 1 SDR/BDR role, and Remote is 215 with 15 SDR/BDR roles. A smaller board with the same sales mix would qualify.
- Flexport is rejected because the snapshot industry is truck transportation, not B2B software, despite 13 SDR/BDR roles.
- Xometry is rejected for 227 open roles and for marketplace/supplier sales titles. Industry is blank.
- Grafana Labs is qualified at 142 open roles across several countries. 142 is below "hundreds", so the enterprise reject does not fire.
- Kong is qualified (93 open roles, 1 SDR/BDR) even though the visible titles are enterprise AEs in several countries.
- Pigment, Profound, and Postman are qualified with no SDR/BDR role, on 2+ sales roles plus senior sales hires. Postman's industry is blank.
- Delinea is qualified, but many visible titles are account managers and channel roles, and the snapshot headcount (68) sits next to 63 openings.
- Mercury (ratio 8.8%) and Pleo are qualified on SDR/AE seats. Their snapshot industry is financial services, not software.
- Airlock Digital, Hightouch, Amplitude, Justworks, Outreach, Sanity, and Tailscale have no industry in the snapshot. They are labeled from the role mix. Nothing on those boards is merchant ops.
