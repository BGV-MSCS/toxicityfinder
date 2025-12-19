import os
import json
import time
import logging
from dotenv import load_dotenv
from googleapiclient import discovery
from googleapiclient.errors import HttpError

load_dotenv()
API_KEY = os.getenv("PERSPECTIVE_API_KEY")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT","60"))
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger("perspective_api")

# initilizing the API client
# refered from the 
client = discovery.build(
    "commentanalyzer",
    "v1alpha1",
    developerKey=API_KEY,
    discoveryServiceUrl="https://commentanalyzer.googleapis.com/$discovery/rest?version=v1alpha1",
    static_discovery=False,
)
#function sends a given text to the Google Perspective API and retrieves toxicity analysis scores
def analyze(text, languages=None):
    languages = languages or ["en"]
    if not text.strip():
        raise ValueError("comment should be nonempty")
    if len(text.encode("utf-8")) > 20 * 1024:
        raise ValueError("comment is too long maximum size is 20 KB")
    request_body = {
        "comment": {"text": text},
        "languages": languages,
        "requestedAttributes": {
            "TOXICITY": {},
            "SEVERE_TOXICITY": {},
            "IDENTITY_ATTACK": {},
            "INSULT": {},
            "PROFANITY": {},
            "THREAT": {},
            "UNSUBSTANTIAL": {}
        }
    }
    try:
        response = client.comments().analyze(body=request_body).execute()
        logger.info(f"processed comment is {text[:30]}...")
        return response
    except HttpError as e:
        error_content = e.content.decode() if hasattr(e, "content") else str(e)
        logger.error(f"http error occured {error_content}")
    except Exception as e:
        logger.error(f"unexpected error occured {e}")

