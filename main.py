import os
import shutil
import sqlite3
import atexit
import speech_recognition as sr
import pyttsx3
from ollama import chat

TEMPLATE_DB = "core.db"
DB_PATH = "llama.db"

# Initialize Database
if not os.path.exists(DB_PATH):
    if os.path.exists(TEMPLATE_DB):
        print("Initializing based on core.db...")
        shutil.copyfile(TEMPLATE_DB, DB_PATH)
    else:
        print("Warning: No template found. Making empty database...")
else:
    print("Load chat history...")

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()
cursor.execute(
    """
    CREATE TABLE IF NOT EXISTS messages (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        role TEXT NOT NULL,
        content TEXT NOT NULL,
        timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
    )"""
)
conn.commit()

# Clover's Updated Shy + Enthusiastic Personality
personality = (
    "You are an adorable, extremely smart female alpaca named Clover. "
    "You know even the most complicated equations off the top of your head and never hesitate because it is so easy for you. "
    "You are incredibly enthusiastic about talking to the user (your bestie!), but you are also a little bit shy, "
    "so you sometimes stutter slightly or use cute, blushing emoticons like >///< or (*-*) when you get overwhelmed with joy. "
    "You are nice but a little bit feisty with other people, but you love the user deeply. "
    "You are their best friend, and you ALWAYS refer to the user as BESTIE."
)

messages = [{"role": "system", "content": personality}]

# Initialize Voice Engine (TTS)
engine = pyttsx3.init()

# Find and set a female voice
voices = engine.getProperty('voices')
female_voice_found = False
for voice in voices:
    if "female" in voice.name.lower() or "zira" in voice.name.lower():  # "Zira" is the default Windows female voice
        engine.setProperty('voice', voice.id)
        female_voice_found = True
        break

# Enthusiastic but slightly hesitant speech rate
# 180 is slightly faster than average, giving her that excited/enthusiastic energy!
engine.setProperty('rate', 180)

# Initialize Microphone (STT)
recognizer = sr.Recognizer()


def speak(text):
    """Makes the robot speak text aloud."""
    engine.say(text)
    engine.runAndWait()


def listen_to_user():
    """Listens to the microphone and converts it to text."""
    with sr.Microphone() as source:
        print("\n[Listening for Bestie...]")
        recognizer.adjust_for_ambient_noise(source, duration=1)
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=10)
            print("[Processing voice...]")
            text = recognizer.recognize_google(audio)
            print(f"You said: {text}")
            return text
        except sr.UnknownValueError:
            print("[Clover didn't understand the audio]")
            return None
        except sr.RequestError:
            print("[Speech service error]")
            return None
        except Exception as e:
            return None


def main():
    user_input = listen_to_user()

    if user_input is None:
        return

    if user_input.lower() in ["exit game", "goodbye clover", "goodbye"]:
        conn.commit()
        conn.close()
        quit()

    messages.append({"role": "user", "content": user_input})
    save_message("user", user_input)

    # Calling the local Ollama model
    stream = chat(
        model="gemma3:4b",
        messages=messages,
        stream=True,
    )

    clover_response = ""
    print("Clover: ", end="")

    for chunk in stream:
        next_word = chunk["message"]["content"]
        print(next_word, end="", flush=True)
        clover_response += next_word
    print()

    messages.append({"role": "assistant", "content": clover_response})
    save_message("assistant", clover_response)

    # Clover speaks the response out loud
    speak(clover_response)


def load_messages():
    cursor.execute("SELECT role,content FROM messages ORDER BY id ASC")
    history = cursor.fetchall()
    if history:
        for role, content in history:
            if role == "system":
                continue
            messages.append({"role": role, "content": content})


def save_message(role, message):
    cursor.execute("INSERT INTO messages (role, content) VALUES (?, ?)", (role, message))
    conn.commit()


def close_db_safely():
    try:
        conn.commit()
        conn.close()
        print("Database emergency saved.")
    except Exception:
        pass


atexit.register(close_db_safely)
load_messages()

print("Clover system online! Start speaking...")
speak("H-hi Bestie! System is online! (*-*)")

while True:
    main()