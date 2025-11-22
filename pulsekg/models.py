from gqlalchemy import Memgraph, Node, Relationship
from typing import List, Optional, Dict, Any
import os

# Memgraph connection
def get_memgraph_connection():
    return Memgraph(
        host=os.environ.get("MEMGRAPH_HOST", "localhost"),
        port=int(os.environ.get("MEMGRAPH_PORT", 7687)),
        username=os.environ.get("MEMGRAPH_USER", ""),
        password=os.environ.get("MEMGRAPH_PW", "")
    )

# Node Models
class Person(Node):
    name: str
    active: Optional[bool]

class Skill(Node):
    name: str

class Project(Node):
    name: str
    description: str
    aliases: List[str] = []

class Repository(Node):
    name: str
    url: str
    description: str

class Publication(Node):
    name: str
    abstract: str
    outlet: str
    url: str

# Relationship Models
class Has(Relationship, type="HAS"):
    level: int

class WorkedOn(Relationship, type="WORKED_ON"):
    pass

class AuthorOf(Relationship, type="AUTHOR_OF"):
    pass

class AssociatedWith(Relationship, type="ASSOCIATED_WITH"):
    pass

# Service class for Memgraph operations
class MemgraphService:
    def __init__(self):
        self.db = get_memgraph_connection()
    
    def get_person_by_name(self, name: str) -> Optional[Person]:
        """Get a person node by name."""
        query = "MATCH (p:Person {name: $name}) RETURN p"
        result = self.db.execute_and_fetch(query, {"name": name})
        for record in result:
            return Person(**record['p']._properties)
        return None
    
    def create_person(self, name: str, active: bool = True) -> Person:
        """Create a new person node."""
        person = Person(name=name, active=active).save(self.db)
        return person
    
    def change_active_status(self, name: str, active: bool) -> Person:
        try: 
            person = Person(name=name).load(self.db)
            person.active = active
            person.save(self.db)
            return [p for p in person]
        except Exception as e:
            print("Error: ", e)
            return []
        
    
    def get_person_skills(self, person_name: str) -> List[Dict[str, Any]]:
        """Get all skills associated with a person."""
        query = """
        MATCH (p:Person {name: $name})-[h:HAS]->(s:Skill)
        RETURN s.name as skill_name, h.level as level
        """
        result = self.db.execute_and_fetch(query, {"name": person_name})
        return [{"skill_name": record["skill_name"], "level": record["level"]} for record in result]
    
    def get_person_projects(self, person_name: str) -> List[Dict[str, Any]]:
        """Get all projects a person worked on."""
        query = """
        MATCH (p:Person {name: $name})-[:WORKED_ON]->(proj:Project)
        RETURN proj.name as name, proj.description as description, proj.aliases as aliases
        """
        result = self.db.execute_and_fetch(query, {"name": person_name})
        return [dict(record) for record in result]
    
    def get_person_repositories(self, person_name: str) -> List[Dict[str, Any]]:
        """Get all repositories a person worked on."""
        query = """
        MATCH (p:Person {name: $name})-[:WORKED_ON]->(r:Repository)
        RETURN r.name as name, r.url as url, r.description as description
        """
        result = self.db.execute_and_fetch(query, {"name": person_name})
        return [dict(record) for record in result]
    
    def get_person_publications(self, person_name: str) -> List[Dict[str, Any]]:
        """Get all publications a person authored."""
        query = """
        MATCH (p:Person {name: $name})-[:AUTHOR_OF]->(pub:Publication)
        RETURN pub.name as name, pub.abstract as abstract, pub.outlet as outlet, pub.url as url
        """
        result = self.db.execute_and_fetch(query, {"name": person_name})
        return [dict(record) for record in result]
    
    def add_existing_skill_to_person(self, person_name: str, skill_name: str, level: int = None):
        "Add existing skill to a person"
        if level:
            query = """
            MATCH (p:Person {name: $person_name})
            MATCH (s:Skill {name: $skill_name})
            MERGE (p)-[:HAS {level: $level}]->(s);
            """
            self.db.execute(query, {
                "person_name": person_name,
                "skill_name": skill_name,
                "level": level
            })
        else:
            query = """
            MATCH (p:Person {name: $person_name})
            MATCH (s:Skill {name: $skill_name})
            MERGE (p)-[:HAS]->(s);
            """
            self.db.execute(query, {
                "person_name": person_name,
                "skill_name": skill_name
            })

    def get_available_skills_for_person(self, person_name:str):
        """Get all skills the person is not connected to"""
        query = """
        MATCH (s:Skill)
        WHERE NOT EXISTS((s)<-[:HAS]-(:Person {name: $person_name}))
        RETURN s.name as name ORDER BY s.name
        """
        result = self.db.execute_and_fetch(query, {
            "person_name": person_name
        })
        return [record["name"] for record in result]
    
    def add_skill_to_person(self, person_name: str, skill_name: str, level: int = None):
        """Add a skill to a person with a specific level."""
        if level:
            query = """
            MERGE (p:Person {name: $person_name})
            MERGE (s:Skill {name: $skill_name})
            MERGE (p)-[h:HAS {level: $level}]->(s)
            """
            self.db.execute(query, {
                "person_name": person_name,
                "skill_name": skill_name,
                "level": level
            })
        else:
            query = """
            MERGE (p:Person {name: $person_name})
            MERGE (s:Skill {name: $skill_name})
            MERGE (p)-[h:HAS]->(s)
            """
            self.db.execute(query, {
                "person_name": person_name,
                "skill_name": skill_name
            })
    
    def update_skill_level(self, person_name: str, skill_name: str, new_level: int):
        """Update level of existing skill for a person"""
        query = """
        MATCH (p:Person {name: $person_name})-[h:HAS]->(s:Skill {name: $skill_name})
        SET h.level = $new_level
        """
        self.db.execute(query, {
            "person_name": person_name,
            "skill_name": skill_name,
            "new_level": new_level
        })
    
    def remove_skill_from_person(self, person_name: str, skill_name: str):
        """Remove a skill from a person."""
        query = """
        MATCH (p:Person {name: $person_name})-[h:HAS]->(s:Skill {name: $skill_name})
        DELETE h
        """
        self.db.execute(query, {
            "person_name": person_name,
            "skill_name": skill_name
        })
        #print([record for record in result])
    
    def get_available_projects_for_person(self, person_name: str) -> List[str]:
        """Get all projects that the person is NOT already connected to."""
        query = """
        MATCH (p:Project)
        WHERE NOT EXISTS((p)<-[:WORKED_ON]-(:Person {name: $person_name}))
        RETURN p.name as name ORDER BY p.name
        """
        result = self.db.execute_and_fetch(query, {"person_name": person_name})
        return [record["name"] for record in result]
    
    def add_person_to_existing_project(self, person_name: str, project_name: str):
        """Add a person to an existing project."""
        query = """
        MATCH (p:Person {name: $person_name})
        MATCH (proj:Project {name: $project_name})
        MERGE (p)-[:WORKED_ON]->(proj)
        WITH p, proj
        MATCH (skill:Skill)-[:ASSOCIATED_WITH]->(proj)
        WHERE NOT EXISTS((p)-[:HAS]->(skill))
        CREATE (p)-[:HAS]->(skill)
        """
        self.db.execute(query, {
            "person_name": person_name,
            "project_name": project_name
        })
    
    def remove_project_from_person(self, person_name: str, project_name: str):
        """Remove a project relationship from a person."""
        query = """
        MATCH (p:Person {name: $person_name})-[w:WORKED_ON]->(proj:Project {name: $project_name})
        DELETE w
        """
        self.db.execute(query, {
            "person_name": person_name,
            "project_name": project_name
        })
    
    def get_available_repositories_for_person(self, person_name: str) -> List[str]:
        """Get all repositories that the person is NOT already connected to."""
        query = """
        MATCH (r:Repository)
        WHERE NOT EXISTS((r)<-[:WORKED_ON]-(:Person {name: $person_name}))
        RETURN r.name as name ORDER BY r.name
        """
        result = self.db.execute_and_fetch(query, {"person_name": person_name})
        return [record["name"] for record in result]

    def add_person_to_existing_repository(self, person_name: str, repo_name: str):
        """Add a repository relationship to a person."""
        query = """
        MATCH (p:Person {name: $person_name})
        MATCH (r:Repository {name: $repo_name})
        MERGE (p)-[:WORKED_ON]->(r)
        WITH p, r
        MATCH (skill:Skill)-[:ASSOCIATED_WITH]->(r)
        WHERE NOT EXISTS((p)-[:HAS]->(skill))
        CREATE (p)-[:HAS]->(skill)
        """
        self.db.execute(query, {
            "person_name": person_name,
            "repo_name": repo_name
        })
    
    def remove_repository_from_person(self, person_name: str, repo_name: str):
        """Remove a repository relationship from a person."""
        query = """
        MATCH (p:Person {name: $person_name})-[w:WORKED_ON]->(r:Repository {name: $repo_name})
        DELETE w
        """
        self.db.execute(query, {
            "person_name": person_name,
            "repo_name": repo_name
        })

    def get_available_publications_for_person(self, person_name: str) -> List[str]:
        """Get all publications that the person is NOT already connected to."""
        query = """
        MATCH (pub:Publication)
        WHERE NOT EXISTS((pub)<-[:AUTHOR_OF]-(:Person {name: $person_name}))
        RETURN pub.name as name ORDER BY pub.name
        """
        result = self.db.execute_and_fetch(query, {"person_name": person_name})
        return [record["name"] for record in result]
    
    def add_person_to_existing_publication(self, person_name: str, pub_name: str):
        """Add a publication relationship to a person."""
        query = """
        MATCH (p:Person {name: $person_name})
        MATCH (pub:Publication {name: $pub_name})
        MERGE (p)-[:AUTHOR_OF]->(pub)
        WITH p, pub
        MATCH (skill:Skill)-[:ASSOCIATED_WITH]->(pub)
        WHERE NOT EXISTS((p)-[:HAS]->(skill))
        CREATE (p)-[:HAS]->(skill)
        """
        self.db.execute(query, {
            "person_name": person_name,
            "pub_name": pub_name
        })
    
    def remove_publication_from_person(self, person_name: str, pub_name: str):
        """Remove a publication relationship from a person."""
        query = """
        MATCH (p:Person {name: $person_name})-[a:AUTHOR_OF]->(pub:Publication {name: $pub_name})
        DELETE a
        """
        self.db.execute(query, {
            "person_name": person_name,
            "pub_name": pub_name
        })
    
    def get_all_skills(self) -> List[str]:
        """Get all available skills in the graph."""
        query = "MATCH (s:Skill) RETURN s.name as name ORDER BY s.name"
        result = self.db.execute_and_fetch(query)
        return [record["name"] for record in result]
    
    def get_all_persons(self) -> List[str]:
        query = "MATCH (p:Person) RETURN p.name as name ORDER BY p.name"
        result = self.db.execute_and_fetch(query)
        return [record["name"] for record in result]
    
    def get_all_projects(self) -> List[str]:
        """Get all available projects in the graph."""
        query = "MATCH (p:Project) RETURN p.name as name ORDER BY p.name"
        result = self.db.execute_and_fetch(query)
        return [record["name"] for record in result]
    
    def get_all_repositories(self) -> List[str]:
        """Get all available repositories in the graph."""
        query = "MATCH (r:Repository) RETURN r.name as name ORDER BY r.name"
        result = self.db.execute_and_fetch(query)
        return [record["name"] for record in result]
    
    def get_all_publications(self) -> List[str]:
        """Get all available publications in the graph."""
        query = "MATCH (p:Publication) RETURN p.name as name ORDER BY p.name"
        result = self.db.execute_and_fetch(query)
        return [record["name"] for record in result]