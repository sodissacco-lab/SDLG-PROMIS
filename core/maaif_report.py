"""District quarterly report in the MAAIF "Production Department Reporting Format (Quarterly)".

Sections A to G follow the Ministry workbook. Every figure is filled from the approved activities and the
registers in the system. Items the system does not record are listed in one table so the DPO can complete
them by hand. Each sector's own activities and results come at the end as appendices.
"""
import io
from collections import OrderedDict

from django.db.models import Avg, Count, Max, Min, Sum

from .crop_vet_models import (
    AgriInput, AIService, CropGrown, CropHarvest, DemonstrationFarm, DiseaseReport, FarmerGroup,
    LivestockCount, LivestockMarket, LivestockMortality, MarketPrice, Outbreak, PestDiseaseReport,
    PostHarvestRecord, SlaughterRecord, TreatmentRecord, VaccinationCampaign,
)
from .ent2_models import Apiary, BSFUnit, VerminReport
from .ent_com_models import SurveillanceRound, Trap, TrapInspection, VectorCount, VectorIncident
from .letterhead import sector_line
from .maaif_models import (
    AnimalFacility, FeedResource, FFSSession, FarmerFieldSchool, InputRelease, ModelFarmer, Stakeholder,
    StorageFacility, ValueAdditionFacility,
)
from .models import Activity, Department
from .narrative import _notes
from .narrative_registers import keep_nonzero
from .reg_models import (
    Boat, CageFarm, DailyCatch, Farmer, FishPond, FishingLicence, HarvestRecord, IllegalFishingIncident,
    LandingSite, LandingSiteRevenue, StockingRecord,
)
from .report_registers import register_tables
from .report_registers_more import more_register_tables
from .reports import build_report, fy_label, quarter_bounds, resolve_period

SECTORS = [("Crops", "A"), ("Veterinary", "B"), ("Fisheries", "C"), ("Entomology", "D"), ("Commercial", "E")]
SEVERITY_ORDER = {"low": 1, "medium": 2, "high": 3}


def _n(v):
    v = v or 0
    try:
        f = float(v)
    except (TypeError, ValueError):
        return v
    return "{:,}".format(int(f)) if f == int(f) else "{:,.1f}".format(f)


def _t(title, header, rows, **kw):
    return dict(title=title, header=header, rows=rows, **kw)


def _in(qs, start, end, field="date"):
    return qs.filter(**{field + "__gte": start, field + "__lte": end})


def _tonnes(kg):
    return round(float(kg or 0) / 1000.0, 2)


def _label(choices, key):
    return dict(choices).get(key, key or "-")


# ---------------------------------------------------------------- A. general information
def _activity_tables(qs):
    by_sector = OrderedDict()
    for dept in Department.objects.order_by("name"):
        by_sector[dept.name] = dict(a=0, m=0, f=0, y=0, p=0)
    for d, m, f, y, p in qs.values_list("department__name", "male", "female", "youth", "pwd"):
        r = by_sector.setdefault(d, dict(a=0, m=0, f=0, y=0, p=0))
        r["a"] += 1
        r["m"] += m or 0
        r["f"] += f or 0
        r["y"] += y or 0
        r["p"] += p or 0
    rows = [[k, v["a"], v["m"], v["f"], v["m"] + v["f"], v["y"], v["p"]] for k, v in by_sector.items()]
    tot = ["Total"] + [sum(r[i] for r in rows) for i in range(1, 7)]
    t1 = _t("A. General information - 1. Extension activities carried out",
            ["Sector", "Activities", "Men reached", "Women reached", "Total reached", "Youth", "Persons with disability"],
            rows + [tot])

    kinds = OrderedDict([
        ("Farm, farmer and site visits / inspections", ("visit", "inspection", "patrol", "supervision")),
        ("Trainings, sensitisation and workshops", ("training", "sensitiz", "sensitis", "workshop")),
        ("Demonstrations", ("demonstration",)),
        ("Surveillance, vaccination, treatment and control", ("surveillance", "vaccination", "treatment", "control", "trap", "enforcement", "outbreak")),
    ])
    cols = ["Crops", "Veterinary", "Fisheries", "Entomology", "Commercial"]
    grid = {k: {c: [0, 0] for c in cols} for k in kinds}
    other = {c: [0, 0] for c in cols}
    for d, t, m, f in qs.values_list("department__name", "activity_type", "male", "female"):
        if d not in cols:
            continue
        low = (t or "").lower()
        for k, words in kinds.items():
            if any(w in low for w in words):
                grid[k][d][0] += 1
                grid[k][d][1] += (m or 0) + (f or 0)
                break
        else:
            other[d][0] += 1
            other[d][1] += (m or 0) + (f or 0)
    rows = []
    for k in list(kinds) + ["Other activities (meetings, office work, planning)"]:
        g = grid.get(k, other)
        rows.append([k] + ["%s / %s" % (_n(g[c][0]), _n(g[c][1])) for c in cols]
                    + ["%s / %s" % (_n(sum(g[c][0] for c in cols)), _n(sum(g[c][1] for c in cols)))])
    t2 = _t("A. 11. Advisory services (number of activities / people reached)",
            ["Type of service"] + cols + ["All sectors"], rows)
    return [t1, t2]


def _farmer_tables(start, end):
    farmers = Farmer.objects.exclude(status="merged")
    flags = [("Crop farmers", "grows_crops"), ("Livestock farmers", "keeps_livestock"), ("Fish farmers", "fish_farming"),
             ("Bee-keepers and sericulture", "does_entomology"), ("Fishers and boat owners", "is_fisher")]
    rows = []
    for label, f in flags:
        base = farmers.filter(**{f: True})
        rows.append([label, base.filter(created_at__date__lte=end).count(),
                     base.filter(created_at__date__gte=start, created_at__date__lte=end).count(),
                     base.filter(created_at__date__lte=end, sex="F").count(),
                     base.filter(created_at__date__lte=end, youth=True).count()])
    allf = farmers.filter(created_at__date__lte=end)
    rows.append(["All registered farmers", allf.count(),
                 farmers.filter(created_at__date__gte=start, created_at__date__lte=end).count(),
                 allf.filter(sex="F").count(), allf.filter(youth=True).count()])
    t1 = _t("A. 6. Farmer registry (as at the end of the quarter)",
            ["Category", "Registered to date", "Registered this quarter", "Women", "Youth"], rows)
    groups = FarmerGroup.objects.filter(created_at__date__lte=end)
    rows = []
    for key, label in FarmerGroup.TYPES:
        g = groups.filter(group_type=key)
        rows.append([label, g.count(), g.filter(created_at__date__gte=start).count(), g.aggregate(s=Sum("members_count"))["s"] or 0])
    t2 = _t("A. 5-7. Farmer groups, SACCOs and cooperatives", ["Type", "Number to date", "Formed this quarter", "Members"], rows)
    return [t1, t2]


# ---------------------------------------------------------------- B. crops
def _crop_tables(start, end):
    out = []
    crops = CropGrown.objects.filter(status="active", created_at__date__lte=end)
    harvest = {}
    for name, kg in _in(CropHarvest.objects.all(), start, end).values_list("crop_grown__crop", "quantity_kg"):
        harvest[name] = harvest.get(name, 0) + float(kg or 0)
    rows = []
    for r in crops.values("crop").annotate(f=Count("farmer", distinct=True), a=Sum("acreage")).order_by("crop"):
        rows.append([r["crop"], r["f"], _n(r["a"]), _tonnes(harvest.get(r["crop"], 0))])
    if rows:
        rows.append(["Total", sum(r[1] for r in rows), _n(sum(float(str(r[2]).replace(",", "")) for r in rows)),
                     round(sum(r[3] for r in rows), 2)])
    out.append(_t("B. 12.1-12.2 Crop enterprises", ["Crop", "Farmers growing", "Acreage", "Harvest recorded this quarter (tonnes)"], rows))

    rows = []
    for r in _in(AgriInput.objects.all(), start, end).values("input_type", "item", "unit").annotate(
            q=Sum("quantity"), f=Count("farmer", distinct=True), g=Count("group", distinct=True)).order_by("input_type", "item"):
        rows.append([_label(AgriInput.TYPES, r["input_type"]), r["item"], _n(r["q"]), r["unit"], r["f"], r["g"]])
    out.append(_t("B. 12.3 Technologies and inputs given to farmers",
                  ["Type", "Item", "Quantity", "Unit", "Farmers", "Groups"], rows))

    rows = [[r["crop"], r["technology"] or "-", r["n"]] for r in
            DemonstrationFarm.objects.filter(status="active", created_at__date__lte=end)
            .values("crop", "technology").annotate(n=Count("id")).order_by("crop")]
    out.append(_t("B. 11. Demonstration sites", ["Crop", "Technology shown", "Sites"], rows))

    out.append(_t("B. 12.4 Crop market prices (UGX, from market price records)",
                  ["Commodity", "Unit", "Markets", "Average", "Lowest", "Highest"],
                  _price_rows("crop", start, end)))

    rows = []
    for r in _in(PostHarvestRecord.objects.all(), start, end).values("storage_method").annotate(
            n=Count("id"), f=Count("farmer", distinct=True), loss=Sum("loss_kg")).order_by("storage_method"):
        rows.append([r["storage_method"] or "Not stated", r["n"], r["f"], _tonnes(r["loss"])])
    out.append(_t("B. 12.5 Post-harvest handling and storage", ["Storage method", "Records", "Farmers", "Loss (tonnes)"], rows))

    rows = []
    for r in _in(PestDiseaseReport.objects.all(), start, end).values("pest_or_disease", "crop").annotate(
            n=Count("id"), area=Sum("area_affected_acres")).order_by("-n"):
        sev = list(_in(PestDiseaseReport.objects.filter(pest_or_disease=r["pest_or_disease"], crop=r["crop"]), start, end)
                   .values_list("severity", flat=True))
        worst = max(sev, key=lambda s: SEVERITY_ORDER.get(s, 0)) if sev else "-"
        acts = [a for a in _in(PestDiseaseReport.objects.filter(pest_or_disease=r["pest_or_disease"], crop=r["crop"]), start, end)
                .values_list("action_taken", flat=True) if a]
        rows.append([r["pest_or_disease"], r["crop"], worst.capitalize(), r["n"], _n(r["area"]), (acts[0][:90] if acts else "-")])
    out.append(_t("B. 12.7 Major crop pests and diseases",
                  ["Pest or disease", "Crop", "Worst severity", "Reports", "Acres affected", "Intervention"], rows))
    return out


def _price_rows(category, start, end):
    rows = []
    qs = _in(MarketPrice.objects.filter(category=category), start, end)
    for r in qs.values("commodity", "unit").annotate(a=Avg("price_ugx"), lo=Min("price_ugx"), hi=Max("price_ugx"),
                                                   m=Count("market", distinct=True)).order_by("commodity"):
        rows.append([r["commodity"], r["unit"], r["m"], _n(round(r["a"])), _n(r["lo"]), _n(r["hi"])])
    return rows


# ---------------------------------------------------------------- C. livestock
def _livestock_tables(start, end):
    out = []
    latest = {}
    for fid, sp, c in LivestockCount.objects.filter(date__lte=end).order_by("farmer_id", "species", "date", "id") \
            .values_list("farmer_id", "species", "count"):
        latest[(fid, sp)] = c
    agg = {}
    for (fid, sp), c in latest.items():
        a = agg.setdefault(sp, [0, 0])
        a[0] += c
        a[1] += 1
    rows = [[_label(LivestockCount._meta.get_field("species").choices, sp), _n(v[0]), v[1]] for sp, v in sorted(agg.items())]
    out.append(_t("C. 13. Livestock numbers (latest count on record per farmer)", ["Species", "Animals", "Households"], rows))

    out.append(_t("C. 13.4 Livestock market prices (UGX, from market price records)",
                  ["Animal or product", "Unit", "Markets", "Average", "Lowest", "Highest"], _price_rows("livestock", start, end)))

    rows = []
    for r in _in(SlaughterRecord.objects.all(), start, end).values("slaughter_place", "species").annotate(
            s=Sum("number_slaughtered"), i=Sum("number_inspected")).order_by("slaughter_place"):
        rows.append([r["slaughter_place"], _label(SlaughterRecord._meta.get_field("species").choices, r["species"]), _n(r["s"]), _n(r["i"])])
    out.append(_t("C. 13.5 Slaughter facilities", ["Facility", "Species", "Slaughtered", "Inspected"], rows))

    rows = []
    for r in _in(DiseaseReport.objects.all(), start, end).values("disease", "species").annotate(
            n=Count("id"), a=Sum("animals_affected"), d=Sum("animals_dead")).order_by("-a"):
        rows.append([r["disease"], _label(DiseaseReport._meta.get_field("species").choices, r["species"]), r["n"], _n(r["a"]), _n(r["d"])])
    out.append(_t("C. 13.6 Major diseases in the quarter", ["Disease", "Species", "Reports", "Animals affected", "Deaths"], rows))

    rows = []
    for r in _in(VaccinationCampaign.objects.all(), start, end).values("disease", "species").annotate(
            n=Count("id"), e=Sum("animals_eligible"), v=Sum("animals_vaccinated")).order_by("disease"):
        cov = "%d%%" % round(100.0 * r["v"] / r["e"]) if r["e"] else "-"
        rows.append([r["disease"], _label(VaccinationCampaign._meta.get_field("species").choices, r["species"]), r["n"], _n(r["e"]), _n(r["v"]), cov])
    out.append(_t("C. 13.7 Vaccinations", ["Disease", "Species", "Campaigns", "Animals eligible", "Animals vaccinated", "Coverage"], rows))

    rows = [[r["drug"], _label(TreatmentRecord._meta.get_field("species").choices, r["species"]), _n(r["a"])] for r in
            _in(TreatmentRecord.objects.all(), start, end).values("drug", "species").annotate(a=Sum("animals_treated")).order_by("drug")]
    ai = _in(AIService.objects.all(), start, end).count()
    if ai:
        rows.append(["Artificial insemination services", "Cattle", ai])
    out.append(_t("C. 13.7 Treatments and other animal health services", ["Drug or service", "Species", "Animals served"], rows))

    rows = [[r["disease"], r["status"].capitalize(), r["start_date"].strftime("%d %b %Y"), r["confirmed_cases"], r["animals_dead"]]
            for r in Outbreak.objects.filter(start_date__lte=end).exclude(end_date__lt=start)
            .values("disease", "status", "start_date", "confirmed_cases", "animals_dead")]
    out.append(_t("C. 13.6 Outbreaks active during the quarter", ["Disease", "Status", "Started", "Confirmed cases", "Animals dead"], rows))

    n_markets = LivestockMarket.objects.filter(status="active", created_at__date__lte=end).count()
    out.append(_t("C. 13.8 Animal disease control and market facilities", ["Facility", "Number"],
                  [["Livestock markets (active)", n_markets]] if n_markets else []))
    return out


# ---------------------------------------------------------------- D. fisheries
def _fisheries_tables(start, end, qs):
    out = []
    fish = qs.filter(department__name="Fisheries")
    counts = OrderedDict()
    for t, m, f in fish.values_list("activity_type", "male", "female"):
        c = counts.setdefault(t, [0, 0])
        c[0] += 1
        c[1] += (m or 0) + (f or 0)
    rows = [[k, v[0], v[1]] for k, v in counts.items()]
    inc = _in(IllegalFishingIncident.objects.all(), start, end).count()
    if inc:
        rows.append(["Illegal fishing incidents recorded", inc, "-"])
    out.append(_t("D. 14. Fisheries activities conducted", ["Activity", "Number conducted", "People reached"], rows))

    ponds = FishPond.objects.filter(created_at__date__lte=end)
    per_owner = ponds.values("owner").annotate(n=Count("id"), a=Sum("size_sqm"))
    buckets = OrderedDict([("1-2 ponds", [0, 0]), ("3-5 ponds", [0, 0]), ("More than 5 ponds", [0, 0])])
    for r in per_owner:
        k = "1-2 ponds" if r["n"] <= 2 else "3-5 ponds" if r["n"] <= 5 else "More than 5 ponds"
        buckets[k][0] += 1
        buckets[k][1] += float(r["a"] or 0)
    rows = [[k, v[0], _n(v[1])] for k, v in buckets.items()]
    rows.append(["Total", sum(v[0] for v in buckets.values()), _n(sum(v[1] for v in buckets.values()))])
    out.append(_t("D. 14.1 Fish farmers", ["Type of farmer", "Farmers", "Pond area (sq. metres)"], rows))

    stocked_now = set(_in(StockingRecord.objects.all(), start, end).values_list("pond_id", flat=True))
    stocked_before = set(StockingRecord.objects.filter(date__lt=start).values_list("pond_id", flat=True))
    rows = []
    for label, qs2 in [("Fish ponds", ponds.exclude(pond_type="tank")), ("Fish tanks", ponds.filter(pond_type="tank"))]:
        ids = set(qs2.values_list("id", flat=True))
        new = len(ids & stocked_now)
        prev = len(ids & stocked_before - stocked_now)
        rows.append([label, prev, new, len(ids) - new - prev, len(ids)])
    cages = CageFarm.objects.filter(created_at__date__lte=end)
    rows.append(["Fish cages (cage farms / cages)", "-", "-", "-", "%s / %s" % (cages.count(), cages.aggregate(s=Sum("number_of_cages"))["s"] or 0)])
    out.append(_t("D. 14.1 Fish farming - stocking status", ["Type", "Stocked earlier", "Stocked this quarter", "Not stocked", "Total"], rows))

    rows = []
    for ls in LandingSite.objects.filter(status="active").select_related("sub_county").order_by("name"):
        rows.append([ls.name, ls.water_body or "-", str(ls.sub_county), "Gazetted" if ls.gazetted else "Not gazetted",
                     Boat.objects.filter(landing_site=ls, status="active").count()])
    out.append(_t("D. 14.2 Landing sites and water bodies", ["Landing site", "Water body", "Sub-county", "Status", "Active boats"], rows))

    rows = []
    for r in _in(DailyCatch.objects.all(), start, end).values("species__name").annotate(k=Sum("quantity_kg")).order_by("-k"):
        rows.append([r["species__name"] or "Not specified", _tonnes(r["k"])])
    if rows:
        rows.append(["Total", round(sum(r[1] for r in rows), 2)])
    out.append(_t("D. 14.4 Capture fish production recorded at landing sites", ["Species", "Quantity landed (tonnes)"], rows))

    hv = _in(HarvestRecord.objects.all(), start, end).aggregate(k=Sum("quantity_kg"))["k"]
    st = _in(StockingRecord.objects.all(), start, end).aggregate(s=Sum("fingerlings"), n=Count("pond", distinct=True))
    rows = []
    if hv:
        rows.append(["Farmed fish harvested (tonnes)", _tonnes(hv)])
    if st["s"]:
        rows.append(["Fingerlings stocked", _n(st["s"])])
        rows.append(["Ponds stocked", st["n"]])
    out.append(_t("D. 14.5 Aquaculture production and inputs", ["Item", "Quantity"], rows))

    licences = FishingLicence.objects.all()
    rows = []
    n_iss = _in(licences, start, end, "issue_date").count()
    if n_iss:
        rows.append(["Licences issued this quarter", n_iss])
    rev = _in(LandingSiteRevenue.objects.all(), start, end).aggregate(s=Sum("amount"))["s"]
    if rev:
        rows.append(["Landing site revenue collected (UGX)", _n(rev)])
    out.append(_t("D. Licensing and revenue", ["Item", "Value"], rows))

    out.append(_t("D. 14. Fish marketing prices (UGX, from market price records)",
                  ["Fish", "Unit", "Markets", "Average", "Lowest", "Highest"], _price_rows("fish", start, end)))
    return out


# ---------------------------------------------------------------- E. entomology
def _entomology_tables(start, end):
    out = []
    rows = []
    for key, label in Apiary.HIVE_TYPES:
        a = Apiary.objects.filter(hive_type=key, status="active", created_at__date__lte=end)
        s = a.aggregate(h=Sum("hives"), c=Sum("colonised_hives"), o=Count("owner", distinct=True))
        if a.exists():
            rows.append([label, s["h"] or 0, s["o"], s["c"] or 0])
    if rows:
        rows.append(["Total"] + [sum(r[i] for r in rows) for i in (1, 2, 3)])
    out.append(_t("E. 15.1 Apiculture - beehives", ["Type of hive", "Hives", "Farmers", "Hives colonised"], rows))

    traps = Trap.objects.filter(created_at__date__lte=end)
    insp = _in(TrapInspection.objects.all(), start, end)
    caught = VectorCount.objects.filter(inspection__in=insp).aggregate(s=Sum("number_caught"))["s"] or 0
    rounds = _in(SurveillanceRound.objects.all(), start, end)
    rows = [
        ["Traps installed this quarter", _in(traps, start, end, "installed_date").count()],
        ["Traps in place (active)", traps.filter(status="active").count()],
        ["Trap inspections", insp.count()],
        ["Flies caught in inspections", _n(caught)],
        ["Surveillance rounds", rounds.count()],
        ["Vector incidents reported", _in(VectorIncident.objects.all(), start, end).count()],
    ]
    out.append(_t("E. 15.5 Non-productive entomology - tsetse and vector control", ["Activity", "Number"], rows))

    rows = []
    bsf = BSFUnit.objects.filter(status="active", created_at__date__lte=end).count()
    if bsf:
        rows.append(["Black soldier fly units (active)", bsf])
    vm = _in(VerminReport.objects.all(), start, end)
    if vm.exists():
        rows.append(["Vermin reports", vm.count()])
        rows.append(["Vermin control actions carried out", vm.filter(controlled=True).count()])
    out.append(_t("E. Other entomology and pest control", ["Item", "Number"], rows))
    return out



# ---------------------------------------------------------------- registers added for the Ministry format
def _maaif_register_tables(start, end):
    out = []
    rows = []
    for r in Stakeholder.objects.filter(status="active").select_related("sub_county").order_by("stakeholder_type", "name"):
        rows.append([r.get_stakeholder_type_display(), r.name, r.focus or "-", str(r.sub_county), r.phone or "-"])
    out.append(_t("A. 5. CSOs, NGOs and agro-input dealers", ["Type", "Name", "What they do or sell", "Sub-county", "Phone"], rows))

    rows = []
    for r in ModelFarmer.objects.filter(status="active", created_at__date__lte=end).select_related("farmer", "farmer__sub_county").order_by("sector", "farmer__name"):
        rows.append([r.get_sector_display(), r.farmer.name, r.farmer.phone or "-", r.enterprise, r.scale or "-", str(r.farmer.sub_county)])
    out.append(_t("A. 11.1 Model farmers", ["Sector", "Farmer", "Phone", "Enterprise", "Scale", "Sub-county"], rows))

    rows = []
    for fs in FarmerFieldSchool.objects.exclude(status="inactive").select_related("sub_county").order_by("sector", "name"):
        ses = _in(FFSSession.objects.filter(school=fs), start, end)
        agg = ses.aggregate(m=Sum("male"), f=Sum("female"))
        rows.append([fs.name, fs.get_sector_display(), fs.enterprise, str(fs.sub_county), fs.members_male + fs.members_female,
                     ses.count(), (agg["m"] or 0) + (agg["f"] or 0)])
    out.append(_t("A. 11.2 Farmer field schools", ["School", "Sector", "Enterprise", "Sub-county", "Members", "Sessions this quarter", "Attendances"], rows))

    rows = []
    for r in _in(InputRelease.objects.all(), start, end).values("sector", "input_type", "item", "unit", "source").annotate(
            q=Sum("quantity"), b=Sum("beneficiaries"), h=Sum("households")).order_by("sector", "input_type", "item"):
        rows.append([_label(InputRelease._meta.get_field("sector").choices, r["sector"]),
                     _label(InputRelease._meta.get_field("input_type").choices, r["input_type"]), r["item"], r["source"] or "-",
                     _n(r["q"]), r["unit"], r["b"], r["h"]])
    out.append(_t("B/C/D/E. Agro-inputs released to farmers (all sectors)",
                  ["Sector", "Type", "Item", "Source", "Quantity", "Unit", "Beneficiaries", "Households"], rows))

    rows = []
    for key, label in StorageFacility._meta.get_field("facility_type").choices:
        q = StorageFacility.objects.filter(facility_type=key, created_at__date__lte=end)
        if q.exists():
            a = q.aggregate(c=Sum("capacity_tonnes"), s=Sum("stored_tonnes"), f=Sum("farmers"), h=Sum("households"))
            rows.append([label, q.count(), q.filter(status="active").count(), _n(a["c"]), _n(a["s"]), _n(a["f"]), _n(a["h"])])
    out.append(_t("B. 12.5 Storage facilities", ["Type", "Facilities", "In use", "Capacity (t)", "Stored (t)", "Farmers", "Households"], rows))

    rows = []
    for r in ValueAdditionFacility.objects.select_related("sub_county").order_by("sector", "facility_type", "name"):
        rows.append([r.get_facility_type_display(), r.name, str(r.sub_county), r.get_status_display(),
                     _n(r.volume_tonnes), r.market_destination or "-"])
    out.append(_t("B. 12.6 Value addition facilities (crops, livestock, fish and honey)",
                  ["Type", "Name or owner", "Sub-county", "Functionality", "Volume processed (t)", "Market destinations"], rows))

    rows = []
    for key, label in FeedResource._meta.get_field("feed_type").choices:
        q = _in(FeedResource.objects.filter(feed_type=key), start, end)
        if q.exists():
            a = q.aggregate(c=Sum("acreage"), t=Sum("quantity_tonnes"), f=Sum("farmers"), h=Sum("households"))
            rows.append([label, _n(a["c"]), _n(a["t"]), _n(a["f"]), _n(a["h"])])
    out.append(_t("C. 13.3 Feed resources for livestock", ["Feed resource", "Acreage", "Quantity (t)", "Farmers", "Households"], rows))

    rows = []
    for r in AnimalFacility.objects.select_related("sub_county").order_by("facility_type", "name"):
        rows.append([r.get_facility_type_display(), r.name, str(r.sub_county), r.get_status_display(), r.livestock_served, r.households_served])
    out.append(_t("C. 13.8 Crushes, dips, slaughter slabs and other animal facilities",
                  ["Type", "Name or location", "Sub-county", "Condition", "Livestock served", "Households served"], rows))
    return out

# ---------------------------------------------------------------- F, G and items to complete by hand
MANUAL_ITEMS = [
    ["A. 1-4", "District profile, headquarters facilities, tractor operations", "Administrative records"],
    ["A. 8-10", "Weather, food security situation and water for production", "Observed or from other offices"],
    ["C. 13.1", "Livestock ownership by farm size bracket", "Counts are recorded, not size brackets"],
    ["E. 15.3-15.4", "Sericulture production and value addition", "Not recorded in the system"],
]


def _challenges(qs):
    chal = _notes(qs, "findings", 5)
    recs = _notes(qs, "follow_up", 5)
    t1 = _t("F. Five major challenges during the quarter (drawn from officers' findings - edit before sending)",
            ["No.", "Challenge"], [[i + 1, c] for i, c in enumerate(chal)] or [["-", "None recorded in approved activities"]])
    t2 = _t("G. Suggested recommendations (drawn from officers' follow-up notes - edit before sending)",
            ["No.", "Recommendation"], [[i + 1, c] for i, c in enumerate(recs)] or [["-", "None recorded in approved activities"]])
    return [t1, t2]


# ---------------------------------------------------------------- appendices
def _appendix(letter, dept_name, period, qs):
    dept = Department.objects.filter(name=dept_name).first()
    if not dept:
        return []
    sq = qs.filter(department=dept)
    out = []
    by_type = OrderedDict()
    for t, o, m, f in sq.values_list("activity_type", "other_activity", "male", "female"):
        name = o if (t or "").startswith("Other") and o else t
        c = by_type.setdefault(name, [0, 0, 0, 0])
        c[0] += 1
        c[1] += m or 0
        c[2] += f or 0
        c[3] += (m or 0) + (f or 0)
    rows = [[k] + v for k, v in sorted(by_type.items())]
    if rows:
        rows.append(["Total"] + [sum(r[i] for r in rows) for i in range(1, 5)])
    out.append(_t("Appendix %s (%s) - activities by type" % (letter, dept_name),
                  ["Activity", "Number", "Men", "Women", "Total reached"], rows, annex=True))
    reg = register_tables(period, dept, None) + more_register_tables(period, dept, None)
    for t in reg:
        rws = keep_nonzero(t["rows"])
        if rws:
            out.append(dict(t, rows=rws, title="Appendix %s (%s) - %s" % (letter, dept_name, t["title"]), annex=True))
    acts = []
    for a in sq.select_related("sub_county", "parish", "officer").order_by("date", "id"):
        place = "District HQ" if a.at_district_hq else (str(a.sub_county) if a.sub_county else "-")
        text = " ".join((a.findings or a.description or "").split())
        acts.append([a.date.strftime("%d %b %Y"), a.activity_label, place,
                     a.officer.get_full_name() or a.officer.username, a.total_beneficiaries,
                     text[:140] + ("..." if len(text) > 140 else "")])
    out.append(_t("Appendix %s (%s) - activities carried out" % (letter, dept_name),
                  ["Date", "Activity", "Place", "Officer", "Reached", "Findings"], acts, annex=True))
    return out


# ---------------------------------------------------------------- entry points
def build(fy, quarter):
    """Returns (data, tables) ready for exports.make_docx / make_pdf and excel()."""
    start, end = quarter_bounds(fy, quarter)
    period = resolve_period("quarterly", end, None, None, None, fy, quarter)
    data = build_report(Activity.objects.all(), period, None, None, False)
    qs = Activity.objects.filter(status="approved", date__gte=start, date__lte=end)
    data["title"] = "PRODUCTION DEPARTMENT QUARTERLY REPORT"
    data["sector_line"] = "MAAIF REPORTING FORMAT - SOROTI DISTRICT"
    data["period"] = "Quarter %d, FY %s (%s to %s)" % (quarter, fy_label(fy), start.strftime("%d %b %Y"), end.strftime("%d %b %Y"))
    data["filename"] = "SDLG_Production_Quarterly_MAAIF_Q%d_%s" % (quarter, fy_label(fy).replace("/", "-"))
    data["prepared_by"] = "SDLG PRODUCTION MIS"
    data["photos"] = []
    data["photo_note"] = ""
    data["register_tables"] = []
    data["annex_title"] = "Appendices: sector-specific activities and results"
    tables = []
    tables += _activity_tables(qs)
    tables += _farmer_tables(start, end)
    tables += _maaif_register_tables(start, end)
    tables += _crop_tables(start, end)
    tables += _livestock_tables(start, end)
    tables += _fisheries_tables(start, end, qs)
    tables += _entomology_tables(start, end)
    tables += _challenges(qs)
    tables.append(_t("To complete by hand (the system does not record these MAAIF items)",
                     ["Item", "What is needed", "Why it is blank"], MANUAL_ITEMS))
    tables = [t for t in tables if t["rows"] or t["title"].startswith(("A.", "F.", "G."))]
    for letter, name in [(l, n) for n, l in SECTORS]:
        tables += _appendix(letter, name, period, qs)
    return data, tables


def excel(data, tables):
    """One sheet for the district report, one sheet per sector appendix."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    main = wb.active
    main.title = "District quarterly report"
    head = PatternFill("solid", fgColor="D9EAD3")

    def put(ws, row, vals, bold=False, fill=None):
        for i, v in enumerate(vals, 1):
            c = ws.cell(row=row, column=i, value=v)
            c.font = Font(bold=bold)
            c.alignment = Alignment(wrap_text=True, vertical="top")
            if fill:
                c.fill = fill

    put(main, 1, ["SOROTI DISTRICT LOCAL GOVERNMENT - PRODUCTION DEPARTMENT"], True)
    put(main, 2, [data["title"] + " (MAAIF format)"], True)
    put(main, 3, [data["period"]])
    r = 5
    sheets = OrderedDict()
    for t in tables:
        if t.get("annex"):
            key = t["title"].split(" - ")[0].replace("Appendix ", "App ").replace("(", "").replace(")", "")[:31]
            ws = sheets.get(key)
            if ws is None:
                ws = wb.create_sheet(key)
                ws._r = 1
                sheets[key] = ws
            put(ws, ws._r, [t["title"]], True)
            put(ws, ws._r + 1, t["header"], True, head)
            for i, row in enumerate(t["rows"]):
                put(ws, ws._r + 2 + i, list(row))
            ws._r += len(t["rows"]) + 4
        else:
            put(main, r, [t["title"]], True)
            put(main, r + 1, t["header"], True, head)
            for i, row in enumerate(t["rows"]):
                put(main, r + 2 + i, list(row))
            r += len(t["rows"]) + 4
    for ws in [main] + list(sheets.values()):
        ws.column_dimensions["A"].width = 52
        for col in "BCDEFGH":
            ws.column_dimensions[col].width = 20
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
