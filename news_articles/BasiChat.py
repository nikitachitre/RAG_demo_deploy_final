import os
from dotenv import load_dotenv

from google import genai

#==========================================================
# Create a folder RAG_Demo
# python -m venv venv            
# venv\Scripts\activate     
# pip install python-dotenv   
# create .env file ,Save your key
# pip install google-genai
# pip install chromadb
#==========================================================

# ==========================================================
# Load Environment Variables
# ==========================================================

load_dotenv()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

# ==========================================================
# Gemini Client
# ==========================================================

client = genai.Client(api_key=GOOGLE_API_KEY)
# The f before a string creates an f-string (formatted string literal).

# It allows you to insert variables or expressions directly inside the string using {}.

prompt = f"""
What is AI
"""

response = client.models.generate_content(
        model="gemini-3.1-flash-lite",
        contents=prompt
    )

print(response.text)