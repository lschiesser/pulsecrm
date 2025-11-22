from django.contrib.auth.tokens import default_token_generator
from django.contrib.sites.shortcuts import get_current_site
from django.forms import BaseModelForm
from django.template.loader import render_to_string
from django.contrib.auth.views import PasswordResetView
from django.urls import reverse, reverse_lazy
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.utils.text import slugify
from django.utils import timezone
from django.shortcuts import render, redirect, get_object_or_404
from django.views import generic, View
from django.urls import reverse_lazy
from django.contrib.contenttypes.models import ContentType
from .models import Person, Unternehmen, Beteiligte, Branche, Interaktion
from .forms import InteraktionForm, PersonenForm, UserForm, UserUpdateForm, SearchForm, CustomResetForm, UnternehmenForm, PersonenFormBusinessCard, UnternehmenBussinessCardForm
from .permissions import StaffMemberRequiredMixin
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from render_block import render_block_to_string
from django.core.mail import send_mail
from django.db.models import Q
from django.http import HttpResponseBadRequest, HttpResponse, Http404, JsonResponse
from .utils import outlook_export, extract_business_card_info
import csv
from datetime import timedelta
from pulsekg.models import MemgraphService
from .schemas import BusinessCardInfo
from django.core.files.storage import default_storage
from django.conf import settings
import os

# Create your views here.
@login_required
def home(request):
    interaktionen = Interaktion.objects.all().order_by('-wann')[:10]
    personen = Person.objects.all().order_by("-updated_at")[:5]
    form = SearchForm()
    ctx = {
        "interaktionen": interaktionen,
        "personen": personen,
        "form": form
    }
    return render(request, 'index.html', context=ctx)

@login_required
def search(request):
    form = SearchForm(request.POST)
    if form.is_valid():
        search_text = form.cleaned_data["search_text"]
        persons = Person.objects.filter(Q(vorname__icontains=search_text) | Q(nachname__icontains=search_text) | Q(position__icontains=search_text) | Q(
            notiz__icontains=search_text) | Q(unternehmen__name__icontains=search_text) | Q(tags__name__icontains=search_text)).distinct()
        unternehmen = Unternehmen.objects.filter(Q(name__icontains=search_text) | Q(
            branche__name__icontains=search_text) | Q(tags__name__icontains=search_text)).distinct()
        interaktionen = Interaktion.objects.filter(Q(titel__icontains=search_text) | Q(
            inhalt__icontains=search_text) | Q(tags__name__icontains=search_text)).distinct()
        interaktionen = interaktionen.order_by("-wann")
        ctx = {
            'personen': persons,
            'unternehmen_list': unternehmen,
            'interaktionen': interaktionen,
            'form': form,
            'search_text': search_text
        }
        return render(request, 'search.html', context=ctx)
    else:
        return HttpResponseBadRequest("Bad request.")

@login_required
def whats_new(request):
    return render(request, "app/whats_new.html")

@login_required
def get_unternehmen(request):
    name = request.GET.get("name")
    if name:
        unternehmen_list = Unternehmen.objects.filter(name__icontains=name).all()
        data = []
        for unternehmen in unternehmen_list:
            data.append({"name": unternehmen.name, "url": unternehmen.get_absolute_url()})
        return JsonResponse({"data": data})
    return JsonResponse()

# Personen
class PersonListView(LoginRequiredMixin, generic.ListView):
    model = Person

class PersonDetailView(LoginRequiredMixin, generic.DetailView):
    model = Person

    def get_context_data(self, **kwargs):
        context =  super().get_context_data(**kwargs)
        content_type = ContentType.objects.get_for_model(Person)
        beteiligte_entries = Beteiligte.objects.filter(content_type=content_type, object_id=self.kwargs["pk"])
        interaktionen = Interaktion.objects.filter(
            beteiligte__in=beteiligte_entries).distinct()
        interaktionen = interaktionen.order_by("-wann")
        context["interaktionen"] = interaktionen
        return context
        

class PersonCreateView(LoginRequiredMixin, generic.CreateView):
    model = Person
    form_class = PersonenForm

class PersonEditView(LoginRequiredMixin, generic.UpdateView):
    model = Person
    form_class = PersonenForm

class PersonDeleteView(StaffMemberRequiredMixin, generic.DeleteView):
    model = Person
    success_url = reverse_lazy("person_list")

def export_kontakte(request):
    personen = Person.objects.all()
    response = HttpResponse(
        content_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="kontakte.csv"'
        },
    )
    writer = csv.writer(response)
    format = request.GET.get("format")
    if format == "o":
        header, rows = outlook_export(persons=personen)
        writer.writerow(header)
        writer.writerows(rows)
    else:
        field_names = [field.name for field in Person._meta.fields]
        writer.writerow(field_names)
        for person in personen:
            row = [getattr(person, field) for field in field_names]
            writer.writerow(row)
    return response


# Unternehnen
class UnternehmenListView(LoginRequiredMixin, generic.ListView):
    model = Unternehmen

class UnternehmenDetailView(LoginRequiredMixin, generic.DetailView):
    model = Unternehmen

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        personen = Person.objects.filter(unternehmen=self.kwargs["pk"]).all()
        context["personen"] = personen
        return context

class UnternehmenCreateView(LoginRequiredMixin, generic.CreateView):
    model = Unternehmen
    form_class = UnternehmenForm

class UnternehmenUpdateView(LoginRequiredMixin, generic.UpdateView):
    model = Unternehmen
    form_class = UnternehmenForm

class UnternehmenDeleteView(StaffMemberRequiredMixin, generic.DeleteView):
    model = Unternehmen
    success_url = reverse_lazy("unternehmen_list")

@login_required
def export_angestellte(request, pk):
    unternehmen = Unternehmen.objects.filter(id=pk).first()
    personen = Person.objects.filter(unternehmen=unternehmen).all()
    response = HttpResponse(
        content_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{slugify(unternehmen.name)}.csv"'
        },
    )
    writer = csv.writer(response)
    format = request.GET.get("format")
    if format == "o":
        header, rows = outlook_export(persons=personen)
        writer.writerow(header)
        writer.writerows(rows)
    else:
        field_names = [field.name for field in Person._meta.fields]
        writer.writerow(field_names)
        for person in personen:
            row = [getattr(person, field) for field in field_names]
            writer.writerow(row)
    return response


# Branchen
class BranchenListView(LoginRequiredMixin, generic.ListView):
    model = Branche

class BranchenDetailView(LoginRequiredMixin, generic.DetailView):
    model = Branche

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        unternehmen = Unternehmen.objects.filter(branche__id=self.kwargs["pk"]).all()
        context["unternehmen_list"] = unternehmen
        return context

class BranchenCreateView(LoginRequiredMixin, generic.CreateView):
    model = Branche
    fields = ["name"]

class BrancheEditView(LoginRequiredMixin, generic.UpdateView):
    model = Branche
    fields = ["name"]

class BranchenDeleteView(StaffMemberRequiredMixin, generic.DeleteView):
    model = Branche
    success_url = reverse_lazy("branchen_list")

# Interaktionen
class InteraktionListView(LoginRequiredMixin, generic.ListView):
    model = Interaktion

class InteraktionDetailView(LoginRequiredMixin, generic.DetailView):
    model = Interaktion

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["editable"] = (
            timezone.now() - context["interaktion"].created_at) < timedelta(hours=1)
        return context

@login_required
def create_interaktion(request):
    if request.method == "POST":
        form = InteraktionForm(request.POST)
        if form.is_valid():
            interaktion = form.save(user=request.user)
            return redirect('interaktion_detail', pk=interaktion.pk)
    else:
        form = InteraktionForm()
    return render(request, "create_interaktion.html", {"form": form})

@login_required
def edit_interaktion(request, pk):
    interaktion = get_object_or_404(Interaktion, pk=pk)
    if request.method == "POST":
        form = InteraktionForm(request.POST, instance=interaktion)
        if form.is_valid():
            form.save(user=request.user)
            return redirect('interaktion_detail', pk=interaktion.pk)
    else:
        form = InteraktionForm(instance=interaktion)
    return render(request, "edit_interaktion.html", {'form': form, 'interaktion': interaktion})

class InteraktionDeleteView(LoginRequiredMixin, generic.DeleteView):
    model = Interaktion
    success_url = reverse_lazy("interaktion_list")

    def get_queryset(self):
        queryset = super().get_queryset()

        # Allow superusers to delete any item
        if self.request.user.is_superuser:
            return queryset

        # Only allow deletion by the creator
        return queryset.filter(created_by=self.request.user)

    def delete(self, request, *args, **kwargs):
        obj = self.get_object()

        # Enforce one-hour deletion restriction for non-superusers
        if not request.user.is_superuser:
            time_since_creation = timezone.now() - obj.created_at
            if time_since_creation.total_seconds() < 3600:  # 3600 seconds = 1 hour
                raise Http404(
                    "You can only delete this item one hour after creation.")

        return super().delete(request, *args, **kwargs)

# Admin stuff
class UserCreationView(PermissionRequiredMixin, generic.CreateView):
    form_class = UserForm
    model = User
    permission_required = "auth.add_user"
    success_url = reverse_lazy('user_list')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request  # Pass the request object to the form
        return kwargs

    def form_valid(self, form):
        response = super().form_valid(form)
        user = form.instance
        current_site = self.request.get_host()
        print(current_site)
        if ':' not in current_site:
            current_site = f"{current_site}:6001"
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        password_reset_link = reverse('password_reset_confirm', kwargs={
            'uidb64': uid,
            'token': token,
        })
        protocol = self.request.scheme
        template = "email/account_activation_email.html"
        ctx = {
            'user': user,
            'domain': current_site,
            'uid': uid,
            'token': token,
            'protocol': protocol
        }
        subject = render_block_to_string(template, 'subject', ctx)
        plain = render_block_to_string(template, 'plain', ctx)
        html = render_block_to_string(template, 'html', ctx)
        send_mail(subject, 
                  plain,  
                  recipient_list=[user.email],
                  html_message=html)
        if form.cleaned_data["kg_node"]:
            person_name = user.get_full_name()
            mg_service = MemgraphService()
            mg_service.create_person(name=person_name)
        return response

class UserUpdateView(PermissionRequiredMixin, generic.UpdateView):
    form_class = UserUpdateForm
    model = User
    permission_required = "auth.change_user"
    success_url = reverse_lazy('user_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        user = form.instance
        name = user.get_full_name()
        mg_service = MemgraphService()
        mg_service.change_active_status(name, form.cleaned_data["is_active"])
        return response
    

class UserListView(StaffMemberRequiredMixin, generic.ListView):
    model = User
    ordering = "first_name"

class UserDetailView(StaffMemberRequiredMixin, generic.DetailView):
    model = User

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        persons = Person.objects.filter(ansprechpartner__id=self.kwargs["pk"]).all()
        print(persons)
        context["person_list"] = persons
        return context

@login_required
def profile(request):
    user = User.objects.filter(id=request.user.id).first()
    return render(request, 'auth/user_detail.html', {"user": user})


class CustomPasswordResetView(PasswordResetView):
    form_class = CustomResetForm

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['request'] = self.request  # Pass the request object to the form
        return kwargs



# Step 1: Upload and extract info
class BusinessCardUploadView(LoginRequiredMixin, View):
    def get(self, request):
        return render(request, "app/upload_card.html")

    def post(self, request):
        file = request.FILES["card_image"]
        file_path = default_storage.save(f"tmp/{file.name}", file)
        abs_path = os.path.join(settings.MEDIA_ROOT, file_path)

        try:
            info: BusinessCardInfo = extract_business_card_info(abs_path)
        except Exception as e:
            return render(request, "app/upload_card.html", {"error": str(e)})
        finally:
            default_storage.delete(f"tmp/{file.name}")

        unternehmen_list = Unternehmen.objects.filter(name__icontains=info.company_name).all()
        if len(unternehmen_list) == 1:
            unternehmen = unternehmen_list[0]
            unternehmen_form = None
        else:
            unternehmen = None
            unternehmen_form = UnternehmenBussinessCardForm(initial={
                "name": info.company_name,
                "address": info.company_address,
            })

        # Pre-fill PersonenForm with extracted info
        person_initial = {
            "vorname": info.first_name,
            "nachname": info.last_name,
            "mail": info.email,
            "telefon": info.phone,
            "position": info.position,
            "unternehmen": unternehmen.pk if unternehmen else None,
        }

        person_form = PersonenFormBusinessCard(initial=person_initial)

        context = {
            "info": info,
            "unternehmen": unternehmen,
            "unternehmen_form": unternehmen_form,
            "person_form": person_form,
        }
        return render(request, "app/edit_card_info.html", context)


# Step 2: Handle submission of forms (Person and ggf. Unternehmen)
class BusinessCardProcessView(LoginRequiredMixin, View):
    def post(self, request):
        unternehmen_form = None
        unternehmen = None
        if "unternehmen_form_submitted" in request.POST:
            unternehmen_form = UnternehmenBussinessCardForm(request.POST)
            if unternehmen_form.is_valid():
                unternehmen = unternehmen_form.save()
        elif "unternehmen_id" in request.POST:
            unternehmen = Unternehmen.objects.get(pk=request.POST["unternehmen_id"])
        person_form = PersonenFormBusinessCard(request.POST)
        if person_form.is_valid():
            person = person_form.save(commit=False)
            if unternehmen:
                person.unternehmen = unternehmen
            person.save()
            return redirect("person_detail", pk=person.pk)

        # If not valid, re-render with errors
        context = {
            "person_form": person_form,
            "unternehmen_form": unternehmen_form,
            "unternehmen": unternehmen,
        }
        return render(request, "app/edit_card_info.html", context)


