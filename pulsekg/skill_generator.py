from ollama import Client
from pydantic import BaseModel
from typing import List
from .prompt_library import PROJECT_PROMPT, PUBLICATION_PROMPT, REPOSITORY_PROMPT
import logging

logging.basicConfig(level=logging.DEBUG)

class SkillResponse(BaseModel):
    skills: List[str]#

class RepoSkillResponse(BaseModel):
    skills: List[str]
    description: str

type_to_prompt = {
    "pub": PUBLICATION_PROMPT,
    "project": PROJECT_PROMPT,
    "subproject": PROJECT_PROMPT,
    "repo": REPOSITORY_PROMPT
}
type_to_abstract = {
    "pub": "Abstract",
    "project": "Description",
    "subproject": "Description",
    "repo": "README"
}
    
def mine_skills(title:str, abstract:str, type:str, ollama_host:str = "http://localhost:11434", model:str = "gemma3:27b") -> dict:
    if type not in type_to_prompt.keys():
        raise ValueError("Type does not exist.")
    ollama_client = Client(host=ollama_host)
    sys_prompt = type_to_prompt[type].strip()
    final_prompt = """
Title: {title}
{descriptor}: {abstract}
""".format(title=title, abstract=abstract, descriptor=type_to_abstract[type]).strip()
    response = ollama_client.chat(
        model=model,
        messages=[
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": final_prompt},
            {"role": "assistant", "content": "```json"}
        ],
        format=RepoSkillResponse.model_json_schema() if type == "repo" else SkillResponse.model_json_schema(),
        stream=False
    )
    answer = response["message"]["content"].strip()
    if type == "repo":
        try:
            response = RepoSkillResponse.model_validate_json(answer)
        except Exception as e:
            response = RepoSkillResponse.model_validate_json(answer)
            logging.info(f"Skill generation for type {type} failed: {e}")
    else:
        try:
            response = SkillResponse.model_validate_json(answer)
        except Exception as e:
            response = SkillResponse.model_validate_strings(answer)
            logging.info(f"Skill generation for type {type} failed: {e}")
    return response