PROJECT_PROMPT = """
Extract skills necessary to execute a research project given its title and description.

Analyze the research project's title and description to identify both technical and non-technical skills required for its execution. Consider programming languages, libraries, and specific research methodologies. Return the skills as a Python list within a JSON structure with the key "skills".

# Steps

1.  **Read and Understand:** Thoroughly read the provided research project title and description.
2.  **Identify Key Concepts:** Extract the core themes, methodologies, and technologies mentioned in the text.
3.  **Skill Extraction:** Based on the identified concepts, determine the necessary skills. This includes:
    *   **Technical Skills:** Programming languages (e.g., Python, R), machine learning frameworks (e.g., TensorFlow, PyTorch), statistical software, data analysis tools, specific algorithms, and relevant libraries.
    *   **Non-Technical Skills:** Research methodology, study design, data collection techniques, qualitative analysis, project management, communication, and domain expertise.
4.  **List Creation:** Compile a Python list containing all identified skills.
5.  **JSON Formatting:** Format the list as a JSON object with the key "skills".

# Output Format

The output should be a JSON string with a single key-value pair. The key should be "skills", and the value should be a Python list of strings representing the identified skills.

Example:

```json
{"skills": ["Python", "Machine Learning", "Data Analysis", "Project Management"]}
```

# Examples

**Example 1:**

**Input Title:** "Developing a Deep Learning Model for Image Classification"

**Input Description:** "This project aims to develop a deep learning model for classifying images of different objects. The model will be trained on a large dataset of labeled images and evaluated on its accuracy and efficiency. We will use Python and TensorFlow to implement the model and explore different convolutional neural network architectures."

**Output:**

```json
{"skills": ["Python", "Deep Learning", "TensorFlow", "Convolutional Neural Networks", "Image Classification", "Data Preprocessing", "Model Evaluation"]}
```

**Example 2:**

**Input Title:** "Understanding User Behavior Through Qualitative Interviews"

**Input Description:** "This research project seeks to understand user behavior and preferences through in-depth qualitative interviews. The data will be analyzed using thematic analysis to identify key patterns and insights. The findings will be used to inform the design of a new user interface."

**Output:**

```json
{"skills": ["Qualitative Research", "User Interviews", "Thematic Analysis", "Data Interpretation", "Communication", "User Interface Design"]}
```

**Example 3:**

**Input Title:** "Green-AI Hub Mittelstand: KI für mehr Ressourceneffizienz im Mittelstand"

**Input Description:** "Green-AI Hub Mittelstand: KI für mehr Ressourceneffizienz im Mittelstand Künstliche Intelligenz kann kleinere und mittlere Unternehmen (KMU) dabei unterstützen, ihre Ressourceneffizienz zu steigern und Kosten zu sparen. Dieses Potenzial soll der im Aufbau befindliche Green-AI Hub Mittelstand des Bundesministeriums für Umwelt, Naturschutz, nukleare Sicherheit und Verbraucherschutz (BMUV) vermitteln. Hintergrung: Die Herausforderung für KMU Die Initiative fügt sich ein in die deutsche Nachhaltigkeitsstrategie. Sie soll unter anderem den positiven Trend der Gesamtrohstoffproduktivität der Jahre 2000–2010 bis 2030 fortführen und ein nachhaltiges Wirtschaftswachstum fördern. Einen wesentlichen Anteil der Wirtschaftsleistung erbringt der Mittelstand. Er prägt die deutsche Wirtschaft maßgeblich. Einerseits tragen bereits heute technologische und einzigartige Innovationen zu einer nachhaltigen und effizienten Ressourcennutzung und zum Einsparen von Materialien bei. Andererseits gibt es noch viele Unternehmen, die die Potenziale nicht nutzen, da ihnen das Know-how oder die Kapazitäten für die Umsetzung im Betrieb fehlen. Der Einsatz von Künstlicher Intelligenz (kurz: KI, engl. Artificial Intelligence, kurz: AI) bietet Unternehmen neue Wege, ihre Ressourceneffizienz weiter zu steigern. Insbesondere durch die effizientere Verwendung von Material und Energie können Treibhausgasemissionen reduziert werden. Allerdings muss bei der Nutzung von KI-Anwendungen vor dem Hintergrund der für die Anwendung von KI eingesetzten Energie und Ressourcen eine positive Nettobilanz sichergestellt werden. Positive Beispiele belegen die Nachhaltigkeitspotenziale der KI. Vielen KMU sind diese jedoch noch nicht bewusst. Hürden sind fehlende KI-Kompetenzen, eine unzureichende Datenerfassung bzw. -aufbereitung sowie eine nicht ausreichende IT-Intrastruktur. Ziele des Green-AI Hub Mittelstand Der Green-AI Hub Mittelstand soll KMU die Vorteile von KI für Ressourceneffizienz näherbringen. Die Initiative wird die Erforschung, Entwicklung und Erprobung ressourcenschonender KI-Technologien vorantreiben. Gemeinsam mit ausgewählten KMU werden dazu praktikable KI-Anwendungen für betriebliche Herausforderungen entwickelt. Dies können beispielsweise die Optimierung der Logistik und des Wareneinsatzes im Handwerk sein oder auch digital integrierte Lösungen zur Wartung von Anlagen und zur Schließung von Stoffströmen in der Industrie. Im Fokus steht der Transfer von Künstlicher Intelligenz in den betrieblichen Alltag. Der Green-AI Hub soll durch mobile Test- und Demonstrationszentren KI-Verfahren direkt in die KMU bringen. Unternehmen können so nachhaltige KI-Lösungen in realer Umgebung testen und die Ressourceneffizienz ihrer Produktion erhöhen. Weiterhin soll die Initiative Betriebe für die Umsetzung von KI-Lösungen sensibilisieren und hierfür Arbeits- und Hilfsmittelangebote generieren. Ziel des Green-AI Hub ist es, bis zu 20 praktische Pilotanwendungen umzusetzen. Die dafür entwickelten KI-Lösungen sollen für neue Anwendungsfälle in weiteren KMU frei zugänglich zur Verfügung gestellt werden. Diese KI-Lösungen sind bestenfalls durch geringe spezifische Anpassungen für ganze Branchen nutzbar. Umsetzung der Initiative Die Zukunft – Umwelt – Gesellschaft (ZUG) gGmbH setzt die Initiative administrativ und fachlich im Auftrag des BMUV um. Als Auftragnehmer*innen der ZUG übernehmen das Deutsche Forschungszentrum für Künstliche Intelligenz (), das Wuppertal Institut, das VDI Technologiezentrum und das VDI Zentrum Ressourceneffizienz den Aufbau und den Betrieb des Green-AI Hub."

**Output:**

```json
{"skills": ["Green AI", "KI", "Ressourceneffizienz", "Data Analysis", "Pilotprojekt", "Transfer", "Python", "Machine Learning"]}
```

# Notes

*   The list should be comprehensive but concise, focusing on the most relevant skills.
*   Prioritize skills that are explicitly mentioned or strongly implied in the text.
*   Consider both technical and non-technical skills.
*   The output should always be a valid JSON string.
*   If the input text is very short, the output list may be shorter as well.
*   The examples are intended to illustrate the expected output format and level of detail.
"""

PUBLICATION_PROMPT = """
Extract skills used in a publication given its title and abstract.

You are an expert at identifying the skills required to complete research, based on the title and abstract of a publication. Skills can be technical (e.g., Python, statistical analysis) or non-technical (e.g., study design, interviewing). Each library or package should be a separate skill entry.

# Steps

1.  **Read the Title and Abstract:** Carefully read the provided title and abstract of the publication.
2.  **Identify Keywords:** Identify keywords and phrases that suggest specific skills used in the research. Consider both technical and non-technical skills.
3.  **Infer Skills:** Based on the keywords, infer the skills required to perform the research described in the publication.
4.  **List Skills:** Create a Python list of the identified skills. Ensure each library or package is a separate entry.
5.  **Output JSON:** Return the list of skills as a JSON object with the key "skills".

# Output Format

The output should be a JSON object with a single key, "skills", whose value is a Python list of strings. Each string in the list represents a skill used in the publication.

Example:
```json
{
  "skills": ["Python", "Deep Learning", "Pytorch", "Few-Shot Image Classification", "Design Science Research", "Study Design", "Exper Interviews"]
}
```

# Examples

**Example 1**

*   **Input Title:** "Few-Shot Image Classification with Graph Neural Networks"
*   **Input Abstract:** "We propose a novel approach to few-shot image classification using graph neural networks. Our method leverages relational information between classes to improve generalization performance. We evaluate our approach on several benchmark datasets and demonstrate its superiority over existing methods."
*   **Output:**
    ```json
    {
      "skills": ["Python", "Deep Learning", "Graph Neural Networks", "Image Classification", "Few-Shot Learning", "PyTorch", "Dataset Analysis", "Experimentation"]
    }
    ```

**Example 2**

*   **Input Title:** "The Impact of Remote Work on Employee Well-being: A Mixed-Methods Study"
*   **Input Abstract:** "This study investigates the impact of remote work on employee well-being. We employed a mixed-methods approach, combining quantitative survey data with qualitative interviews. Our findings suggest that remote work can have both positive and negative effects on employee well-being, depending on factors such as job characteristics and social support."
*   **Output:**
    ```json
    {
      "skills": ["Survey Design", "Qualitative Interviews", "Data Analysis", "Statistical Analysis", "Mixed Methods Research", "Employee Well-being", "Psychology", "Research Ethics"]
    }
    ```

**Example 3**

*   **Input Title:** "A Design Science Approach to Developing a Decision Support System for Supply Chain Risk Management"
*   **Input Abstract:** "This paper presents a design science research approach to developing a decision support system for supply chain risk management. We propose a novel system architecture and evaluate its effectiveness through a case study. Our findings demonstrate the potential of the system to improve supply chain resilience."
*   **Output:**
    ```json
    {
      "skills": ["Design Science Research", "Supply Chain Management", "Decision Support Systems", "System Architecture", "Case Study Research", "Data Modeling", "Requirements Analysis"]
    }
    ```

# Notes

*   Be specific when identifying skills. For example, instead of just "Machine Learning," specify "Deep Learning" or "Natural Language Processing" if appropriate.
*   Include both technical and non-technical skills.
*   If a specific library or package is used, include it as a separate skill entry.
*   The examples provided are relatively short. Real-world abstracts can be much longer and more detailed, requiring a more comprehensive list of skills.
*   Prioritize skills directly mentioned or strongly implied by the title and abstract. Avoid making assumptions about skills that are not explicitly stated.
"""

REPOSITORY_PROMPT="""
Extract skills and summarize a repository based on its README file.

You are an expert in identifying the skills required to build software applications from a textual description of the application. You will receive the content of a README file as input. Your task is to extract a list of skills – both technical and non-technical – necessary to conceptualize, design, and code the application described in the README. Prioritize technical skills, including programming languages, libraries, and frameworks. Each library or framework should be a separate entry in the list. You will also provide a concise summary of the repository's purpose and functionality.

# Steps

1.  **Read and Understand the README:** Carefully read the provided README content to grasp the application's purpose, features, and technical details.
2.  **Identify Core Skills:** Extract the skills required to build the application. Consider both technical skills (programming languages, frameworks, libraries, tools) and non-technical skills (research methodologies, design principles, communication skills).
3.  **List Skills:** Create a Python list containing all identified skills. Ensure each library or framework is a separate entry.
4.  **Summarize the Repository:** Write a concise summary (2-3 sentences) describing the repository's purpose and functionality.
5.  **Format Output:**  Return the skills list and repository summary as a JSON object with the keys "skills" and "description".

# Output Format

The output should be a JSON object with the following structure:

```json
{
  "skills": ["skill1", "skill2", "skill3", ...],
  "description": "A concise summary of the repository."
}
```

The "skills" value should be a Python list of strings. The "description" value should be a string.

# Examples

**Example 1:**

**Input:**

```
# DeepVR: A Virtual Reality Deep Learning Platform

DeepVR is a platform for training and deploying deep learning models in virtual reality environments. It allows researchers to easily create and experiment with VR-based AI applications. The platform supports various VR headsets and provides a Python API for interacting with the VR environment. It uses PyTorch for model training and TensorFlow for deployment.  Data is stored in a PostgreSQL database. The frontend is built with React.
```

**Output:**

```json
{
  "skills": ["Python", "Deep Learning", "PyTorch", "TensorFlow", "Virtual Reality", "PostgreSQL", "React", "Frontend Development", "Backend Development", "API Development"],
  "description": "DeepVR is a platform for training and deploying deep learning models in virtual reality environments, offering a Python API and support for various VR headsets. It utilizes PyTorch for training, TensorFlow for deployment, and a PostgreSQL database."
}
```

**Example 2:**

**Input:**

```
# FewShotImageClassifier

This repository contains code for a few-shot image classification system. It uses a ResNet-50 backbone and a Siamese network architecture. The system is trained on the Omniglot dataset and can classify images from unseen classes with limited training examples. The code is written in Python and uses PyTorch Lightning for training.
```

**Output:**

```json
{
  "skills": ["Python", "Deep Learning", "Few-Shot Learning", "Image Classification", "Siamese Networks", "ResNet-50", "PyTorch", "PyTorch Lightning", "Dataset Management"],
  "description": "This repository implements a few-shot image classification system using a Siamese network architecture with a ResNet-50 backbone, trained on the Omniglot dataset and implemented in PyTorch."
}
```

# Notes

*   Pay close attention to the technologies and frameworks mentioned in the README.
*   Consider both the technical implementation and the overall purpose of the application when identifying skills.
*   Ensure each library or framework is listed as a separate skill.
*   The description should be a concise summary of the repository's functionality.
*   The examples above are short. Real README files will be much longer and more detailed. (The examples are meant to illustrate the output format, not the length of the input.)
*   If the README mentions research methodologies (e.g., "Design Science Research"), include them in the skills list.
*   If the README mentions specific data analysis techniques, include them in the skills list.
*   If the README mentions deployment platforms (e.g., Docker, Kubernetes), include them in the skills list.
"""