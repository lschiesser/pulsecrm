from django_select2.views import AutoResponseView
from django.http import JsonResponse
from django import forms
from django_select2.forms import Select2MultipleWidget, Select2Widget, Select2TagWidget
from django.contrib.auth.models import User
from .models import Person, Tag


class PersonSelect2MultipleWidget(Select2MultipleWidget):
    search_fields = [
        'vorname__icontains',
        'nachname__icontains'
    ]


class UserSelect2MultipleWidget(Select2MultipleWidget):
    search_fields = [
        'username__icontains',
    ]

class BrancheSelect2MultipleWidget(Select2MultipleWidget):
    search_fields = [
        'name__icontains'
    ]

class UnternehmenSelect2Widget(Select2Widget):
    search_fields = [
        'name__icontains'
    ]

class UserSelect2Widget(Select2Widget):
    search_fields = [
        'username__icontains',
        'first_name__icontains',
        'last_name__icontains'
    ]


class TagSelect2Widget(Select2TagWidget):

    def value_from_datadict(self, data, files, name):
        """
        This method is used to extract the value from the submitted form data.
        We can customize it to handle both new tags and existing tags.
        """
        # Get the list of tags from the form data (it comes as a list of strings)
        tag_names = data.getlist(name)

        # Process the tags here: Fetch existing and create new ones
        tag_objects = []
        for name in tag_names:
                # New tag name, create or get it
            if name.isdigit():
                tag = Tag.objects.get(id=name)
            else:
                tag, created = Tag.objects.get_or_create(name=name.strip())
            # Collect the tag IDs for form submission
            tag_objects.append(tag.id)
        # Return the list of tag IDs, which is what ModelMultipleChoiceField expects
        return tag_objects
    
    def optgroups(self, name, value, attrs=None):
        """
        Custom method to display both existing queryset options and selected ones.
        """
        # Get all available tags (the queryset from the field)
        queryset = self.choices.queryset
        selected = set(value)  # IDs of the currently selected tags

        # List to hold all the options (selected and available)
        options = []

        # Add available options (from queryset)
        for i, tag in enumerate(queryset):
            options.append(
                self.create_option(name, tag.id, tag.name,
                                   (str(tag.id) in selected), i)
            )

        # Add selected tags (from value) that may not be in the queryset
        # This ensures new tags are also displayed
        for val in value:
            if not queryset.filter(id=val).exists():  # If it's not in the queryset
                tag = Tag.objects.get(id=val)
                options.append(
                    self.create_option(
                        name, tag.id, tag.name, True, len(options))
                )

        # Return the list of options (subgroup)
        return [(None, options, 0)]
