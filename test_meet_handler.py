from meet_handler import join_meet
from config import MEET_URL

driver = join_meet(MEET_URL)
input("Press Enter to close the browser...")
driver.quit()
