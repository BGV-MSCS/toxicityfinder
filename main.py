import os
import subprocess
import time
from dotenv import load_dotenv

def starttmuxsessions(sessionname, command):
    existingtmuxsessions = subprocess.run(
        ["tmux", "list-sessions"],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True
    ).stdout
    if sessionname in existingtmuxsessions:
        print(f"tmux session '{sessionname}' already exists, skipping creation.")
    else:
        print(f"starting {sessionname}...")
        subprocess.run(["tmux", "new", "-d", "-s", sessionname, command], check=True)

def main():
    load_dotenv()
    projectdirectory = os.getenv("PROJECT_DIR")
    if not projectdirectory:
        raise EnvironmentError("project directory is not set check the envirnment variable")
    os.chdir(projectdirectory)
    print(f"changed the directory to {projectdirectory}")
    processes = {
        "toxicity_producer": "uv run python producer.py",
        "toxicity_consumer": "uv run python consumer.py"
    }
    for name, cmd in processes.items():
        starttmuxsessions(name, cmd)
        time.sleep(2)
    print("toxicity producer and consumer started successfully in tmux sessions")

if __name__ == "__main__":
    main()
