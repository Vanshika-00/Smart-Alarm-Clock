"""
WakeMeNot - Prototype Alarm (Tkinter)
Features:
 - Modern, clean UI based on provided screenshots
 - Set/edit an alarm with a label and challenge type
 - Choose challenge type: Math / GK / Coding
 - When alarm fires: fullscreen modal with a clean UI
 - Alarm stops only if question answered correctly
 - GK & Coding questions loaded from JSON banks
 - Basic ringtone selection and a placeholder for custom ringtones
"""

import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import threading
import time
import json
import random
import os
import sys
import re
from datetime import datetime, timedelta
import ctypes

# --- Sound Libraries (NO external installation needed) ---
# This version uses built-in or system-native commands, which is less reliable
# and not cross-platform, but requires no 'pip install'.
if sys.platform == "win32":
    # On Windows, we use the built-in ctypes library to interact with the system's
    # winsound functions. This is the most reliable method without external libraries.
    from ctypes import wintypes

    WINMM = ctypes.WinDLL('winmm')
    SND_FILENAME = 0x00020000
    SND_ASYNC = 0x0001
    SND_PURGE = 0x0040

    def play_sound(filepath):
        try:
            WINMM.PlaySoundW(wintypes.LPCWSTR(filepath), None, SND_FILENAME | SND_ASYNC)
        except Exception as e:
            print(f"Error playing sound on Windows: {e}")
    
    def stop_sound():
        try:
            WINMM.PlaySoundW(None, None, SND_PURGE)
        except Exception as e:
            print(f"Error stopping sound on Windows: {e}")
    
elif sys.platform == "darwin":
    # On macOS, we use the 'afplay' command
    def play_sound(filepath):
        try:
            os.system(f"afplay '{filepath}'")
        except Exception as e:
            print(f"Error playing sound on macOS: {e}")
    
    def stop_sound():
        # There is no simple way to stop this from Python. The process finishes.
        pass

else: # Linux and other Unix-like systems
    # On Linux, we assume 'aplay' is available
    def play_sound(filepath):
        try:
            os.system(f"aplay '{filepath}'")
        except Exception as e:
            print(f"Error playing sound on Linux: {e}")

    def stop_sound():
        # There is no simple way to stop this from Python. The process finishes.
        pass
    
# --- Question Bank Loading ---
# Note: It is assumed that 'gk_questions.json' and 'coding_questions.json' exist in the same directory.
BASE_DIR = os.path.dirname(__file__) if "__file__" in globals() else os.getcwd()

def load_bank(path):
    """Loads questions from a JSON file."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        messagebox.showerror("Error", f"Question bank not found: {os.path.basename(path)}")
        return []
    except Exception as e:
        messagebox.showerror("Error", f"Failed loading {os.path.basename(path)}: {e}")
        return []

GK_BANK = load_bank(os.path.join(BASE_DIR, "gk_questions.json"))
CODING_BANK = load_bank(os.path.join(BASE_DIR, "coding_questions.json"))

# --- Ringtone Mapping ---
# IMPORTANT: You must place your ringtone files (.wav or .mp3) in the same directory as this script.
# If a file is not found, a warning will be shown and no sound will play.
RINGTONES = {
    "Classic Bell": "classic_bell.wav",
    "Digital Beep": "digital_beep.wav",
    "Morning Birds": "morning_birds.wav",
    "Piano Melody": "piano_melody.wav",
    "Traditional Alarm": "traditional_alarm.wav"
}

# --- Custom Toggle Switch Widget ---
class ToggleSwitch(tk.Canvas):
    def __init__(self, parent, command=None, *args, **kwargs):
        super().__init__(parent, *args, **kwargs)
        self.command = command
        self.on_color = "#1a73e8"
        self.off_color = "#e6e6e6"
        self.knob_color = "white"
        
        self.width = 40
        self.height = 20
        self.radius = self.height / 2
        
        # Safe access to parent bg
        parent_bg = parent.cget("bg") if hasattr(parent, "cget") else "#ffffff"
        self.configure(width=self.width, height=self.height, highlightthickness=0, bg=parent_bg)
        
        self.is_on = False
        
        self.bind("<Button-1>", self.toggle)
        self.draw_switch()

    def toggle(self, event=None):
        self.is_on = not self.is_on
        self.draw_switch()
        if self.command:
            self.command(self.is_on)

    def draw_switch(self):
        self.delete("all")
        
        if self.is_on:
            bg_color = self.on_color
            knob_x = self.width - self.radius
        else:
            bg_color = self.off_color
            knob_x = self.radius
            
        self.create_oval(0, 0, self.width, self.height, fill=bg_color, outline=bg_color)
        self.create_oval(self.radius/2, self.radius/2, self.width-self.radius/2, self.height-self.radius/2, fill=bg_color, outline=bg_color)
        self.create_oval(knob_x - self.radius + 1, 1, knob_x + self.radius - 1, self.height - 1, fill=self.knob_color, outline=bg_color)

    def set_state(self, state):
        self.is_on = state
        self.draw_switch()

# --- Question Generators ---
def generate_math():
    """Generates a random math problem."""
    a = random.randint(10, 50)
    b = random.randint(10, 50)
    op = random.choice(["+", "-", "*"])
    if op == '+':
        expr = f"{a} + {b}"
        ans = str(a + b)
    elif op == '-':
        expr = f"{a} - {b}"
        ans = str(a - b)
    else:  # '*'
        expr = f"{a} * {b}"
        ans = str(a * b)
    return expr, ans

def generate_gk_or_coding(bank):
    """Generates a question from a given bank, including options.

    Important: do NOT mutate the original bank (we copy the options).
    """
    if not bank:
        return "No questions available.", "NA", []
    q = random.choice(bank)
    question = q.get("question", "N/A")
    # ensure answer is a string
    answer = str(q.get("answer", "N/A"))
    # copy options so we don't modify the bank
    raw_options = q.get("options", []) or []
    options = [str(opt) for opt in raw_options]
    if answer not in options:
        options.append(answer)
    random.shuffle(options)
    return question, answer, options

# --- Main Application ---
class AlarmApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Smart Alarm")
        self.root.geometry("800x600")
        self.root.configure(bg="#f0f2f5") # Light gray background
        # Keep UI the same: create a style object (don't attach to root)
        style = ttk.Style(self.root)
        style.theme_use('alt')

        # Variables
        self.alarms = [] # A list to hold alarm data (dictionaries)
        self.alarm_threads = {}

        self.setup_ui()
        self.load_sample_alarms()

    def setup_ui(self):
        # Header
        header_frame = tk.Frame(self.root, bg="white", padx=20, pady=15)
        header_frame.pack(fill="x", side="top")
        tk.Label(header_frame, text="Smart Alarm", font=("Segoe UI", 18, "bold"), bg="white", fg="#4a4a4a").pack(side="left")
        
        # Add Alarm Button
        add_btn = tk.Button(header_frame, text="+ Add Alarm", font=("Segoe UI", 12, "bold"), bg="#1a73e8", fg="white", bd=0, relief="flat", padx=15, pady=8, command=self.open_add_alarm)
        add_btn.pack(side="right")
        add_btn.bind("<Enter>", lambda e: add_btn.configure(bg="#155cb8"))
        add_btn.bind("<Leave>", lambda e: add_btn.configure(bg="#1a73e8"))

        # Your Alarms label
        tk.Label(self.root, text="Your Alarms", font=("Segoe UI", 14, "bold"), bg="#f0f2f5", fg="#4a4a4a").pack(anchor="w", padx=20, pady=(20, 10))

        # Alarms List Frame
        self.alarms_frame = tk.Frame(self.root, bg="#f0f2f5")
        self.alarms_frame.pack(fill="both", expand=True, padx=20, pady=(0, 20))
        self.render_alarms()

    def load_sample_alarms(self):
        """Loads some sample alarms for demonstration."""
        self.alarms = [
            {"time": "07:00", "label": "Morning Exercise", "challenge": "Math", "ringtone": "Classic Bell", "enabled": True},
            {"time": "12:30", "label": "Lunch Break", "challenge": "General Knowledge", "ringtone": "Digital Beep", "enabled": True},
            {"time": "22:00", "label": "Study Time", "challenge": "Coding", "ringtone": "Morning Birds", "enabled": False}
        ]
        self.render_alarms()
        self.schedule_alarms()

    def render_alarms(self):
        """Renders the list of alarms on the main screen."""
        for widget in self.alarms_frame.winfo_children():
            widget.destroy()

        for idx, alarm in enumerate(self.alarms):
            self.create_alarm_card(self.alarms_frame, idx, alarm)

    def create_alarm_card(self, parent, idx, alarm):
        """Creates a single alarm card UI element."""
        card_frame = tk.Frame(parent, bg="white", bd=1, relief="solid", padx=15, pady=10)
        card_frame.pack(fill="x", pady=8, padx=5)
        
        # Main content frame
        content_frame = tk.Frame(card_frame, bg="white")
        content_frame.pack(fill="x", side="left", expand=True)

        # Time and Bell Icon
        time_frame = tk.Frame(content_frame, bg="white")
        time_frame.pack(anchor="w")
        tk.Label(time_frame, text="🔔", font=("Arial", 16), bg="white", fg="#4a4a4a").pack(side="left", padx=(0, 5))
        tk.Label(time_frame, text=alarm['time'], font=("Arial", 24, "bold"), bg="white", fg="#4a4a4a").pack(side="left")

        # Challenge Type
        challenge_frame = tk.Frame(content_frame, bg="white")
        challenge_frame.pack(anchor="w", pady=(5, 0))
        tk.Label(challenge_frame, text=alarm['challenge'], font=("Arial", 10, "bold"), bg="#e6e6e6", fg="#4a4a4a", padx=5, pady=2, relief="flat", bd=0).pack(side="left")

        # Alarm Label
        tk.Label(content_frame, text=alarm['label'], font=("Arial", 12), bg="white", fg="#7a7a7a").pack(anchor="w", pady=(5, 0))
        
        # Action buttons
        actions_frame = tk.Frame(card_frame, bg="white")
        actions_frame.pack(side="right")
        
        edit_btn = tk.Button(actions_frame, text="✎", font=("Arial", 16), bg="white", fg="#7a7a7a", bd=0, relief="flat", command=lambda i=idx: self.open_add_alarm(i))
        edit_btn.pack(side="left", padx=5)
        
        delete_btn = tk.Button(actions_frame, text="🗑", font=("Arial", 16), bg="white", fg="#7a7a7a", bd=0, relief="flat", command=lambda i=idx: self.delete_alarm(i))
        delete_btn.pack(side="left", padx=5)
        
        # Toggle Switch
        def on_toggle(is_on):
            self.alarms[idx]['enabled'] = is_on
            self.schedule_alarms()

        switch = ToggleSwitch(actions_frame, command=on_toggle)
        switch.set_state(alarm['enabled'])
        switch.pack(side="right", padx=10)
        
    def open_add_alarm(self, idx=None):
        """Opens the modal to add or edit an alarm."""
        EditAlarmWindow(self.root, self, idx)

    def save_alarm(self, idx, time, label, challenge, ringtone):
        """Saves or updates an alarm in the list."""
        # Convert time string with AM/PM to 24-hour format
        try:
            dt_obj = datetime.strptime(time, "%I:%M %p")
            time_24hr = dt_obj.strftime("%H:%M")
        except ValueError:
            time_24hr = time # Fallback for initial data
            
        if idx is not None:
            self.alarms[idx] = {"time": time_24hr, "label": label, "challenge": challenge, "ringtone": ringtone, "enabled": self.alarms[idx]['enabled']}
        else:
            self.alarms.append({"time": time_24hr, "label": label, "challenge": challenge, "ringtone": ringtone, "enabled": True})
        self.render_alarms()
        self.schedule_alarms()
        
    def delete_alarm(self, idx):
        if messagebox.askyesno("Delete Alarm", "Are you sure you want to delete this alarm?"):
            del self.alarms[idx]
            self.render_alarms()
            self.schedule_alarms()

    def toggle_alarm(self, idx):
        self.alarms[idx]['enabled'] = not self.alarms[idx]['enabled']
        self.schedule_alarms()
        
    def schedule_alarms(self):
        # Cancel all existing threads
        for thread in list(self.alarm_threads.values()):
            if thread and thread.is_alive():
                # For this simple demo, we just let them finish; a real app would use a stop flag.
                pass
        self.alarm_threads = {}

        for idx, alarm in enumerate(self.alarms):
            if alarm['enabled']:
                time_str = alarm['time']
                try:
                    now = datetime.now()
                    alarm_time = datetime.strptime(time_str, "%H:%M").replace(year=now.year, month=now.month, day=now.day)
                    if alarm_time <= now:
                        # If the alarm time is in the past, set it for the next day
                        alarm_time += timedelta(days=1)
                    
                    delay = (alarm_time - now).total_seconds()
                    
                    # For demo purposes, we can use a short delay to test it
                    # delay = 5
                    
                    thread = threading.Thread(target=self.alarm_countdown, args=(delay, alarm), daemon=True)
                    thread.start()
                    self.alarm_threads[idx] = thread
                except ValueError:
                    messagebox.showerror("Error", f"Invalid time format for alarm {alarm['time']}")
    
    def alarm_countdown(self, delay, alarm_data):
        time.sleep(delay)
        if not self.root.winfo_exists():
            return
        
        # This will show the alarm and handle the challenge.
        AlarmChallengeWindow(self.root, self, alarm_data)

class EditAlarmWindow(tk.Toplevel):
    def __init__(self, parent, app, idx=None):
        super().__init__(parent)
        self.parent = parent
        self.app = app
        self.idx = idx
        self.title("Edit Alarm" if idx is not None else "Add Alarm")
        self.geometry("600x600")
        self.configure(bg="#f0f2f5")
        
        # Make the window non-resizable
        self.resizable(False, False)
        
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Variables
        alarm_data = app.alarms[idx] if idx is not None else {}
        time_str = alarm_data.get("time", "07:00")
        try:
            dt_obj = datetime.strptime(time_str, "%H:%M")
            hour_12hr = dt_obj.strftime("%I")
            minute = dt_obj.strftime("%M")
            ampm = dt_obj.strftime("%p")
        except ValueError:
            # Fallback for invalid time string
            hour_12hr = "07"
            minute = "00"
            ampm = "AM"
        
        self.alarm_label_var = tk.StringVar(value=alarm_data.get("label", "New Alarm"))
        self.challenge_type_var = tk.StringVar(value=alarm_data.get("challenge", "Math"))
        self.ringtone_var = tk.StringVar(value=alarm_data.get("ringtone", "Classic Bell"))
        self.hour_var = tk.StringVar(value=hour_12hr)
        self.minute_var = tk.StringVar(value=minute)
        self.ampm_var = tk.StringVar(value=ampm)
        
        self.setup_ui()
        
    def setup_ui(self):
        # Main container with padding and background
        main_frame = tk.Frame(self, bg="white", padx=25, pady=25)
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Title at the top of the main container
        tk.Label(main_frame, text="Edit Alarm", font=("Arial", 16, "bold"), bg="white", fg="#4a4a4a").pack(anchor="w", pady=(0, 10))
        
        # Create a Canvas and Scrollbar for the scrollable content
        canvas = tk.Canvas(main_frame, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(main_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = tk.Frame(canvas, bg="white")
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # Populate the scrollable frame with all the form elements
        
        # Alarm Time
        tk.Label(scrollable_frame, text="Alarm Time", font=("Arial", 12), bg="white", fg="#4a4a4a").pack(anchor="w", pady=(0, 5))
        
        time_frame = tk.Frame(scrollable_frame, bg="white")
        time_frame.pack(fill="x", pady=(0, 15))
        
        hours = [f"{h:02d}" for h in range(1, 13)]
        minutes = [f"{m:02d}" for m in range(0, 60)]
        ampm = ["AM", "PM"]
        
        ttk.Combobox(time_frame, textvariable=self.hour_var, values=hours, font=("Arial", 12), width=5, state="readonly").pack(side="left", padx=(0, 5))
        tk.Label(time_frame, text=":", font=("Arial", 12), bg="white").pack(side="left")
        ttk.Combobox(time_frame, textvariable=self.minute_var, values=minutes, font=("Arial", 12), width=5, state="readonly").pack(side="left", padx=(5, 5))
        ttk.Combobox(time_frame, textvariable=self.ampm_var, values=ampm, font=("Arial", 12), width=5, state="readonly").pack(side="left")
        
        # Alarm Label
        tk.Label(scrollable_frame, text="Alarm Label", font=("Arial", 12), bg="white", fg="#4a4a4a").pack(anchor="w", pady=(0, 5))
        ttk.Entry(scrollable_frame, textvariable=self.alarm_label_var, font=("Arial", 12)).pack(fill="x", pady=(0, 15))
        
        # Question Type
        tk.Label(scrollable_frame, text="Question Type", font=("Arial", 12), bg="white", fg="#4a4a4a").pack(anchor="w", pady=(0, 5))
        for text, desc, value in [("Mathematics", "Arithmetic & algebra problems", "Math"), ("General Knowledge", "UPSC, SSC & govt exam questions", "General Knowledge"), ("Coding", "Basic programming questions", "Coding")]:
            frame = tk.Frame(scrollable_frame, bg="#f5f5f5", bd=1, relief="solid", padx=15, pady=10)
            frame.pack(fill="x", pady=5)
            tk.Radiobutton(frame, text=text, variable=self.challenge_type_var, value=value, font=("Arial", 12, "bold"), bg="#f5f5f5").pack(anchor="w")
            tk.Label(frame, text=desc, font=("Arial", 10), bg="#f5f5f5", fg="#7a7a7a").pack(anchor="w")

        # Ringtone Selection
        tk.Label(scrollable_frame, text="Choose Ringtone", font=("Arial", 12), bg="white", fg="#4a4a4a").pack(anchor="w", pady=(15, 5))
        ringtones = list(RINGTONES.keys()) + ["Custom"]
        for ringtone in ringtones:
            if ringtone == "Custom":
                upload_btn = tk.Button(scrollable_frame, text="Upload Custom Ringtone", command=self.upload_ringtone, font=("Arial", 10), bg="white", fg="#1a73e8", bd=0)
                upload_btn.pack(pady=(10, 5))
            else:
                radio_btn = tk.Radiobutton(scrollable_frame, text=ringtone, variable=self.ringtone_var, value=ringtone, font=("Arial", 12), bg="white", fg="#4a4a4a")
                radio_btn.pack(anchor="w", pady=2)
            
        # Action Buttons (Fixed at the bottom, outside the scrollable area)
        button_frame = tk.Frame(self, bg="white", padx=25, pady=10)
        button_frame.pack(side="bottom", fill="x")
        
        cancel_btn = tk.Button(button_frame, text="Cancel", command=self.on_close, font=("Arial", 12), bg="white", fg="#7a7a7a", relief="flat", padx=15, pady=8)
        cancel_btn.pack(side="left", padx=(0, 10))
        
        save_btn_text = "Update Alarm" if self.idx is not None else "Save Alarm"
        save_btn = tk.Button(button_frame, text=save_btn_text, command=self.save_alarm, font=("Arial", 12, "bold"), bg="#1a73e8", fg="white", relief="flat", padx=15, pady=8)
        save_btn.pack(side="right")

    def upload_ringtone(self):
        """Placeholder for ringtone upload functionality."""
        filename = filedialog.askopenfilename(title="Select a Ringtone File", filetypes=(("Audio Files", "*.wav"), ("All files", "*.*")))

        if filename:
            self.ringtone_var.set(os.path.basename(filename))
            messagebox.showinfo("Ringtone Uploaded", f"Using custom ringtone: {os.path.basename(filename)}")
            
    def save_alarm(self):
        hour = self.hour_var.get()
        minute = self.minute_var.get()
        ampm = self.ampm_var.get()
        
        # Correctly format time from 12-hour to 24-hour
        try:
            dt_obj = datetime.strptime(f"{hour}:{minute} {ampm}", "%I:%M %p")
            time_str = dt_obj.strftime("%H:%M")
        except ValueError:
            messagebox.showerror("Error", "Invalid time format selected.")
            return

        label = self.alarm_label_var.get()
        challenge = self.challenge_type_var.get()
        ringtone = self.ringtone_var.get()
        self.app.save_alarm(self.idx, time_str, label, challenge, ringtone)
        self.destroy()

    def on_close(self):
        self.destroy()

class CustomMessageBox(tk.Toplevel):
    def __init__(self, parent, title, message, success_callback=None):
        super().__init__(parent)
        self.title(title)
        self.message = message
        self.success_callback = success_callback
        self.configure(bg="white", padx=20, pady=20)
        self.resizable(False, False)
        self.grab_set()
        self.transient(parent)
        
        # Center the window
        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_width = parent.winfo_width()
        parent_height = parent.winfo_height()
        
        self.update_idletasks()
        self_width = self.winfo_width()
        self_height = self.winfo_height()
        
        x = parent_x + (parent_width // 2) - (self_width // 2)
        y = parent_y + (parent_height // 2) - (self_height // 2)
        self.geometry(f"+{x}+{y}")
        
        tk.Label(self, text=self.message, font=("Arial", 12), bg="white", wraplength=300).pack(pady=10)
        
        ok_btn = tk.Button(self, text="OK", command=self.on_ok, font=("Arial", 10, "bold"), bg="#1a73e8", fg="white", relief="flat", padx=15, pady=5)
        ok_btn.pack(pady=10)
        
    def on_ok(self):
        self.destroy()
        if self.success_callback:
            self.success_callback()

class AlarmChallengeWindow(tk.Toplevel):
    def __init__(self, parent, app, alarm_data):
        super().__init__(parent)
        self.parent = parent
        self.app = app
        self.alarm_data = alarm_data
        self.challenge_type = self.alarm_data.get("challenge", "Math")
        
        self.title("ALARM! 🔔")
        self.geometry("800x600")
        self.configure(bg="#f0f2f5")
        
        self.attributes("-topmost", True)
        self.grab_set()
        
        # Variables for sound control
        self.sound_thread = None
        self.stop_event = threading.Event()
        
        # Disable close button
        self.protocol("WM_DELETE_WINDOW", lambda: None)
        
        self.setup_ui()

    def normalize(self, s):
        """Normalize answer text for tolerant comparison."""
        s = str(s).strip().lower()
        s = re.sub(r'^[\da-z]+\s*[\)\.\-:\s]+\s*', '', s)  # remove enumerators
        s = re.sub(r'[^\w\s]', '', s)  # remove punctuation
        s = re.sub(r'\s+', ' ', s).strip()
        return s

    def _play_ringtone_loop(self, filepath, stop_event):
        """Plays the ringtone in a loop until the stop event is set."""
        while not stop_event.is_set():
            play_sound(filepath)
            time.sleep(1) # Small delay to prevent busy looping if play_sound finishes quickly

    def play_ringtone(self):
        """Starts a background thread to play the selected ringtone."""
        ringtone_name = self.alarm_data.get("ringtone")
        filepath = RINGTONES.get(ringtone_name)
        
        if not filepath:
            print(f"No ringtone file defined for '{ringtone_name}'")
            return

        filepath = os.path.join(BASE_DIR, filepath)
        
        # Make sure the file exists before starting the thread
        if not os.path.exists(filepath):
            messagebox.showwarning("Ringtone Not Found", f"The ringtone file '{os.path.basename(filepath)}' could not be found.")
            return

        self.sound_thread = threading.Thread(target=self._play_ringtone_loop, args=(filepath, self.stop_event), daemon=True)
        self.sound_thread.start()

    def stop_ringtone(self):
        """Stops the ringtone playback."""
        self.stop_event.set()
        stop_sound()

    def setup_ui(self):
        # Start playing the ringtone when the alarm window opens
        self.play_ringtone()
        
        container = tk.Frame(self, bg="white", padx=40, pady=40)
        container.pack(fill="both", expand=True, padx=50, pady=50)
        
        tk.Label(container, text="Solve to Stop Alarm", font=("Arial", 18, "bold"), bg="white", fg="#4a4a4a").pack(pady=(0, 20))
        
        # Generate question & answer
        if self.challenge_type == "Math":
            q_text, self.correct_answer = generate_math()
        else:
            bank = GK_BANK if self.challenge_type == "General Knowledge" else CODING_BANK
            q_text, self.correct_answer, _ = generate_gk_or_coding(bank)  # ignore options

        # Display question
        tk.Label(container, text=q_text, font=("Arial", 16), bg="white", wraplength=500).pack(pady=(10, 20))
        
        # Input field for all question types
        self.answer_var = tk.StringVar(master=self, value="")
        ttk.Entry(container, textvariable=self.answer_var, font=("Arial", 14)).pack(fill="x", padx=50, pady=10)
        
        # Submit button
        submit_btn = tk.Button(container, text="Submit Answer", command=self.check_answer, font=("Arial", 12, "bold"), bg="#1a73e8", fg="white", relief="flat", padx=20, pady=10)
        submit_btn.pack(pady=20)
        
    def check_answer(self):
        ans = str(self.answer_var.get()).strip()
        if not ans:
            CustomMessageBox(self, "No Answer", "Please type an answer.")
            return

        is_correct = False
        # Case-insensitive compare
        if self.normalize(ans) == self.normalize(self.correct_answer):
            is_correct = True
        else:
            # Numeric compare (in case of math problems)
            try:
                if float(ans) == float(self.correct_answer):
                    is_correct = True
            except (ValueError, TypeError):
                pass

        if is_correct:
            self.stop_ringtone()
            CustomMessageBox(self, "Correct!", "Good job! Alarm stopped.", success_callback=self.destroy)
        else:
            CustomMessageBox(self, "Wrong!", f"Wrong answer!\nYour answer: {ans}\nExpected: {self.correct_answer}")


if __name__ == "__main__":
    root = tk.Tk()
    app = AlarmApp(root)
    root.mainloop()
