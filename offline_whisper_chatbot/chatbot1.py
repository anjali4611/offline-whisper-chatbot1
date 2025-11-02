import tkinter as tk
from tkinter import scrolledtext
import threading
import speech_recognition as sr
import whisper
import pyttsx3
import sqlite3
import os
import subprocess
from datetime import datetime
import random

# -------------------- Check FFmpeg --------------------
def ensure_ffmpeg():
    """Ensure ffmpeg is available."""
    try:
        subprocess.run(["ffmpeg", "-version"], capture_output=True)
        print("✅ FFmpeg is available.")
    except FileNotFoundError:
        print("⚠️ FFmpeg not found. Please install it from: https://www.gyan.dev/ffmpeg/builds/")
        raise SystemExit("Please install FFmpeg and add it to PATH before running.")

ensure_ffmpeg()

# -------------------- Setup --------------------
model = whisper.load_model("base")
recognizer = sr.Recognizer()
engine = pyttsx3.init()

# -------------------- Database Setup --------------------
def init_db():
    """Initialize database if not exists."""
    conn = sqlite3.connect("chatbot_logs.db")
    cursor = conn.cursor()
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS chat_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_text TEXT,
        bot_text TEXT,
        timestamp TEXT
    )
    """)
    conn.commit()
    conn.close()

init_db()

# -------------------- Smart Reply Logic --------------------
def smart_reply(user_text: str) -> str:
    """Simple local chatbot logic (offline)."""
    text = user_text.lower()

    if any(word in text for word in ["hi", "hello", "hey"]):
        return random.choice([
            "Hello there! How are you today?",
            "Hey! Nice to talk with you again!",
            "Hi! What’s up?"
        ])
    elif "how are you" in text:
        return random.choice([
            "I’m doing great, thanks for asking! How about you?",
            "Feeling smart as always! How are you doing?",
            "All systems running smoothly! How’s your day?"
        ])
    elif "your name" in text:
        return "I’m your offline Whisper chatbot, always ready to listen!"
    elif "time" in text:
        return f"The current time is {datetime.now().strftime('%I:%M %p')}."
    elif "bye" in text:
        return "Goodbye! Talk to you soon!"
    else:
        return random.choice([
            "That sounds interesting. Tell me more!",
            "Hmm, I’m listening...",
            "I see! Could you explain that a bit more?",
            "That’s cool! What else would you like to talk about?"
        ])

# -------------------- Functions --------------------
def speak(text):
    """Speak the given text using pyttsx3"""
    engine.say(text)
    engine.runAndWait()

def save_to_db(user_text, bot_text):
    """Thread-safe DB write — new connection per thread"""
    try:
        conn = sqlite3.connect("chatbot_logs.db", check_same_thread=False)
        cursor = conn.cursor()
        cursor.execute("INSERT INTO chat_logs (user_text, bot_text, timestamp) VALUES (?, ?, ?)",
                       (user_text, bot_text, datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        conn.commit()
        conn.close()
    except Exception as e:
        print("DB Error:", e)

def bot_reply(user_text):
    """Generate bot reply and save to DB"""
    reply = smart_reply(user_text)

    chat_box.config(state=tk.NORMAL)
    chat_box.insert(tk.END, "Bot: " + reply + "\n", "bot")
    chat_box.config(state=tk.DISABLED)
    chat_box.yview(tk.END)

    threading.Thread(target=speak, args=(reply,), daemon=True).start()
    threading.Thread(target=save_to_db, args=(user_text, reply), daemon=True).start()

def listen_audio():
    """Listen, transcribe, show in chat, and reply"""
    with sr.Microphone() as source:
        chat_box.config(state=tk.NORMAL)
        chat_box.insert(tk.END, "🎙️ Listening...\n", "system")
        chat_box.config(state=tk.DISABLED)
        chat_box.yview(tk.END)

        audio = recognizer.listen(source)
        chat_box.config(state=tk.NORMAL)
        chat_box.insert(tk.END, "🔍 Processing...\n", "system")
        chat_box.config(state=tk.DISABLED)
        chat_box.yview(tk.END)

        temp_wav = "temp_audio.wav"
        with open(temp_wav, "wb") as f:
            f.write(audio.get_wav_data())

        try:
            result = model.transcribe(temp_wav)
            user_text = result["text"].strip()

            chat_box.config(state=tk.NORMAL)
            chat_box.insert(tk.END, "You: " + user_text + "\n", "user")
            chat_box.config(state=tk.DISABLED)
            chat_box.yview(tk.END)

            bot_reply(user_text)

        except Exception as e:
            chat_box.config(state=tk.NORMAL)
            chat_box.insert(tk.END, f"❌ Error: {e}\n", "system")
            chat_box.config(state=tk.DISABLED)

        finally:
            if os.path.exists(temp_wav):
                os.remove(temp_wav)

def start_listening():
    threading.Thread(target=listen_audio, daemon=True).start()

def send_message():
    user_text = entry_box.get().strip()
    if user_text:
        chat_box.config(state=tk.NORMAL)
        chat_box.insert(tk.END, "You: " + user_text + "\n", "user")
        chat_box.config(state=tk.DISABLED)
        chat_box.yview(tk.END)
        entry_box.delete(0, tk.END)
        bot_reply(user_text)

# -------------------- GUI --------------------
root = tk.Tk()
root.title("Offline Whisper Chatbot")
root.geometry("500x550")
root.resizable(False, False)
root.configure(bg="#1e1e1e")

chat_box = scrolledtext.ScrolledText(root, wrap=tk.WORD, width=60, height=25, bg="#252526", fg="white", font=("Arial", 10))
chat_box.pack(padx=10, pady=10)
chat_box.config(state=tk.DISABLED)

entry_frame = tk.Frame(root, bg="#1e1e1e")
entry_frame.pack(pady=10)

entry_box = tk.Entry(entry_frame, width=40, font=("Arial", 10))
entry_box.grid(row=0, column=0, padx=5)

send_btn = tk.Button(entry_frame, text="Send", bg="#0078d7", fg="white", font=("Arial", 10, "bold"), command=send_message)
send_btn.grid(row=0, column=1, padx=5)

listen_btn = tk.Button(entry_frame, text="🎤 Start Listening", bg="#00b050", fg="white", font=("Arial", 10, "bold"), command=start_listening)
listen_btn.grid(row=0, column=2, padx=5)

chat_box.tag_config("user", foreground="#4FC3F7")
chat_box.tag_config("bot", foreground="#A5D6A7")
chat_box.tag_config("system", foreground="#FFD54F")

chat_box.config(state=tk.NORMAL)
chat_box.insert(tk.END, "🤖 Offline Whisper Chatbot ready!\n\n", "system")
chat_box.config(state=tk.DISABLED)

root.mainloop()
