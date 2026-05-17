# Write-Audit-Publish on a Bauplan Medallion Pipeline

A working demo of the Write-Audit-Publish (WAP) pattern implemented on Bauplan. The pipeline processes 5000 synthetic travel bookings through a Bronze, Silver, and Gold medallion architecture with two data quality expectations gating the Gold layer.

The point of this repo is not the data. It is the failure mode. One class of bug, the semantically invalid but type-valid record, passes every standard check and lands silently in production. Business-logic audits, run inline before any data reaches main, are the only reliable gate.

## The Bug

A honeymoon booking with `travel_date` more than 90 days after `wedding_date` is not a date formatting error and not a null. It is a coherence violation. Standard schema validation will not catch it.

In the dataset:

- 350 rows have a silent date format swap: `DD/MM/YYYY` ingested as `MM/DD/YYYY`. No exception thrown.
- 250 rows have a honeymoon coherence violation: `travel_date` is 150 to 180 days after `wedding_date`. The system was perfectly happy.

Both pass type checks. Both pass null checks.

## Pipeline

```
bookings_raw
    -> bookings_bronze   (raw ingest, no transformation)
    -> bookings_silver   (derives days_travel_after_wedding)
        -> test_no_null_dates         [expectation]
        -> test_honeymoon_coherence   [expectation]
    -> bookings_gold     (aggregated by package_type and destination)
```

All models run on an isolated branch. The expectations run inline before Gold materializes. If either expectation fails, the job status is FAILED and the branch is never merged. Main stays clean with no rollback required.

## What Write-Audit-Publish Means Here

Traditional pipelines write to production first and validate after. The audit is a post-mortem. By the time it fires, the data is already live.

The WAP pattern inverts this:

1. Write to a branch, not to main
2. Audit inline as part of the pipeline run
3. Publish (merge to main) only if all expectations pass

In `wap.py`, this is four lines of logic:

```python
state = client.run(project_dir=".", ref=BRANCH, strict="on")

if str(state.job_status).lower() != "success":
    print(f"Pipeline failed on branch {BRANCH} -- main is untouched.")
else:
    client.merge_branch(source_ref=BRANCH, into_branch="main")
```

## Repository Structure

```
.
├── models.py              # Bauplan pipeline: Bronze, Silver, Gold + expectations
├── wap.py                 # WAP loop: run on branch, merge only on success
├── generate-bookings.py   # Generates 5000 synthetic bookings with seeded bugs
├── bauplan_project.yaml   # Bauplan project config
├── data/
│   └── bookings_raw.csv   # Generated dataset (gitignored in production use)
└── presentation/
    └── shane_wap_bauplan_v2.pptx
```

## Setup

**Requirements**: Python 3.12+, a Bauplan account, AWS credentials with S3 access for initial data import.

```bash
python -m venv venv
source venv/bin/activate
pip install bauplan

# Authenticate
bauplan config set api_key YOUR_API_KEY --profile YOUR_PROFILE
export BAUPLAN_PROFILE=YOUR_PROFILE
```

**Generate the dataset:**

```bash
python generate-bookings.py
# Writes data/bookings_raw.csv (5000 rows, two seeded bug types)
```

**Upload to S3 and create the Bauplan table:**

```bash
aws s3 cp data/bookings_raw.csv s3://YOUR_BUCKET/bookings_raw.csv
bauplan table create bookings_raw --search-uri s3://YOUR_BUCKET/bookings_raw.csv
```

**Create your working branch:**

```bash
bauplan checkout -b YOUR_USERNAME.wap-demo
```

**Run the WAP loop:**

```bash
python wap.py
```

With the buggy dataset, the output is:

```
Job status: FAILED
Pipeline failed on branch YOUR_USERNAME.wap-demo -- main is untouched.
```

After filtering the bad rows and reimporting clean data, rerun and the output is:

```
Job status: SUCCESS
All checks passed. Branch YOUR_USERNAME.wap-demo merged to main.
```

## Bauplan Version

Tested on `bauplan 0.1.11` (macOS aarch64).

## Author

Pavan Kumar
MSDS, University of Washington Seattle
