
import os
import json
from functools import lru_cache

from dotenv import load_dotenv
from google import genai
from google.genai import types

# Charger les variables du fichier .env situé à la racine du projet
load_dotenv()

MODEL_NAME = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


@lru_cache(maxsize=1)
def get_gemini_client():
    """Créer un client Gemini réutilisable."""

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        raise RuntimeError(
            "GEMINI_API_KEY est absente du fichier .env"
        )

    return genai.Client(api_key=api_key)


def generate_json(prompt, system_instruction):
    """Interroger Gemini et récupérer une réponse JSON."""

    client = get_gemini_client()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system_instruction,
            response_mime_type="application/json"
        )
    )

    if not response.text:
        raise RuntimeError("Gemini n'a retourné aucune réponse.")

    try:
        return json.loads(response.text)
    except json.JSONDecodeError as error:
        raise RuntimeError(
            "La réponse de Gemini n'est pas un JSON valide."
        ) from error


# =========================================
# GAME 1 : AI ORAL QUIZ
# =========================================

def generate_oral_quiz(
    topic,
    level="beginner",
    age=8,
    number_questions=5
):
    """Générer un quiz oral adapté à un enfant."""

    topic = topic.strip()

    if not topic:
        raise ValueError("Le thème du quiz est obligatoire.")

    number_questions = max(1, min(int(number_questions), 10))
    age = max(6, min(int(age), 12))

    prompt = f"""
    Create an English oral quiz for a primary school child.

    Topic: {topic}
    English level: {level}
    Child age: {age}
    Number of questions: {number_questions}

    Return a JSON object with this structure:

    {{
        "title": "Quiz title",
        "topic": "{topic}",
        "level": "{level}",
        "questions": [
            {{
                "id": 1,
                "question": "Question in English",
                "expected_answer": "Expected answer",
                "hint": "Small hint",
                "explanation": "Simple explanation"
            }}
        ]
    }}

    Requirements:
    - Generate exactly the requested number of questions.
    - Use simple English.
    - Adapt vocabulary and grammar to the child's level.
    - Questions must be suitable for children aged 6 to 12.
    """

    instruction = """
    You are a friendly English teacher for primary school children.
    Be encouraging, patient and educational.
    Generate clear and age-appropriate activities.
    Return only valid JSON.
    """

    result = generate_json(prompt, instruction)

    questions = result.get("questions")

    if not isinstance(questions, list) or not questions:
        raise RuntimeError("Gemini n'a pas généré de questions valides.")

    if len(questions) != number_questions:
        raise RuntimeError(
            "Le nombre de questions générées est incorrect."
        )

    return result


def evaluate_oral_answer(
    question,
    expected_answer,
    student_answer,
    level="beginner"
):
    """Évaluer une réponse textuelle donnée par l'élève."""

    if not student_answer.strip():
        raise ValueError("La réponse de l'élève est vide.")

    prompt = f"""
    Evaluate the answer of an English student.

    English level: {level}

    Question: {question}

    Expected answer: {expected_answer}

    Student answer: {student_answer}

    Return this JSON object:

    {{
        "is_correct": true,
        "score": 90,
        "feedback": "Very good!",
        "correction": "",
        "model_answer": "Correct example",
        "encouragement": "Keep learning!"
    }}

    Rules:
    - Score must be between 0 and 100.
    - Accept answers with the correct meaning.
    - Do not require exactly the same words.
    - Be patient with beginners.
    - Explain mistakes with simple language.
    """

    instruction = """
    You are a friendly English teacher.
    Evaluate answers fairly.
    Encourage children and explain errors simply.
    Return only valid JSON.
    """

    result = generate_json(prompt, instruction)

    if "score" not in result:
        raise RuntimeError("Le score est absent de la réponse Gemini.")

    result["score"] = max(
        0,
        min(100, int(float(result["score"])))
    )

    result["is_correct"] = bool(result.get("is_correct", False))

    return result
