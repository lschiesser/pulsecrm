from django.urls import path, include
from . import views

urlpatterns = [
    path("", views.kg_home, name="kg_home"),
    path('chat/', views.chat_view, name='chat'),
    #path('test/', views.chat_view2, name="test"),
    path('add/<str:article_type>/', views.GenerateSkillsView.as_view(), name='generate_skills'),
    path('add/<str:article_type>/confirm/', views.ConfirmAndSaveView.as_view(), name='confirm_skills'),
    path("graph/", views.show_kg, name="graph"),
    path("api/graph-data/", views.graph_data, name="graph_data"),
    path("my-data/", views.dashboard, name="dashboard"),
    path("my-data/projects/", views.manage_projects, name="manage_projects"),
    path("my-data/project/remove", views.remove_project, name="remove_project"),
    path("my-data/repos/", views.manage_repos, name="manage_repos"),
    path("my-data/repo/remove/", views.remove_repo, name="remove_repo"),
    path("my-data/publications/", views.manage_publications, name="manage_publications"),
    path("my-data/publication/remove", views.remove_publication, name="remove_publication"),
    path("my-data/skills/", views.manage_skills, name="manage_skills"),
    path("my-data/skill/remove/", views.remove_skill, name="remove_skill"),
    path("my-data/skill/update/", views.update_skill_level, name="update_skill_level"),
    path("person/add/", views.create_person, name="create_person"),
    path("admin/assign-project", views.admin_assign_project, name="admin-assign-project")
]