import json
import os
import requests
import subprocess
import os
from pathlib import Path

REPO_PATH = Path(__file__).parent.parent / "pixelart_contributions"

from datetime import date, timedelta
from dotenv import load_dotenv


load_dotenv()

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

SAVE_FILE = "drawing.json"
GITHUB_API = "https://api.github.com/graphql"

TARGET_COUNTS = {
    0: 0,
    1: 2,
    2: 6,
    3: 12,
    4: 20
}


def load_drawing():
    """Load the 52x7 matrix saved by the frontend."""

    with open(SAVE_FILE, "r") as file:
        return json.load(file)


def get_last_completed_saturday():
    """
    Find the Saturday ending the most recently
    completed Sunday-Saturday week.
    """

    today = date.today()

    # Python:
    # Monday    = 0
    # Tuesday   = 1
    # ...
    # Saturday  = 5
    # Sunday    = 6

    days_since_saturday = (today.weekday() - 5) % 7

    # If today IS Saturday, that week isn't considered
    # complete until the day is over, so use last Saturday.
    if days_since_saturday == 0:
        days_since_saturday = 7

    return today - timedelta(days=days_since_saturday)


def matrix_to_dates(matrix):
    """
    Convert:

        matrix[column][row]

    into:

        {
            date: intensity
        }

    row 0 = Sunday
    row 1 = Monday
    ...
    row 6 = Saturday
    """

    last_saturday = get_last_completed_saturday()

    number_of_columns = len(matrix)

    # The rightmost column ends on last_saturday.
    # Therefore its Sunday is six days earlier.
    last_sunday = last_saturday - timedelta(days=6)

    # Move backwards to the Sunday of column 0.
    first_sunday = last_sunday - timedelta(
        weeks=number_of_columns - 1
    )

    contributions = {}

    for column in range(number_of_columns):

        week_start = first_sunday + timedelta(
            weeks=column
        )

        for row in range(7):

            current_date = week_start + timedelta(
                days=row
            )

            intensity = matrix[column][row]

            contributions[current_date] = intensity

    return contributions


def get_github_contributions():

    if not GITHUB_TOKEN:
        raise RuntimeError(
            "GITHUB_TOKEN was not found in .env"
        )

    query = """
    query {
        viewer {
            login

            contributionsCollection {
                contributionCalendar {

                    totalContributions

                    weeks {
                        contributionDays {
                            date
                            contributionCount
                            contributionLevel
                        }
                    }

                }
            }
        }
    }
    """

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}"
    }

    response = requests.post(
        GITHUB_API,
        json={"query": query},
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    result = response.json()

    if "errors" in result:
        raise RuntimeError(result["errors"])

    viewer = result["data"]["viewer"]

    calendar = (
        viewer["contributionsCollection"]
        ["contributionCalendar"]
    )

    contributions = {}

    for week in calendar["weeks"]:

        for day in week["contributionDays"]:

            contributions[day["date"]] = {
                "count": day["contributionCount"],
                "level": day["contributionLevel"]
            }

    return {
        "username": viewer["login"],
        "total": calendar["totalContributions"],
        "days": contributions
    }


def add_current_week(contributions):
    today = date.today()

    # Python weekday:
    # Monday = 0 ... Sunday = 6
    #
    # Convert this to number of days since Sunday.
    days_since_sunday = (today.weekday() + 1) % 7

    current_sunday = today - timedelta(days=days_since_sunday)

    current_date = current_sunday

    while current_date <= today:

        contributions[current_date] = 4

        current_date += timedelta(days=1)

    return contributions


def calculate_contribution_plan(desired, existing):

    plan = {}

    for day, desired_level in desired.items():

        existing_count = existing.get(
            day.isoformat(),
            {"count": 0}
        )["count"]

        target_count = TARGET_COUNTS[desired_level]

        commits_needed = max(
            0,
            target_count - existing_count
        )

        plan[day] = {
            "desired_level": desired_level,
            "existing_count": existing_count,
            "target_count": target_count,
            "commits_needed": commits_needed
        }

    return plan


def create_commit(day, number):

    env = os.environ.copy()

    commit_date = f"{day.isoformat()}T12:00:00+00:00"

    env["GIT_AUTHOR_DATE"] = commit_date
    env["GIT_COMMITTER_DATE"] = commit_date

    paint_file = REPO_PATH / "paint.txt"

    with open(paint_file, "a") as file:
        file.write(f"{day} contribution {number}\n")

    subprocess.run(
        ["git", "add", "paint.txt"],
        cwd=REPO_PATH,
        check=True
    )

    subprocess.run(
        [
            "git",
            "commit",
            "-m",
            f"Pixel contribution {day} #{number}"
        ],
        cwd=REPO_PATH,
        env=env,
        check=True
    )


def create_commits(plan):

    total = sum(
        info["commits_needed"]
        for info in plan.values()
    )

    print(f"Creating {total} commits...")

    for day, info in plan.items():

        amount = info["commits_needed"]

        for number in range(1, amount + 1):
            create_commit(day, number)

    print("Finished creating commits.")


def push_commits():

    subprocess.run(
        ["git", "push", "origin", "main"],
        cwd=REPO_PATH,
        check=True
    )


def main():

    # 1. Load the drawing made in the frontend
    matrix = load_drawing()

    # 2. Convert pixels into dates
    desired = matrix_to_dates(matrix)

    # 3. Add the current incomplete week as level 4
    desired = add_current_week(desired)

    # 4. Read the REAL contribution graph from GitHub
    github = get_github_contributions()
    existing = github["days"]

    # 5. Compare desired drawing with existing GitHub activity
    plan = calculate_contribution_plan(
        desired,
        existing
    )

    # 6. For now, just print the plan
    """
    for day, info in plan.items():
        print(day, info)"""

    answer = input("Create these commits? (y/n): ")

    if answer.lower() != "y":
        print("Cancelled.")
        return

    create_commits(plan)

    answer = input("Push them to GitHub? (y/n): ")

    if answer.lower() != "y":
        print("Commits created locally but NOT pushed.")
        return

    push_commits()

    print("Done.")


if __name__ == "__main__":
    main()