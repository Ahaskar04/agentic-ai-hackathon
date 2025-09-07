import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
import time

MEET_NAME = "AI Bot Agent"

def join_meet(url):
    options = uc.ChromeOptions()
    options.add_argument("--use-fake-ui-for-media-stream")
    options.add_argument("--disable-infobars")
    options.add_argument("--disable-popup-blocking")
    options.add_argument("--start-maximized")

    # Optional: disable mic and camera
    prefs = {
        "profile.default_content_setting_values.media_stream_mic": 2,
        "profile.default_content_setting_values.media_stream_camera": 2,
    }
    options.add_experimental_option("prefs", prefs)

    driver = uc.Chrome(options=options)
    driver.get(url)

    time.sleep(5)

    try:
        # Fill in name field
        name_field = driver.find_element(By.XPATH, "//input[@type='text']")
        name_field.clear()
        name_field.send_keys(MEET_NAME)

        time.sleep(1)

        # Turn off mic and camera if visible
        try:
            mic_btn = driver.find_element(By.XPATH, "//div[@aria-label='Turn off microphone (CTRL + D)']")
            mic_btn.click()
        except:
            pass
        try:
            cam_btn = driver.find_element(By.XPATH, "//div[@aria-label='Turn off camera (CTRL + E)']")
            cam_btn.click()
        except:
            pass

        time.sleep(1)

        # Click Ask to join
        ask_to_join = driver.find_element(By.XPATH, "//span[text()='Ask to join']/..")
        ask_to_join.click()

        print("[✔] Name entered and Ask to join clicked.")
    except Exception as e:
        print("[!] Failed to auto-join:", e)

    return driver
