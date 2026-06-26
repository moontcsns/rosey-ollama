import os
import shutil
import sqlite3
import atexit
import speech_recognition as sr
import pyttsx3
import threading
import time
from ollama import chat

TEMPLATE_DB = "core.db"
DB_PATH = "llama.db"

# =====================================================================
# 1. DATABASE SETUP
# =====================================================================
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

# =====================================================================
# 2. VOICE ENGINE (TTS) & MICROPHONE (STT) SETUP
# =====================================================================
engine = pyttsx3.init()
voices = engine.getProperty('voices')
for voice in voices:
    if "female" in voice.name.lower() or "zira" in voice.name.lower():
        engine.setProperty('voice', voice.id)
        break

engine.setProperty('rate', 180)  # Enthusiastic speech rate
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
        except Exception:
            return None


# =====================================================================
# 3. HARDWARE & MOTOR CONFIGURATION
# =====================================================================
try:
    import Adafruit_PCA9685
    import RPi.GPIO as GPIO

    HARDWARE_AVAILABLE = True
except ImportError:
    HARDWARE_AVAILABLE = False
    print("\n[Warning: Hardware libraries not found. Running in Simulation Mode.]")

PIN_MOTION_SENSOR = 4
MOTOR_HEAD_PAN = 0
MOTOR_HEAD_TILT = 1
MOTOR_LEFT_ARM = 2
MOTOR_RIGHT_ARM = 3

SERVO_MIN = 150
SERVO_CENTER = 375
SERVO_MAX = 600

if HARDWARE_AVAILABLE:
    pwm = Adafruit_PCA9685.PCA9685()
    pwm.set_pwm_freq(60)
    GPIO.setmode(GPIO.BCM)
    GPIO.setup(PIN_MOTION_SENSOR, GPIO.IN)


def move_servo(channel, target_pulse):
    if HARDWARE_AVAILABLE:
        pwm.set_pwm(channel, 0, target_pulse)


# =====================================================================
# 4. MOVEMENT FUNCTIONS
# =====================================================================
def coordinate_movement(action_type):
    print(f"[Robot Motion Triggered: {action_type}]")
    if action_type == "walk":
        for _ in range(3):
            move_servo(MOTOR_LEFT_ARM, SERVO_MAX)
            move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)
            time.sleep(0.3)
            move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
            move_servo(MOTOR_RIGHT_ARM, SERVO_MIN)
            time.sleep(0.3)
    elif action_type == "shy":
        move_servo(MOTOR_HEAD_TILT, SERVO_MIN + 50)
        move_servo(MOTOR_HEAD_PAN, SERVO_MIN + 100)
        move_servo(MOTOR_LEFT_ARM, SERVO_MIN + 50)
        move_servo(MOTOR_RIGHT_ARM, SERVO_MAX - 50)
        time.sleep(1.5)
    elif action_type == "excited":
        for _ in range(2):
            move_servo(MOTOR_HEAD_TILT, SERVO_CENTER + 80)
            move_servo(MOTOR_LEFT_ARM, SERVO_MAX)
            move_servo(MOTOR_RIGHT_ARM, SERVO_MIN)
            time.sleep(0.2)
            move_servo(MOTOR_HEAD_TILT, SERVO_CENTER - 50)
            move_servo(MOTOR_LEFT_ARM, SERVO_MIN)
            move_servo(MOTOR_RIGHT_ARM, SERVO_MAX)
            time.sleep(0.2)

    # Reset to center safely
    move_servo(MOTOR_HEAD_PAN, SERVO_CENTER)
    move_servo(MOTOR_HEAD_TILT, SERVO_CENTER)
    move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
    move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)


def coordinate_fast_movement(action_type):
    print(f"[Robot Fast Motion Triggered: {action_type}]")
    if action_type == "run":
        for _ in range(5):
            move_servo(MOTOR_LEFT_ARM, SERVO_MAX)
            move_servo(MOTOR_RIGHT_ARM, SERVO_MIN)
            time.sleep(0.1)
            move_servo(MOTOR_LEFT_ARM, SERVO_MIN)
            move_servo(MOTOR_RIGHT_ARM, SERVO_MAX)
            time.sleep(0.1)
    move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
    move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)


# =====================================================================
# 5. BACKGROUND BACKGROUND SENSOR MONITORING
# =====================================================================
def monitor_motion_sensor():
    if not HARDWARE_AVAILABLE:
        return
    print("[Motion sensor thread active]")
    while True:
        if GPIO.input(PIN_MOTION_SENSOR):
            print("\n[Motion Detected! Clover noticed you!]")
            coordinate_movement("excited")
            speak("Oh! H-hi Bestie! I saw you walk in! (*-*)")
            time.sleep(10)
        time.sleep(0.5)


# =====================================================================
# 6. DATABASE HELPER FUNCTIONS
# =====================================================================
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


# =====================================================================
# 7. THE MAIN CORE LOGIC LOOP
# =====================================================================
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

    stream = chat(model="gemma2:2b", messages=messages, stream=True)

    clover_response = ""
    print("Clover: ", end="")
    for chunk in stream:
        next_word = chunk["message"]["content"]
        print(next_word, end="", flush=True)
        clover_response += next_word
    print()

    messages.append({"role": "assistant", "content": clover_response})
    save_message("assistant", clover_response)

    # Speak out loud
    speak(clover_response)

    # Coordinated Movements based on text context
    user_lower = user_input.lower()
    if "run" in user_lower or "fast" in user_lower:
        coordinate_fast_movement("run")
    elif "walk" in user_lower or "move" in user_lower:
        coordinate_movement("walk")
    elif ">///<" in clover_response or "h-hi" in clover_response.lower():
        coordinate_movement("shy")
    elif "!" in clover_response or "bestie" in clover_response.lower():
        coordinate_movement("excited")


# =====================================================================
# 8. SYSTEM INITIALIZATION & EXECUTION
# =====================================================================
load_messages()

# Spin up sensor check in background ONE TIME
sensor_thread = threading.Thread(target=monitor_motion_sensor, daemon=True)
sensor_thread.start()

# Home the servos once
move_servo(MOTOR_HEAD_PAN, SERVO_CENTER)
move_servo(MOTOR_HEAD_TILT, SERVO_CENTER)
move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)

print("Clover system online! Start speaking...")
speak("H-hi Bestie! System is online! (*-*)")

# Simple, infinite, ultra-fast loop
while True:
    main()