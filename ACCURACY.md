# Accuracy audit

Checked 9 December 2026 against the committed snapshot (`fixtures/signals.json`, collected 2 August 2026) and `fixtures/verdicts.json`. Job-board identity was rechecked on the public Greenhouse, Lever, and Ashby APIs the same day. Headcounts were checked against the pages linked below. Eval math was recomputed from `eval/eval_set.json` and the committed verdicts.

## Real run on 12 December 2026

`fixtures/realtime-2026-12-12.json` is a collector run, not a new model score. It was produced at `2026-12-12T09:50:48Z` by `app.collector.summarize` on the live public job-board responses. No vendor headcount was copied in. The model was not called: this environment has no Anthropic key, so the scored table on the page is still the 2 August 2026 verdict file. Those verdicts were not edited.

| Board | What was requested | Name returned | Open roles | Sales | SDR/BDR | Posted in 30 days |
|---|---|---|---|---|---|---|
| Greenhouse `tailscale` | `GET https://boards-api.greenhouse.io/v1/boards/tailscale` and the jobs list | Tailscale | 90 | 18 | 0 | 18 |
| Greenhouse `cognism` | `GET https://boards-api.greenhouse.io/v1/boards/cognism` and the jobs list | Cognism | 6 | 1 | 0 | 1 |
| Greenhouse `honeycomb` | `GET https://boards-api.greenhouse.io/v1/boards/honeycomb` and the jobs list | Honeycomb.io | 17 | 4 | 0 | 2 |
| Greenhouse `grafanalabs` | `GET https://boards-api.greenhouse.io/v1/boards/grafanalabs` and the jobs list | Grafana Labs | 123 | 21 | 3 | 15 |
| Ashby `vanta` | `GET https://api.ashbyhq.com/posting-api/job-board/vanta` | No organization field. A listed job URL is `https://jobs.ashbyhq.com/vanta/7e8b02ec-cf23-41de-87c7-3910459f34a2` and the posting text begins "At Vanta, our mission". The row keeps the watchlist name. | 49 | 20 | 1 | 4 |
| Ashby `clickup` | `GET https://api.ashbyhq.com/posting-api/job-board/clickup` | No organization field. A listed job URL is `https://jobs.ashbyhq.com/clickup/1e8c7f3d-3cd6-4393-b17f-6a858f480ba9` and the posting text begins "At ClickUp,". The row keeps the watchlist name. | 50 | 10 | 0 | 4 |

Tailscale's open-role count was 55 in the 2 August snapshot, 89 when the board was rechecked on 9 December 2026, and 90 in this collect. The August score of 82 was not applied to the new counts.

The README used to say firmographics come from AI-Ark. The collector does not call that API. Headcounts on the August rows are the vendor fields stored with that snapshot. The 12 December file has none.

The page still shows the August model text, including sentences the 9 December audit marked ungrounded. Those notes are on the row. Scores were not rewritten.

The qualifier is strict. That is a real result, not a rounding choice: accuracy 23/43, precision 6/6, recall 6/26, false negatives 20, false positives 0. Those counts were not changed. Verdict scores were not rewritten. Where a sentence in the model text contradicts the snapshot, the demo shows a note next to the original text.

| Claim | Source checked | Verdict | Fix |
|---|---|---|---|
| 43 companies, 6 model-qualified, 29 distinct scores from 0 to 82 | Recomputed from `fixtures/signals.json` and `fixtures/verdicts.json` | True | None. These are the metric cards. |
| Hand-label agreement is accuracy 23/43, precision 6/6, recall 6/26 (tp 6, fp 0, fn 20, tn 17) | Recomputed in `eval/eval.py` from `eval/eval_set.json` (26 qualify, 17 reject) and the committed verdicts | True | None. The low recall is the model rejecting companies the reviewer qualified. |
| Every verdict's four dimensions sum to its score (within 2) | Recomputed across all 43 rows | True | None. |
| Tailscale score 82, 8 sales roles, 1 SDR, all 8 posted in 30 days, on the Tailscale board | Snapshot fields; Greenhouse board name on 9 Dec 2026 is "Tailscale". Live job count that day was 89, not 55. | Snapshot identity is true. The count is stale. | The page says the counts are the 2 August 2026 snapshot, and quotes the 89-vs-55 recheck. |
| Delinea has 68 employees | [Revelio, about 945 in June 2026](https://www.reveliolabs.com/companies/delinea/employees); [Latka, 1,204 in December 2025](https://getlatka.com/companies/delinea.com); [LinkedIn company page, about 1,057](https://www.linkedin.com/company/delinea) | False | Demo note. Watchlist no longer sends 68 on a future collect. The model text still quotes 68 because that is what it was given. |
| Delinea reasoning: "16 AEs" | Snapshot `sales_roles` is 16. Titles include account managers and channel roles, not 16 AEs. | Ungrounded | Note on the row. Score unchanged. |
| ClickUp has 340 employees, domain bit.ly | [Forbes company page, about 1,000 as of March 2026](https://www.forbes.com/companies/clickup/); [LeadWave, about 1,300 before a 22% cut in May 2026](https://getleadwave.io/dossier/clickup). Domain is clickup.com. | False | Domain in `config/companies.yaml` set to clickup.com. Headcount removed from the watchlist. Demo note. |
| ClickUp reasoning: "23.4% of headcount" | 15 / 64 open roles = 23.4%. Headcount on the row was 340. | Ungrounded | Note on the row. |
| Community Health Systems has 24,711 employees and one open Greenhouse job | [CHS Form 10-K filed 19 Feb 2026: about 57,000 employees at 31 Dec 2025](https://chsnet.gcs-web.com/static-files/6c4b3a9b-8140-469a-850f-303fda6c915c), also summarized by [StockAnalysis](https://stockanalysis.com/stocks/cyh/employees/). Greenhouse slug `community` was HTTP 404 on 9 Dec 2026. | Headcount false. The one-job figure cannot be tied to CHS's careers site now. | Demo note. Headcount removed from the watchlist. Score 0 was not edited. |
| Northside Hospital, 16,578 employees, hospital industry, 4 open roles | Greenhouse `GET /v1/boards/northside` returns name "Northside Veterinary Clinic". Live jobs on 9 Dec 2026: Licensed Veterinary Technician, Veterinary Assistant, Veterinary Receptionist, Brooklyn. | False identity | Demo shows Northside Veterinary Clinic and drops the hospital headcount before a live rerun. Watchlist renamed. Model text is kept and marked. |
| Advocate Health Care's Lever board has no sales roles | `jobs.lever.co/advocate` on 9 Dec 2026 lists SSDI hearings representative and SSDI case manager in Orlando, not a hospital system. | False identity | Watchlist name is now Advocate. Demo note. The zero-sales count is about that board. |
| Zeta Global is the company behind Lever slug `zeta` | [A live Zeta posting](https://jobs.lever.co/zeta/38accd53-250f-4e8f-b635-261f31f78b65) identifies Zeta (zeta.tech), a banking-technology company, not Zeta Global. | False identity | Watchlist name is Zeta, domain zeta.tech. Demo note. The model called it marketing-tech; that note is on the row. |
| Tempo Software, 365 employees, software development, Greenhouse slug `tempo` | Board name is "Tempo". Live jobs on 9 Dec 2026 are mechanical and materials engineering roles, not tempo.io. | False identity | Watchlist name is Tempo. Software headcount and industry removed. Demo note. |
| Flexport industry is truck transportation; headcount 2,857 | [Flexport about page](https://www.flexport.com/company/about-us/) describes a freight forwarder. [PitchBook, 2,978 employees, profile updated Nov 2026](https://pitchbook.com/profiles/company/63690-94). | Headcount is in range. Industry label is crude. | Industry removed from the watchlist. Demo note. Headcount left. |
| Cognism reasoning: "54.5% of headcount" | Snapshot is 6 sales roles of 11 open roles. Headcount is 461. [Tracxn, 453 employees as of 30 Sep 2026](https://tracxn.com/d/companies/cognism/__5swYX1rauQnak8SvENBTqDB-svnEvGB_V6rEl9Qgcx4) is close to 461. | The percentage is ungrounded. The headcount is roughly right. | Note on the row. |
| Amplitude reasoning: "19% of headcount" | 8 / 42 open roles. The snapshot has no headcount. | Ungrounded | Note on the row. |
| Remote reasoning: "13% of headcount" and "6 Solutions Consultants" | 28 / 215 open roles. No headcount in the snapshot. Titles passed to the model include one solutions consultant. | Ungrounded | Note on the row. |
| Filigran reasoning: "22 total headcount" | `total_open_roles` is 22. Vendor `employee_count` is 236. | Ungrounded | Note on the row. |
| Airwallex reasoning: no senior sales leader, and "111 AE roles" | Snapshot `senior_sales_roles` is 63. 111 is not a field (133 sales minus 22 SDR is the likely invention). | Ungrounded | Note on the row. Score unchanged. |
| Greenhouse score 72 with motion_fit 28 was a reject | Prompt in `app/qualifier.py` says qualify only if the total clears 55 and motion_fit is at least 15. 0+20+28+24 = 72. | The model broke its own rule. | Not edited. Called out on the row. This is part of recall 6/26. |
| Honeycomb "hiring multiple headcount" | Snapshot title: "Sales Development Rep- Hiring Multiple Headcount". Headcount 302 vs [about 294–297 in late 2026](https://leadiq.com/c/honeycombio/5a1d9d9e2300005e008d7b03/employee-directory). | The phrase is grounded. Headcount is close. | None. |
| Airlock Digital board is a US enterprise sales org that is not Airlock | Greenhouse board name is "Airlock Digital". Live jobs on 9 Dec 2026 still include US enterprise and mid-market sales director roles. Count moved from 27 to 15. | Identity holds. Count is stale. | Covered by the snapshot-date note. No rename. |
| Cognism 461 and Honeycomb 302 are exact current headcounts | Tracxn and LeadIQ, late 2026, are within about 10 people. | Roughly consistent, not re-audited as exact. | Left as vendor figures. |

Ashby's effect on board coverage ("roughly doubled") is the author's earlier note in the README. It was not re-measured for this audit and is not a metric on the page.

No opener text was saved with the August run. The sample tab does not invent any. A live qualify drafts one, and mock mode uses a template that is not presented as model output.
