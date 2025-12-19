import os
import pandas as pd
import matplotlib.pyplot as plot
import matplotlib.dates as mdates
from db import get_cursor
import seaborn as sns

PLOTS_DIR = "plots"
os.makedirs(PLOTS_DIR, exist_ok=True)
# this function counts the total number of posts in each dataset
# that is 4chan and reddit and plots a bar chart showing dataset sizes
# x-axis is dataset name i.e 4chan or Reddit and y-axis is number of posts
def datasetsize():
    with get_cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM chan_posts;")
        chancount = cur.fetchone()[0]
        cur.execute("SELECT COUNT(*) FROM reddit_posts;")
        redditcount = cur.fetchone()[0]
    df = pd.DataFrame({
        "Dataset": ["4chan", "Reddit"],
        "Count": [chancount, redditcount]
    })
    plot.figure(figsize=(6, 4))
    plot.bar(df["Dataset"], df["Count"], color=["#66c2a5", "#fc8d62"])
    plot.title("Dataset sizes 4chan vs Reddit")
    plot.ylabel("Number of posts")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "datasetsizes.png"), dpi=300)
    plot.close()

# this function calculates the length of each post in characters and plots a histogram for fourchan vs reddit
# x-axis post length in characters and y-axis is number of posts
def postlengthdistribution():
    with get_cursor() as cur:
        cur.execute("""
            SELECT LENGTH(content)
            FROM chan_posts
            WHERE content IS NOT NULL;
        """)
        fourchanpostlength = [r[0] for r in cur.fetchall()]
        cur.execute("""
            SELECT LENGTH(data->>'body')
            FROM reddit_posts
            WHERE data->>'body' IS NOT NULL;
        """)
        redditpostlength = [r[0] for r in cur.fetchall()]
    plot.figure(figsize=(8, 5))
    plot.hist(fourchanpostlength, bins=50, alpha=0.6, label="4chan")
    plot.hist(redditpostlength, bins=50, alpha=0.6, label="Reddit")
    plot.legend()
    plot.title("Posts length distribution")
    plot.xlabel("Characters")
    plot.ylabel("Count")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "postlengthdistribution.png"), dpi=300)
    plot.close()

# this function plots the number of posts per day for both fourchan and reddit
# x-axis date and  y-axis is number of posts
def plotpostsperdaycombined():
    with get_cursor() as cur:
        cur.execute("""
            SELECT date_trunc('day', created_at), COUNT(*)
            FROM chan_posts
            GROUP BY 1 ORDER BY 1;
        """)
        chandataframe = pd.DataFrame(cur.fetchall(), columns=["day", "count"])
        cur.execute("""
            SELECT date_trunc('day', created_at), COUNT(*)
            FROM reddit_posts
            GROUP BY 1 ORDER BY 1;
        """)
        redditdataframe = pd.DataFrame(cur.fetchall(), columns=["day", "count"])
    plot.figure(figsize=(10, 5))
    plot.plot(chandataframe["day"], chandataframe["count"], label="4chan", linewidth=2)
    plot.plot(redditdataframe["day"], redditdataframe["count"], label="Reddit", linewidth=2)
    plot.legend()
    plot.title("Posts per day for 4chan vs reddit")
    plot.xlabel("Date")
    plot.ylabel("Posts")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "postsperdaycombined.png"), dpi=300)
    plot.close()

# this function plots a histogram of toxicity scores for 4chan and reddit posts
# x-axis have toxicity score 0–1 and y-axis have number of posts
def toxicityhistogram():
    with get_cursor() as cur:
        cur.execute("SELECT toxicityscore FROM chan_posts WHERE toxicityscore IS NOT NULL;")
        chantoxicityscore = [r[0] for r in cur.fetchall()]
        cur.execute("SELECT toxicityscore FROM reddit_posts WHERE toxicityscore IS NOT NULL;")
        reddittoxicityscore = [r[0] for r in cur.fetchall()]
    plot.figure(figsize=(8, 5))
    plot.hist(chantoxicityscore, bins=50, alpha=0.6, label="4chan")
    plot.hist(reddittoxicityscore, bins=50, alpha=0.6, label="Reddit")
    plot.title("Toxicity Score Distribution")
    plot.xlabel("Toxicity (0 - 1)")
    plot.ylabel("Frequency")
    plot.legend()
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "toxicityhistogram.png"), dpi=300)
    plot.close()

# this function calculates the average toxicity per dataset and plots a bar chart
# x-axis have the dataset name that is  4chan /reddit and y-axis has average toxicity
def averagetoxicitybydataset():
    with get_cursor() as cur:
        cur.execute("SELECT AVG(toxicityscore) FROM chan_posts WHERE toxicityscore IS NOT NULL;")
        chanavgtoxicity = cur.fetchone()[0] or 0
        cur.execute("SELECT AVG(toxicityscore) FROM reddit_posts WHERE toxicityscore IS NOT NULL;")
        redditaveragetoxicity = cur.fetchone()[0] or 0
    df = pd.DataFrame({
        "Dataset": ["4chan", "Reddit"],
        "Average Toxicity": [chanavgtoxicity, redditaveragetoxicity]
    })
    plot.figure(figsize=(6, 4))
    plot.bar(df["Dataset"], df["Average Toxicity"], color=["#8da0cb", "#e78ac3"])
    plot.ylabel("Average Toxicity")
    plot.title("Average Toxicity (4chan vs Reddit)")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "averagetoxicitybydataset.png"), dpi=300)
    plot.close()

# this function plots the number of /pol/ threads created per day
# x-axis is date and y-axis is number of threads
def threadsperdaypolboard():
    with get_cursor() as cur:
        cur.execute("""
            SELECT 
                DATE(
                    to_timestamp(
                        regexp_replace(
                            regexp_replace(data->>'now', '\\([A-Za-z]{3}\\)', '', 'g'),
                            '([0-9]{2}/[0-9]{2}/[0-9]{2})([0-9]{2}:[0-9]{2}:[0-9]{2})',
                            '\\1 \\2'
                        ),
                        'MM/DD/YY HH24:MI:SS'
                    ) AT TIME ZONE 'UTC'
                ) AS thread_day,
                COUNT(*) AS num_threads
            FROM chan_posts
            WHERE board_name = 'pol'
              AND (data->>'resto')::int = 0
              AND to_timestamp(
                    regexp_replace(
                        regexp_replace(data->>'now', '\\([A-Za-z]{3}\\)', '', 'g'),
                        '([0-9]{2}/[0-9]{2}/[0-9]{2})([0-9]{2}:[0-9]{2}:[0-9]{2})',
                        '\\1 \\2'
                    ),
                    'MM/DD/YY HH24:MI:SS'
                  ) AT TIME ZONE 'UTC'
                  BETWEEN '2025-11-01 00:00:00+00'
                  AND     '2025-11-14 23:59:59+00'
            GROUP BY thread_day
            ORDER BY thread_day;
        """)
        df = pd.DataFrame(cur.fetchall(), columns=["day", "threads"])
    df["day"] = pd.to_datetime(df["day"])
    fullrange = pd.date_range(start="2025-11-01", end="2025-11-14", freq="D")
    df = df.set_index("day").reindex(fullrange, fill_value=0).rename_axis("day").reset_index()
    df["threads"] = df["threads"].astype(int)
    plot.figure(figsize=(10, 5))
    plot.plot(df["day"], df["threads"], marker="o")
    plot.title("/pol/ Threads per Day (Nov 1–14, 2025)")
    plot.xlabel("Date")
    plot.ylabel("Number of Threads")
    plot.xticks(df["day"], df["day"].dt.strftime("%b %d"), rotation=45)
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "threadsperdaypolboard.png"), dpi=300)
    plot.close()
# this function plots the number of /pol/ posts per hour
# x-axis is Hours and y-axis number of posts
def postsperhourpolboard():
    with get_cursor() as cur:
        cur.execute("""
            SELECT 
                DATE_TRUNC(
                    'hour',
                    to_timestamp(
                        regexp_replace(data->>'now', '\\([A-Za-z]{3}\\)', '', 'g'),
                        'MM/DD/YYHH24:MI:SS'
                    ) AT TIME ZONE 'UTC'
                ) AS post_hour,
                COUNT(*) AS num_posts
            FROM chan_posts
            WHERE board_name = 'pol'
              AND to_timestamp(
                    regexp_replace(data->>'now', '\\([A-Za-z]{3}\\)', '', 'g'),
                    'MM/DD/YYHH24:MI:SS'
                  ) AT TIME ZONE 'UTC'
                  BETWEEN '2025-11-01 00:00:00+00' AND '2025-11-14 23:59:59+00'
            GROUP BY post_hour
            ORDER BY post_hour;
        """)
        df = pd.DataFrame(cur.fetchall(), columns=["hour", "posts"])
    df["hour"] = pd.to_datetime(df["hour"])
    fullrange = pd.date_range(start="2025-11-01 00:00", end="2025-11-14 23:00", freq="H")
    df = df.set_index("hour").reindex(fullrange, fill_value=0).rename_axis("hour").reset_index()
    df["posts"] = df["posts"].astype(int)
    plot.figure(figsize=(14, 6))
    plot.plot(df["hour"], df["posts"], marker="o", markersize=2, linewidth=1)
    plot.gca().xaxis.set_major_locator(mdates.DayLocator())         
    plot.gca().xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))  
    plot.gcf().autofmt_xdate(rotation=45)
    plot.title("/pol/ Posts per Hour (Nov 1–14, 2025)")
    plot.xlabel("Date (binned hourly)")
    plot.ylabel("Number of Posts")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "postsperhourpolboard.png"), dpi=300)
    plot.close()

def topicfrequencyovertime():
    topics = {
        "ChatGPT": "%chatgpt%",
        "Claude": "%claude%",
        "Gemini": "%gemini%",
        "LLaMA": "%llama%"
    }
    dfs = []
    with get_cursor() as cur:
        for name, pattern in topics.items():
            cur.execute(
                f"""
                SELECT date_trunc('day', created_at) AS day,
                       COUNT(*)
                FROM chan_posts
                WHERE content ILIKE '{pattern}'
                GROUP BY 1
                ORDER BY 1;
                """
            )
            df = pd.DataFrame(cur.fetchall(), columns=["day", "count"])
            df["topic"] = name
            dfs.append(df)
            cur.execute(
                f"""
                SELECT date_trunc('day', created_at) AS day,
                       COUNT(*)
                FROM reddit_posts
                WHERE data->>'body' ILIKE '{pattern}'
                GROUP BY 1
                ORDER BY 1;
                """
            )
            df2 = pd.DataFrame(cur.fetchall(), columns=["day", "count"])
            df2["topic"] = name + " (Reddit)"
            dfs.append(df2)
    if not dfs:
        return
    final = pd.concat(dfs, ignore_index=True)
    plot.figure(figsize=(12, 6))
    for label in final["topic"].unique():
        subset = final[final["topic"] == label]
        plot.plot(subset["day"], subset["count"], label=label, linewidth=2)
    plot.title("Topic Frequency Over Time for (ChatGPT / Claude / Gemini / LLaMA)")
    plot.xlabel("Date")
    plot.ylabel("Posts mentioning topic")
    plot.legend()
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "topicfrequencyovertime.png"), dpi=300)
    plot.close()

# this function calculates the average toxicity per subreddit like ChatGPT, LocalLLaMA, MachineLearning, artificial and plots a bar chart
#x-axis is subreddit and y-axis is average toxicity i.e 0 to 1
def toxicitybysubreddit():
    with get_cursor() as cur:
        cur.execute("""
            SELECT
                data->>'subreddit_name_prefixed' AS subreddit,
                toxicityscore
            FROM reddit_posts
            WHERE toxicityscore IS NOT NULL
              AND data->>'subreddit_name_prefixed' IN ('r/ChatGPT', 'r/LocalLLaMA', 'r/MachineLearning', 'r/artificial');
        """)
        rows = cur.fetchall()
    if not rows:
        print("No Reddit toxicity data found.")
        return
    df = pd.DataFrame(rows, columns=["subreddit", "toxicity"])
    mean_toxicity = df.groupby("subreddit")["toxicity"].mean().reset_index()
    plot.figure(figsize=(8, 5))
    plot.bar(
        mean_toxicity["subreddit"],
        mean_toxicity["toxicity"],
        color=["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    )
    plot.ylabel("Average Toxicity")
    plot.title("Average Toxicity by Subreddit")
    plot.xticks(rotation=45)
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "toxicitybysubreddit.png"), dpi=300)
    plot.close()

# this function generates a scatter plot showing the relationship between post length and toxicity score specifically for the g board
# x-axis is length of each post in characters and y-axis is toxicity score (ranging from 0 to 1)
def gboardpostlengthvstoxicity():
    with get_cursor() as cur:
        cur.execute("""
            SELECT LENGTH(content) AS post_length, toxicityscore
            FROM chan_posts
            WHERE board_name = 'g'
              AND content IS NOT NULL
              AND toxicityscore IS NOT NULL;
        """)
        rows = cur.fetchall()
    if not rows:
        print("no data for /g/ post length vs toxicity")
        return
    df = pd.DataFrame(rows, columns=["post_length", "toxicity"])
    plot.figure(figsize=(8, 5))
    plot.scatter(df["post_length"], df["toxicity"], alpha=0.5, s=10)
    plot.title("/g/ Post length vs toxicity")
    plot.xlabel("Post Length (characters)")
    plot.ylabel("Toxicity score")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "gboardpostlengthvstoxicity.png"), dpi=300)
    plot.close()
# this function plots the distribution of thread sizes i.e number of posts per thread specifically for the g board
# x-axis is number of posts per thread and y-axis is number of threads
def gboardthreadsizedistribution():
    with get_cursor() as cur:
        cur.execute("""
            SELECT thread_number, COUNT(*) AS posts_per_thread
            FROM chan_posts
            WHERE board_name = 'g'
            GROUP BY thread_number;
        """)
        thread_sizes = [r[1] for r in cur.fetchall()]
    if not thread_sizes:
        print("no thread data for /g/ board")
        return
    plot.figure(figsize=(8, 5))
    plot.hist(thread_sizes, bins=50, alpha=0.7, color="#66c2a5", log=True)
    plot.title("/g/ Thread Size Distribution")
    plot.xlabel("Posts per Thread")
    plot.ylabel("Number of Threads (log scale)")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "gboardthreadsizedistribution.png"), dpi=300)
    plot.close()
# this function generates a heatmap showing hourly posting activity on the g board x-axis hour of the day (0 to 23)
# and y-axis is day of the week (0=Sunday, 1=Monday, ..., 6=Saturday)
def gboardhourlyactivityheatmap():
    with get_cursor() as cur:
        cur.execute("""
            SELECT EXTRACT(DOW FROM created_at)::int AS day_of_week,
                   EXTRACT(HOUR FROM created_at)::int AS hour_of_day,
                   COUNT(*) AS posts
            FROM chan_posts
            WHERE board_name = 'g'
            GROUP BY 1,2;
        """)
        rows = cur.fetchall()
    if not rows:
        print("no data for /g/ hourly activity heatmap")
        return
    df = pd.DataFrame(rows, columns=["day_of_week", "hour_of_day", "posts"])
    pivot = df.pivot(index="day_of_week", columns="hour_of_day", values="posts").fillna(0)
    pivot = pivot.reindex([0,1,2,3,4,5,6])
    plot.figure(figsize=(14, 6))
    sns.heatmap(pivot, cmap="YlGnBu", linewidths=0.5)
    plot.title("/g/ Hourly Activity Heatmap")
    plot.xlabel("Hour of day")
    plot.ylabel("Day of Week (0 means sunday)")
    plot.tight_layout()
    plot.savefig(os.path.join(PLOTS_DIR, "gboardhourlyactivityheatmap.png"), dpi=300)
    plot.close()

def run_all_plots():
    print("generating the plots")
    datasetsize()
    postlengthdistribution()
    plotpostsperdaycombined()
    toxicityhistogram()
    averagetoxicitybydataset()
    threadsperdaypolboard()
    postsperhourpolboard()
    topicfrequencyovertime()
    toxicitybysubreddit()
    gboardthreadsizedistribution()
    gboardpostlengthvstoxicity()
    print(f" plots generated and saved inside the {PLOTS_DIR}/ directory")

if __name__ == "__main__":
    run_all_plots()


