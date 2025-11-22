from django import forms
from django.core.validators import MinValueValidator, MaxValueValidator
from django_select2 import forms as s2forms
from django.utils.safestring import mark_safe

class PersonWidget(s2forms.Select2MultipleWidget):
    """Widget for searching and selecting multiple persons"""
    
    def build_attrs(self, base_attrs, extra_attrs=None):
        base_attrs = super().build_attrs(base_attrs, extra_attrs)
        base_attrs.update({
            "data-minimum-input-length": 2,  # Start searching after 2 characters
            "data-placeholder": "Namen eingeben zum Suchen...",
            "data-close-on-select": "false",  # Keep dropdown open for multiple selections
            "data-allow-clear": "true",
        })
        return base_attrs

class ProjectWidget(s2forms.Select2Widget):
    def build_attrs(self, base_attrs, extra_attrs=None):
        base_attrs = super().build_attrs(base_attrs, extra_attrs)
        base_attrs.update({
            "data-minimum-input-length": 0,
            "data-placeholder": "Projekt eingeben zum Suchen...",
            "data-close-on-select": "true",
            "data-allow-clear": "true"
        })
        return base_attrs

class SkillWidget(s2forms.Select2Widget):

    def build_attrs(self, base_attrs, extra_attrs=None):
        base_attrs = super().build_attrs(base_attrs, extra_attrs)
        base_attrs.update({
            "data-minimum-input-length": 0,  # Start searching after 2 characters
            "data-placeholder": "Skill eingeben zum Suchen...",
            "data-close-on-select": "true",  # Keep dropdown open for multiple selections
            "data-allow-clear": "true",
        })
        return base_attrs

class ProjectForm(forms.Form):
    title = forms.CharField(
        label="Titel",
        widget=forms.TextInput(),
        required=True
    )
    abstract = forms.CharField(
        label="Abstract",
        widget=forms.Textarea(attrs={"rows": 8}),
        required=True
    )
    personen = forms.MultipleChoiceField(
        label="Personen",
        widget=PersonWidget,
        required=True
    )
    aliases = forms.CharField(
        label="Aliasse (z.B. Projektkürzel)",
        widget=forms.TextInput(),
        required=False
    )
    url = forms.URLField(
        required=False,
        label="URL",
    )
    outlet = forms.CharField(
        required=False,
        label="Outlet"
    )
    project = forms.ChoiceField(
        label="Überprojekt",
        widget=ProjectWidget,
        required=True
    )

    def __init__(self, *args, **kwargs):
        type = kwargs.pop("type", None)
        person_choices = kwargs.pop("person_choices", None)
        project_choices = kwargs.pop("project_choices", None)
        super().__init__(*args, **kwargs)

        if person_choices:
            if isinstance(person_choices[0], str):
                choices = [(person, person) for person in person_choices]
            else:
                choices = person_choices
        if project_choices:
            if isinstance(project_choices[0], str):
                project_choices = [(p, p) for p in project_choices]
        
        self.fields["personen"].choices = choices
        self.fields["project"].choices = project_choices

        # A dictionary to hold fields to remove for a cleaner logic
        fields_to_remove = []

        if type=="pub":
            self.fields["url"].required = True
            self.fields["outlet"].required = True
            self.fields["personen"].label = "Autoren des "
            fields_to_remove.extend(["aliases", "project"])
        elif type == "repo":
            self.fields["url"].required = True
            self.fields["abstract"].label = "README (raw version)"
            self.fields["personen"].label = "Contributor"
            fields_to_remove.extend(["outlet", "aliases", "project"])
        elif type == "project":
            self.fields["abstract"].label = "Projektbeschreibung"
            fields_to_remove.extend(["url", "outlet", "project"])
        elif type == "subproject":
            self.fields["abstract"].label = "Projektbeschreibung"
            fields_to_remove.extend(["url", "outlet", "aliases"])
        
        for field_name in fields_to_remove:
            if field_name in self.fields:
                del self.fields[field_name]
        for field_name, field in self.fields.items():
            if field.required:
                field.label = mark_safe(
                    f'{field.label if not field.label is None else field_name.capitalize()} <span class="text-danger">*</span>')
    
    def clean_personen(self):
        personen = self.cleaned_data.get("personen")

        if not personen:
            raise forms.ValidationError("Es muss mindestens eine Person ausgewählt werden")
        
        if isinstance(personen, list):
            if len(personen) == 0:
                raise forms.ValidationError("Es muss mindestens eine Person ausgwählt werden")
            return personen

class SkillConfirmationForm(forms.Form):
    skills = forms.CharField(
        label="Generierte Skills",
        help_text="Skills können komma-separiert angegeben werden",
        widget=forms.Textarea(attrs={"rows": 3})
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if field.required:
                field.label = mark_safe(
                    f'{field.label if not field.label is None else field_name.capitalize()} <span class="text-danger">*</span>')

class AddProjectForm(forms.Form):
    project = forms.ChoiceField(
        choices=[],
        widget=forms.Select(attrs={'class': 'form-control'})
    )
    
    def __init__(self, *args, **kwargs):
        available_projects = kwargs.pop('available_projects', [])
        super().__init__(*args, **kwargs)
        self.fields['project'].choices = [('', 'Bitte auswählen')] + [(p, p) for p in available_projects]

class AddExistingSkillForm(forms.Form):
    skill = forms.ChoiceField(#
        choices=[],
        widget=SkillWidget
        )
    
    level = forms.ChoiceField(
        widget=forms.Select(attrs={'class': 'form-control'}),
        choices=[
            (None, 'Level auswählen'),
            (1, "Grundlagen"),
            (2, "Wissen"),
            (3, "Experte"),
        ],
        required=False
    )
    
    def __init__(self, *args, **kwargs):
        available_projects = kwargs.pop('available_skills', [])
        super().__init__(*args, **kwargs)
        self.fields['skill'].choices = [('', 'Bitte auswählen')] + [(p, p) for p in available_projects]

class SkillForm(forms.Form):
    skill_name = forms.CharField(
        max_length=100,
        required=True,
        label="Skill",
        widget=forms.TextInput(attrs={"class": "form-control"})
    )
    level = forms.ChoiceField(
        widget=forms.Select(attrs={'class': 'form-control'}),
        choices=[
            (None, 'Level auswählen'),
            (1, "Grundlagen"),
            (2, "Wissen"),
            (3, "Experte"),
        ],
        required=False
    )

class CreatePersonForm(forms.Form):
    name = forms.CharField()

class AdminAssignProjectForm(forms.Form):
    person = forms.ChoiceField(
        choices=[],
        widget=ProjectWidget
    )
    project = forms.ChoiceField(
        choices=[],
        widget=ProjectWidget
    )

    def __init__(self, *args, **kwargs):
        persons = kwargs.pop('persons', [])
        projects = kwargs.pop('projects', [])
        super().__init__(*args, **kwargs)
        self.fields['person'].choices = [('', 'Bitte auswählen')] + [(p, p) for p in persons]
        self.fields["project"].choices = [('', 'Bitte auswählen')] + [(p, p) for p in projects]
