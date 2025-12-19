import os
import time
import json
from pyfaktory import Client, Consumer
from utils import getlogger
from perspectiveapi import analyze
from htmlstriping import cleantext
from db import get_cursor

logger = getlogger("toxicity_worker")
FAKTORY_URL = os.getenv("FAKTORY_SERVER_URL")
# ATTR is the list of all the perspective api attributes we want to analyze for toxicity, 
ATTR = [
    "TOXICITY", "SEVERE_TOXICITY", "INSULT",
    "PROFANITY", "IDENTITY_ATTACK", "THREAT", "UNSUBSTANTIAL"
]
MAX_BYTES = 20 * 1024
# this function takes the raw response from the perspective api and extracts the scores
# for all the attributes listed in ATTR array It converts them into a simple dictionary where
# the keys are lowercase attribute names and values are floating-point scores
def extractscores(response):
    scores = {}
    attr = response.get("attributeScores", {})
    for a in ATTR:
        try:
            v = attr.get(a, {}).get("summaryScore", {}).get("value") or 0.0
        except:
            v = 0.0
        scores[a.lower()] = float(v)
    return scores

# this function is the workr that processes individual furcha posts it first cleans
# the text to remove html and unnecessary characters then checks that the text is not
# empty or too large for perspective api It then sleeps briefly to respect the API
# rate limit (~1 request per second) calls the Perspective API to analyze toxicity
# and extracts the scores finally it updates the database with all the individualscores
def fourchanToxicityWorker(postid, content):
    txt = cleantext(content)
    if not txt:
        with get_cursor(commit=True) as cur:
            cur.execute("UPDATE chan_posts SET queued_at=NULL WHERE id=%s", (postid,))
        logger.info("for fourchan empty content and cleared queued_at for %s", postid)
        return    
    if len(txt.encode("utf-8")) > MAX_BYTES:
        logger.warning("for fourchan skipping the large text %s for post", postid)
        return
    time.sleep(1.1)
    try:
        res = analyze(txt)
    except Exception as e:
        logger.error("google perspective API request failed %s", e)
        raise
    if not res:
        raise Exception("perspective api returned empty response")
    if "error" in res:
        raise Exception("perspective api returned error" + json.dumps(res))
    scores = extractscores(res)
    with get_cursor(commit=True) as cur:
        cur.execute("""
            UPDATE chan_posts SET
                toxicityscore=%s,
                severetoxicityscore=%s,
                insultscore=%s,
                profanityscore=%s,
                identityattackscore=%s,
                threatscore=%s,
                unsubstantialscore=%s,
                toxicityall=%s,
                toxicitymeasuredat=NOW(),
                queued_at = NULL
            WHERE id=%s
        """, (
            scores["toxicity"],
            scores["severe_toxicity"],
            scores["insult"],
            scores["profanity"],
            scores["identity_attack"],
            scores["threat"],
            scores["unsubstantial"],
            json.dumps(res),
            postid,
        ))
    logger.info("fourchan toxicity is processed %s for postid", postid)

# function is the worker that processes individual reddit posts/ comments similar to fourchanToxicityWorker
# it extracts the text from either the body or selftext then cleans it and checks for empty ness or size of text  
#then waits slightly to respect API rate limit and then calls the perspective API after once got the response it 
#extracts scores then the results are saved into the database for that specific postid/commentid
def redditToxicityWorker(postid, commid, js):
    body = js.get("body") or js.get("selftext") or ""
    txt = cleantext(body)
    if not txt:
        with get_cursor(commit=True) as cur:
            cur.execute("""
            UPDATE reddit_posts
            SET queued_at = NULL
            WHERE post_id=%s AND comment_id=%s
        """, (postid, commid))
        logger.info("for reddit this is empty content and cleared queued_at %s/%s", postid, commid)
        return
    if len(txt.encode("utf-8")) > MAX_BYTES:
        logger.warning("the reddit is skipping large comment %s/%s", postid, commid)
        return
    time.sleep(1.1)
    try:
        res = analyze(txt)
    except Exception as e:
        logger.error("google perspective api request failed: %s", e)
        raise
    if not res:
        raise Exception("perspective api returned empty response")
    if "error" in res:
        raise Exception("perspective returned error" + json.dumps(res))
    scores = extractscores(res)
    with get_cursor(commit=True) as cur:
        cur.execute("""
            UPDATE reddit_posts SET
                toxicityscore=%s,
                severetoxicityscore=%s,
                insultscore=%s,
                profanityscore=%s,
                identityattackscore=%s,
                threatscore=%s,
                unsubstantialscore=%s,
                toxicityall=%s,
                toxicitymeasuredat=NOW(),
                queued_at = NULL
            WHERE post_id=%s AND comment_id=%s
        """, (
            scores["toxicity"],
            scores["severe_toxicity"],
            scores["insult"],
            scores["profanity"],
            scores["identity_attack"],
            scores["threat"],
            scores["unsubstantial"],
            json.dumps(res),
            postid,
            commid,
        ))
    logger.info("reddit toxicity is processed %s/%s", postid, commid)

if __name__ == "__main__":
    with Client(faktory_url=FAKTORY_URL, role="consumer") as fk:
        consumer = Consumer(
            client=fk,
            queues=["fourchanToxicityQueue", "redditToxicityQueue"],
            concurrency=1,
        )
        consumer.register("fourchan_toxicity", fourchanToxicityWorker)
        consumer.register("reddit_toxicity", redditToxicityWorker)
        logger.info("toxicity worker started...........")
        consumer.run()
