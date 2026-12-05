
import json

from app.services.ai_service import (
    generate_oral_quiz,
    evaluate_oral_answer
)

print("===== TEST 1 : GENERATION DU QUIZ =====")

quiz = generate_oral_quiz(
    topic="Animals",
    level="beginner",
    age=8,
    number_questions=3
)

print(json.dumps(quiz, indent=4, ensure_ascii=False))

print("\n===== TEST 2 : EVALUATION DE LA REPONSE =====")

first_question = quiz["questions"][0]

evaluation = evaluate_oral_answer(
    question=first_question["question"],
    expected_answer=first_question["expected_answer"],
    student_answer=first_question["expected_answer"],
    level="beginner"
)

print(json.dumps(evaluation, indent=4, ensure_ascii=False))

print("\nSUCCESS : LES DEUX TESTS SONT TERMINES !")
