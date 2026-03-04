import pyautogui
import json
import time
import os
import pandas as pd
import pyperclip
import sys
import tkinter as tk
from tkinter import messagebox
from pynput import keyboard

# Configuration
CONFIG_FILE = "coords.json"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(SCRIPT_DIR, "Returns.csv") 
RESULT_FILE = os.path.join(SCRIPT_DIR, "Result.txt")

MARK_KEY = keyboard.Key.f8  
STOP_KEY = keyboard.Key.esc  

# Global flag for emergency stop and stats
stop_flag = False
returns_completed = 0
start_time = 0

points_to_save = [
    "Sale Order", 
    "Organization", 
    "Return Invoice Field", 
    "Copy Target Area", 
    "Action Button"
]

recorded_coords = {}
current_index = 0

def on_press(key):
    global current_index, recorded_coords, stop_flag
    
    if key == STOP_KEY:
        print("\n🛑 EMERGENCY STOP DETECTED! Exiting...")
        stop_flag = True
        return False 

    if key == MARK_KEY:
        point_name = points_to_save[current_index]
        x, y = pyautogui.position()
        recorded_coords[point_name] = (x, y)
        print(f"✅ Captured {point_name} at ({x}, {y})")
        current_index += 1
        if current_index < len(points_to_save):
            print(f"👉 NEXT STEP: Hover over [{points_to_save[current_index]}] and press F8")
        else:
            print("\n🎉 All coordinates saved successfully!")
            return False 

def show_summary_popup(count, elapsed_time):
    """Displays a graphical popup with the results."""
    root = tk.Tk()
    root.withdraw()  # Hide the main tkinter window
    
    minutes = int(elapsed_time // 60)
    seconds = int(elapsed_time % 60)
    
    summary_msg = (
        f"📊 WORK SUMMARY 📊\n\n"
        f"✅ Returns Completed: {count}\n"
        f"⏱️ Total Time: {minutes}m {seconds}s\n\n"
        f"Great job! 🚀"
    )
    
    messagebox.showinfo("Process Finished", summary_msg)
    root.destroy()

def capture_mode():
    global current_index
    current_index = 0
    print("\n" + "="*40)
    print("🎯  COORDINATE SETUP MODE  🎯")
    print("="*40)
    print(f"👉 FIRST STEP: Hover over [{points_to_save[0]}] and press F8")
    
    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()
    
    if not stop_flag and len(recorded_coords) == len(points_to_save):
        with open(CONFIG_FILE, "w") as f:
            json.dump(recorded_coords, f)
    else:
        sys.exit()

def clear_field(coord):
    if stop_flag: return
    pyautogui.click(coord, clicks=3, interval=0.1)
    time.sleep(0.3) 
    pyautogui.press('delete')
    pyautogui.press('backspace')
    time.sleep(0.1)

def save_to_result_file(order_number):
    file_exists = os.path.exists(RESULT_FILE)
    with open(RESULT_FILE, "a", encoding="utf-8") as f:
        if not file_exists:
            f.write("Done\n")
        f.write(f"{order_number}\n")

def run_workflow(coords, organization, return_number):
    global returns_completed
    if stop_flag: return
    
    pyautogui.PAUSE = 0.5 
    
    # Automation Steps
    pyautogui.click(coords["Sale Order"])
    pyautogui.press('enter')

    clear_field(coords["Organization"])
    if stop_flag: return
    pyautogui.write(str(organization), interval=0.1)

    pyautogui.press('tab', presses=2)
    pyautogui.write("IMMEDIATE")
    pyautogui.press('tab')
    pyautogui.write("RETURN")
    pyautogui.press('tab')

    clear_field(coords["Return Invoice Field"])
    if stop_flag: return
    pyautogui.write(str(return_number))
    pyautogui.press('tab')

    pyautogui.press('space')
    pyautogui.press('tab')
    pyautogui.write("14")
    pyautogui.press('tab', presses=11)
    pyautogui.write("Wrong Printing")
    time.sleep(0.5)

    pyautogui.keyDown('alt')
    pyautogui.press('b')
    pyautogui.press('n')
    pyautogui.keyUp('alt')
    time.sleep(0.5)

    pyautogui.press('enter')
    time.sleep(0.5)

    pyautogui.hotkey('ctrl', 's')
    time.sleep(2.5) 

    pyautogui.click(coords["Copy Target Area"], clicks=2, interval=0.1)
    time.sleep(0.5) 
    pyautogui.hotkey('ctrl', 'c')
    time.sleep(0.5) 
    
    copied_text = pyperclip.paste().strip()
    if copied_text:
        save_to_result_file(copied_text)
        returns_completed += 1  # Increment counter
        print(f"✅ Saved Result: {copied_text}")

    if stop_flag: return
    pyautogui.click(coords["Action Button"])
    time.sleep(0.5)
    pyautogui.press('enter', presses=2, interval=0.3)
    time.sleep(0.5)

    pyautogui.hotkey('alt', 'f4')
    time.sleep(1.0)

# --- Main Execution ---
if __name__ == "__main__":
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            temp_coords = json.load(f)
        if "Action Button" not in temp_coords:
            os.remove(CONFIG_FILE)

    if not os.path.exists(CONFIG_FILE):
        capture_mode()
    
    with open(CONFIG_FILE, "r") as f:
        coords = json.load(f)

    if not os.path.exists(CSV_PATH):
        print(f"❌ Error: {CSV_PATH} not found.")
    else:
        df = pd.read_csv(CSV_PATH)
        tasks = df[['Child Code', 'Cons Billing Number']].drop_duplicates()

        print(f"📋 Found {len(tasks)} unique records.")
        print("Starting in 5 seconds...")
        time.sleep(5)

        start_time = time.time()  # Start the clock
        emergency_listener = keyboard.Listener(on_press=on_press)
        emergency_listener.start()

        for index, row in tasks.iterrows():
            if stop_flag: break
            run_workflow(coords, row['Child Code'], row['Cons Billing Number'])
            
        emergency_listener.stop()
        
        # Calculate total time
        end_time = time.time()
        total_duration = end_time - start_time
        
        # Show final popup
        show_summary_popup(returns_completed, total_duration)
        print("\n✨ Script finished.")