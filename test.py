from playwright.sync_api import sync_playwright
import os
import time

# Folder where your session (cookies/login) will be saved
PROFILE_DIR = os.path.expanduser("~/linkedin_session")

def create_session():
    # Ensure the directory exists
    if not os.path.exists(PROFILE_DIR):
        os.makedirs(PROFILE_DIR)

    with sync_playwright() as p:
        print(f"Opening browser. Saving data to: {PROFILE_DIR}")
        
        # launch_persistent_context returns a Context object
        context = p.chromium.launch_persistent_context(
            PROFILE_DIR, 
            headless=False,  # Headed mode so you can see the login screen
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
        )
        
        page = context.new_page()
        page.goto("https://www.linkedin.com/login")
        
        print("\n" + "!"*40)
        print("INSTRUCTIONS:")
        print("1. Log in to LinkedIn in the browser window.")
        print("2. Solve any CAPTCHAs.")
        print("3. Once you see your feed, MANUALLY CLOSE the browser window.")
        print("!"*40 + "\n")
        
        # This loop keeps the Python script running until the browser window is closed
        while True:
            try:
                # If we can get the title, the page is still open
                page.title()
                time.sleep(1) 
            except:
                # If page.title() fails, the browser was closed
                print("Detected browser closure. Session saved successfully!")
                break

if __name__ == "__main__":
    create_session()