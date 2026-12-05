import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("Erreur : clé API introuvable.")
else:
    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents="Introduce yourself in one simple English sentence."
        )

        print("Connexion à Gemini réussie !")
        print(response.text)

    except Exception as e:
        print("Erreur :", e)