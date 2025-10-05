import json
import os
import re
import time
import openai
from functools import lru_cache
from pydantic import List

# Чтение API ключа из переменной окружения
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("Не найден OPENAI_API_KEY в окружении. Установите его: export OPENAI_API_KEY='ваш_ключ'")
openai.api_key = OPENAI_API_KEY

#------------------Альтернативно через .env -----
# from dotenv import load_dotenv
# import os
# import openai

# load_dotenv()  # читает .env в текущей директории
# OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
# if not OPENAI_API_KEY:
#     raise ValueError("Не найден OPENAI_API_KEY")
# openai.api_key = OPENAI_API_KEY

CACHE_FILE = ".llm_cache.json"

# ----------------- Кеширование -----------------
try:
    with open(CACHE_FILE, "r", encoding="utf-8") as f:
        llm_cache = json.load(f)
except:
    llm_cache = {}

def save_cache():
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(llm_cache, f, indent=2)

def rate_limited_llm_request(prompt: str, model="gpt-4", sleep_sec=1):
    # Rate limiting
    time.sleep(sleep_sec)
    if prompt in llm_cache:
        return llm_cache[prompt]

    response = openai.ChatCompletion.create(
        model=model,
        messages=[{"role": "user", "content": prompt}]
    )
    result = response.choices[0].message.content
    llm_cache[prompt] = result
    save_cache()
    return result

def llm_assess_function(func_code: str, imports: List[str]):
    """
    Возвращает словарь с уровнем и шаблоном сообщения
    """
    prompt = f"Выбери уровень логирования (debug/info/warning/error) и сгенерируй шаблон лог-сообщения для функции:\n{func_code}\nImports: {imports}"
    res = rate_limited_llm_request(prompt)
    # Простейший парсинг ответа в словарь
    # В реальном проекте можно использовать JSON output через LLM
    match_level = re.search(r"(debug|info|warning|error)", res, re.IGNORECASE)
    level = match_level.group(0).lower() if match_level else "info"
    msg_match = re.search(r"\"(.+?)\"", res)
    msg_template = msg_match.group(1) if msg_match else "Function executed"
    return {"level": level, "msg_template": msg_template}
