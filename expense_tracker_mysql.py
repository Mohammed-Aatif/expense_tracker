#!/usr/bin/env python3
"""Personal Expense Tracker - MySQL version.

Setup:  py -m pip install mysql-connector-python  
Then edit DB_CONFIG below (host/user/password) or set the environment
variables MYSQL_HOST, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE.

Usage:
  py expense_tracker_mysql.py add 250 food "Lunch"
  py expense_tracker_mysql.py list --month 2026-12
  py expense_tracker_mysql.py summary
  py expense_tracker_mysql.py delete 3
  py expense_tracker_mysql.py export expenses.csv
"""
import argparse
import csv
import os
import sys
from datetime import date, datetime

try:
    import mysql.connector
except ImportError:
    sys.exit("mysql-connector-python is not installed. Run: py -m pip install mysql-connector-python")

DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "localhost"),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", "password"),
}
DB_NAME = os.environ.get("MYSQL_DATABASE", "expense_db")


def connect():
    # 1) connect to the server and make sure the database exists
    server = mysql.connector.connect(**DB_CONFIG)
    cur = server.cursor()
    cur.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_NAME}`")
    cur.close()
    server.close()

    # 2) connect to the database and make sure the table exists
    conn = mysql.connector.connect(database=DB_NAME, **DB_CONFIG)
    cur = conn.cursor()
    cur.execute(
        """CREATE TABLE IF NOT EXISTS expenses (
               id INT AUTO_INCREMENT PRIMARY KEY,
               date DATE NOT NULL,
               amount DECIMAL(12,2) NOT NULL CHECK (amount > 0),
               category VARCHAR(50) NOT NULL,
               note VARCHAR(255) DEFAULT ''
           )"""
    )
    conn.commit()
    cur.close()
    return conn


def valid_date(s):
    try:
        return datetime.strptime(s, "%Y-%m-%d").strftime("%Y-%m-%d")
    except ValueError:
        raise argparse.ArgumentTypeError("use YYYY-MM-DD")


def valid_month(s):
    try:
        return datetime.strptime(s, "%Y-%m").strftime("%Y-%m")
    except ValueError:
        raise argparse.ArgumentTypeError("use YYYY-MM")


def positive_amount(s):
    try:
        v = float(s)
    except ValueError:
        raise argparse.ArgumentTypeError("amount must be a number")
    if v <= 0:
        raise argparse.ArgumentTypeError("amount must be greater than 0")
    return v


def query(conn, sql, params=()):
    cur = conn.cursor(dictionary=True)
    cur.execute(sql, params)
    rows = cur.fetchall()
    cur.close()
    return rows


def cmd_add(conn, a):
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO expenses (date, amount, category, note) VALUES (%s, %s, %s, %s)",
        (a.date, a.amount, a.category.lower(), a.note),
    )
    conn.commit()
    print(f"Added #{cur.lastrowid}: {a.amount:.2f} on {a.category.lower()} ({a.date})")
    cur.close()


def _filters(a):
    where, params = [], []
    if getattr(a, "month", None):
        where.append("DATE_FORMAT(date, '%%Y-%%m') = %s")
        params.append(a.month)
    if getattr(a, "category", None):
        where.append("category = %s")
        params.append(a.category.lower())
    clause = (" WHERE " + " AND ".join(where)) if where else ""
    return clause, params


def cmd_list(conn, a):
    clause, params = _filters(a)
    rows = query(conn, f"SELECT * FROM expenses{clause} ORDER BY date DESC, id DESC", params)
    if not rows:
        print("No expenses found.")
        return
    print(f"{'ID':>4}  {'Date':<10}  {'Amount':>10}  {'Category':<12}  Note")
    print("-" * 60)
    for r in rows:
        print(f"{r['id']:>4}  {str(r['date']):<10}  {float(r['amount']):>10.2f}  {r['category']:<12}  {r['note']}")
    print("-" * 60)
    print(f"{'Total':>16}  {sum(float(r['amount']) for r in rows):>10.2f}")


def cmd_summary(conn, a):
    clause, params = _filters(a)
    rows = query(
        conn,
        f"SELECT category, SUM(amount) AS total, COUNT(*) AS n FROM expenses{clause} "
        "GROUP BY category ORDER BY total DESC",
        params,
    )
    if not rows:
        print("No expenses found.")
        return
    grand = sum(float(r["total"]) for r in rows)
    print(f"Summary{' for ' + a.month if a.month else ''}")
    print(f"{'Category':<14}{'Total':>10}{'%':>7}  {'#':>3}")
    for r in rows:
        total = float(r["total"])
        pct = total / grand * 100
        print(f"{r['category']:<14}{total:>10.2f}{pct:>6.1f}%  {r['n']:>3}  {'#' * int(pct // 5)}")
    print(f"{'TOTAL':<14}{grand:>10.2f}")


def cmd_delete(conn, a):
    cur = conn.cursor()
    cur.execute("DELETE FROM expenses WHERE id = %s", (a.id,))
    conn.commit()
    print(f"Deleted #{a.id}." if cur.rowcount else f"No expense with id {a.id}.")
    cur.close()


def cmd_export(conn, a):
    rows = query(conn, "SELECT * FROM expenses ORDER BY date, id")
    with open(a.file, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "date", "amount", "category", "note"])
        for r in rows:
            w.writerow([r["id"], r["date"], float(r["amount"]), r["category"], r["note"]])
    print(f"Exported {len(rows)} expenses to {a.file}")


def build_parser():
    p = argparse.ArgumentParser(description="Personal expense tracker (MySQL)")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("add", help="add an expense")
    s.add_argument("amount", type=positive_amount)
    s.add_argument("category")
    s.add_argument("note", nargs="?", default="")
    s.add_argument("--date", type=valid_date, default=date.today().isoformat())
    s.set_defaults(func=cmd_add)

    s = sub.add_parser("list", help="list expenses")
    s.add_argument("--month", type=valid_month)
    s.add_argument("--category")
    s.set_defaults(func=cmd_list)

    s = sub.add_parser("summary", help="totals by category")
    s.add_argument("--month", type=valid_month)
    s.set_defaults(func=cmd_summary)

    s = sub.add_parser("delete", help="delete an expense by id")
    s.add_argument("id", type=int)
    s.set_defaults(func=cmd_delete)

    s = sub.add_parser("export", help="export all expenses to CSV")
    s.add_argument("file")
    s.set_defaults(func=cmd_export)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        conn = connect()
    except mysql.connector.Error as e:
        sys.exit(f"Could not connect to MySQL: {e}\nCheck that the server is running and DB_CONFIG has the right user/password.")
    try:
        args.func(conn, args)
    finally:
        conn.close()


if __name__ == "__main__":
    main()