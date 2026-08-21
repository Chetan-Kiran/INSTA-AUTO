import os
import time
import cv2
import numpy as np
from PIL import Image
import pyautogui

pyautogui.FAILSAFE = True

CONFIDENCE = 0.25  # Slightly lowered for dark mode variations
MAX_REELS_PER_CHAT = 15


def load_template_gray(filename):
    path = os.path.abspath(filename)
    if not os.path.exists(path):
        print(f"[ERROR] Missing file: {path}")
        return None
    try:
        pil_img = Image.open(path).convert("L")
        return np.array(pil_img)
    except Exception as e:
        print(f"[ERROR] Failed loading {path}: {e}")
        return None


def locate_all_in_region(template_gray, region=None):
    screenshot = pyautogui.screenshot(region=region)
    screen_gray = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2GRAY)

    res = cv2.matchTemplate(screen_gray, template_gray, cv2.TM_CCOEFF_NORMED)
    loc = np.where(res >= CONFIDENCE)

    matches = []
    h, w = template_gray.shape
    offset_x = region[0] if region else 0
    offset_y = region[1] if region else 0

    for pt in zip(*loc[::-1]):
        matches.append((offset_x + pt[0] + w // 2, offset_y + pt[1] + h // 2))

    return matches


def process_unread_chats():
    print("Starting in 3 seconds... Bring Chrome to the FRONT!")
    time.sleep(3)

    unread_template = load_template_gray("unread_dot.png")
    if unread_template is None:
        return

    screen_w, screen_h = pyautogui.size()

    # Dynamic Region: Left 30% of screen, skipping only top 100px (browser bar)
    sidebar_region = (0, 100, int(screen_w * 0.30), screen_h - 150)

    print("Scanning sidebar for unread chats...")
    raw_matches = locate_all_in_region(unread_template, region=sidebar_region)

    unique_chats = []
    for x, y in raw_matches:
        if not any(abs(y - uy) < 35 for _, uy in unique_chats):
            unique_chats.append((x, y))

    if not unique_chats:
        print("No unread messages found in the sidebar.")
        return

    print(f"Found {len(unique_chats)} actual unread chat(s).")

    for idx, (dot_x, dot_y) in enumerate(unique_chats, start=1):
        print(f"\n--- Opening Chat {idx}/{len(unique_chats)} at ({dot_x}, {dot_y}) ---")

        # Click 120px to the left of the blue dot (directly onto the profile name)
        click_x = max(100, dot_x - 120)
        click_y = dot_y

        pyautogui.moveTo(click_x, click_y, duration=0.3)
        pyautogui.click()
        time.sleep(2.5)

        react_to_reels_in_chat(screen_w, screen_h, max_count=MAX_REELS_PER_CHAT)


def react_to_reels_in_chat(screen_w, screen_h, max_count=15):
    reel_template = load_template_gray("reel_icon.png")
    if reel_template is None:
        return

    chat_pane_region = (int(screen_w * 0.30), 120, int(screen_w * 0.70), screen_h - 220)

    reacted = 0
    processed_coords = set()

    for _ in range(5):
        reels = locate_all_in_region(reel_template, region=chat_pane_region)

        for reel_x, reel_y in reels:
            if reacted >= max_count:
                break

            coord_key = (round(reel_x, -1), round(reel_y, -1))
            if coord_key in processed_coords:
                continue

            pyautogui.moveTo(reel_x, reel_y, duration=0.25)
            pyautogui.doubleClick()

            processed_coords.add(coord_key)
            reacted += 1
            print(f"  -> Reacted to Reel #{reacted} at ({reel_x}, {reel_y})")
            time.sleep(1.2)

        if reacted >= max_count:
            break

        pyautogui.moveTo(int(screen_w * 0.6), int(screen_h * 0.5))
        pyautogui.scroll(300)
        time.sleep(1.5)

    print(f"Completed {reacted} Reel reaction(s) in this thread.")


if __name__ == "__main__":
    process_unread_chats()