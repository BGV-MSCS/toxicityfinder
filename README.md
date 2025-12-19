
# producer
I ma not going to explain the each methid here because i for that we can check the comments. on each function what in the producer.py , the issue i faced while doing the prospective is rate limit and for that i had 2 options to implement the globle variable and do the requests accordinglyu and secod is using the queues and producer and consumer concept for that reason iam usinf the faktory 
since i know how to use that properly from project 2, the core logic is to  ensures jobs are only pushed when the queue can handle them avoids duplicates and recovers gracefully from consumer crashes To prevent overload we tracks active jobs in the database using MAX_ACTIVE and only requeues posts that are stale based on queued_at and STALE_INTERVAL also producer will use sleep intervals  such as  LOOP_SLEEP_EMPTY, LOOP_SLEEP_ACTIVE, LOOP_SLEEP_FULL to reduce unnecessary database queries and stabilize processing ,jobs from Reddit and 4chan are balanced fairly and JSON serialization issues is handled to avoid queue errors, Overal the producer acts as a controlled pipeline and state manager coordinating job flow safely and efficiently.

# Consumer
conumer will works by fetching jobs from faktry queues and cleaning the text and sending it to perspective api for scoring ,the logic is to handle each post safely checking and if it is empty or too large for the api and waiting slightly to respect the rate limit it then extracts scores for multiple attributes and updates the database, the worker also handles errors from the api and clears queued_at so failed or empty posts can be retried the mindset is to have a controlled pipeline that processes jobs reliably keeps the db consistent and recovers gracefully from api failures while making sure reddit and fourchan posts are processed in parallel without overloading the system

# Plots.py 
plots.py file contain all the plots that i am doing for this project 
1. datasetsize-->this function counts how many posts come from fourchan and how many from reddit it then creates a simple bar chart showing which dataset is larger and x-axis shows dataset names and the y-axis shows total post counts

2. postlengthdistribution-->this function calculates the number of characters in each post for both datasets and plots overlapping histograms this shows writing behavior differences between reddit and fourchan, such as which platform tends to have longer posts.

3. plotpostsperdaycombined-->function groups posts by their creation date and plots a time-series line graph comparing daily activity this helps me to  see which platform is more active on which days

4. toxicityhistogram-->the function creates two overlapping histograms of toxicity scores that is 0 to 1 and the plot reveals how toxicity spreads across both platforms showing how frequently posts fall into high toxicity ranges

5. averagetoxicitybydataset-->this function computes the average toxicity score for the datasets its a basic bar chart contrasts the general toxicity levels of the two platforms

6. threadsperdaypolboard-->this function is to the /pol/ (politically incorrect) board and it determines the posts that start threads and counts the number of threads generated daily from November 1 to November 14, 2025 it will then generates a daily line graph illustrating trends in thread generation

7. postsperhourpolboard-->this function checks posting frequency by hour within the same date range and it transforms fourchan's timestamp format into a correct datetime categorizes messages by hour populates absent hours with zeroes and produces a comprehensive hourly activity line graph


8. topicfrequencyovertime-->The script identifies posts that reference:
ChatGPT
Claude
Gemini
LLaMA
it performs this task for both fourchan and Reddi and the function generates a single time series graph that illustrates the frequency of each topic's occurrence across time enabling the monitoring of popularity or fluctuations in conversation

9. toxicitybysubreddit-->his function computes the average toxicity in selected AI-related subreddits such as
r/ChatGPT
r/LocalLLaMA
r/MachineLearning
r/artificial
it generates a bar graph showing which subreddit tends to be more toxic on average.

10. gboardpostlengthvstoxicity--> this function creates a scatter plot showing how post length correlates with toxicity and each point represents one post allowing me to detect patterns eample whether shorter posts tend to be more toxic.

11. gboardthreadsizedistribution--> function counts how many posts each thread contains on /g/ and plots a histogram of thread sizes

12. gboardhourlyactivityheatmap--> calculates posting activity by day of the week (Sunday–Saturday) and hour of the day (0–23).iam using the seaborn library it generates a heatmap that illustrates the periods of peak activity for /g/ thereby uncovering daily and hourly usage trends

# How to run this project
1. make sure you clone the latest version from github using git clone reponame
2. alter the chan_posts and reddit_posts tables , alter commands i havbe included in the databasecommands alter.txt file
3.  install all the required packages all packages u can find it inside the pyproject.toml file 
4. run the main file for the toxicity score 
 ``` $ uv run python main.py```
this will start the sepetate tmux sessions for the bothe producer and consumer 
u can verify usin the command ``` $tmux ls ```
once its running properlu continue to generate the plots 
5. to generate the plots run the ```$ uv run python plots.py```
this wull generate the plots and store them in the plots/ directory