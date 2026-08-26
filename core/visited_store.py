import json
import os

VISITED_FILE = "data/visited_jobs.json"

def load_visited():
    if not os.path.exists(VISITED_FILE):
        return set()

    try:
        with open(VISITED_FILE, "r") as f:
            data = f.read().strip()
            if not data:
                return set()  # treat as empty set
            return set(json.loads(data))
    except json.JSONDecodeError:
        return set()  #  reset
        
def save_visited(visited):
    with open(VISITED_FILE, "w") as f:
        json.dump(list(visited), f, indent=2)
