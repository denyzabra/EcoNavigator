"""Application settings and configuration."""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Base Paths
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
KNOWLEDGE_BASE_DIR = DATA_DIR / "knowledge_base"
USER_DATA_DIR = DATA_DIR / "user_data"

# API Keys
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY")
CARBON_INTERFACE_API_KEY = os.getenv("CARBON_INTERFACE_API_KEY")
EDAMAM_APP_ID = os.getenv("EDAMAM_APP_ID")
EDAMAM_APP_KEY = os.getenv("EDAMAM_APP_KEY")

# Application Settings
DEBUG = os.getenv("DEBUG", "True").lower() == "true"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ChromaDB Settings
CHROMA_PERSIST_DIRECTORY = os.getenv(
    "CHROMA_PERSIST_DIRECTORY",
    str(DATA_DIR / "chroma_db")
)
CHROMA_COLLECTION_NAME = os.getenv(
    "CHROMA_COLLECTION_NAME",
    "eco_navigator_knowledge"
)

# Gemini Model Settings
GEMINI_MODEL_NAME = "gemini-2.5-flash"  # Latest stable Gemini 2.5 Flash model (2025)  
GEMINI_EMBEDDING_MODEL = "models/embedding-001"
GEMINI_TEMPERATURE = 0.7
GEMINI_MAX_TOKENS = 2048

# Agent Settings
AGENT_MAX_RETRIES = 3
AGENT_TIMEOUT_SECONDS = 30

# Memory Settings
SESSION_MEMORY_MAX_MESSAGES = 20  # Max messages to keep in short-term memory
LONG_TERM_MEMORY_TOP_K = 5  # Number of memories to retrieve from vector store

# Logging Settings
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = BASE_DIR / "logs" / "econavigator.log"

# Validate critical settings
if not GEMINI_API_KEY:
    raise ValueError("GEMINI_API_KEY not found in environment variables!")
