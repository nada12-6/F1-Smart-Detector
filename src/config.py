import os
from dotenv import load_dotenv

load_dotenv()

YEAR_MIN = 2014  # le filtre year >= YEAR_MIN s'applique UNE SEULE FOIS, à la fusion finale
class Settings:

    def __init__(self):

        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_KEY")
        self.database_url=os.getenv("DATABASE_URL")
        self.groq_api_key = os.getenv("GROQ_API_KEY")
        self.groq_model = os.getenv("GROQ_MODEL")

settings = Settings()