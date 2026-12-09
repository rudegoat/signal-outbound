"""Notes on snapshot rows that do not match a public check.

The committed fixtures stay the August 2026 model input, so the eval still
scores that run. The demo uses these notes so a false headcount or a
misidentified job board is not shown as a current fact. Live runs drop the
fields listed here before calling the model.
"""

CORRECTIONS: dict[str, dict] = {
    "northside": {
        "display_name": "Northside Veterinary Clinic",
        "model_company": "Northside Veterinary Clinic",
        "drop": ("employee_count", "industry"),
        "data_note": (
            "The snapshot called this board Northside Hospital and attached a "
            "headcount of 16,578. The Greenhouse board name is Northside "
            "Veterinary Clinic, and the live jobs are veterinary technician, "
            "assistant, and receptionist roles in Brooklyn."
        ),
        "grounding_note": (
            "The model text describes a 16.5k-employee hospital. That came from "
            "the mislabeled watchlist, not from the job board."
        ),
    },
    "advocate": {
        "display_name": "Advocate",
        "model_company": "Advocate",
        "drop": (),
        "data_note": (
            "This Lever board is not Advocate Health Care. Live postings are "
            "SSDI hearings roles in Orlando, not a hospital system."
        ),
        "grounding_note": (
            "The model called it a hospital system. The snapshot had no industry "
            "and no headcount; the name on the watchlist was wrong."
        ),
    },
    "zeta": {
        "display_name": "Zeta",
        "model_company": "Zeta",
        "drop": (),
        "data_note": (
            "Lever slug zeta is Zeta (zeta.tech), a banking-technology company. "
            "It is not Zeta Global."
        ),
        "grounding_note": (
            "The model called it a marketing-tech company. That is Zeta Global, "
            "which is a different business from this board."
        ),
    },
    "tempo": {
        "display_name": "Tempo",
        "model_company": "Tempo",
        "drop": ("employee_count", "industry"),
        "data_note": (
            "The Greenhouse board is named Tempo and its live jobs are mechanical "
            "and materials engineering roles. It is not Tempo Software (tempo.io). "
            "The snapshot headcount of 365 and the software-development industry "
            "were for the other company."
        ),
        "grounding_note": (
            "The model treated it as B2B software because the watchlist said so."
        ),
    },
    "delinea": {
        "display_name": "Delinea",
        "model_company": "Delinea",
        "drop": ("employee_count",),
        "data_note": (
            "Vendor headcount 68 is not credible next to 63 open roles. Public "
            "2026 figures put Delinea around 950 to 1,400 people (Revelio about "
            "945 in June 2026, LinkedIn about 1,057, Latka 1,204 for December 2025)."
        ),
        "grounding_note": (
            "The model repeated the vendor headcount and called all 16 sales "
            "roles AEs. The snapshot's sales titles include account managers and "
            "channel roles."
        ),
    },
    "clickup": {
        "display_name": "ClickUp",
        "model_company": "ClickUp",
        "drop": ("employee_count",),
        "data_note": (
            "Vendor headcount 340 is low. Forbes listed about 1,000 employees in "
            "March 2026, and ClickUp described a staff of about 1,300 before a "
            "22% cut in May 2026. The watchlist domain was bit.ly; it is now clickup.com."
        ),
        "grounding_note": (
            "23.4% is 15 of 64 open roles, not 23.4% of headcount."
        ),
    },
    "community": {
        "display_name": "Community Health Systems",
        "model_company": "Community Health Systems",
        "drop": ("employee_count",),
        "data_note": (
            "Vendor headcount 24,711 does not match Community Health Systems' "
            "Form 10-K filed 19 February 2026, which reports about 57,000 "
            "employees at 31 December 2025. The Greenhouse slug community "
            "returned one job in this snapshot and was a 404 on 9 December 2026, "
            "so that job count is not a verified CHS careers total."
        ),
    },
    "flexport": {
        "display_name": "Flexport",
        "model_company": "Flexport",
        "drop": ("industry",),
        "data_note": (
            "Headcount 2,857 is close to later public figures (PitchBook 2,978, "
            "profile updated November 2026). The vendor industry was truck "
            "transportation. Flexport describes itself as a freight forwarder "
            "and logistics platform."
        ),
    },
    "cognism": {
        "display_name": "Cognism",
        "grounding_note": (
            "54.5% is 6 of 11 open roles, not 54.5% of the 461-person headcount."
        ),
    },
    "amplitude": {
        "display_name": "Amplitude",
        "grounding_note": (
            "19% is 8 of 42 open roles. The snapshot had no headcount."
        ),
    },
    "remotecom": {
        "display_name": "Remote",
        "grounding_note": (
            "13% is 28 of 215 open roles. The snapshot had no headcount. The "
            "model also said 6 solutions consultants; the titles passed to the "
            "model include one."
        ),
    },
    "filigran": {
        "display_name": "Filigran",
        "grounding_note": (
            "22 is the open-role count. The vendor headcount on the same row is 236."
        ),
    },
    "airwallex": {
        "display_name": "Airwallex",
        "grounding_note": (
            "The model said no senior sales leader was visible and cited 111 AE "
            "roles. The snapshot has senior_sales_roles 63, and 111 is not a field."
        ),
    },
    "greenhouse": {
        "display_name": "Greenhouse",
        "grounding_note": (
            "Score 72 and motion_fit 28 clear the prompt rule (qualify at 55 or "
            "above, with motion_fit at least 15). The model rejected the company "
            "anyway. The verdict was not edited. This is the strictness behind "
            "recall 6/26."
        ),
    },
}


def prepare_live_signals(company: dict) -> dict:
    """Copy one company and drop fields a public check showed were false."""
    if not isinstance(company, dict):
        return {}
    row = dict(company)
    fix = CORRECTIONS.get(str(row.get("slug") or ""))
    if not fix:
        return row
    if fix.get("model_company"):
        row["company"] = fix["model_company"]
    for field in fix.get("drop", ()):
        row.pop(field, None)
    return row
