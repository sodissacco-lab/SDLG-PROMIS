"""Registers for the MAAIF quarterly report items that had no home in the system."""
from django.db import models

from .crop_vet_models import FarmerGroup  # noqa: F401
from .reg_models import Farmer, Place, Stamped  # noqa: F401


class InputRelease(Place):
    date = models.DateField(verbose_name='Date released')
    sector = models.CharField(max_length=12, choices=[('Crops', 'Crops'), ('Veterinary', 'Livestock'), ('Fisheries', 'Fisheries'), ('Entomology', 'Entomology')], verbose_name='Sector')
    input_type = models.CharField(max_length=12, verbose_name='Type', choices=[('seed', 'Seed or planting material'), ('fertiliser', 'Fertiliser'), ('chemical', 'Pesticide or chemical'), ('tools', 'Tools or equipment'), ('animals', 'Animals or birds'), ('vet_drug', 'Veterinary drugs or vaccines'), ('feed', 'Feed or feed ingredients'), ('fish', 'Fish fry or fingerlings'), ('hives', 'Beehives'), ('other', 'Other')])
    item = models.CharField(max_length=120, verbose_name='Item')
    quantity = models.DecimalField(max_digits=10, decimal_places=1, verbose_name='Quantity')
    unit = models.CharField(max_length=20, default='kg', verbose_name='Unit')
    source = models.CharField(max_length=100, blank=True, verbose_name='Source (for example Agric Extension Grant, MAAIF, partner)')
    farmer = models.ForeignKey('core.Farmer', on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='Farmer (if one person received it)')
    group = models.ForeignKey('core.FarmerGroup', on_delete=models.SET_NULL, null=True, blank=True, related_name='+', verbose_name='Group (if a group received it)')
    beneficiaries = models.PositiveIntegerField(default=1, verbose_name='Number of beneficiaries')
    households = models.PositiveIntegerField(default=1, verbose_name='Number of households')
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return "%s %s" % (self.item, self.date)


class ModelFarmer(Stamped):
    farmer = models.ForeignKey('core.Farmer', on_delete=models.PROTECT, related_name='model_farmer_records')
    sector = models.CharField(max_length=12, choices=[('Crops', 'Crops'), ('Veterinary', 'Livestock'), ('Fisheries', 'Fisheries'), ('Entomology', 'Entomology')], verbose_name='Sector')
    enterprise = models.CharField(max_length=120, verbose_name='Enterprise (for example maize, dairy goats, fish ponds)')
    year_selected = models.PositiveIntegerField(null=True, blank=True, verbose_name='Year selected')
    scale = models.CharField(max_length=120, blank=True, verbose_name='Size or scale (for example 3 acres, 4 ponds)')
    achievements = models.TextField(blank=True, verbose_name='What makes this a model farm')
    status = models.CharField(max_length=10, choices=[('active', 'Active'), ('inactive', 'Inactive')], default='active')

    class Meta:
        ordering = ['farmer__name']

    def __str__(self):
        return "%s - %s" % (self.farmer, self.enterprise)


class FarmerFieldSchool(Place):
    name = models.CharField(max_length=150)
    sector = models.CharField(max_length=12, choices=[('Crops', 'Crops'), ('Veterinary', 'Livestock'), ('Fisheries', 'Fisheries'), ('Entomology', 'Entomology')], verbose_name='Sector')
    enterprise = models.CharField(max_length=120, verbose_name='Enterprise or topic')
    facilitator = models.CharField(max_length=150, blank=True)
    start_date = models.DateField(null=True, blank=True, verbose_name='Date started')
    members_male = models.PositiveIntegerField(default=0, verbose_name='Male members')
    members_female = models.PositiveIntegerField(default=0, verbose_name='Female members')
    status = models.CharField(max_length=10, choices=[('active', 'Running'), ('completed', 'Completed'), ('inactive', 'Stopped')], default='active')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class FFSSession(Stamped):
    school = models.ForeignKey('core.FarmerFieldSchool', on_delete=models.PROTECT, related_name='sessions')
    date = models.DateField()
    topic = models.CharField(max_length=200)
    male = models.PositiveIntegerField(default=0)
    female = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return "%s %s" % (self.school, self.date)


class ValueAdditionFacility(Place):
    sector = models.CharField(max_length=12, choices=[('Crops', 'Crops'), ('Veterinary', 'Livestock'), ('Fisheries', 'Fisheries'), ('Entomology', 'Entomology')], verbose_name='Sector')
    facility_type = models.CharField(max_length=14, verbose_name='Type', choices=[('maize_mill', 'Maize mill'), ('rice_mill', 'Rice mill'), ('cassava_mill', 'Cassava mill'), ('nut_sheller', 'Groundnut sheller or mill'), ('coffee_huller', 'Coffee huller'), ('oil_press', 'Oil press'), ('honey', 'Honey processing'), ('fish', 'Fish processing or smoking'), ('milk', 'Milk cooling or processing'), ('meat', 'Meat processing'), ('other', 'Other')])
    name = models.CharField(max_length=150, verbose_name='Name or owner')
    phone = models.CharField(max_length=40, blank=True)
    volume_tonnes = models.DecimalField(max_digits=10, decimal_places=1, null=True, blank=True, verbose_name='Volume processed in the latest quarter (tonnes)')
    market_destination = models.CharField(max_length=200, blank=True, verbose_name='Market destinations')
    remarks = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=[('active', 'Functional'), ('inactive', 'Not functional')], default='active')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class AnimalFacility(Place):
    facility_type = models.CharField(max_length=14, verbose_name='Type', choices=[('crush', 'Cattle crush'), ('dip', 'Dip tank or spray race'), ('slab', 'Slaughter slab'), ('abattoir', 'Abattoir'), ('quarantine', 'Quarantine station'), ('holding', 'Holding ground'), ('other', 'Other')])
    name = models.CharField(max_length=150, verbose_name='Name or location')
    livestock_served = models.PositiveIntegerField(default=0, verbose_name='Livestock served')
    households_served = models.PositiveIntegerField(default=0, verbose_name='Households served')
    remarks = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=[('active', 'Functional'), ('repair', 'Needs rehabilitation'), ('inactive', 'Not functional')], default='active')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class StorageFacility(Place):
    facility_type = models.CharField(max_length=14, verbose_name='Type', choices=[('granary', 'Local granary'), ('grain_bags', 'Super grain bags'), ('silo_plastic', 'Plastic silo'), ('silo_metal', 'Metallic silo'), ('warehouse', 'Warehouse or store'), ('cold', 'Cold room'), ('other', 'Other')])
    name = models.CharField(max_length=150, verbose_name='Owner or name')
    capacity_tonnes = models.DecimalField(max_digits=10, decimal_places=1, null=True, blank=True, verbose_name='Capacity (tonnes)')
    stored_tonnes = models.DecimalField(max_digits=10, decimal_places=1, null=True, blank=True, verbose_name='Produce stored (tonnes)')
    farmers = models.PositiveIntegerField(default=0, verbose_name='Number of farmers')
    households = models.PositiveIntegerField(default=0, verbose_name='Number of households')
    remarks = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=[('active', 'Active'), ('inactive', 'Inactive')], default='active')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class FeedResource(Place):
    date = models.DateField()
    feed_type = models.CharField(max_length=12, verbose_name='Feed resource', choices=[('improved', 'Improved pasture'), ('natural', 'Natural pasture'), ('silage', 'Silage'), ('hay', 'Hay'), ('concentrate', 'Concentrates'), ('fodder', 'Fodder crops'), ('other', 'Other')])
    acreage = models.DecimalField(max_digits=8, decimal_places=1, null=True, blank=True, verbose_name='Acreage')
    quantity_tonnes = models.DecimalField(max_digits=10, decimal_places=1, null=True, blank=True, verbose_name='Quantity (tonnes)')
    farmers = models.PositiveIntegerField(default=0)
    households = models.PositiveIntegerField(default=0)
    remarks = models.TextField(blank=True)

    class Meta:
        ordering = ['-date', '-id']

    def __str__(self):
        return "%s %s" % (self.get_feed_type_display(), self.date)


class Stakeholder(Place):
    stakeholder_type = models.CharField(max_length=12, verbose_name='Type', choices=[('cso', 'Civil society organisation'), ('ngo', 'NGO or development partner'), ('dealer', 'Agro-input dealer'), ('other', 'Other')])
    name = models.CharField(max_length=150)
    contact_person = models.CharField(max_length=150, blank=True)
    phone = models.CharField(max_length=40, blank=True)
    focus = models.CharField(max_length=200, blank=True, verbose_name='What they do or sell')
    status = models.CharField(max_length=10, choices=[('active', 'Active'), ('inactive', 'Inactive')], default='active')

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


MAAIF_MODELS = [InputRelease, ModelFarmer, FarmerFieldSchool, FFSSession, ValueAdditionFacility, AnimalFacility, StorageFacility, FeedResource, Stakeholder]
