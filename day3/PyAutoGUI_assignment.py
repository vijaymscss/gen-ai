
from datetime import date
import pyautogui
import pyperclip
import time
import re

GROWW_URL = "https://groww.in/share-market-today"


#Open brave

pyautogui.hotkey("command", "space")
time.sleep(2)

pyautogui.write("Brave Browser", interval=0.1)
pyautogui.press("enter")
time.sleep(2)



#Open grow

pyautogui.hotkey("command", "t")
time.sleep(1)

pyautogui.hotkey("command", "l")
pyautogui.write(GROWW_URL, interval=0.03)
pyautogui.press("enter")

time.sleep(3)


#Copy groww page

pyautogui.hotkey("command", "a")
time.sleep(1)

pyautogui.hotkey("command", "c")
time.sleep(2)

page_text = pyperclip.paste()


#Extract data

gainers_match = re.search(
    r"Top Gainers(.*?)(?=Top Losers)",
    page_text,
    re.IGNORECASE | re.DOTALL
)

losers_match = re.search(
    r"Top Losers(.*?)(?=Most Traded by Volume)",
    page_text,
    re.IGNORECASE | re.DOTALL
)

if not gainers_match or not losers_match:
    print("ERROR: Could not find both sections.")
    raise SystemExit

gainers_text = gainers_match.group(1)
losers_text = losers_match.group(1)



#parse data

def extract_stocks(section_text, category):

    stocks = []
    lines = [
        line.strip()
        for line in section_text.splitlines()
        if line.strip()
    ]

    previous_line = None

    for line in lines:

        # Match percentage format: (3.76%)
        match = re.fullmatch(
            r"\(\s*([+-]?\d+(?:\.\d+)?)%\s*\)",
            line
        )

        if match:

            if previous_line and previous_line.lower() != "see more":

                percentage = float(match.group(1))

                # Top losers should have negative values
                if category == "Losers":
                    percentage = -abs(percentage)
                else:
                    percentage = abs(percentage)

                stocks.append({
                    "category": category,
                    "name": previous_line,
                    "change": f"{percentage:.2f}%"
                })

            previous_line = None

        else:
            previous_line = line

    return stocks


gainers = extract_stocks(gainers_text, "Gainers")
losers = extract_stocks(losers_text, "Losers")

all_stocks = gainers + losers


#generate TSV data

rows = [
    ["Category", "Stock Name", "Change %"]
]

for stock in all_stocks:
    rows.append([
        stock["category"],
        stock["name"],
        stock["change"]
    ])

final_data = "\n".join(
    "\t".join(row)
    for row in rows
)

# Copy table to clipboard
pyperclip.copy(final_data)


#open tsv
with open("groww_stocks.tsv", "w", encoding="utf-8") as file:
    file.write(final_data)



#open gridcraft


pyautogui.hotkey("command", "space")
time.sleep(2)

pyautogui.write("GridCraft", interval=0.1)
pyautogui.press("enter")

time.sleep(3)


pyautogui.hotkey("command", "n")
time.sleep(1)


pyautogui.hotkey("command", "v")
time.sleep(1)

# Save grid
file_name = f"daily_report_{date.today().isoformat()}"
pyautogui.hotkey("command", "s")
time.sleep(1.5)
pyautogui.write(file_name, interval=0.05)
pyautogui.press("enter")
time.sleep(1)

# Take and save screenshot of GridCraft
screenshot_path = f"{file_name}.png"
pyautogui.screenshot(screenshot_path)
print(f"Screenshot saved to {screenshot_path}")