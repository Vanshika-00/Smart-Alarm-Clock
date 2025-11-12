#!/usr/bin/env python3
"""
WakeMeNot - Prototype Alarm (Tkinter)
Features (prototype):
 - Set an alarm (quick demo mode: seconds)
 - Choose challenge type: Math / GK / Coding
 - When alarm fires: fullscreen modal + flashing + system bell
 - Alarm stops only if question answered correctly
 - GK & Coding pulled from JSON banks (separate files)
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading, time, json, random, os, sys
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(__file__)

# Paths to question banks
GK_PATH = os.path.join(BASE_DIR, "gk_questions.json")
CODING_PATH = os.path.join(BASE_DIR, "coding_questions.json")

# Load banks
def load_bank(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Failed loading {path}: {e}")
        return []

GK_BANK = load_bank(GK_PATH)
CODING_BANK = load_bank(CODING_PATH)

# Simple math generator
def generate_math(difficulty="easy"):
    if difficulty == "easy":
        a = random.randint(2, 20)
        b = random.randint(2, 20)
        op = random.choice(["+", "-", "*"])
    elif difficulty == "medium":
        a = random.randint(10, 99)
        b = random.randint(2, 99)
        op = random.choice(["+", "-", "*", "//"])
    else:
        # hard: expression of two ops
        a = random.randint(10, 99)
        b = random.randint(2, 99)
        c = random.randint(2, 20)
        op = random.choice(["+", "-", "*"])
        op2 = random.choice(["+", "-", "*"])
        expr = f"{a} {op} {b} {op2} {c}"
        try:
            val = eval(expr)
        except Exception:
            val = a + b + c
        return expr, str(val)

    expr = f"{a} {op} {b}"
    try:
        val = eval(expr.replace("//", "//"))
    except Exception:
        val = a + b
    return expr, str(val)


#CHUNK - 2


#CHUNK - 2 (Cool UI + Always-on-top + Modal + Auto-popup)

class AlarmApp:
    def __init__(self, root):
        self.root = root
        self.root.title("⏰ WakeMeNot - Alarm Challenge")
        self.root.geometry("480x450")
        self.root.configure(bg="#fff0f5")  # Soft pastel background

        # Fonts
        self.title_font = ("Comic Sans MS", 18, "bold")
        self.label_font = ("Helvetica", 13)
        self.button_font = ("Helvetica", 12, "bold")

        # Variables
        self.alarm_time = tk.StringVar()
        self.challenge_type = tk.StringVar(value="Math")
        self.difficulty = tk.StringVar(value="easy")

        # Main frame
        container = tk.Frame(root, bg="#fff0f5")
        container.pack(expand=True, fill="both", padx=25, pady=25)

        # Title
        ttk.Label(container, text="⏰ WakeMeNot Alarm", font=self.title_font, background="#fff0f5", foreground="#ff69b4").pack(pady=15)

        # Alarm input
        ttk.Label(container, text="⏱ Set Alarm (seconds for demo)", font=self.label_font, background="#fff0f5").pack(pady=5)
        self.time_entry = ttk.Entry(container, textvariable=self.alarm_time, font=self.label_font, width=25)
        self.time_entry.pack(pady=5)

        # Challenge type
        ttk.Label(container, text="Choose Challenge Type", font=self.label_font, background="#fff0f5").pack(pady=10)
        self.challenge_combo = ttk.Combobox(container, values=["Math", "GK", "Coding"], textvariable=self.challenge_type, font=self.label_font, width=22, state="readonly")
        self.challenge_combo.pack()

        # Difficulty
        ttk.Label(container, text="Difficulty (Math only)", font=self.label_font, background="#fff0f5").pack(pady=10)
        self.diff_combo = ttk.Combobox(container, values=["easy", "medium", "hard"], textvariable=self.difficulty, font=self.label_font, width=22, state="readonly")
        self.diff_combo.pack()

        # Set alarm button
        self.set_btn = tk.Button(container, text="Set Alarm", font=self.button_font, bg="#ff69b4", fg="white",
                                 activebackground="#ff85c1", relief="raised", bd=3, padx=12, pady=6, command=self.set_alarm)
        self.set_btn.pack(pady=25)

        # Footer hint
        ttk.Label(container, text="⚡ Alarm stops only if you solve the challenge!", font=("Helvetica", 10, "italic"),
                  background="#fff0f5", foreground="#ff1493").pack(pady=5)

    # --------- METHODS ----------
    def set_alarm(self):
        try:
            delay = int(self.alarm_time.get())
        except ValueError:
            messagebox.showerror("Invalid input", "Please enter a valid number")
            return

        challenge = self.challenge_type.get()
        diff = self.difficulty.get()
        messagebox.showinfo("Alarm Set", f"Alarm will ring in {delay} seconds!\nChallenge: {challenge}")

        threading.Thread(target=self.alarm_countdown, args=(delay, challenge, diff), daemon=True).start()

    def alarm_countdown(self, delay, challenge, difficulty):
        time.sleep(delay)
        self.show_alarm_window(challenge, difficulty)

    def show_alarm_window(self, challenge, difficulty):
        self.alarm_win = tk.Toplevel(self.root)
        self.alarm_win.title("ALARM! 🔔")
        self.alarm_win.geometry("600x350")
        self.alarm_win.configure(bg="red")
        self.alarm_win.protocol("WM_DELETE_WINDOW", lambda: None)

        # Always on top + modal
        self.alarm_win.lift()
        self.alarm_win.attributes("-topmost", True)
        self.alarm_win.grab_set()

        ttk.Label(self.alarm_win, text="Wake up! Solve the challenge to stop alarm!", background="red",
                  foreground="white", font=("Helvetica", 16, "bold")).pack(pady=15)

        # Generate question
        if challenge == "Math":
            q_text, self.correct_answer = generate_math(difficulty)
        elif challenge == "GK":
            q = random.choice(GK_BANK) if GK_BANK else {"question":"No GK questions","answer":"NA"}
            q_text, self.correct_answer = q["question"], q["answer"]
        elif challenge == "Coding":
            q = random.choice(CODING_BANK) if CODING_BANK else {"question":"No Coding questions","answer":"NA"}
            q_text, self.correct_answer = q["question"], q["answer"]

        ttk.Label(self.alarm_win, text=q_text, background="red", foreground="white", font=("Helvetica", 14)).pack(pady=10)

        self.answer_var = tk.StringVar()
        ttk.Entry(self.alarm_win, textvariable=self.answer_var, font=("Helvetica", 12)).pack(pady=5)
        ttk.Button(self.alarm_win, text="Submit", command=self.check_answer).pack(pady=10)

        threading.Thread(target=self.flash_alarm_bg, daemon=True).start()

    def flash_alarm_bg(self):
        colors = ["red", "yellow"]
        while True:
            for c in colors:
                if not self.alarm_win.winfo_exists():
                    return
                self.alarm_win.configure(bg=c)
                time.sleep(0.5)

    def check_answer(self):
        ans = self.answer_var.get().strip()
        self.alarm_win.lift()
        self.alarm_win.attributes("-topmost", True)
        if ans.lower() == self.correct_answer.lower():
            messagebox.showinfo("Correct!", "Good job! Alarm stopped.")
            self.alarm_win.destroy()
        else:
            messagebox.showwarning("Wrong!", "Wrong answer! Alarm continues 😏")
            self.alarm_win.lift()
            self.alarm_win.attributes("-topmost", True)







#CHUNK - 3

if __name__ == "__main__":
    root = tk.Tk()
    app = AlarmApp(root)
    root.mainloop()
