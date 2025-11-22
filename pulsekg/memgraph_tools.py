from gqlalchemy import Memgraph, Node, Relationship, Field
from typing import List, Optional
import os
import logging
from ollama import Client
import os

logging.basicConfig(level=logging.INFO)

def generate_embedding(text: str) -> List[float]:
    client = Client(
        host=os.environ.get("OLLAMA_URL", "http://localhost:11434")
    )
    result = client.embed(
        model=os.environ.get("EMBEDDING_MODEL", "embeddinggemma:latest"),
        input=text
    )
    return result["embeddings"][0]

class Person(Node):
    name: str
    active: Optional[bool] = Field()

class Publication(Node):
    __label__= ["Publication", "EmbeddingNode"]
    name: str 
    abstract: str
    outlet: str = Field()
    url: str = Field()
    embed: Optional[List[float]]

class Project(Node):
    __label__= ["Project", "EmbeddingNode"]
    name: str 
    description: Optional[str]
    aliases: Optional[List[str]]
    embed: Optional[List[float]]

class Subproject(Project):
    name: str
    description: str

class Repository(Node):
    __label__= ["Repository", "EmbeddingNode"]
    name: str
    description: Optional[str]
    url: str = Field()
    embed: Optional[List[float]]

class Skill(Node):
    name: str

class Has(Relationship, type="HAS"):
    level: Optional[int]

class AssociatedWith(Relationship, type="ASSOCIATED_WITH"):
    pass

class WorkedOn(Relationship, type="WORKED_ON"):
    pass

class AuthorOf(Relationship, type="AUTHOR_OF"):
    pass

class PartOf(Relationship, type="PART_OF"):
    pass

# --- Utility Functions ----

def create_one_to_many_relationship(
        db:Memgraph,
        start_node: Node,
        end_nodes: List[Node],
        relationship: Relationship
):
    if not start_node._id:
        raise ValueError("Start node has not been saved yet")
    for end_node in end_nodes:
        if not end_node._id:
            continue
        try:
            relationship_instance = relationship(
                _start_node_id=start_node._id,
                _end_node_id=end_node._id
            ).load(db)
        except:
            relationship_instance = relationship(
                _start_node_id=start_node._id,
                _end_node_id=end_node._id
            ).save(db)

def create_many_to_one_relationship(
        db:Memgraph,
        start_nodes: List[Node],
        end_node: Node,
        relationship: Relationship
):
    if not end_node._id:
        raise ValueError("End Node has not been saved yet")
    for start_node in start_nodes:
        if not start_node._id:
            raise ValueError("Start Node has not been saved yet")
        try:
            relationship_instance = relationship(
                _start_node_id=start_node._id,
                _end_node_id=end_node._id
            ).load(db)
        except:
            relationship_instance = relationship(
                _start_node_id=start_node._id,
                _end_node_id=end_node._id
            ).save(db)

def create_one_to_one_relationship(
        db:Memgraph,
        start_node: Node,
        end_node: Node,
        relationship: Relationship
):
    if not start_node._id:
        raise ValueError("Start node has not been saved yet")
    
    if not end_node._id:
        raise ValueError("End Node has not been saved yet")
    try: 
        relationship_instance = relationship(
            _start_node_id=start_node._id,
            _end_node_id=end_node._id
        ).load(db)
    except:
        relationship_instance = relationship(
            _start_node_id=start_node._id,
            _end_node_id=end_node._id
        ).save(db)    
    


def add_skills_from_project(title:str, description:str, persons:List[str], skills:List[str], aliases:List[str] = None):
    db = Memgraph(host=os.environ.get("MEMGRAPH_HOST", "127.0.0.1"), port=int(os.environ.get("MEMGRAPH_PORT", 7687)), username=os.environ.get("MEMGRAPH_USER", ""), password=os.environ.get("MEMGRAPH_PW", ""),lazy=True)
    try:
        project = Project(name=title, description=description).load(db)
    except:
        embed = generate_embedding(description)
        if aliases:
            project = Project(name=title, description=description, aliases=aliases, embed=embed).save(db)
        else:
            project = Project(name=title, description=description, embed=embed).save(db)
    people = []
    for person in persons:
        p = Person(name=person).load(db)
        people.append(p)
    skill_nodes = []
    for skill in skills:
        try:
            skill_node = Skill(name=skill).load(db)
        except:
            skill_node = Skill(name=skill).save(db)
        skill_nodes.append(skill_node)
    create_many_to_one_relationship(
        db=db,
        start_nodes=skill_nodes,
        end_node=project,
        relationship=AssociatedWith
    )
    for person in people:
        create_one_to_many_relationship(
            db=db,
            start_node=person,
            end_nodes=skill_nodes,
            relationship=Has
        )
        create_one_to_one_relationship(
            db=db,
            start_node=person,
            end_node=project,
            relationship=WorkedOn
        )
        
def add_skills_from_subproject(title:str, description:str, persons:List[str], skills:List[str], project:str):
    db = Memgraph(host=os.environ.get("MEMGRAPH_HOST", "127.0.0.1"), port=int(os.environ.get("MEMGRAPH_PORT", 7687)), username=os.environ.get("MEMGRAPH_USER", ""), password=os.environ.get("MEMGRAPH_PW", ""),lazy=True)
    try:
        subproject = Subproject(name=title, description=description).load(db)
    except:
        subproject = Subproject(name=title, description=description).save(db)
    try:
        project = Project(name=project).load(db)
    except Exception as e:
        raise Exception(f"Project not found: {e}")
    people = []
    for person in persons:
        p = Person(name=person).load(db)
        people.append(p)
    skill_nodes = []
    for skill in skills:
        try:
            skill_node = Skill(name=skill).load(db)
        except:
            skill_node = Skill(name=skill).save(db)
        skill_nodes.append(skill_node)
    create_many_to_one_relationship(
        db=db,
        start_nodes=skill_nodes,
        end_node=subproject,
        relationship=AssociatedWith
    )
    create_one_to_one_relationship(
        db=db,
        start_node=subproject,
        end_node=project,
        relationship=PartOf
    )
    for person in people:
        create_one_to_many_relationship(
            db=db,
            start_node=person,
            end_nodes=skill_nodes,
            relationship=Has
        )
        create_one_to_one_relationship(
            db=db,
            start_node=person,
            end_node=subproject,
            relationship=WorkedOn
        )    

def add_skills_from_publication(title:str, abstract:str, outlet:str, url:str, persons:List[str], skills:List[str]):
    db = Memgraph(host=os.environ.get("MEMGRAPH_HOST", "127.0.0.1"), port=int(os.environ.get("MEMGRAPH_PORT", 7687)), username=os.environ.get("MEMGRAPH_USER", ""), password=os.environ.get("MEMGRAPH_PW", ""))
    try:
        pub = Publication(name=title, abstract=abstract, outlet=outlet, url=url).load(db)
    except:
        embed = generate_embedding(abstract)
        pub = Publication(name=title, abstract=abstract, outlet=outlet, url=url, embed=embed).save(db)
    people = []
    for person in persons:
        p = Person(name=person).load(db)
        people.append(p)
    skill_nodes = []
    for skill in skills:
        try:
            skill_node = Skill(name=skill).load(db)
        except:
            skill_node = Skill(name=skill).save(db)
        skill_nodes.append(skill_node)
    create_many_to_one_relationship(
        db=db,
        start_nodes=skill_nodes,
        end_node=pub,
        relationship=AssociatedWith
    )
    for person in people:
        create_one_to_many_relationship(
            db=db,
            start_node=person,
            end_nodes=skill_nodes,
            relationship=Has
        )
        create_one_to_one_relationship(
            db=db,
            start_node=person,
            end_node=pub,
            relationship=AuthorOf
        )

def add_skills_from_repository(title:str, url:str, description:str, persons:List[str], skills:List[str]):
    db = Memgraph(host=os.environ.get("MEMGRAPH_HOST", "127.0.0.1"), port=int(os.environ.get("MEMGRAPH_PORT", 7687)), username=os.environ.get("MEMGRAPH_USER", ""), password=os.environ.get("MEMGRAPH_PW", ""))
    try:
        repo = Repository(name=title, url=url).load(db)
    except:
        embed = generate_embedding(description)
        repo = Repository(name=title, url=url, description=description, embed=embed).save(db)
    people = []
    for person in persons:
        p = Person(name=person).load(db)
        people.append(p)
    skill_nodes = []
    for skill in skills:
        try:
            skill_node = Skill(name=skill).load(db)
        except:
            skill_node = Skill(name=skill).save(db)
        skill_nodes.append(skill_node)
    create_many_to_one_relationship(
        db=db,
        start_nodes=skill_nodes,
        end_node=repo,
        relationship=AssociatedWith
    )
    for person in people:
        create_one_to_many_relationship(
            db=db,
            start_node=person,
            end_nodes=skill_nodes,
            relationship=Has
        )
        create_one_to_one_relationship(
            db=db,
            start_node=person,
            end_node=repo,
            relationship=WorkedOn
        )