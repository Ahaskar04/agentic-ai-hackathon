from PIL import Image
import io
import easyocr
import base64
import time

reader = easyocr.Reader(['en'])

def capture_screenshot(driver, filename="screenshot.png"):
    time.sleep(20)  # Wait to ensure Meet UI/video fully loads

    try:
        # Capture full browser viewport using base64
        screenshot_base64 = driver.get_screenshot_as_base64()
        image_data = base64.b64decode(screenshot_base64)
        image = Image.open(io.BytesIO(image_data))
        image.save(filename)
        print(f"[✔] Screenshot saved: {filename}")
        return filename
    except Exception as e:
        print(f"[❌] Screenshot capture failed: {e}")
        return None

def extract_text(image_path):
    if not image_path:
        return "[No image path provided]"
    try:
        result = reader.readtext(image_path, detail=0)
        return " ".join(result)
    except Exception as e:
        return f"[❌] OCR failed: {e}"
