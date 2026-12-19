from typing import Optional

def _pyautogui():
    try:
        import pyautogui
        pyautogui.FAILSAFE = True
        return pyautogui
    except Exception:
        return None

def move_mouse(x: int, y: int) -> str:
    pg = _pyautogui()
    if not pg: return "pyautogui unavailable"
    pg.moveTo(x, y, duration=0.2)
    return "moved"

def click(x: int, y: int, button: str = "left") -> str:
    pg = _pyautogui()
    if not pg: return "pyautogui unavailable"
    pg.click(x, y, button=button)
    return "clicked"

def type_text(text: str) -> str:
    pg = _pyautogui()
    if not pg: return "pyautogui unavailable"
    pg.write(text, interval=0.02)
    return "typed"

def press(keys: str) -> str:
    pg = _pyautogui()
    if not pg: return "pyautogui unavailable"
    pg.hotkey(*keys.split("+"))
    return "pressed"

def scroll(amount: int) -> str:
    pg = _pyautogui()
    if not pg: return "pyautogui unavailable"
    pg.scroll(amount)
    return "scrolled"
