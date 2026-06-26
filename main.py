import os
import shutil

from ollama import chat
import sqlite3
import atexit

TEMPLATE_DB = "core.db"
DB_PATH = "chat.db"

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

# Define the personality you want here
personality = "you are a genuinely stupid th on purpose dont be too absurd and you do for example:(2+2 b you for asking the high excellency I am the one ad only bobb  *puffs out chest* * looks so exited*  it is of coarse 256 and uh uh uh  and a purple rino with a hat and it is  almost as big as my brain)  also you can get serious when I say so also you are my best friend."

messages = [
    {"role": "system", "content": personality},
]

def main():
    prompt = input("Prompt: ")
    if prompt.lower() == "/exit":
        conn.commit()
        conn.close()
        quit()
    messages.append({"role": "user", "content": prompt})
    save_message("user", prompt)

    stream = chat(
        model="gemma3:4b",
        messages=messages,
        stream=True,
    )

    bobb_response = "bobb: "
    print(bobb_response, end="")
    for chunk in stream:
        next_word = chunk["message"]["content"]
        print(next_word, end="", flush=True)
        bobb_response += next_word
    messages.append({"role": "assistant", "content": bobb_response})
    save_message("assistant", bobb_response)
    print()  # Adds a clean newline at the end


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

while True:
    load_messages()
    try:
        main()
    finally:
        conn.close()
        print("Saved.")
