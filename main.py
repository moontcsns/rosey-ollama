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
    import threading
    import time

    # Try to import hardware libraries; if testing on PC, it will use mock functions
    try:
        import Adafruit_PCA9685
        import RPi.GPIO as GPIO

        HARDWARE_AVAILABLE = True
    except ImportError:
        HARDWARE_AVAILABLE = False
        print("\n[Warning: Hardware libraries not found. Running in Simulation Mode.]")

    # --- HARDWARE CONFIGURATION ---
    PIN_MOTION_SENSOR = 4  # GPIO pin for PIR motion sensor

    # Servo channels on the PCA9685 board
    MOTOR_HEAD_PAN = 0
    MOTOR_HEAD_TILT = 1
    MOTOR_LEFT_ARM = 2
    MOTOR_RIGHT_ARM = 3

    # Servo Pulse Lengths (adjust these to match your specific motors)
    SERVO_MIN = 150  # Minimum pulse length out of 4096
    SERVO_CENTER = 375  # Neutral position
    SERVO_MAX = 600  # Maximum pulse length out of 4096

    if HARDWARE_AVAILABLE:
        # Initialize PCA9685 servo driver
        pwm = Adafruit_PCA9685.PCA9685()
        pwm.set_pwm_freq(60)

        # Initialize GPIO for the sensor
        GPIO.setmode(GPIO.BCM)
        GPIO.setup(PIN_MOTION_SENSOR, GPIO.IN)


    def move_servo(channel, target_pulse):
        """Safely moves a specific motor channel if hardware is present."""
        if HARDWARE_AVAILABLE:
            pwm.set_pwm(channel, 0, target_pulse)


    def coordinate_movement(action_type):
        """
        Coordinates multi-joint movements.
        Blends and timings are automatically handled here based on her mood.
        """
        print(f"[Robot Motion Triggered: {action_type}]")

        if action_type == "walk":
            # Simulate a walking/waddling animation by shifting weight and swinging arms
            for _ in range(3):  # Take 3 step cycles
                move_servo(MOTOR_LEFT_ARM, SERVO_MAX)
                move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)
                time.sleep(0.3)
                move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
                move_servo(MOTOR_RIGHT_ARM, SERVO_MIN)
                time.sleep(0.3)
            # Return to home
            move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
            move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)

        elif action_type == "shy":
            # Head tilts down and away, arms pull inward
            move_servo(MOTOR_HEAD_TILT, SERVO_MIN + 50)
            move_servo(MOTOR_HEAD_PAN, SERVO_MIN + 100)
            move_servo(MOTOR_LEFT_ARM, SERVO_MIN + 50)
            move_servo(MOTOR_RIGHT_ARM, SERVO_MAX - 50)
            time.sleep(1.5)
            # Return to look at bestie
            move_servo(MOTOR_HEAD_TILT, SERVO_CENTER)
            move_servo(MOTOR_HEAD_PAN, SERVO_CENTER)

        elif action_type == "excited":
            # Quick head nods and arms waving high
            for _ in range(2):
                move_servo(MOTOR_HEAD_TILT, SERVO_CENTER + 80)
                move_servo(MOTOR_LEFT_ARM, SERVO_MAX)
                move_servo(MOTOR_RIGHT_ARM, SERVO_MIN)
                time.sleep(0.2)
                move_servo(MOTOR_HEAD_TILT, SERVO_CENTER - 50)
                move_servo(MOTOR_LEFT_ARM, SERVO_MIN)
                move_servo(MOTOR_RIGHT_ARM, SERVO_MAX)
                time.sleep(0.2)
            move_servo(MOTOR_HEAD_TILT, SERVO_CENTER)
            move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
            move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)


    def monitor_motion_sensor():
        """Background thread that automatically checks the motion sensor."""
        if not HARDWARE_AVAILABLE:
            return

        print("[Motion sensor thread active]")
        while True:
            # If the sensor detects a person
            if GPIO.input(PIN_MOTION_SENSOR):
                print("\n[Motion Detected! Clover noticed you!]")
                coordinate_movement("excited")
                speak("Oh! H-hi Bestie! I saw you walk in! (*-*)")
                time.sleep(10)  # Cooldown so she doesn't keep repeating constantly
            time.sleep(0.5)


    # --- INTEGRATING INTO YOUR EXISTING SCRIPT EXECUTION ---

    # 1. To link movements directly to text/voice commands, replace your original main loop:
    old_main = main


    def main():
        # We call your original logic first to handle voice input & database
        # Capture user voice input string by tapping into the global logic
        # Note: To fully automate, we check the global messages log or user_input
        old_main()

        # Check what Clover just said or what the user asked
        if messages:
            last_user_message = messages[-2]["content"].lower() if len(messages) >= 2 else ""
            last_clover_message = messages[-1]["content"]

            # Physical action triggers based on keywords
            if "walk" in last_user_message or "move" in last_user_message:
                coordinate_movement("walk")
            elif ">///<" in last_clover_message or "h-hi" in last_clover_message.lower():
                coordinate_movement("shy")
            elif "!" in last_clover_message or "bestie" in last_clover_message.lower():
                coordinate_movement("excited")


    # 2. Spin up the background thread for the motion sensor so it works at the same time
    sensor_thread = threading.Thread(target=monitor_motion_sensor, daemon=True)
    sensor_thread.start()

    # Initialize servos to center upon startup
    move_servo(MOTOR_HEAD_PAN, SERVO_CENTER)
    move_servo(MOTOR_HEAD_TILT, SERVO_CENTER)
    move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
    move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)


    def coordinate_fast_movement(action_type):
        """
        An accelerated movement function designed for faster locomotion/running simulations.
        Decreases the delay time between servo states to speed up motor performance.
        """
        print(f"[Robot Fast Motion Triggered: {action_type}]")

        if action_type == "run":
            # Simulate a rapid running/scurrying cycle by minimizing the time delay between motor adjustments
            for _ in range(5):  # Fast cycle
                move_servo(MOTOR_LEFT_ARM, SERVO_MAX)
                move_servo(MOTOR_RIGHT_ARM, SERVO_MIN)
                time.sleep(0.1)  # Dropped from 0.3 to 0.1 for maximum execution speed
                move_servo(MOTOR_LEFT_ARM, SERVO_MIN)
                move_servo(MOTOR_RIGHT_ARM, SERVO_MAX)
                time.sleep(0.1)
            # Return to standard safe alignment
            move_servo(MOTOR_LEFT_ARM, SERVO_CENTER)
            move_servo(MOTOR_RIGHT_ARM, SERVO_CENTER)


    # Update the main logic integration to recognize "run" or "fast" commands
    # Paste this directly under the code added previously to expand her capabilities:
    old_movement_check = main


    def main():
        old_movement_check()
        if messages:
            last_user_message = messages[-2]["content"].lower() if len(messages) >= 2 else ""
            if "run" in last_user_message or "fast" in last_user_message:
                coordinate_fast_movement("run")