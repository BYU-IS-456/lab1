"""Settings for this lab, read from environment variables.

load_dotenv() copies the values in your .env file into the environment. A
variable that is already set in your terminal wins over the same one in .env.
"""

import os

from dotenv import load_dotenv

load_dotenv()

MODEL = os.getenv("MODEL", "qwen3:1.7b")  # which Ollama model to use
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")  # where Ollama is running. 127.0.0.1, not localhost: on Windows, localhost adds about 2 seconds to every request
NUM_CTX = int(os.getenv("NUM_CTX", "8192"))  # context window, in tokens
TEMPERATURE = float(os.getenv("TEMPERATURE", "0"))  # 0 = least random
