import sqlite3

import pytest

from nl_sql_agent.read_only import QueryRejected, open_read_only, run_select


def test_select_returns_rows(db_path):
    result = run_select(db_path, "SELECT COUNT(*) AS n FROM patients")
    assert result == {"columns": ["n"], "rows": [[10]], "truncated": False}


def test_like_cte_and_subquery_are_allowed(db_path):
    sql = """
    WITH women AS (SELECT id FROM patients WHERE gender LIKE 'f')
    SELECT COUNT(*) FROM (SELECT id FROM women)
    """
    assert run_select(db_path, sql)["rows"] == [[5]]


def test_rows_are_truncated(db_path):
    result = run_select(db_path, "SELECT id FROM patients", max_rows=3)
    assert len(result["rows"]) == 3
    assert result["truncated"] is True


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "EXPLAIN SELECT 1",
        "DELETE FROM patients",
        "DROP TABLE patients",
        "UPDATE patients SET gender = 'X'",
        "INSERT INTO patients (id) VALUES ('new')",
        "CREATE TABLE stolen (x)",
        "PRAGMA table_info(patients)",
        "ATTACH DATABASE 'other.db' AS other",
        "SELECT * FROM sqlite_master",
        "SELECT load_extension('evil')",
        "SELECT randomblob(1000000000)",
        "SELECT 1; DROP TABLE patients",
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c) SELECT COUNT(*) FROM c",
    ],
)
def test_dangerous_queries_are_refused(db_path, sql):
    with pytest.raises(QueryRejected):
        run_select(db_path, sql)


def test_database_is_unchanged_after_attacks(db_path):
    with pytest.raises(QueryRejected):
        run_select(db_path, "DELETE FROM patients")
    assert run_select(db_path, "SELECT COUNT(*) FROM patients")["rows"] == [[10]]


def test_slow_query_is_stopped(db_path):
    sql = "SELECT COUNT(*) FROM patients a, patients b, patients c, patients d, patients e"
    with pytest.raises(QueryRejected):
        run_select(db_path, sql, timeout_seconds=-1)


def test_too_long_query_is_refused(db_path):
    with pytest.raises(QueryRejected):
        run_select(db_path, "SELECT 1 " + " " * 5000)


LIMIT = 4000  # deliberately not imported from read_only: the test pins the value


def _query_of_length(n: int) -> str:
    # "SELECT '" (8) + (n - 9) x + "'" (1) = n characters, no whitespace at the edges
    return "SELECT '" + "x" * (n - 9) + "'"


def test_query_of_exactly_4000_chars_runs(db_path):
    sql = _query_of_length(LIMIT)
    assert len(sql) == LIMIT
    assert run_select(db_path, sql)["rows"] == [["x" * (LIMIT - 9)]]


def test_query_of_4001_chars_is_refused(db_path):
    sql = _query_of_length(LIMIT + 1)
    assert len(sql) == LIMIT + 1 and sql == sql.strip()
    with pytest.raises(QueryRejected, match="4000"):
        run_select(db_path, sql)


@pytest.mark.parametrize("pad", ["leading", "trailing"])
def test_limit_counts_surrounding_whitespace(db_path, pad):
    # 4000 characters after strip, 4001 raw: must be refused.
    core = _query_of_length(LIMIT)
    sql = " " + core if pad == "leading" else core + " "
    assert len(sql) == LIMIT + 1 and len(sql.strip()) == LIMIT
    with pytest.raises(QueryRejected, match="4000"):
        run_select(db_path, sql)



def test_connection_is_read_only_even_without_the_authorizer(db_path):
    """Tests the mode=ro layer alone: no prefix check, no authorizer."""
    conn = open_read_only(db_path)
    try:
        with pytest.raises(sqlite3.OperationalError, match="readonly"):
            conn.execute("DELETE FROM patients")
    finally:
        conn.close()
    assert run_select(db_path, "SELECT COUNT(*) FROM patients")["rows"] == [[10]]