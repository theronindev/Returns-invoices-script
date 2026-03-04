import pyautogui
import json
import time
import os
import pandas as pd
import pyperclip
import sys
from pynput import keyboard

# Configuration
CONFIG_FILE = "coords.json"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CSV_PATH = os.path.join(SCRIPT_DIR, "Returns.csv") 
RESULT_FILE = os.path.join(SCRIPT_DIR, "Result.txt")

MARK_KEY = keyboard.Key.f8  
STOP_KEY = keyboard.Key.esc  

# Global flag for emergency stop
stop_flag = False

# The order of points the script will ask you to save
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
            # Tell the user what the NEXT step is
            print(f"👉 NEXT STEP: Hover over [{points_to_save[current_index]}] and press F8")
        else:
            print("\n🎉 All coordinates saved successfully!")
            return False 

def capture_mode():
    global current_index
    current_index = 0
    print("\n" + "="*40)
    print("🎯  COORDINATE SETUP MODE  🎯")
    print("="*40)
    print(f"Instructions:")
    print(f"1. Open your software window.")
    print(f"2. Follow the prompts below.")
    print(f"3. Hover your mouse over the target and press {MARK_KEY}")
    print(f"4. Press {STOP_KEY} to cancel at any time.")
    print("-" * 40)
    
    # Prompt for the very first step
    print(f"👉 FIRST STEP: Hover over [{points_to_save[0]}] and press F8")
    
    with keyboard.Listener(on_press=on_press) as listener:
        listener.join()
    
    if not stop_flag and len(recorded_coords) == len(points_to_save):
        with open(CONFIG_FILE, "w") as f:
            json.dump(recorded_coords, f)
        print(f"💾 Coordinates saved to {CONFIG_FILE}\n")
    else:
        print("\n❌ Setup incomplete. Script will exit.")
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
    if stop_flag: return
    pyautogui.PAUSE = 0.5 
    
    # 1. Click Sale Order
    pyautogui.click(coords["Sale Order"])
    pyautogui.press('enter')

    # 2. Organization: Clear and Write
    clear_field(coords["Organization"])
    if stop_flag: return
    pyautogui.write(str(organization), interval=0.1)

    # 3. Double Tab
    pyautogui.press('tab', presses=2)

    # 4. Fixed Fields
    pyautogui.write("IMMEDIATE")
    pyautogui.press('tab')
    pyautogui.write("RETURN")
    pyautogui.press('tab')

    # 5. Return Invoice: Clear and Write
    clear_field(coords["Return Invoice Field"])
    if stop_flag: return
    pyautogui.write(str(return_number))
    pyautogui.press('tab')

    # 6. Space then Tab
    pyautogui.press('space')
    pyautogui.press('tab')

    # 7. Reason (14) then 11 Tabs
    pyautogui.write("14")
    pyautogui.press('tab', presses=11)

    # 8. Note: Wrong Printing
    pyautogui.write("Wrong Printing")
    time.sleep(0.5)

    # 9. ALT + B + N
    if stop_flag: return
    pyautogui.keyDown('alt')
    pyautogui.press('b')
    pyautogui.press('n')
    pyautogui.keyUp('alt')
    time.sleep(0.5)

    # 10. Press Enter
    pyautogui.press('enter')
    time.sleep(0.5)

    # 11. Save (CTRL + S)
    pyautogui.hotkey('ctrl', 's')
    time.sleep(2.5) 

    # 12. Double Click and Copy result
    if stop_flag: return
    pyautogui.click(coords["Copy Target Area"], clicks=2, interval=0.1)
    time.sleep(0.5) 
    pyautogui.hotkey('ctrl', 'c')
    time.sleep(0.5) 
    
    # 13. Get from clipboard and save
    copied_text = pyperclip.paste().strip()
    if copied_text:
        save_to_result_file(copied_text)
        print(f"✅ Saved Result: {copied_text}")

    # 14. Action Button and Enter twice
    if stop_flag: return
    pyautogui.click(coords["Action Button"])
    time.sleep(0.5)
    pyautogui.press('enter')
    time.sleep(0.3)
    pyautogui.press('enter')
    time.sleep(0.5)

    # 15. Close Window (ALT + F4)
    if stop_flag: return
    pyautogui.hotkey('alt', 'f4')
    print(f"🚪 Window closed. Processing next...")
    time.sleep(1.0)

# --- Main Execution ---
if __name__ == "__main__":
    # Check if we need to re-run setup
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            temp_coords = json.load(f)
        if "Action Button" not in temp_coords:
            print("⚠️ Update detected: Need to capture 'Action Button'.")
            os.remove(CONFIG_FILE)

    if not os.path.exists(CONFIG_FILE):
        capture_mode()
    
    with open(CONFIG_FILE, "r") as f:
        coords = json.load(f)

    if not os.path.exists(CSV_PATH):
        print(f"❌ Error: {CSV_PATH} not found in the script folder.")
    else:
        # Read the CSV
        df = pd.read_csv(CSV_PATH)
        tasks = df[['Child Code', 'Cons Billing Number']].drop_duplicates()

        print(f"📋 Found {len(tasks)} unique records.")
        print(f"🚀 HOLD '{STOP_KEY}' to STOP at any time.")
        print("Starting in 5 seconds... SWITCH TO YOUR APP!")
        time.sleep(5)

        emergency_listener = keyboard.Listener(on_press=on_press)
        emergency_listener.start()

        for index, row in tasks.iterrows():
            if stop_flag: break
            org_val = row['Child Code']
            inv_val = row['Cons Billing Number']
            print(f"🔄 Row {index + 1}/{len(tasks)} | Inv: {inv_val}")
            run_workflow(coords, org_val, inv_val)
            
        emergency_listener.stop()
        print("\n✨ Process finished.")