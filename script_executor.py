import pyautogui
import time
import json
import os

def execute_actions(actions, cancel_callback=None):
    for action in actions:
        if cancel_callback and cancel_callback():
            break
        if action.get("type") == "locate":
            image = action["image"]
            confidence = action.get("confidence", 0.9)
            button = action.get("button", "left")
            offset = action.get("offset", {"x": 0, "y": 0})
            location = pyautogui.locateCenterOnScreen(image, confidence=confidence)
            if location:
                x = location[0] + offset.get("x", 0)
                y = location[1] + offset.get("y", 0)
                if action["action"] == "click":
                    pyautogui.click(x, y, button=button, interval=0.5)
                elif action["action"] == "moveTo":
                    pyautogui.moveTo(x, y)
        elif action.get("type") == "moveTo":
            pyautogui.moveTo(action["x"], action["y"], duration=action.get("duration", 0))
        elif action.get("type") == "click":
            pyautogui.click(button=action.get("button", "left"))
        elif action.get("type") == "write":
            pyautogui.write(action["text"], interval=action.get("interval", 0.05))
        elif action.get("type") == "hotkey":
            pyautogui.hotkey(*action["keys"])
        elif action.get("type") == "wait":
            for _ in range(int(action["seconds"]*10)):
                if cancel_callback and cancel_callback():
                    break
                time.sleep(0.1)
        elif action.get("type") == "loop":
            repeat = action.get("repeat", 1)
            for _ in range(repeat):
                if cancel_callback and cancel_callback():
                    break
                execute_actions(action["actions"], cancel_callback)

def execute_script(script_json):
    actions = script_json.get("actions", [])
    execute_actions(actions)

def execute_script_with_cancel(script_json, cancel_callback):
    actions = script_json.get("actions", [])
    execute_actions(actions, cancel_callback)

if __name__ == "__main__":
    # Exemplo de uso: python script_executor.py modelo_script.json
    import sys
    if len(sys.argv) > 1:
        with open(sys.argv[1], "r", encoding="utf-8") as f:
            script_json = json.load(f)
        execute_script(script_json)
    else:
        print("Passe o caminho do arquivo JSON como argumento.")
