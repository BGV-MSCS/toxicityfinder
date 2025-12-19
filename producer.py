import os
import time
import json
from pyfaktory import Client, Job, Producer
from db import get_cursor
from utils import getlogger

logger = getlogger("toxicity_producer")
FAKTORY_URL = os.getenv("FAKTORY_SERVER_URL")

# these variables control the behavior and pacing of the producer to ensure it works efficiently and
#  safely with the consumer and faktry queue

#BATCH determines how many jobs the producer fetches from the database and marks as queued 
#in a single push cycle preventing too many small or overly large pushes into the queues
BATCH = int(os.getenv("BATCH")) 
#MAX_ACTIVE preventing the producer from pushing more jobs until the queue has room ensuring a 
#controlled flow that synchronizes with the consumer’s processing rate
MAX_ACTIVE = int(os.getenv("MAX_ACTIVE"))
#STALE_INTERVAL defines how long a queued job is considered valid before being treated as 
#stale and eligible for requeue in case a consumer failed or crashed
STALE_INTERVAL = os.getenv("STALE_INTERVAL", "30 minutes")
#LOOP_SLEEP_EMPTY specifies how long the producer sleeps when there are no jobs to
# push this is for reducing the unnecessary database queries
LOOP_SLEEP_EMPTY = int(os.getenv("LOOP_SLEEP_EMPTY"))
#LOOP_SLEEP_ACTIVE is the short sleep after successfully pushing jobs to give the consumer time to process them
LOOP_SLEEP_ACTIVE = int(os.getenv("LOOP_SLEEP_ACTIVE"))
#LOOP_SLEEP_FULL is a longer sleep when the active job count exceeds 
LOOP_SLEEP_FULL = int(os.getenv("LOOP_SLEEP_FULL"))

# this function counts how many fourchan posts are currently active in the database
# iam  considered the post is active if it has not yet been scored i.e toxicityscore IS NULL
# and has already been queued recently to faktory i.e queued_at is set and within the STALE_INTERVAL
#The main purpose of this function is to allow the producer to know how many fourchan jobs are already pending or being processed 
# so it can avoid overloading the queue and  keep the number of active jobs within a safe limit
def countActiveChanJobs():
    with get_cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) FROM chan_posts
            WHERE board_name = 'g'
              AND toxicityscore IS NULL
              AND queued_at IS NOT NULL
              AND queued_at >= NOW() - INTERVAL %s
        """, (STALE_INTERVAL,))
        return cur.fetchone()[0]

# this function counts how many reddit posts or comments are currently active in the database a 
# reddit job is considered active if it has not yet been scored i.e toxicityscore IS NULL and has already 
# been queued recently queued_at is set and within the STALE_INTERVAL similar to countActiveChanJobs, 
# this is used by the producer to determine the numberof active reddit jobs so that it does not overfill the queue and keeps the processin workload under control
def countActiveRedditJobs():
    with get_cursor() as cur:
        cur.execute("""
            SELECT COUNT(*) FROM reddit_posts
            WHERE toxicityscore IS NULL
              AND queued_at IS NOT NULL
              AND queued_at >= NOW() - INTERVAL %s
        """, (STALE_INTERVAL,))
        return cur.fetchone()[0]

# this function selects unprocessed fourchan posts from the database that are either not
# yet queued or have been queued a long time ago i.e stale it will then marks them as queued
#  by setting queued_at = NOW() to prevent duplicates  afterwars it pushes these posts
# into the faktory queue named fourchanToxicityQueue as jobs for the consumer to process the 
# limit parameter controls how many posts are pushed at once, this function ensures the producer only 
# pushes jobs that are eligible and prevents overloading the queue by marking them as queued immediately
def pushFourchanJobToQueue(limit=BATCH):
    with get_cursor() as cur:
        cur.execute("""
            SELECT id, content
            FROM chan_posts
            WHERE board_name = 'g'
              AND toxicityscore IS NULL
              AND (queued_at IS NULL OR queued_at < NOW() - INTERVAL %s)
              AND content IS NOT NULL
              AND trim(content) <> ''
            ORDER BY id ASC
            LIMIT %s
        """, (STALE_INTERVAL, limit))
        rows = cur.fetchall()
    if not rows:
        logger.debug("for fourchan there are no pending jobs to enqueue into the queue")
        return 0
    with get_cursor(commit=True) as cur:
        for postid, _ in rows:
            cur.execute("""
                UPDATE chan_posts
                SET queued_at = NOW()
                WHERE id = %s
            """, (postid,))
    with Client(faktory_url=FAKTORY_URL, role="producer") as fk:
        producer = Producer(client=fk)
        for postid, content in rows:
            job = Job(
                jobtype="fourchan_toxicity",
                args=(postid, content),
                queue="fourchanToxicityQueue"
            )
            producer.push(job)
    logger.info("for fourchan we have enqueued the %d jobs into the fourchanToxicityQueue queue", len(rows))
    return len(rows)

# this function selects unprocessed reddit  comments from the database that are
# either not queued or have been queued a long time ago i.e stale It will then marks them as
# queued in the database to prevent duplicates and pushes them into the faktory servers 
# queuenamed redditToxicityQueue as jobs for the consumer to process the limit parameter
# controls how many comments are pushed at once this function ensures safe
# behavior by only pushing eligible jobs and maintaining control over the queue
# size for reddit content
def pushRedditJobToQueue(limit=BATCH):
    with get_cursor() as cur:
        cur.execute("""
            SELECT post_id, comment_id, data
            FROM reddit_posts
            WHERE toxicityscore IS NULL
              AND (queued_at IS NULL OR queued_at < NOW() - INTERVAL %s)
            ORDER BY post_id ASC
            LIMIT %s
        """, (STALE_INTERVAL, limit))
        rows = cur.fetchall()

    if not rows:
        logger.debug("for reddit there are no pending jobs to enqueue into the redditToxicityQueue queue")
        return 0
    with get_cursor(commit=True) as cur:
        for pid, cid, _ in rows:
            cur.execute("""
                UPDATE reddit_posts
                SET queued_at = NOW()
                WHERE post_id = %s AND comment_id = %s
            """, (pid, cid))
    with Client(faktory_url=FAKTORY_URL, role="producer") as fk:
        producer = Producer(client=fk)
        for postid, commid, js in rows:
            cleanJson = json.loads(json.dumps(js))
            job = Job(
                jobtype="reddit_toxicity",
                args=(postid, commid, cleanJson),
                queue="redditToxicityQueue"
            )
            producer.push(job)

    logger.info("for reddit we have enqueued the %d jobs into the  redditToxicityQueue queue", len(rows))
    return len(rows)


if __name__ == "__main__":
    logger.info("toxicity producer started....and pushing the jobs into the respected queues.")
    while True:
        activechanjobs = countActiveChanJobs()
        activeredditjobs = countActiveRedditJobs()
        totalactivejobs = activechanjobs + activeredditjobs
        if totalactivejobs >= MAX_ACTIVE:
            logger.info("active jobs (%d) >= MAX_ACTIVE (%d) — sleeping %ds",
                        totalactivejobs, MAX_ACTIVE, LOOP_SLEEP_FULL)
            time.sleep(LOOP_SLEEP_FULL)
            continue
        canpush = MAX_ACTIVE - totalactivejobs
        pushlimit = min(BATCH, max(1, canpush // 2))
        fourchanfunc = pushFourchanJobToQueue(limit=pushlimit)
        redditfunc = pushRedditJobToQueue(limit=pushlimit)
        pushed = fourchanfunc + redditfunc
        if pushed == 0:
            time.sleep(LOOP_SLEEP_EMPTY)
        else:
            time.sleep(LOOP_SLEEP_ACTIVE)
