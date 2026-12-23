"""Summarize anonymous, weekly pilot observations and draft unit economics."""
import argparse
import csv
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from statistics import median

FIELDS = "shop week onboarded active minutes_before minutes_after mismatches price_inr monthly_cost_inr would_pay".split()
def number(row, name, maximum, decimal=False):
    raw = row[name]
    pattern = r"(?:0|[1-9][0-9]{0,7})(?:\.[0-9]{1,2})?" if decimal else r"(?:0|[1-9][0-9]{0,7})"
    if not isinstance(raw,str) or not re.fullmatch(pattern,raw) or Decimal(raw)>maximum:
        raise ValueError("Invalid "+name)
    return Decimal(raw) if decimal else int(raw)

def summarize(stream, *, through_week=4, enrolled=None):
    if type(through_week) is not int or not 1 <= through_week <= 4:
        raise ValueError("report_week must be an integer from 1 to 4.")
    reader=csv.DictReader(stream)
    tracks_independence = reader.fieldnames == FIELDS + ["independent"]
    if reader.fieldnames != FIELDS and not tracks_independence:
        raise ValueError("Use the supplied template headers in order.")
    weeks={}
    independent_weeks = {}
    baselines = {}
    unknown_active = 0
    seen = set()
    for row in reader:
        if None in row or not re.fullmatch(r"P[0-9]{3}",row["shop"] or ""):
            raise ValueError("Use anonymous codes P001 through P999.")
        shop=row["shop"]
        week=number(row,"week",4)
        if week==0 or (shop,week) in seen or shop=="P000":
            raise ValueError("Each shop needs a unique week from 1 to 4.")
        seen.add((shop, week))
        active=number(row,"active",1)
        onboarded=number(row,"onboarded",1)
        before=number(row,"minutes_before",10080)
        after=number(row,"minutes_after",10080)
        errors=number(row,"mismatches",100000)
        if active and not onboarded:
            raise ValueError("Active shops must have completed onboarding.")
        if not active and (before or after):
            raise ValueError("Time measurements require an active week.")
        if row["would_pay"] not in {"yes","no","unknown"}:
            raise ValueError("Use yes, no or unknown for willingness to pay.")
        price=number(row,"price_inr",9999999,True)
        cost=number(row,"monthly_cost_inr",9999999,True)
        if tracks_independence:
            flag = row["independent"]
            if flag not in {"0", "1", ""} or (flag == "1" and not active):
                raise ValueError("Use 1 for independent completed reviews, 0 for assisted/inactive, or blank for unknown.")
            if enrolled is not None and shop not in enrolled:
                raise ValueError("Scorecard contains a participant outside this cohort register.")
        if week > through_week:
            continue
        if tracks_independence and active and not flag:
            unknown_active += 1
        if tracks_independence and flag == "1":
            if baselines.setdefault(shop, before) != before:
                raise ValueError("Use the same measured baseline for each participant's paired reviews.")
            independent_weeks.setdefault(shop, {})[week] = after
        weeks[shop,week]=(onboarded,active,before-after,errors,row["would_pay"],price-cost)
    latest={shop:weeks[shop,max(w for s,w in weeks if s==shop)] for shop,_ in weeks}
    active=[r for r in weeks.values() if r[1]]
    willing=[r for r in latest.values() if r[4]=="yes"]
    weekly = {}
    for week in range(1, 5):
        observed = {shop for shop, w in weeks if w == week}
        previous_active = {shop for (shop, w), row in weeks.items() if w == week - 1 and row[1]}
        active_now = {shop for shop in observed if weeks[shop, week][1]}
        weekly[str(week)] = dict(observed=len(observed), active=len(active_now),
            missing_among_shops_seen_in_file=len(latest) - len(observed),
            previously_active=len(previous_active), previously_active_observed=len(previous_active & observed),
            active_two_weeks=len(previous_active & active_now))
    independent = None
    if tracks_independence and weeks:
        repeats = sum(any(w - 1 in sessions for w in sessions) for sessions in independent_weeks.values())
        savings = [baselines[shop] - median(times.values()) for shop, times in independent_weeks.items()]
        independent = {
            "confirmed_repeat_shops": repeats,
            "active_reviews_with_unknown_assistance": unknown_active,
            "enrolled_including_withdrawals": len(enrolled) if enrolled is not None else None,
            "shops_with_paired_times": len(savings),
            "median_paired_minutes_saved": median(savings) if savings else None,
        }
    return dict(independent_review=independent, weekly_observation_counts=weekly, shops=len(latest),observed_shop_weeks=len(weeks),onboarded_at_last_observation=sum(r[0] for r in latest.values()),
        active_by_week={str(w):sum(r[1] for (_,week),r in weeks.items() if week==w) for w in range(1,5)},
        average_minutes_saved_per_active_week=str((Decimal(sum(r[2] for r in active))/len(active)).quantize(Decimal(".1"),rounding=ROUND_HALF_UP)) if active else None,
        reported_mismatches=sum(r[3] for r in weeks.values()),would_pay_yes=len(willing),
        would_pay_answered=sum(r[4]!="unknown" for r in latest.values()),
        hypothetical_monthly_contribution_inr=str(sum((r[5] for r in willing),Decimal("0.00"))),
        release_decision="human review")
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv",type=Path)
    args=parser.parse_args()
    try:
        with args.csv.open(encoding="utf-8-sig",newline="") as stream:
            print(json.dumps(summarize(stream),indent=2))
    except (ValueError,OSError) as exc:
        parser.exit(2,str(exc)+"\n")
