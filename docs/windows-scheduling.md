# Windows local batch scheduling

Windows Task Scheduler is the proposed local demonstration alternative to Airflow following WSL initialization failures. The original Airflow DAGs are retained but not executed. The daily task runs at midnight local time under the current logged-in Windows account, with overlap prevention and a bounded runtime. It is not an unattended production deployment.

The historical demonstration validates the approved local extraction, transforms it, loads only the approved output and verifies the analytics. It refuses to replace a current nonhistorical snapshot. It does not connect to Supabase. Do not run the Airflow DAGs or direct warehouse writes concurrently. Each attempt produces a sanitized JSON receipt under ignored `state/windows_scheduled/`. A failed stage blocks the next stage. No automatic retries; review failure evidence before retrying. If an interruption leaves `execution.lock`, verify no task is running before removing that empty lock directory.

The runner also accepts `--mode live` using the existing explicit live-read guard. Fresh read-only source integration and activation of a live schedule are not established by the historical demonstration. Professor/team acceptance of the orchestration change is still required.
