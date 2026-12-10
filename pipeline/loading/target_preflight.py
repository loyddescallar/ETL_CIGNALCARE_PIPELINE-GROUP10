"""Mandatory target checks for controlled loading."""

from pipeline.loading import load_s01 as L


def require(condition, message):
    if not condition:
        raise ValueError(message)


def expected_columns():
    details = [
        (
            name,
            "integer" if name in L.INTS else
            "timestamp without time zone"
            if name == "created_at" else "text",
            "YES" if name in L.NULLABLE else "NO"
        )
        for name in L.COLS
    ] + [("batch_id", "text", "NO")]

    audit = [
        (name, "text", "NO")
        for name in (
            "batch_id run_id transformation_run_id "
            "batch_window table_name load_type"
        ).split()
    ]

    audit += [
        ("started_at", "timestamp with time zone", "NO"),
        ("finished_at", "timestamp with time zone", "NO"),
        ("duration_seconds", "double precision", "NO")
    ]

    audit += [
        (name, "integer", "NO")
        for name in (
            "records_received records_inserted "
            "records_updated records_rejected"
        ).split()
    ]

    audit += [
        (name, "text", "NO")
        for name in (
            "status pre_load_result post_load_result "
            "load_code_version output_sha256"
        ).split()
    ]

    return {
        "troubleshoot_outcomes": details,
        "load_log": audit
    }


def validate_columns(actual):
    require(
        actual == expected_columns(),
        "Physical target schema mismatch"
    )


def verify_target(cur):
    actual = {}

    for table in expected_columns():
        cur.execute("""
            SELECT column_name, data_type, is_nullable
            FROM information_schema.columns
            WHERE table_schema = 'warehouse'
              AND table_name = %s
            ORDER BY ordinal_position
        """, (table,))

        actual[table] = cur.fetchall()

    validate_columns(actual)

    for table, key in [
        ("troubleshoot_outcomes", "id"),
        ("load_log", "batch_id")
    ]:
        cur.execute("""
            SELECT pg_get_constraintdef(c.oid)
            FROM pg_constraint c
            JOIN pg_class t ON t.oid = c.conrelid
            JOIN pg_namespace n ON n.oid = t.relnamespace
            WHERE n.nspname = 'warehouse'
              AND t.relname = %s
              AND c.contype = 'p'
              AND c.convalidated
        """, (table,))

        require(
            cur.fetchall() == [(f"PRIMARY KEY ({key})",)],
            f"Primary key mismatch: {table}"
        )

        cur.execute("""
            SELECT
                has_schema_privilege('warehouse', 'USAGE')
                AND has_table_privilege(%s, 'SELECT')
                AND has_table_privilege(%s, 'INSERT')
        """, ("warehouse." + table, "warehouse." + table))

        require(
            cur.fetchone()[0],
            f"Insufficient privileges: {table}"
        )

    cur.execute("""
        SELECT EXISTS (
            SELECT 1 FROM pg_indexes
            WHERE schemaname = 'warehouse'
              AND tablename = 'troubleshoot_outcomes'
              AND indexname = 'troubleshoot_batch_idx'
        )
    """)

    require(cur.fetchone()[0], "Missing batch index")

    cur.execute("""
        SELECT EXISTS (
            SELECT 1 FROM pg_constraint c
            JOIN pg_class t ON t.oid = c.conrelid
            JOIN pg_namespace n ON n.oid = t.relnamespace
            WHERE n.nspname = 'warehouse'
              AND t.relname = 'troubleshoot_outcomes'
              AND c.conname = 'positive_steps'
              AND c.contype = 'c'
              AND c.convalidated
        )
    """)

    require(cur.fetchone()[0], "Missing step-count constraint")

    print("PASS: Automated target catalog preflight")
