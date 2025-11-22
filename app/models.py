from django.db import models
from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey, GenericRelation
from django.contrib.contenttypes.models import ContentType
from django.urls import reverse
from django.contrib.auth.models import User
from simple_history.models import HistoricalRecords

# Create your models here.

class Person(models.Model):
    titel = models.CharField(max_length=10, null=True, blank=True)
    anrede = models.CharField(choices=[
        ("Mr", "Mr"),
        ("Mrs", "Mrs"),
    ], default="Mr", max_length=10)
    vorname = models.CharField(max_length=255, verbose_name="First name")
    nachname = models.CharField(max_length=255, verbose_name="Last name")
    position = models.CharField(max_length=255, null=True, blank=True)
    phone = models.CharField(max_length=255, null=True, blank=True)
    mail = models.EmailField(null=True, blank=True)
    unternehmen = models.ForeignKey("Company", on_delete=models.PROTECT)
    notiz = models.TextField(null=True, blank=True, verbose_name="Note")
    erstkontakt = models.CharField(choices=[
        ("M", "Fair"),
        ("V", "Event"),
        ("D", "Service Provider"),
        ("P", "Project"),
        ("A", "Thesis"),
        ("I", "Initiation Contact"),
        ("W", "Forwarded Contact"),
        ("L", "LinkedIn"),
    ], max_length=1, default="M"
    )
    ansprechpartner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Contact Partner")
    tags = models.ManyToManyField("Tag", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords(m2m_fields=["tags"])

    class Meta:
        ordering = ["nachname"]

    def __str__(self) -> str:
        if self.titel:
            return f"{self.titel} {self.vorname} {self.nachname}"
        return f"{self.vorname} {self.nachname}"
    
    def get_absolute_url(self):
        return reverse("person_detail", args=[str(self.id)])
    
    def last_contacted(self):
        content_type = ContentType.objects.get_for_model(Person)
        beteiligte_entries = Beteiligte.objects.filter(
            content_type=content_type, object_id=self.id)
        last_interaktion = Interaktion.objects.filter(
            beteiligte__in=beteiligte_entries).order_by('-wann').first()
        if last_interaktion:
            return last_interaktion.wann
        return None
    


class Unternehmen(models.Model):
    name = models.CharField(max_length=255)
    address = models.TextField()
    branche = models.ManyToManyField('Industry', related_name='branche')
    size = models.CharField(choices=[
        ('na', '---'),
        ("small", "< 10"),
        ("mittel", "10 - 49"),
        ("groß", "50 - 249"),
        ("konzern", "250+")
    ], default=("na"), max_length=10)
    website = models.URLField(null=True, blank=True)
    beschreibung = models.TextField(null=True, blank=True, verbose_name="Description")
    tags = models.ManyToManyField("Tag", null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    history = HistoricalRecords(m2m_fields=["branche", "tags"])
    
    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
    
    def get_absolute_url(self):
        return reverse("unternehmen_detail", args=[str(self.id)])


class Beteiligte(models.Model):
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')

    def __str__(self) -> str:
        return str(self.content_object)


class Interaktion(models.Model):
    titel = models.CharField(max_length=255)
    beteiligte = models.ManyToManyField(
        Beteiligte, related_name='interaktionen')
    inhalt = models.TextField()
    wann = models.DateTimeField()
    art = models.CharField(choices=[
        ("tel", "Telefonat"),
        ("mail", "E-Mail"),
        ("meet", "Meeting"),
        ("v", "Veranstaltung"),
    ], default=("tel"), max_length=10)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    tags = models.ManyToManyField("Tag", null=True, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='created_interaktionen')
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='updated_interaktionen',)
    history = HistoricalRecords(m2m_fields=["beteiligte", "tags"])
    
    def get_absolute_url(self):
        return reverse("interaktion_detail", args=[str(self.id)])


# evtl. class Branche
class Branche(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
    
    def get_absolute_url(self):
        return reverse("branchen_detail", args=[str(self.id)])

def get_name(self):
    return f"{self.first_name} {self.last_name}"

def user_get_absolute_url(self):
    return reverse('user_detail', args=[str(self.id)])


class Tag(models.Model):
    name = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return self.name

User.add_to_class("__str__", get_name)
User.add_to_class('get_absolute_url', user_get_absolute_url)

class UserMeta:
    ordering = ["first_name"]
User.add_to_class("Meta", UserMeta)