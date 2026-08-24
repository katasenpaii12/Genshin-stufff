# ai_helper.py - Our LLM messenger! 🤖
# One small file that knows how to talk to AI providers.
# app.py will NEVER talk to Gemini/Groq directly - only to this file.
# That means switching providers later = editing THIS file only!

import json
import os
import requests

# Anchor the config to THIS file's folder, so everything works
# no matter which folder you run Python from
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(BASE_DIR, 'ai_config.json')


class LLMBusyError(Exception):
    """
    Raised when ALL providers are rate-limited or unreachable.
    Flask routes catch this and show users a pretty message
    instead of an ugly crash.
    """
    pass


def load_config():
    """Load API keys and model names from ai_config.json"""
    if not os.path.exists(CONFIG_FILE):
        raise LLMBusyError("ai_config.json not found! It must sit next to app.py.")
    with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
        return json.load(f)


def keys_are_placeholders(config):
    """True if the user forgot to paste real API keys"""
    gem = config.get('gemini_api_key', '')
    groq = config.get('groq_api_key', '')
    return 'PASTE' in gem and 'PASTE' in groq


def ask_gemini(prompt, system, config, history=None):
    """One HTTP request to Google's Gemini API. Returns answer text.
    'history' is the conversation so far: [{'role': 'user'|'assistant', 'content': ...}]"""
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{config['gemini_model']}:generateContent")

    params = {'key': config['gemini_api_key']}

    # Build the conversation. Gemini calls the AI speaker 'model' (not 'assistant')
    contents = []
    if history:
        for msg in history:
            role = 'model' if msg.get('role') == 'assistant' else 'user'
            contents.append({'role': role, 'parts': [{'text': msg['content']}]})
    contents.append({'role': 'user', 'parts': [{'text': prompt}]})

    body = {'contents': contents}

    if system:
        # Gemini's special way of saying "behave like this character"
        body['systemInstruction'] = {'parts': [{'text': system}]}

    response = requests.post(url, params=params, json=body, timeout=20)

    if response.status_code != 200:
        # Surface the REAL reason (catches bad model names, dead keys, 429s...)
        raise Exception(f"Gemini HTTP {response.status_code}: {response.text[:200]}")

    data = response.json()
    return data['candidates'][0]['content']['parts'][0]['text']


def ask_groq(prompt, system, config, history=None):
    """One HTTP request to Groq (it copies OpenAI's format!). Returns answer text.
    'history' is the conversation so far: [{'role': 'user'|'assistant', 'content': ...}]"""
    url = 'https://api.groq.com/openai/v1/chat/completions'

    headers = {
        'Authorization': f"Bearer {config['groq_api_key']}",
        'Content-Type': 'application/json'
    }

    # The conversation: optional system soul, then the story so far, then the new line
    messages = []
    if system:
        messages.append({'role': 'system', 'content': system})
    if history:
        for msg in history:
            messages.append({'role': msg.get('role', 'user'), 'content': msg['content']})
    messages.append({'role': 'user', 'content': prompt})

    body = {'model': config['groq_model'], 'messages': messages}

    response = requests.post(url, headers=headers, json=body, timeout=20)

    if response.status_code != 200:
        raise Exception(f"Groq HTTP {response.status_code}: {response.text[:200]}")

    data = response.json()
    return data['choices'][0]['message']['content']


def ask_llm(prompt, system=None, history=None):
    """
    The main door to AI! 🚪
    Try Gemini first; if she's busy, try Groq.
    prompt  = the new message. system = the character's soul (optional).
    history = the conversation so far (optional): [{'role': ..., 'content': ...}]
    Returns the answer text (string).
    Raises LLMBusyError if BOTH fail (rate limits, no internet...).
    """
    config = load_config()

    if keys_are_placeholders(config):
        raise LLMBusyError("No API keys found! Open ai_config.json and paste your keys first 🙂")

    # --- Attempt 1: Gemini ---
    try:
        print("🔮 Asking Gemini...")
        answer = ask_gemini(prompt, system, config, history)
        print("✅ Gemini answered!")
        return answer
    except Exception as e:
        print(f"⚠️ Gemini failed ({e}) - trying Groq...")

    # --- Attempt 2: Groq ---
    try:
        print("⚡ Asking Groq...")
        answer = ask_groq(prompt, system, config, history)
        print("✅ Groq answered!")
        return answer
    except Exception as e:
        print(f"⚠️ Groq failed too ({e})")

    # Everyone is tired 😴
    raise LLMBusyError("The Travelers are resting! All free AI quotas are used up - try again in a minute ⏳")
