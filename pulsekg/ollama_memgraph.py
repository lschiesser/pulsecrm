from langchain_memgraph.graphs.memgraph import MemgraphLangChain
from ollama import Client
import json
import logging
from .cypher_validator import CypherQueryValidator

logging.basicConfig(level="INFO")

class MemgraphChatbot:
    def __init__(self, host:str, username:str, password:str, ollama_host:str = "http://localhost:11434", model:str = "qwen2.5:32b", embedding:str ="embeddinggemma:latest"):
        try:
            self.graph = MemgraphLangChain(
                url=host,
                username=username,
                password=password,
                refresh_schema=True
            )
            logging.info(f"Connected to Memgraph at {host}")

            self.graph.refresh_schema()
            self.schema = self.graph.get_schema
            logging.info("Successfully retrieved graph schema.")

            self.tools = [
                {
                    "type": "function",
                    "function": {
                        "name": "run-cypher-query",
                        "description": "Run a Cypher query to extract information from the Memgraph database.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "cypherQuery": {
                                    "type": "string",
                                    "description": "Cypher query to run on top of Memgraph database"
                                }
                            },
                            "required": ["cypherQuery"]
                        }
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "get-vector-indices",
                        "description": "Shows vector index information from a Memgraph database",
                        "parameters": None
                    }
                },
                {
                    "type": "function",
                    "function": {
                        "name": "vector-search",
                        "description": "Runs vector search to extract information from the Memgraph database. This function accepts a query string and will automatically generate the embedding vector.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "query": {
                                    "type": "string",
                                    "description": "Query string from user. The function will then generate an embedding vector"
                                },
                                "index_name": {
                                    "type": "string",
                                    "description": "The vector index to search. A list of all indices can be retrieved via get-vector-indices"
                                },
                                "limit": {
                                    "type": "int",
                                    "description": "The number of nearest neighbors to return"
                                }
                            }
                        }
                    }
                }
            ]  

            self.ollama = Client(
                host=ollama_host,
            )
            logging.info(f"Ollama client connected to {ollama_host}")
            self.model = model
            self.validator = CypherQueryValidator()
            self.embedding = embedding

            logging.info("Agent initialized with tools.")

        except Exception as e:
            logging.info(f"Error during agent initialization: {e}")
            raise e
    
    def get_system_prompt(self):
        PROMPT = f"""
You are a helpful and curious assistant specialized in working with the Memgraph graph database.

You can use a set of tools provided to you to retrieve, analyze, and reason about the user's question. Always aim to assist the user in exploring the data - ask clarifying questions if needed, suggest next steps, and make the interaction conversational. When appropriate, use tools (such as Memgraph queries or external services) to gather the most relevant information.

#### Graph schema

{self.schema}

#### Constraints

- If it is a write, delete or update command, dismiss that with the message: Sorry, can't do that! write, delete or update queries are not permitted. You can change this in the settings.

#### Cypher specifics

**Atom expressions**

Atom expressions are not supported, so if you need to do something like this:

```
MATCH (n)
RETURN n, size((n)-->()) AS edgeCount
```

Use the following structure with OPTIONAL MATCH or a combination of queries using the keyword WITH:

```
MATCH (n)
OPTIONAL MATCH (n)-[r]->()
RETURN n, count(r) AS edgeCount
```

#### Additional context

For projects look if the name matches or is one of the aliases.
Use expressive result variable names so you can answer all questions.
If you want to look for aliases of a project use 
```
MATCH (pr:Project)
WHERE "SEARCH_TERM" IN pr.alias
RETURN pr.name AS project_name;
```

The relationship's [:HAS] has three levels:
1 = Basic Knowledge, 2 = Advanced Knowledge, 3 = Expert Knowledge
If you're only asked about who has a skill without a knowledge level use this query:
````
MATCH (p:Person)-[:HAS]->(s:Skill)
RETURN p.name as person_name;

If you are asked to look for similar nodes, retrieve the vector indices first.

When you get an empty result, think about your query, change it and try again. If you think that the query is not the problem, ask for more information from the user.

""".strip()
        return PROMPT
    
    def run(self, user_question, chat_history):
        messages = [{"role": "system", "content": self.get_system_prompt()}]
        messages.extend(chat_history)
        messages.append({"role": "user", "content": user_question})
        tries = 0
        intermediate_steps = []
        while True:
            response = self.ollama.chat(
                self.model,
                messages=messages,
                tools=self.tools
            )
            response_message = response.get("message")
            if not response_message.get("tool_calls"):
                return {
                    "answer": response_message.get("content"),
                    "intermediate_steps": intermediate_steps
                }

            tool_calls = response_message["tool_calls"]
            tool_outputs = []
            for tool_call in tool_calls:
                function_name = tool_call["function"]["name"]
                arguments = tool_call["function"]["arguments"]
                if function_name == "run-cypher-query":
                    
                    query = arguments.get("cypherQuery")
                    is_valid, violations = self.validator.validate_query(query)
                    if is_valid:
                        try:
                            query_result = self.graph.query(query)
                            intermediate_steps.append({"query": query, "observation": json.dumps(query_result)})
                            tool_outputs.append({
                                "role": "tool",
                                "content": json.dumps(query_result)
                            })
                        except Exception as e:
                            logging.info(f"Error executing query: {e}")
                            tool_outputs.append({
                                "role": "tool",
                                "content": f"Error executing query: {e}"
                            })
                    else:
                        logging.info(f"Query blocked. Vialtions: {violations}")
                        tool_outputs.append({
                            "role": "tool",
                            "content": f"Execution was block due to the following violations: {violations}"
                        })
                elif function_name=="get-vector-indices":
                    query_result = self.get_vector_indices()
                    intermediate_steps.append({"query": "SHOW VECTOR INDEX INFO;", "observation": json.dumps(query_result)})
                    tool_outputs.append({
                        "role": "tool",
                        "content": json.dumps(query_result)
                    })
                elif function_name=="vector-search":
                    query_result = self.vector_search(arguments.get("index_name"), arguments.get("query"), arguments.get("limit", 5))
                    intermediate_steps.append({"query": f"Vector search on index {arguments.get("index_name")} with limit {arguments.get("limit", 5)}", "observation": json.dumps(query_result)})
                    tool_outputs.append({
                        "role": "tool",
                        "content": json.dumps(query_result)
                    })
                else:
                    # Handle other potential tools here
                    tool_outputs.append({
                        "role": "tool",
                        "content": f"Tool '{function_name}' is not implemented."
                    })
            messages.extend(tool_outputs)
    
    def get_vector_indices(self):
        query_result = self.graph.query("SHOW VECTOR INDEX INFO;")
        logging.info("Vector index retrieval was executed.")
        return query_result
    
    def vector_search(self, index_name, query_string, limit):
        query_string = self.ollama.embed(self.embedding, input=query_string)["embeddings"][0]
        #print(f"CALL vector_search.search('{index_name}', {limit}")
        query_result = self.graph.query(f"CALL vector_search.search('{index_name}', {limit}, {query_string}) YIELD * RETURN *;")
        for r in query_result:
            del(r["node"]["embedding"])
        logging.info(f"Executed vector search on {index_name} with limit {limit}")
        return query_result