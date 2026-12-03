# Shortage Watch

Does having more manufacturers protect a drug from going into shortage, and if so, how many is enough?

## Why this matters

In June 2026, the chemo drug ifosfamide went into shortage after a factory in Germany that made it for Baxter stopped production over inspection problems. By late August, 94% of major U.S. cancer centers reported being short. Shortages like this hit cheap, essential generic drugs over and over, and a common explanation is that too few companies make them. I wanted to test that with data.

## What I've built so far

- **A daily data collector.** A GitHub Actions job downloads FDA's full drug shortage list twice a day and saves a compressed snapshot to this repo. FDA's site only shows today's list, so these snapshots are building a history that doesn't exist anywhere else.
- **A match between shortages and manufacturers.** I link each shortage record to the FDA Orange Book by application number, then count how many companies hold an approval for each drug.
- **A cohort analysis.** I count each drug's manufacturers as of January 1, 2022, then check which drugs went into shortage afterward. Counting before the shortage matters, because FDA fast-tracks new generic approvals for drugs in shortage. Counting today would make one-company drugs look safer than they really are.

## What I've found so far

- About two-thirds of FDA's shortage list isn't shortages. Of 224 drugs on the list, 149 are there only because one company is discontinuing its version.
- 69 of the 75 drugs in real shortage (92%) match the Orange Book.
- **The main question is still open.** Only about 35 drugs went into a new shortage after January 2022 under FDA's definition. With so few, the confidence intervals for every manufacturer group overlap, so I can't yet tell whether more manufacturers help. That's different from showing they don't.

## Decision log

Every choice in this project, the options I considered, and why I picked one are in [DECISIONS.md](DECISIONS.md). That includes the mistakes I caught along the way.

## Data sources

- [openFDA drug shortages API](https://open.fda.gov/apis/drug/drugshortages/)
- [FDA Orange Book data files](https://www.fda.gov/drugs/drug-approvals-and-databases/orange-book-data-files)

## Project layout

data/raw/ daily shortage snapshots and Orange Book files
src/get_shortages.py downloads FDA's shortage list
src/get_orange_book.py downloads the Orange Book
src/match_orange_book.py matches shortage records to Orange Book approvals
src/shortage_rate_by_manufacturers.py shortage rate by number of manufacturers
src/cohort_2022.py counts manufacturers as of 2022 and follows drugs forward
.github/workflows/daily_snapshot.yml runs the download twice a day
DECISIONS.md every decision and why


## Running it

Requires [uv](https://docs.astral.sh/uv/).

uv sync
uv run python src/get_shortages.py
uv run python src/get_orange_book.py
uv run python src/match_orange_book.py
uv run python src/cohort_2022.py


## Status

In progress. I'm working on getting more shortage data, counting company exits as a second outcome, and pinning down manufacturer counts with older editions of the Orange Book.
