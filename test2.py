import os
import time
import random
from playwright.sync_api import sync_playwright

# Ensure this matches your confirmed path
PROFILE_DIR = "/Users/kumarshresth7/linkedin_session"

def scrape_linkedin_authenticated(target_url, iteration):
    if not os.path.exists(PROFILE_DIR):
        os.makedirs(PROFILE_DIR)

    with sync_playwright() as p:
        print(f"[{iteration}] 📂 Loading session...")
        
        context = p.chromium.launch_persistent_context(
            PROFILE_DIR,
            headless=False,
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            slow_mo=1000 # This slows down actions slightly
        )
        
        page = context.pages[0]

        try:
            # 1. Go to Feed first (Human behavior)
            page.goto("https://www.linkedin.com/feed/", wait_until="domcontentloaded")
            time.sleep(2) 

            # 2. Check login
            if "login" in page.url or page.locator("a[href*='login']").is_visible():
                print(f"[{iteration}] ⚠️ NOT LOGGED IN. Please log in manually now.")
                page.wait_for_selector("input.search-global-typeahead__input", timeout=0)
                print(f"[{iteration}] ✅ Login detected!")

            # 3. Go to Target
            print(f"[{iteration}] 🚀 Navigating to profile: {target_url}")
            page.goto(target_url, wait_until="domcontentloaded")
            
            # 4. Scroll (Reduced to 3 scrolls for speed during testing)
            for _ in range(3):
                page.keyboard.press("PageDown")
                time.sleep(1)

            # 5. Extract Experience
            # Using the robust "Parent Section" strategy
            experience_section = page.locator("section").filter(has=page.locator("#experience")).first
            
            if experience_section.count() > 0:
                # Just printing the first 50 chars to keep console clean during loop
                print(f"[{iteration}] ✅ Found Experience Section (Length: {len(experience_section.inner_text())} chars)")
            else:
                print(f"[{iteration}] ⚠️ Could not find Experience section.")

        except Exception as e:
            print(f"[{iteration}] ❌ Error: {e}")
            page.screenshot(path=f"debug_error_{iteration}.png")
            
        finally:
            context.close()
            print(f"[{iteration}] 🔒 Browser closed.")

if __name__ == "__main__":
    url = "https://www.linkedin.com/in/satyanadella"
    
    TOTAL_REQUESTS = 50
    
    print(f"Starting stress test: {TOTAL_REQUESTS} requests...")
    
    for i in range(1, TOTAL_REQUESTS + 1):
        print(f"\n--- STARING REQUEST {i} OF {TOTAL_REQUESTS} ---")
        
        scrape_linkedin_authenticated(url, i)
        
        # The requested delay
        print("⏳ Waiting 1 second before next request...")
        time.sleep(1) 
        
    print("\n✅ Stress test completed.")