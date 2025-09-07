from meet_handler import join_meet
from vision import capture_screenshot, extract_text
from config import MEET_URL
import sys

try:
    driver = join_meet(MEET_URL)
    image_path = capture_screenshot(driver)
    text = extract_text(image_path)
    print("Extracted Text:\n", text)
finally:
    try:
        driver.quit()
    except Exception as e:
        print("[⚠️] Chrome driver quit error:", e)
    sys.exit(0)
