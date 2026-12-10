"""Textes de lecture par niveau. "answer" = position de la bonne réponse (0, 1 ou 2)."""


def _q(question, options, answer):
    return {"question": question, "options": options, "answer": answer}


TEXTS = {
    "b1": {"level": "beginner", "title": "My Cat",
           "text": "I have a cat. Her name is Mimi. She is white. She likes milk.",
           "questions": [_q("What is the cat's name?", ["Mimi", "Lola", "Bella"], 0),
                         _q("What color is the cat?", ["black", "white", "brown"], 1)]},
    "b2": {"level": "beginner", "title": "My Bag",
           "text": "This is my bag. It is red. I have a book and a pen in my bag.",
           "questions": [_q("What color is the bag?", ["blue", "green", "red"], 2),
                         _q("What is in the bag?", ["a book and a pen", "a ball", "an apple"], 0)]},
    "e1": {"level": "elementary", "title": "A Day at the Park",
           "text": "On Sunday, Sam goes to the park with his father. They play football. "
                   "After the game, Sam eats a banana and drinks some water.",
           "questions": [_q("When does Sam go to the park?", ["on Monday", "on Sunday", "on Friday"], 1),
                         _q("What does Sam eat?", ["a banana", "a cake", "a sandwich"], 0)]},
    "i1": {"level": "intermediate", "title": "The Lost Puppy",
           "text": "Yesterday, Lina found a small puppy near her school. It was hungry and scared. "
                   "She gave it some food, and then her mother helped her find its owner.",
           "questions": [_q("Where did Lina find the puppy?", ["near her school", "in a shop", "at the beach"], 0),
                         _q("Who helped Lina?", ["her teacher", "her brother", "her mother"], 2)]},
}