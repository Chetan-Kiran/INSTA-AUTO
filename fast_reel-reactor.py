import time
from playwright.sync_api import sync_playwright

def fast_reel_reactor():
    print("Launching persistent Chrome browser session...")
    
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=r"C:\chrome_dev_profile",
            headless=False,
            channel="chrome"
        )
        
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://www.instagram.com/direct/inbox/", wait_until="domcontentloaded")
        time.sleep(3)

        # 1. Fetch unread conversations
        unread_chats = page.locator("div[role='button']").filter(has_text="·").all()
        if not unread_chats:
            unread_chats = page.locator("div[role='link']").all()

        print(f"Found {len(unread_chats)} unread conversation(s).")

        for chat_idx in range(len(unread_chats)):
            try:
                current_chats = page.locator("div[role='button']").filter(has_text="·").all()
                if not current_chats:
                    current_chats = page.locator("div[role='link']").all()

                if chat_idx >= len(current_chats):
                    break

                print(f"\n---> Opening Unread Chat Thread #{chat_idx + 1}...")
                current_chats[chat_idx].click()
                time.sleep(3)

                chat_pane = page.locator("div[role='main'], section").last
                
                # Deduplicate unique reel cards by Y-offset
                raw_cards = chat_pane.locator("div[role='none']:has(img), div[style*='--mwp-message-row-background']").all()
                unique_cards = []
                seen_y = set()

                for card in raw_cards:
                    box = card.bounding_box()
                    if box and box['height'] > 100:
                        rounded_y = round(box['y'] / 25) * 25
                        if rounded_y not in seen_y:
                            seen_y.add(rounded_y)
                            unique_cards.append(card)

                total_reels = len(unique_cards)
                print(f"Found {total_reels} unique Reel card(s).")

                if total_reels == 0:
                    continue

                max_process = min(total_reels, 5)

                # Target sequence: #1 -> #3 -> #2 -> Remaining
                jump_sequence = []
                if max_process >= 1: jump_sequence.append(0)  # Reel 1
                if max_process >= 3: jump_sequence.append(2)  # Reel 3
                if max_process >= 2: jump_sequence.append(1)  # Reel 2
                
                for i in range(max_process):
                    if i not in jump_sequence:
                        jump_sequence.append(i)

                reacted_count = 0

                for card_idx in jump_sequence:
                    card = unique_cards[card_idx]
                    display_num = card_idx + 1
                    
                    try:
                        # 2. Precise detection of active reaction pill badge (prevents false skips & toggling)
                        reaction_badge = card.locator("div[aria-label*='reacted'], div[role='button'] span:has-text('😮')")
                        if reaction_badge.count() > 0 and reaction_badge.first.is_visible():
                            print(f"  -> Reel #{display_num} already reacted to. Skipping.")
                            continue

                        # Scroll card into viewport center
                        card.evaluate("node => node.scrollIntoView({ behavior: 'smooth', block: 'center' })")
                        time.sleep(0.6)

                        # Hover directly over this specific card
                        card.hover()
                        time.sleep(0.5)

                        # Scope reaction trigger search STRICTLY inside this card or immediate sibling
                        react_btn = card.locator("div[aria-label^='React to message'], button[aria-label^='React to message'], svg[aria-label^='React to message']").first
                        
                        if not react_btn.is_visible():
                            # Sibling fallback locator
                            react_btn = chat_pane.locator("div[aria-label^='React to message']").first

                        if react_btn.is_visible():
                            react_btn.click(force=True)
                            time.sleep(0.6)

                            # Target floating popup bar
                            reaction_popup = chat_pane.locator("div[style*='transform']").filter(has_text="❤️").first
                            if not reaction_popup.is_visible():
                                reaction_popup = page.locator("div[style*='transform']").filter(has=page.locator("span, div")).last

                            box = reaction_popup.bounding_box()
                            if box:
                                # Click exact coordinate of slot 3 (😮)
                                target_x = box['x'] + (box['width'] * 0.42)
                                target_y = box['y'] + (box['height'] / 2)

                                page.mouse.click(target_x, target_y)
                                reacted_count += 1
                                print(f"  -> Reacted with 😮 to Reel #{display_num}")
                            else:
                                print(f"  -> Reaction popup missing for Reel #{display_num}")
                        else:
                            print(f"  -> React trigger not found for Reel #{display_num}")

                    except Exception as e:
                        print(f"  -> Error processing Reel #{display_num}: {e}")

                    time.sleep(0.6)

                print(f"Finished chat #{chat_idx + 1} with {reacted_count} reaction(s). Moving to next chat...")

            except Exception as e:
                print(f"Error handling chat thread #{chat_idx + 1}: {e}")

        print("\nAll unread chats completed.")
        context.close()

if __name__ == "__main__":
    fast_reel_reactor()