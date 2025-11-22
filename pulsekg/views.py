import json
import logging
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.views.decorators.csrf import csrf_exempt
from django.contrib import messages
from django.views import View
from django.views.decorators.http import require_POST
from django.contrib.auth.mixins import LoginRequiredMixin

from .ollama_memgraph import MemgraphChatbot
from .memgraph_tools import add_skills_from_project, add_skills_from_publication, add_skills_from_repository, add_skills_from_subproject
from .skill_generator import mine_skills
from .models import MemgraphService
from .forms import ProjectForm, SkillConfirmationForm, AddProjectForm, SkillForm, AddExistingSkillForm, CreatePersonForm, AdminAssignProjectForm
import os
from .pymg_client import MemgraphClient

# --- Configuration ---
# Set up logging to see LangChain's verbose output in the console
logging.basicConfig(level=logging.INFO)

@login_required
def kg_home(request):
    return render(request, "pulsekg/kg_home.html")

@login_required
def chat_view(request):
    """
    Handles the chat interaction.
    - Renders the main chat page on GET requests.
    - Processes user messages on POST requests, interacts with the LangChain agent, and returns the response.
    """
    if request.method == 'POST':
        try:
            # --- Extract data from the request ---
            data = json.loads(request.body)
            user_message = data.get('question')
            print(user_message)
            history = data.get('history', [])

            if not user_message:
                return JsonResponse({'error': 'No message provided'}, status=400)
            
            chatbot_agent = MemgraphChatbot(
                host=os.environ.get("MEMGRAPH_URL", "bolt://localhost:7687"), 
                username=os.environ.get("MEMGRAPH_USER", ""), 
                password=os.environ.get("MEMGRAPH_PW", ""),
                ollama_host=os.environ.get("OLLAMA_URL", "http://localhost:11434"),
                embedding=os.environ.get("EMBEDDING_MODEL", "embeddinggemma:latest")
            )
            result = chatbot_agent.run(user_message, history)


            logging.debug(f"Answer: {result["answer"]}")
            logging.debug(f"Cypher Query: {result["intermediate_steps"]}")
            
            # --- Return the response ---
            return JsonResponse(result)

        except json.JSONDecodeError:
            return JsonResponse({'error': 'Invalid JSON'}, status=400)
        except Exception as e:
            logging.error(f"An error occurred: {e}")
            return JsonResponse({'error': str(e)}, status=500)

    # For GET requests, just render the chat page
    return render(request, 'pulsekg/chat2.html')

class GenerateSkillsView(LoginRequiredMixin, View):
    def get(self, request, article_type):
        mg_service = MemgraphService()
        personen = mg_service.get_all_persons()
        projects = mg_service.get_all_projects()
        form = ProjectForm(type=article_type, person_choices=personen, project_choices=projects)
        return render(request, 'pulsekg/generate_skills.html', {"form": form, "article_type": article_type})
    
    def post(self, request, article_type):
        mg_service = MemgraphService()
        personen = mg_service.get_all_persons()
        projects = mg_service.get_all_projects()
        form = ProjectForm(request.POST, 
                           type=article_type,
                           person_choices=personen,
                           project_choices=projects
                           )
        if form.is_valid():
            title = form.cleaned_data["title"]
            abstract = form.cleaned_data["abstract"]
            personen = form.cleaned_data.get("personen", [])
            if article_type == "pub":
                url = form.cleaned_data["url"]
                outlet = form.cleaned_data["outlet"]
            elif article_type == "repo":
                url = form.cleaned_data["url"]
            elif article_type == "subproject":
                project = form.cleaned_data["project"]
            try:
                generated_skills = mine_skills(
                    title=title,
                    abstract=abstract,
                    type=article_type,
                    ollama_host=os.environ.get("OLLAMA_URL", "http://localhost:11434"),
                    model=os.environ.get("OLLAMA_MODEL", "gemma3:27b")
                )
                request.session["article_data"] = {
                    "title": title,
                    "abstract": generated_skills.description if article_type == "repo" else abstract,
                    "personen": personen,
                    "skills": generated_skills.skills
                }
                if article_type == "pub":
                    request.session["article_data"]["url"] = url
                    request.session["article_data"]["outlet"] = outlet
                elif article_type == "repo":
                    request.session["article_data"]["url"] = url
                elif article_type == "project":
                    alias_list = [alias.strip() for alias in form.cleaned_data["aliases"].split(",") if alias.strip()]
                    request.session["article_data"]["aliases"] = alias_list
                elif article_type == "subproject":
                    request.session["article_data"]["project"] = project
                return redirect('confirm_skills', article_type=article_type)
            except Exception as e:
                messages.error(request, f"Skill generation falied: {e}")
                logging.info("Error: ", e)
                return render(request, 'pulsekg/generate_skills.html', {"form": form})
        else:
            return render(request, 'pulsekg/generate_skills.html', {"form": form})

class ConfirmAndSaveView(LoginRequiredMixin, View):
    def get(self, request, article_type):
        if article_type == "project" and not request.user.is_staff:
            return redirect("kg_home")
        article_data = request.session.get("article_data")
        if not article_data:
            return redirect("generate_skills")
        
        form = SkillConfirmationForm(initial={
            "skills": ", ".join(article_data["skills"])
        })
        return render(request, 'pulsekg/confirm_skills.html', {
            "form": form,
            "title": article_data["title"],
            "abstract": article_data["abstract"],
            "personen": article_data["personen"]
        })
    
    def post(self, request, article_type):
        article_data = request.session.get("article_data")
        form = SkillConfirmationForm(request.POST)

        if not article_data:
            return redirect("generate_skills")
        
        if form.is_valid():
            skill_list = [skill.strip() for skill in form.cleaned_data["skills"].split(",") if skill.strip()]
            personen = article_data["personen"]
            if article_type == "pub":
                add_skills_from_publication(
                    title=article_data["title"],
                    outlet=article_data["outlet"],
                    url=article_data["url"],
                    abstract=article_data["abstract"],
                    persons=personen,
                    skills=skill_list
                )
            elif article_type == "project":
                
                add_skills_from_project(
                    title=article_data["title"],
                    description=article_data["abstract"],
                    persons=personen,
                    skills=skill_list,
                    aliases=article_data["aliases"]
                )
            elif article_type == "repo":
                add_skills_from_repository(
                    title=article_data["title"],
                    url=article_data["url"],
                    description=article_data["abstract"],
                    persons=personen,
                    skills=skill_list
                )
            elif article_type == "subproject":
                add_skills_from_subproject(
                    title=article_data["title"],
                    description=article_data["abstract"],
                    persons=personen,
                    skills=skill_list,
                    project=article_data["project"]
                )
            else:
                redirect("kg_home")
            return redirect("kg_home")
        else:
            return render(request, 'pulsekg/confirm_skills.html', {
            "form": form,
            "title": article_data["title"],
            "abstract": article_data["abstract"],
            "personen": article_data["personen"]
        })
            
@login_required           
def show_kg(request):
    """Render the main visualization page"""
    return render(request, 'pulsekg/graph.html')

@csrf_exempt
@login_required
def graph_data(request):
    """API endpoint to get graph data from Memgraph"""
    if request.method == 'GET':
        try:
            client = MemgraphClient()
            data = client.get_all_nodes_and_edges()
            return JsonResponse(data, safe=False)
        
        except Exception as e:
            logging.error(f"Error in graph_data view: {e}")
            return JsonResponse({
                'error': 'Failed to fetch graph data',
                'message': str(e)
            }, status=500)
    
    return JsonResponse({'error': 'Method not allowed'}, status=405)

## My Data ##
@login_required
def dashboard(request):
    """Main dashboard view."""
    person_name = request.user.get_full_name()
    
    mg_service = MemgraphService()
    
    # Get person's data
    skills = mg_service.get_person_skills(person_name)
    projects = mg_service.get_person_projects(person_name)
    repositories = mg_service.get_person_repositories(person_name)
    publications = mg_service.get_person_publications(person_name)
    
    context = {
        'person_name': person_name,
        'skills': skills,
        'projects': projects,
        'repositories': repositories,
        'publications': publications,
    }
    
    return render(request, 'pulsekg/dashboard.html', context)

@login_required
def manage_projects(request):
    """Manage projects for the current person."""
    person_name = request.user.get_full_name()
    
    mg_service = MemgraphService()
    
    if request.method == 'POST':
        available_projects = mg_service.get_available_projects_for_person(person_name)
        form = AddProjectForm(request.POST, available_projects=available_projects)
        if form.is_valid():
            project_name = form.cleaned_data['project']
            
            mg_service.add_person_to_existing_project(person_name, project_name)
            messages.success(request, f'Added to project: {project_name}')
            return redirect('manage_projects')
    else:
        available_projects = mg_service.get_available_projects_for_person(person_name)
        form = AddProjectForm(available_projects=available_projects)
    
    projects = mg_service.get_person_projects(person_name)
    
    return render(request, 'pulsekg/manage_projects.html', {
        'form': form,
        'projects': projects,
        'person_name': person_name,
        'available_projects_count': len(available_projects)
    })

@require_POST
@login_required
def remove_project(request):
    """Remove a project from the current person."""
    person_name = request.user.get_full_name()
    if not person_name:
        return JsonResponse({'success': False, 'error': 'No person selected'})
    
    project_name = request.POST.get('project_name')
    if not project_name:
        return JsonResponse({'success': False, 'error': 'No project name provided'})
    
    mg_service = MemgraphService()
    mg_service.remove_project_from_person(person_name, project_name)
    
    return JsonResponse({'success': True})

@login_required
def manage_repos(request):
    """Manage repositories for the current person."""
    person_name = request.user.get_full_name()
    
    mg_service = MemgraphService()
    
    if request.method == 'POST':
        available_projects = mg_service.get_available_repositories_for_person(person_name)
        form = AddProjectForm(request.POST, available_projects=available_projects)
        if form.is_valid():
            project_name = form.cleaned_data['project']
            
            mg_service.add_person_to_existing_repository(person_name, project_name)
            messages.success(request, f'Added to respository: {project_name}')
            return redirect('manage_repos')
    else:
        available_projects = mg_service.get_available_repositories_for_person(person_name)
        form = AddProjectForm(available_projects=available_projects)
    
    projects = mg_service.get_person_repositories(person_name)
    
    return render(request, 'pulsekg/manage_repos.html', {
        'form': form,
        'repositories': projects,
        'person_name': person_name,
        'available_projects_count': len(available_projects)
    })

@require_POST
@login_required
def remove_repo(request):
    """Remove a project from the current person."""
    person_name = request.user.get_full_name()
    if not person_name:
        return JsonResponse({'success': False, 'error': 'No person selected'})
    
    project_name = request.POST.get('repo_name')
    if not project_name:
        return JsonResponse({'success': False, 'error': 'No project name provided'})
    
    mg_service = MemgraphService()
    mg_service.remove_repository_from_person(person_name, project_name)
    
    return JsonResponse({'success': True})

@login_required
def manage_publications(request):
    person_name = request.user.get_full_name()

    mg_service = MemgraphService()

    if request.method == "POST":
        available_publications = mg_service.get_available_publications_for_person(person_name)
        form = AddProjectForm(request.POST, available_projects=available_publications)
        if form.is_valid():
            project_name = form.cleaned_data['project']
            
            mg_service.add_person_to_existing_publication(person_name, project_name)
            messages.success(request, f'Added to publication: {project_name}')
            return redirect('manage_publications')
    else:
        available_projects = mg_service.get_available_publications_for_person(person_name)
        form = AddProjectForm(available_projects=available_projects)


    publications = mg_service.get_person_publications(person_name)
    return render(request, "pulsekg/manage_publications.html", {
        "publications": publications,
        "person_name": person_name,
        "form": form,
        "available_projects_count": len(available_projects)
    })

@require_POST
@login_required
def remove_publication(request):
    """Remove a publication from the current person."""
    person_name = request.user.get_full_name()
    
    pub_name = request.POST.get('pub_name')
    if not pub_name:
        return JsonResponse({'success': False, 'error': 'No publication name provided'})
    
    mg_service = MemgraphService()
    mg_service.remove_publication_from_person(person_name, pub_name)
    
    return JsonResponse({'success': True})

@login_required
def manage_skills(request):
    person_name = request.user.get_full_name()

    mg_servivce = MemgraphService()
    available_skills = mg_servivce.get_available_skills_for_person(person_name)
    if request.method == "POST":
        existing_form = AddExistingSkillForm(request.POST, available_skills=available_skills)
        new_form = SkillForm(request.POST)

        if existing_form.is_valid():
            skill_name = existing_form.cleaned_data["skill"]
            level = existing_form.cleaned_data["level"]
            level = int(level) if len(level) else None
            mg_servivce.add_skill_to_person(person_name, skill_name, level)
            return redirect('manage_skills')

        if new_form.is_valid():
            skill_name = new_form.cleaned_data['skill_name']
            level = new_form.cleaned_data['level']
            level = int(level) if len(level) else None
            mg_servivce.add_skill_to_person(person_name, skill_name, level)
            return redirect('manage_skills')
    else:
        existing_form = AddExistingSkillForm(available_skills=available_skills)
        new_form = SkillForm()

    skills = mg_servivce.get_person_skills(person_name)

    return render(request, "pulsekg/manage_skills.html", {
        "skills": skills,
        "person_name": person_name,
        "form": existing_form,
        "new_form": new_form,
        "available_projects_count": len(available_skills)
    })

@require_POST
@login_required
def update_skill_level(request):
    person_name = request.user.get_full_name()

    mg_service = MemgraphService()

    skill_name = request.POST.get("skill_name")
    new_level = request.POST.get("level")
    if not skill_name or not new_level:
        return JsonResponse({'success': False, 'error': 'Missing skill name or level'})
    
    try:
        new_level = int(new_level)
        if new_level < 1 or new_level > 3:
            return JsonResponse({'success': False, 'error': 'Level must be between 1 and 3'})
    except ValueError:
        return JsonResponse({'success': False, 'error': 'Invalid level value'})
    
    mg_service.update_skill_level(person_name, skill_name, new_level)
    
    return JsonResponse({'success': True})

@require_POST
@login_required
def remove_skill(request):
    person_name = request.user.get_full_name()

    skill_name = request.POST.get("skill_name")
    if not skill_name:
        return JsonResponse({'success': False, 'error': 'No skill name provided'})
    
    mg_service = MemgraphService()
    mg_service.remove_skill_from_person(person_name, skill_name)
    
    return JsonResponse({'success': True})

@staff_member_required
def create_person(request):
    
    if request.method == "POST":
        form = CreatePersonForm(request.POST)
        if form.is_valid():
            mg_service = MemgraphService()
            mg_service.create_person(form.cleaned_data["name"])
            return redirect("kg_home")
    else:
        form = CreatePersonForm()
    return render(request, "pulsekg/create_person.html", {"form": form})

@staff_member_required
def admin_assign_project(request):
    mg_service = MemgraphService()
    persons = mg_service.get_all_persons()
    projects = mg_service.get_all_projects()
    if request.method == "POST":
        form = AdminAssignProjectForm(request.POST, persons=persons, projects=projects)
        if form.is_valid():
            mg_service.add_person_to_existing_project(
                person_name=form.cleaned_data["person"],
                project_name=form.cleaned_data["project"]
            )
            return redirect("graph")
    else:
        form = AdminAssignProjectForm(persons=persons, projects=projects)
    
    return render(request, "pulsekg/admin_assing_project.html", {"form": form})