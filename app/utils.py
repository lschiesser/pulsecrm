import random
import string
# app/llm_extract.py
from ollama import Client
from .schemas import BusinessCardInfo
import os

HOST = os.getenv("OLLAMA_URL", "http://localhost:11434")

def outlook_export(persons):
    m_to_o = {
        "titel": "Title",
        "vorname": "First Name",
        "nachname" : "Last Name",
        "unternehmen": "Company", 
        "position": "Job Title",
        "phone": "Business Phone",
        "mail": "E-Mail Address",
    }
    header = list(m_to_o.values()) + ["Categories"]
    field_names = list(m_to_o.keys())
    rows = []
    for person in persons:
        row = [getattr(person, field) for field in field_names]
        row += [" Kontakt"]
        rows.append(row)
    return header, rows

def generate_pw():
    length = random.randint(10, 32)
    characters = string.ascii_letters + string.digits + '!"#$%&()*+,-./:<= >?@[]^_`{|}~'
    password = ''.join(random.choice(characters) for i in range(length))
    return password

def extract_business_card_info(image_path: str) -> BusinessCardInfo:
    """
    Extract structured info from a business card image using llama3.2-vision.
    """
    prompt = """
    You are a precise information extraction assistant.
    From the image of the business card, extract and return ONLY the following fields in JSON:
    - first_name
    - last_name
    - position
    - email
    - phone (null if missing)
    - company_name
    - company_address

    Output only valid JSON, with keys exactly matching the above.
    """
    client = Client(host=HOST)
    response = client.chat(
        model="llama3.2-vision",
        messages=[
            {
                "role": "user",
                "content": prompt,
                "images": [image_path]
            }
        ],
        format=BusinessCardInfo.model_json_schema()
    )

    # The model should return JSON as text
    content = response["message"]["content"].strip()

    try:
        return BusinessCardInfo.model_validate_json(content)
    except Exception as e:
        raise ValueError(f"Invalid LLM output: {e}\nOutput was: {content}")
