# Decision Log

## D001: Research question
**Date:** 2026-11-13

**Question:** Does having more manufacturers protect a drug from going
into shortage, and how many manufacturers is enough?

**Why it matters:** In June 2026, the chemo drug ifosfamide went into
shortage after a German factory that made it for Baxter stopped
production over inspection problems. By late August, 94% of major
cancer centers reported being short, and some doctors had to decide
which patients got treated. This isn't rare: about half of the new
shortages in 2026 involved drugs made by only one company. If I can
show how much each extra manufacturer lowers shortage risk, hospitals
and policymakers can spot the most fragile drugs before the next one hits.

**Initial guess:** Drugs with one manufacturer go short most often.
Around 5 manufacturers is the sweet spot because competition pushes
companies to get their product out and no one has a monopoly.

**Revised guess (still before seeing any data):** After thinking through
price competition: drugs with one manufacturer go short most often. Risk
is lowest around 2 to 3 manufacturers: enough backup that if one stops,
the others can cover, but not so many that price competition makes the
drug unprofitable. But, I expect risk to rise again. The
alternative is that it just levels off.

**What would change my mind:** If drugs with one manufacturer don't go
short more often than drugs with 2 or 3. If risk keeps falling as
manufacturers are added, with no sweet spot. Or if how much of the
supply one company controls predicts shortages better than the number
of manufacturers (the ifosfamide pattern).

## D002: The shortage list alone can't answer my question
**Date:** 2026-11-17

**What I found:** The openFDA shortage data has 1,585 records but only
227 drugs, because each record is one product (company, strength and
package size), not one drug or one company. 158 of the 227 drugs in
shortage (70%) list only one company. Ifosfamide has 8 records from
4 companies and still went short. Only 59 records are marked Resolved,
all last updated in 2026, which suggests FDA drops old resolved
shortages from the list.

**Decision:** Use the FDA shortage list to tell me which drugs went
short. Add a second dataset listing all drugs and how many companies
make each one, whether or not they've been in shortage. Count
manufacturers as unique company names per drug, not records.

**Options considered:** Using only the shortage list. Rejected because
it has no comparison group.
- **Why:** The FDA shortage list only includes drugs that went into
  shortage, so it doesn't show how many drugs have one company overall.
  Without that, I can't tell whether one-company drugs actually go
  short more often, or just make up most drugs in general.

**What would change my mind:** If I can't find a reliable list of all
drugs and their manufacturers, I'd narrow the question to drugs that
have been in shortage at least once.

## D003: How to store daily snapshots
**Date:** 2026-11-18

**What I found:** Each daily snapshot is 2.7 MB, about 1 GB a year.
The record count changed overnight (1,585 to 1,584), so the list
really does change day to day. Compressed, each snapshot is about 420 KB (down from 2.7 MB), roughly
150 MB a year.

**Decision:** Compress every snapshot (.json.gz) and commit it to
GitHub. Automate the daily download with GitHub Actions so it runs
even if I forget or my laptop is off. Running it by hand stays as a
backup.

**Options considered:**
- Commit raw files: rejected, about 1 GB a year makes the repo slow
  and bulky.
- Keep files only on my laptop: rejected, one laptop failure would
  erase history that can't be recovered.
- Run the script by hand every day: rejected as the main method,
  because a missed day is lost for good.
- **Why:** The bigger risk is missing days, not running out of space.
  The API only shows today's list, so a day I don't capture is gone
  forever.

**What would change my mind:** If GitHub's scheduled runs skip days
often, I'd add a second collector on my laptop. If the compressed
files still grow too large, I'd save only the records that changed
each day.

## D004: Name snapshots by FDA's date and run twice a day
**Date:** 2026-11-27

**What I found:** GitHub started my scheduled runs 5 to 11 hours late.
The run meant for Nov 23 started at 6:10 pm Pacific, which was already
Nov 24 in UTC (GitHub's time zone). It was saved as Nov 24, and the
real Nov 24 run overwrote it. I recovered that file from git history
(commit 1cc1adf) and labeled it Nov 23 by Pacific date, since older
snapshots didn't record FDA's date.

**Decision:** Name each snapshot by FDA's "last_updated" date instead
of the date on GitHub's clock. Run the bot twice a day (7:15 am and
7:15 pm Pacific). Sort records and remove the gzip timestamp so
unchanged data produces an identical file and no extra commit.

**Options considered:**
- One run a day, scheduled earlier: rejected, delays were up to
  11 hours, so any start time could still cross midnight.
- Add the run time to every file name: rejected, I'd get two files
  for some days and have to pick which one counts.
- **Why:** FDA's date describes what data the file holds, not when the
  bot happened to run. Two runs give each day a second chance.

**What would change my mind:** If FDA's last_updated date stops
changing daily or turns out to mean something else, I'd switch back to
the run date with the time included.