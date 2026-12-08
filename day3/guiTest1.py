import pyautogui
import pyperclip
import time

print(pyautogui.size())


pyautogui.hotkey('command', 'space')
time.sleep(2)

pyautogui.write('notepad++', interval=0.1)
pyautogui.press('enter')
time.sleep(2)


pyautogui.hotkey('ctrl', 'n')
time.sleep(1)


pyperclip.copy('test!')





