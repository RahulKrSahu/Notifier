
import os
import logging
import smtplib
import requests

from pathlib import Path
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from email.message import EmailMessage


load_dotenv()

URL = "https://nests.tribal.gov.in/show_content.php?lang=1&level=0&ls_id=15&lid=13"

FILE = Path(__file__).with_name("last_updated.txt")

SENDER_EMAIL = os.getenv("SENDER_EMAIL")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD")
RECEIVER_EMAIL = os.getenv("RECEIVER_EMAIL")


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler(
            Path(__file__).with_name("monitor.log"),
            encoding="utf-8"
        )
    ]
)

logger = logging.getLogger(__name__)


def get_latest_update():

    logger.info("Fetching NESTS website...")

    response = requests.get(
        URL,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")

    element = soup.select_one("div.pull-right.smallfont")

    if element is None:
        raise ValueError("Last Updated element not found!")

    latest_update = " ".join(
        element.get_text(" ", strip=True).split()
    )

    if not latest_update.startswith("Last Updated On "):
        raise ValueError(f"Unexpected website content: {latest_update}")

    logger.info("Latest website update: %s", latest_update)

    return latest_update


def send_notification(old_date, new_date):

    if not all([SENDER_EMAIL, SENDER_PASSWORD, RECEIVER_EMAIL]):
        raise ValueError("Email credentials missing in .env file!")

    logger.info("Sending email notification...")

    message = EmailMessage()

    message["Subject"] = "NESTS Website Update Detected!"
    message["From"] = SENDER_EMAIL
    message["To"] = RECEIVER_EMAIL

    message.set_content(f"""
Hello,

A new update has been detected on the NESTS Government website.

Previous Update:
{old_date}

New Update:
{new_date}

Please visit the website to check the latest updates.

Website:
{URL}

Regards,
Notifier System
""")

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
        server.login(SENDER_EMAIL, SENDER_PASSWORD)
        server.send_message(message)

    logger.info("Email notification sent successfully!")


def check_website():

    logger.info("========== Monitoring Started ==========")

    new_date = get_latest_update()

    if not FILE.exists():
        FILE.write_text(new_date, encoding="utf-8")
        logger.info("Initial website date saved.")
        return

    old_date = FILE.read_text(encoding="utf-8").strip()

    logger.info("Previous date: %s", old_date)
    logger.info("Current date: %s", new_date)

    if old_date == new_date:
        logger.info("No changes detected.")

    else:
        logger.info("Website update detected!")

        send_notification(old_date, new_date)

        FILE.write_text(new_date, encoding="utf-8")

        logger.info("Previous date file updated successfully.")

    logger.info("========== Monitoring Completed ==========")


if __name__ == "__main__":

    try:
        check_website()

    except Exception:
        logger.exception("Website monitoring failed!")
