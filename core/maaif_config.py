from . import maaif_models as x
from .reg_config import CONFIGS, SHARED_PLACE, Register

PLACE = SHARED_PLACE

Register(
    "input-releases", x.InputRelease, "Agro-inputs release", "input release", None,
    ["date", "sector", "input_type", "item", "quantity", "unit", "source", "farmer", "group",
     "beneficiaries", "households"] + PLACE + ["remarks"],
    [("Date", "date"), ("Sector", "sector"), ("Type", "get_input_type_display"), ("Item", "item"),
     ("Quantity", "quantity"), ("Unit", "unit"), ("Source", "source"),
     ("Beneficiaries", "beneficiaries"), ("Households", "households"), ("Sub-county", "sub_county")],
    search=("item__icontains", "source__icontains", "farmer__name__icontains", "group__name__icontains"),
    status_field=None, kind="record", date_field="date", sum=("quantity", "Quantity released"),
)

Register(
    "model-farmers", x.ModelFarmer, "Model farmers", "model farmer", None,
    ["farmer", "sector", "enterprise", "year_selected", "scale", "achievements", "status"],
    [("Farmer", "farmer.name"), ("Phone", "farmer.phone"), ("Sector", "sector"), ("Enterprise", "enterprise"),
     ("Scale", "scale"), ("Selected", "year_selected"), ("Sub-county", "farmer.sub_county"),
     ("Status", "get_status_display")],
    search=("farmer__name__icontains", "enterprise__icontains"),
    sub_county="farmer__sub_county",
)

Register(
    "farmer-field-schools", x.FarmerFieldSchool, "Farmer field schools", "farmer field school", None,
    ["name", "sector", "enterprise", "facilitator", "start_date", "members_male", "members_female"] + PLACE + ["status"],
    [("Name", "name"), ("Sector", "sector"), ("Enterprise", "enterprise"), ("Facilitator", "facilitator"),
     ("Male", "members_male"), ("Female", "members_female"), ("Sessions", "sessions.count"),
     ("Sub-county", "sub_county"), ("Status", "get_status_display")],
    search=("name__icontains", "enterprise__icontains", "facilitator__icontains"),
    dup=True,
    children=[{"title": "Sessions held", "key": "ffs-sessions", "fk": "school"}],
)

Register(
    "ffs-sessions", x.FFSSession, "Field school sessions", "field school session", None,
    ["school", "date", "topic", "male", "female"],
    [("Date", "date"), ("School", "school.name"), ("Topic", "topic"), ("Male", "male"), ("Female", "female")],
    search=("school__name__icontains", "topic__icontains"),
    sub_county="school__sub_county", status_field=None, kind="record", date_field="date",
)

Register(
    "value-addition-facilities", x.ValueAdditionFacility, "Value addition facilities", "value addition facility", None,
    ["sector", "facility_type", "name", "phone", "volume_tonnes", "market_destination", "remarks"] + PLACE + ["status"],
    [("Sector", "sector"), ("Type", "get_facility_type_display"), ("Name or owner", "name"),
     ("Phone", "phone"), ("Volume (t)", "volume_tonnes"), ("Sub-county", "sub_county"),
     ("Status", "get_status_display")],
    search=("name__icontains", "market_destination__icontains"), dup=True,
)

Register(
    "animal-facilities", x.AnimalFacility, "Crushes, dips and slaughter facilities", "animal facility", "Veterinary",
    ["facility_type", "name", "livestock_served", "households_served", "remarks"] + PLACE + ["status"],
    [("Type", "get_facility_type_display"), ("Name or location", "name"), ("Livestock served", "livestock_served"),
     ("Households", "households_served"), ("Sub-county", "sub_county"), ("Status", "get_status_display")],
    search=("name__icontains",), dup=True,
)

Register(
    "storage-facilities", x.StorageFacility, "Storage facilities", "storage facility", None,
    ["facility_type", "name", "capacity_tonnes", "stored_tonnes", "farmers", "households", "remarks"] + PLACE + ["status"],
    [("Type", "get_facility_type_display"), ("Owner or name", "name"), ("Capacity (t)", "capacity_tonnes"),
     ("Stored (t)", "stored_tonnes"), ("Farmers", "farmers"), ("Sub-county", "sub_county"),
     ("Status", "get_status_display")],
    search=("name__icontains",), dup=True,
)

Register(
    "feed-resources", x.FeedResource, "Pastures and feed resources", "feed resource record", "Veterinary",
    ["date", "feed_type", "acreage", "quantity_tonnes", "farmers", "households", "remarks"] + PLACE,
    [("Date", "date"), ("Feed", "get_feed_type_display"), ("Acreage", "acreage"),
     ("Quantity (t)", "quantity_tonnes"), ("Farmers", "farmers"), ("Sub-county", "sub_county")],
    status_field=None, kind="record", date_field="date",
)

Register(
    "stakeholders", x.Stakeholder, "CSOs, NGOs and agro-input dealers", "stakeholder", None,
    ["stakeholder_type", "name", "contact_person", "phone", "focus"] + PLACE + ["status"],
    [("Type", "get_stakeholder_type_display"), ("Name", "name"), ("Contact", "contact_person"),
     ("Phone", "phone"), ("What they do", "focus"), ("Sub-county", "sub_county"), ("Status", "get_status_display")],
    search=("name__icontains", "focus__icontains"), dup=True,
)
