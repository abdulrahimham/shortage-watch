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
snapshots didn't record FDA's date. FDA updated its list on Nov 27,
then not again on Nov 28 or 29 (Thanksgiving weekend), so there are no
files for those two days. A missing date can mean FDA didn't update,
not that the bot failed. The run log shows which.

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

**What would change my mind:** If FDA's last_updated date turns out
not to match when the data actually changed (for example, the data
changes but the date doesn't), I'd switch to naming files by run date
with the time included.

## D005: Use the Orange Book to count manufacturers
**Date:** 2026-11-30

**Decision:** Count manufacturers using the FDA Orange Book: the number
of different companies holding an active (not discontinued) approval
for each drug. This limits my question to FDA-approved drugs listed in
the Orange Book, which leaves out biologics and some older unapproved
drugs.

**Options considered:**
- NDC Directory: rejected as the main source, because it counts every
  company whose name is on the package, including repackagers and
  distributors, so it overcounts manufacturers. I'll use it later as a
  cross-check (a robustness check).
- **Why:** My question is about the number of manufacturers.
  Overcounting puts the error right in the thing I'm measuring, while
  missing some drugs only narrows the scope.

**Known limitation:** The Orange Book shows who holds an approval, not
who actually makes or sells the drug. Approved doesn't mean selling,
and selling doesn't mean approved. Ifosfamide shows both: Meitheal
holds an approval but isn't in FDA's shortage record, while SteriMax is
in the shortage record without a U.S. approval (most likely a temporary
import during the shortage). Two approval holders could also rely on
the same factory.

**Update (2026-12-01):** I matched shortage records to the Orange Book
by application number (NDA019763 in the shortage file = type N, number
019763 in the Orange Book). 176 of 224 drugs on the shortage list (79%)
matched. Of the 48 that didn't, 9 are biologics, which the Orange Book
leaves out by design, and most of the rest are "To Be Discontinued"
records (see D006).

**What would change my mind:** If many drugs on the shortage list turn
out to be missing from the Orange Book, my results would only cover a
small part of the problem, and I'd add the NDC Directory to fill the
gaps.
 
## D006: What counts as a shortage
**Date:** 2026-12-01

**What I found:** 92% of the shortage records I couldn't match to the
Orange Book were "To Be Discontinued," compared with 25% of all
records. These records usually mean one company is stopping its
version of a drug, not that the drug is running out nationwide. That's
why common generics like allopurinol listed only one company.

**Decision:** A drug counts as "in shortage" if it has at least one
Current or Resolved record. "To Be Discontinued" records on their own
don't count.

**Options considered:**
- Count every record: rejected, it treats one company quitting the
  same as a nationwide shortage.
- Count Current as shortages and track To Be Discontinued separately
  as a possible early warning sign: saved for later, when I build the
  prediction model.
- **Why:** My question is whether a drug runs out, not whether one
  company stops making its version.

**What would change my mind:** If To Be Discontinued records often
come right before a real shortage of the same drug, I'd bring them
back as a predictor.

## D007: Count manufacturers before shortages happen (2022 cohort)
**Date:** 2026-12-02

**What I found:** My first result showed one-company drugs had the
lowest shortage rate (0.9%), even among drugs with generics (1.2%).
But I counted manufacturers as of today. FDA fast-tracks new generic
approvals for drugs in shortage, so a drug that went short with 1
company can show 4 companies today. That moves shortages out of the
"1" row and makes one-company drugs look safer than they are (reverse
causality).

**Decision:** Count each drug's manufacturers as of January 1, 2022,
using only approvals dated before then. Then check which drugs went
into shortage after that date, using FDA's initial posting date. Leave
out drugs already in shortage before 2022 and drugs with no approval
before 2022. The Orange Book doesn't say when a product was
discontinued, so run it two ways: a low count (only approvals still
active today) and a high count (all approvals from before 2022,
including ones discontinued since).

**Options considered:**
- Start in 2020: more years to watch, but FDA has already dropped many
  shortages that started and ended since then.
- Start in 2024: the shortage list is most complete, but only about
  2 years to watch, so too few shortages.
- **Why:** 2022 balances the two. It also fits the prediction model
  later: learn from the past, test on recent years.

**What would change my mind:** If the low and high counts give very
different answers, the missing discontinuation dates matter too much,
and I'd need older editions of the Orange Book.

## D008: First cohort result: can't tell yet
**Date:** 2026-12-02

**What I found:** Counting manufacturers as of Jan 1, 2022, 34 drugs
(low count) or 35 (high count) went into shortage afterward, out of
about 2,500 to 4,100 drugs. Shortage rates by number of manufacturers
ranged from 0% to 2.7%, and the 95% ranges (Wilson intervals) overlap
for every group. The low and high counts also disagree: the 2-company
group has the highest rate in one version and the lowest in the other.
One-company drugs never had the highest rate in any version.

**Decision:** Report this as "can't tell yet," not as evidence either
way.

**Options considered:**
- Report the low-count table alone, where one-company drugs look
  safest: rejected, it depends on a count I know is uncertain and on
  differences of a few drugs.
- **Why:** Under FDA's strict definition, new shortages are rare. FDA
  counted 4 new shortages in 2025, while ASHP and the University of
  Utah counted 89. Too few shortages means wide ranges.

**What would change my mind:** If I get more shortages to work with
(University of Utah data) or pin down manufacturer counts (older
Orange Book editions) and the ranges stop overlapping.

## D009: Count independent manufacturers by parent company
**Date:** 2026-12-03

**What I found:** Comparing my Nov 17 and Dec 2 snapshots, 51 records
disappeared. 21 were discontinuations that went through, and FDA
removed them. The other 30 were Pfizer shortages that FDA relabeled
under Hospira, a company Pfizer owns. In the Orange Book, Pfizer and
Hospira count as two separate applicants.

**Decision:** Count manufacturers by parent company, so sister
companies like Pfizer and Hospira count as one. Use ownership as of my
January 2022 baseline. Keep the count by company name as a
robustness check.

**Options considered:**
- Count each company name separately: rejected as the main count,
  because sister companies often share factories and business
  decisions, so they can't really back each other up.
- **Why:** My hypothesis is that more manufacturers protect a drug
  because one can cover when another fails. Only independent companies
  can do that.

**What would change my mind:** If sister companies turn out to usually
run separate factories and cover for each other during shortages, I'd
count them separately.