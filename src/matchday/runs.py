"""One row in ops.pipeline_runs per execution."""

import psycopg


def start_run(conn: psycopg.Connection, source: str) -> int:
    row = conn.execute(
        """
        INSERT INTO ops.pipeline_runs (source, status)
        VALUES (%s, 'running')
        RETURNING run_id
        """,
        (source,),
    ).fetchone()
    if row is None:
        raise RuntimeError("pipeline_runs insert did not return a run_id")
    return int(row[0])


def finish_run(
    conn: psycopg.Connection,
    run_id: int,
    status: str,
    loaded_rows: int,
    detail: str,
) -> None:
    conn.execute(
        """
        UPDATE ops.pipeline_runs
        SET status = %s,
            finished_at = now(),
            loaded_rows = %s,
            detail = %s
        WHERE run_id = %s
        """,
        (status, loaded_rows, detail, run_id),
    )
