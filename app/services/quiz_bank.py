"""Banque de questions de secours (vérifiées à la main).

Elle sert quand Gemini est lent, en panne ou renvoie des questions invalides :
le jeu continue toujours, avec des questions dont la réponse est sûre.
"""

import random

# --- AI Oral Quiz : une réponse courte (1 à 3 mots), dite à voix haute ---------------
ORAL = {
    "beginner": [
        {"question": "What colour is a banana?", "expected_answer": "yellow",
         "accepted_answers": [], "hint": "It is the colour of the sun.",
         "explanation": "A banana is yellow."},
        {"question": "How many legs does a dog have?", "expected_answer": "four",
         "accepted_answers": ["4"], "hint": "Count: one, two, three...",
         "explanation": "A dog has four legs."},
        {"question": "What do we use to write on paper?", "expected_answer": "pen",
         "accepted_answers": ["pencil"], "hint": "You hold it in your hand.",
         "explanation": "We write with a pen or a pencil."},
        {"question": "What animal says meow?", "expected_answer": "cat",
         "accepted_answers": ["kitten"], "hint": "It likes milk and mice.",
         "explanation": "A cat says meow."},
        {"question": "What colour is the sky on a sunny day?", "expected_answer": "blue",
         "accepted_answers": [], "hint": "The sea has the same colour.",
         "explanation": "The sky is blue on a sunny day."},
        {"question": "What do we drink that comes from a cow?", "expected_answer": "milk",
         "accepted_answers": [], "hint": "It is white.",
         "explanation": "Milk comes from a cow."},
    ],
    "elementary": [
        {"question": "What is the opposite of hot?", "expected_answer": "cold",
         "accepted_answers": ["cool"], "hint": "Ice is this.",
         "explanation": "The opposite of hot is cold."},
        {"question": "How many days are there in a week?", "expected_answer": "seven",
         "accepted_answers": ["7"], "hint": "Monday to Sunday.",
         "explanation": "There are seven days in a week."},
        {"question": "What do you wear on your feet?", "expected_answer": "shoes",
         "accepted_answers": ["socks", "shoe", "sock"], "hint": "You put them on before you go out.",
         "explanation": "We wear shoes and socks on our feet."},
        {"question": "Which season comes after winter?", "expected_answer": "spring",
         "accepted_answers": [], "hint": "Flowers begin to grow.",
         "explanation": "Spring comes after winter."},
        {"question": "What is the first meal of the day?", "expected_answer": "breakfast",
         "accepted_answers": [], "hint": "You eat it in the morning.",
         "explanation": "Breakfast is the first meal of the day."},
        {"question": "Where do students learn at school?", "expected_answer": "classroom",
         "accepted_answers": ["class"], "hint": "Teacher, desks and a board are inside.",
         "explanation": "Students learn in the classroom."},
    ],
    "intermediate": [
        {"question": "What is the plural of child?", "expected_answer": "children",
         "accepted_answers": [], "hint": "It does not end with the letter s.",
         "explanation": "The plural of child is children."},
        {"question": "What is the past tense of go?", "expected_answer": "went",
         "accepted_answers": [], "hint": "It starts with the letter w.",
         "explanation": "The past tense of go is went."},
        {"question": "What do we call a person who cooks in a restaurant?", "expected_answer": "chef",
         "accepted_answers": ["cook"], "hint": "He or she wears a tall white hat.",
         "explanation": "A chef cooks in a restaurant."},
        {"question": "What is the opposite of difficult?", "expected_answer": "easy",
         "accepted_answers": ["simple"], "hint": "A very simple exercise is this.",
         "explanation": "The opposite of difficult is easy."},
        {"question": "Which month comes after March?", "expected_answer": "april",
         "accepted_answers": [], "hint": "It starts with the letter A.",
         "explanation": "April comes after March."},
        {"question": "What do we call the place where we borrow books?", "expected_answer": "library",
         "accepted_answers": [], "hint": "It is quiet and full of books.",
         "explanation": "We borrow books in a library."},
    ],
}

# --- AI Vocabulary & Listening : l'enfant écoute une phrase, puis choisit une réponse ---
# evidence = mots de la phrase qui prouvent la bonne réponse (vérifiés par Python).
LISTENING = {
    "beginner": [
        {"sentence": "I have a red apple.", "question": "What colour is the apple?",
         "options": ["red", "green", "yellow", "blue"], "correct_index": 0,
         "evidence": "red apple", "explanation": "The apple is red."},
        {"sentence": "The cat is under the table.", "question": "Where is the cat?",
         "options": ["on the table", "under the table", "in the bag", "behind the door"],
         "correct_index": 1, "evidence": "under the table",
         "explanation": "The cat is under the table."},
        {"sentence": "I like milk and bread.", "question": "What does the child like?",
         "options": ["milk and bread", "juice and cake", "fish and rice", "tea and eggs"],
         "correct_index": 0, "evidence": "milk and bread",
         "explanation": "The child likes milk and bread."},
        {"sentence": "My dog is big and brown.", "question": "What colour is the dog?",
         "options": ["black", "white", "brown", "grey"], "correct_index": 2,
         "evidence": "brown", "explanation": "The dog is brown."},
        {"sentence": "She has three pencils.", "question": "How many pencils does she have?",
         "options": ["two", "three", "four", "five"], "correct_index": 1,
         "evidence": "three pencils", "explanation": "She has three pencils."},
        {"sentence": "The bird is in the tree.", "question": "Where is the bird?",
         "options": ["in the tree", "on the house", "in the water", "under the chair"],
         "correct_index": 0, "evidence": "in the tree",
         "explanation": "The bird is in the tree."},
    ],
    "elementary": [
        {"sentence": "Tom plays football on Saturday.", "question": "When does Tom play football?",
         "options": ["on Monday", "on Friday", "on Saturday", "on Sunday"], "correct_index": 2,
         "evidence": "on Saturday", "explanation": "Tom plays football on Saturday."},
        {"sentence": "Anna wears a yellow coat because it is cold.", "question": "Why does Anna wear a coat?",
         "options": ["It is cold.", "It is hot.", "It is late.", "It is new."], "correct_index": 0,
         "evidence": "because it is cold", "explanation": "Anna wears a coat because it is cold."},
        {"sentence": "We eat lunch at twelve o'clock.", "question": "What time do they eat lunch?",
         "options": ["at ten", "at eleven", "at twelve", "at one"], "correct_index": 2,
         "evidence": "twelve o'clock", "explanation": "They eat lunch at twelve o'clock."},
        {"sentence": "My brother is taller than me.", "question": "Who is taller?",
         "options": ["the brother", "the sister", "the father", "the speaker"], "correct_index": 0,
         "evidence": "brother is taller", "explanation": "The brother is taller."},
        {"sentence": "The library opens at nine and closes at five.", "question": "When does the library close?",
         "options": ["at nine", "at five", "at six", "at four"], "correct_index": 1,
         "evidence": "closes at five", "explanation": "The library closes at five."},
        {"sentence": "I usually go to school by bus.", "question": "How does the child go to school?",
         "options": ["by bus", "by car", "by bike", "on foot"], "correct_index": 0,
         "evidence": "by bus", "explanation": "The child goes to school by bus."},
    ],
    "intermediate": [
        {"sentence": "Yesterday we visited the museum and then we had pizza.", "question": "What did they do after the museum?",
         "options": ["They had pizza.", "They went home.", "They played games.", "They saw a film."],
         "correct_index": 0, "evidence": "had pizza",
         "explanation": "After the museum, they had pizza."},
        {"sentence": "If it rains tomorrow, we will stay at home.", "question": "What will they do if it rains?",
         "options": ["go to the park", "stay at home", "visit a friend", "go swimming"],
         "correct_index": 1, "evidence": "stay at home",
         "explanation": "If it rains, they will stay at home."},
        {"sentence": "My sister has been learning the piano for two years.", "question": "How long has she been learning the piano?",
         "options": ["one year", "two years", "three years", "four years"],
         "correct_index": 1, "evidence": "for two years",
         "explanation": "She has been learning the piano for two years."},
        {"sentence": "The train to London leaves at half past seven.", "question": "When does the train leave?",
         "options": ["at 7:00", "at 7:15", "at 7:30", "at 7:45"], "correct_index": 2,
         "evidence": "half past seven", "explanation": "Half past seven is 7:30."},
        {"sentence": "Although he was tired, he finished his homework.", "question": "What did he do?",
         "options": ["He went to bed.", "He finished his homework.", "He watched TV.", "He called a friend."],
         "correct_index": 1, "evidence": "finished his homework",
         "explanation": "He finished his homework."},
        {"sentence": "Mia forgot her umbrella, so she got wet.", "question": "Why did Mia get wet?",
         "options": ["She forgot her umbrella.", "She fell in a river.", "She washed her hair.", "She lost her coat."],
         "correct_index": 0, "evidence": "forgot her umbrella",
         "explanation": "Mia forgot her umbrella."},
    ],
}


def sample(kind, level, count, exclude_questions=()):
    """Tire `count` questions du niveau demandé, sans celles déjà posées."""
    bank = ORAL if kind == "oral-quiz" else LISTENING
    items = bank.get(level) or bank["beginner"]
    excluded = {q.lower() for q in exclude_questions}
    fresh = [i for i in items if i["question"].lower() not in excluded]
    pool = fresh if len(fresh) >= count else items
    return [dict(i) for i in random.sample(pool, min(count, len(pool)))]
