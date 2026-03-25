from playwright.sync_api import Page, expect, sync_playwright
import os

def verify_feature(page: Page):
    print("Navigating to Dashboard...")
    page.goto("http://localhost:5000")
    page.wait_for_timeout(2000) # Give streamlit time to load

    # Check title
    print("Checking title...")
    expect(page.get_by_text("Pi-Sentry Dashboard")).to_be_visible()
    page.wait_for_timeout(500)

    # Check alert banner exists
    print("Checking alert banner...")
    expect(page.get_by_text("Unrecognized Devices Detected!")).to_be_visible()
    page.wait_for_timeout(500)

    # Check Top talkers table exists
    print("Checking Top Talkers table...")
    expect(page.get_by_text("Top Talkers (Bandwidth Consumption)")).to_be_visible()
    page.wait_for_timeout(500)

    # Take screenshot
    print("Taking screenshot...")
    page.screenshot(path="/home/jules/verification/verification.png")
    page.wait_for_timeout(1000)

if __name__ == "__main__":
    os.makedirs("/home/jules/verification/video", exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(record_video_dir="/home/jules/verification/video")
        page = context.new_page()
        try:
            verify_feature(page)
        finally:
            context.close()  # Important: close context to save the video
            browser.close()
