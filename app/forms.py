from typing import Any
from django.contrib.auth.forms import UserCreationForm, PasswordResetForm
from django import forms
from django.contrib.auth.models import User, Permission
from django.contrib.contenttypes.models import ContentType
from .models import Person, Unternehmen, Beteiligte, Branche, Interaktion, Tag
from .widgets import PersonSelect2MultipleWidget, UserSelect2MultipleWidget, UserSelect2Widget, BrancheSelect2MultipleWidget, UnternehmenSelect2Widget, TagSelect2Widget
from render_block import render_block_to_string
from django.core.mail import send_mail
from django.contrib.sites.shortcuts import get_current_site
from django.utils.safestring import mark_safe
from django.utils.translation import gettext_lazy as _
from django_select2.forms import Select2TagWidget
from .utils import generate_pw

class InteraktionForm(forms.ModelForm):
    beteiligte_persons = forms.ModelMultipleChoiceField(
        queryset=Person.objects.all(),
        widget=PersonSelect2MultipleWidget,
        label="External persons involved",
        required=False
    )
    beteiligte_users = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(is_active=True).all().order_by("first_name"),
        required=False,
        widget=UserSelect2MultipleWidget,
        label="Internal Person involved"
    )
    wann = forms.DateTimeField(
        label="When did the interaction take place?",
        widget=forms.DateTimeInput(attrs={"type": "datetime-local"})
    )
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),  # Fetch all existing tags
        widget=TagSelect2Widget(
            # attrs={'data-tags': 'true', 'data-placeholder': 'Select or add tags',
            #        'data-allow-clear': 'true'}
        ),
        required=False
    )

    class Meta:
        model = Interaktion
        fields = ["titel", "wann", "art", "inhalt", "beteiligte_persons", "beteiligte_users", "tags"]
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            beteiligte_persons = Person.objects.filter(
                id__in=self.instance.beteiligte.filter(content_type=ContentType.objects.get_for_model(
                    Person)).values_list('object_id', flat=True)
            )
            beteiligte_users = User.objects.filter(
                id__in=self.instance.beteiligte.filter(content_type=ContentType.objects.get_for_model(
                    User)).values_list('object_id', flat=True)
            )
            self.fields['beteiligte_persons'].initial = beteiligte_persons
            self.fields['beteiligte_users'].initial = beteiligte_users
            print(self.instance.wann.isoformat(timespec="minutes"))
            self.initial["wann"] = self.instance.wann.isoformat(
                timespec="minutes").replace('+00:00', '')
        for field_name, field in self.fields.items():
            if field.required:
                field.label = mark_safe(
                    f'{field.label} <span class="text-danger">*</span>')
    
    def save(self, commit=True, user=None):
        interaktion = super().save(commit=False)
        if not interaktion.pk and user:
            interaktion.created_by = user
        if user:
            interaktion.updated_by = user
        if commit:
            interaktion.save()
            interaktion.beteiligte.clear()
            beteiligte_persons = self.cleaned_data['beteiligte_persons']
            beteiligte_users = self.cleaned_data['beteiligte_users']
            person_content_type = ContentType.objects.get_for_model(Person)
            user_content_type = ContentType.objects.get_for_model(User)

            for person in beteiligte_persons:
                beteiligte_person = Beteiligte.objects.create(
                    content_type=person_content_type, object_id=person.id)
                interaktion.beteiligte.add(beteiligte_person)

            for user in beteiligte_users:
                beteiligte_user = Beteiligte.objects.create(
                    content_type=user_content_type, object_id=user.id)
                interaktion.beteiligte.add(beteiligte_user)

            tags = self.cleaned_data["tags"]
            interaktion.tags.set(tags)
            interaktion.save()
        return interaktion
    
class PersonenForm(forms.ModelForm):
    ansprechpartner = forms.ModelChoiceField(
        label="Contact Person",
        queryset=User.objects.filter(is_active=True).all().order_by("first_name"),
        widget=UserSelect2Widget
    )
    unternehmen = forms.ModelChoiceField(
        label="Company",
        queryset=Unternehmen.objects.all(),
        widget=UnternehmenSelect2Widget
    )
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),  # Fetch all existing tags
        widget=TagSelect2Widget(
            # attrs={'data-tags': 'true', 'data-placeholder': 'Select or add tags',
            #        'data-allow-clear': 'true'}
        ),
        required=False
    )

    class Meta:
        model = Person
        fields = ["titel", "anrede", "vorname", "nachname", "phone", "mail", "unternehmen", "position", "erstkontakt", "ansprechpartner", "notiz", "tags"]
    
    def __init__(self, *args, **kwargs):
        super(PersonenForm, self).__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field.required:
                field.label = mark_safe(
                    f'{field.label if not field.label is None else field_name.capitalize()} <span class="text-danger">*</span>')


# Subclass for business card workflow: unternehmen not required
class PersonenFormBusinessCard(PersonenForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["unternehmen"].required = False
        del self.fields["tags"]


class UnternehmenForm(forms.ModelForm):
    branche = forms.ModelMultipleChoiceField(
        label="Industry",
        queryset=Branche.objects.all(),
        widget=BrancheSelect2MultipleWidget,
    )
    tags = forms.ModelMultipleChoiceField(
        queryset=Tag.objects.all(),  # Fetch all existing tags
        widget=TagSelect2Widget(
            # attrs={'data-tags': 'true', 'data-placeholder': 'Select or add tags',
            #        'data-allow-clear': 'true'}
        ),
        required=False
    )
    class Meta:
        model = Unternehmen
        fields = ["name", "address", "branche", "size", "website", "beschreibung", "tags"]
        labels = {
            "website": _("Website (mit https, am besten aus dem Browser kopieren)"),
            "branche": _("Branche"),
        }
    
    def __init__(self, *args, **kwargs):
        super(UnternehmenForm, self).__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field.required:
                field.label = mark_safe(
                    f'{field.label if not field.label is None else field_name.capitalize()} <span class="text-danger">*</span>')

class UnternehmenBussinessCardForm(UnternehmenForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        del self.fields["tags"]



class UserForm(forms.ModelForm):
    kg_node = forms.BooleanField(label="Personen Node im Pulse-KG erstellen?", required=False)
    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "email", "is_staff"]
    
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            is_new_user = user.pk is None
            user.save()
            if is_new_user:
                user.set_password(generate_pw())
            if user.is_staff:
                content_type = ContentType.objects.get_for_model(User)
                can_add_user = Permission.objects.get(codename="add_user", content_type=content_type)
                can_change_user = Permission.objects.get(codename="change_user", content_type=content_type)
                user.user_permissions.add(can_add_user, can_change_user)
            user.save()

        return user

class UserUpdateForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ["first_name", "last_name", "username", "email", "is_staff", "is_active"]

    def save(self, commit=True):
        user = super().save(commit=False)
        if commit:
            previous_is_staff = User.objects.get(pk=user.pk).is_staff
            user.save()
            if user.is_staff and not previous_is_staff:
                # Add permissions if the user is now staff
                content_type = ContentType.objects.get_for_model(User)
                can_add_user = Permission.objects.get(
                    codename="add_user", content_type=content_type)
                can_change_user = Permission.objects.get(
                    codename="change_user", content_type=content_type)
                user.user_permissions.add(can_add_user, can_change_user)
            elif not user.is_staff and previous_is_staff:
                # Remove permissions if the user is no longer staff
                content_type = ContentType.objects.get_for_model(User)
                can_add_user = Permission.objects.get(
                    codename="add_user", content_type=content_type)
                can_change_user = Permission.objects.get(
                    codename="change_user", content_type=content_type)
                user.user_permissions.remove(can_add_user, can_change_user)
            user.save()
        return user

class SearchForm(forms.Form):
    search_text = forms.CharField()

class CustomResetForm(PasswordResetForm):
    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
    def send_mail(self, subject_template_name, email_template_name,
                  context, from_email, to_email, html_email_template_name=None):
        """
        Send a django.core.mail.EmailMultiAlternatives to `to_email`.
        """
        # Load the plain text template
        current_site = self.request.get_host()
        print(current_site)
        if ':' not in current_site:
            current_site = f"{current_site}:6001"
        context['domain'] = current_site
        print(context)
        html_email_template_name = "registration/password_reset_email.html"
        subject = render_block_to_string(
            html_email_template_name, 'subject', context)
        plain = render_block_to_string(
            html_email_template_name, 'plain', context)
        html = render_block_to_string(
            html_email_template_name, 'html', context)
        send_mail(subject,
                  plain,
                  recipient_list=[to_email],
                  html_message=html)
