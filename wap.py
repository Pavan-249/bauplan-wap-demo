import bauplan

BRANCH = "pavan-249.wap-demo"

client = bauplan.Client()

state = client.run(
    project_dir=".",
    ref=BRANCH,
    strict="on",
)

print(f"Job status: {state.job_status}")

if str(state.job_status).lower() != "success":
    print(f"Pipeline failed on branch {BRANCH} — main is untouched.")
else:
    client.merge_branch(
        source_ref=BRANCH,
        into_branch="main",
    )
    print(f"All checks passed. Branch {BRANCH} merged to main.")