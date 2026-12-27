# 0009: Backups

Date: 2026-12-27 · Status: Accepted

## Situation

The inventory is one small database file. Copying the file while Hermes writes to it can give a broken copy.

## Decision

- `hermes beverages backup` copies the database with SQLite's backup function, checks the copy, and only then gives it its
  final name, `backups/YYYY-MM-DD.db`. A second copy on a day replaces the first.
- The newest 14 are kept, counted and not by age. Old ones are only deleted after a new one succeeded.
- `hermes beverages setup` creates one Hermes cron job at 04:10 that runs without a language model.
- The job prints nothing on success, so Hermes sends nothing. On failure it ends with an error code. Hermes then sends a
  message that the job failed, shows it as failed, and keeps the error text in the job's output.
- Failures go to Hermes' home channel, unless `--deliver` names another target.

## Consequences

- To restore, copy one file back.
- If the job pauses for weeks, the old backups stay. If the database is damaged, the good backups stay too.
- The backups are on the same disk. They do not replace a server backup.
- Deleted entries stay in the backups for up to 14 more runs.
- Without a home channel, a failure is only visible in Hermes' list of jobs.

## Rejected

- **Printing the error and ending normally.** The message would then contain the reason, but Hermes would list the job as
  successful. A failed backup should look like one everywhere.
- **Creating the job during installation.** Nobody expects an installation to start scheduled jobs.
- **Compressed or uploaded backups.** The file is small, and uploading belongs to the server's backup.
