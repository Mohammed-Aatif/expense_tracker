# ---------------------------------------------------------------
#  PERSONAL EXPENSE TRACKER - WEBSITE VERSION (Flask + MySQL)
# ---------------------------------------------------------------
#  Run with:   py app.py
#  Then open:  http://127.0.0.1:5000   in your browser
# ---------------------------------------------------------------

from datetime import date

import mysql.connector
from flask import Flask, redirect, render_template_string, request, url_for

# ---------- SETTINGS: change the password to your own ----------
HOST = "localhost"
USER = "root"
PASSWORD = "password" 
DATABASE = "expense_db"

app = Flask(__name__)


# ---------- connect to MySQL (and create database/table if needed) ----------
def get_connection():
    server = mysql.connector.connect(host=HOST, user=USER, password=PASSWORD)
    cursor = server.cursor()
    cursor.execute("CREATE DATABASE IF NOT EXISTS " + DATABASE)
    cursor.close()
    server.close()

    conn = mysql.connector.connect(
        host=HOST, user=USER, password=PASSWORD, database=DATABASE
    )
    cursor = conn.cursor()
    cursor.execute(
        """CREATE TABLE IF NOT EXISTS expenses (
               id INT AUTO_INCREMENT PRIMARY KEY,
               date DATE,
               amount DECIMAL(10,2),
               category VARCHAR(50),
               note VARCHAR(255)
           )"""
    )
    conn.commit()
    cursor.close()
    return conn


# ---------- the web page (HTML) ----------
PAGE = """
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Expense Tracker</title>
  <style>
    body { font-family: Arial, sans-serif; background: #f4f6f8; margin: 0; padding: 20px; color: #222; }
    .box { max-width: 800px; margin: auto; }
    h1 { text-align: center; }
    .card { background: white; border-radius: 8px; padding: 16px; margin-bottom: 16px;
            box-shadow: 0 1px 4px rgba(0,0,0,0.1); }
    form.add { display: flex; flex-wrap: wrap; gap: 8px; }
    input { padding: 8px; border: 1px solid #bbb; border-radius: 4px; flex: 1; min-width: 120px; }
    button { padding: 8px 14px; border: none; border-radius: 4px; background: #2d7ff9;
             color: white; cursor: pointer; }
    button.del { background: #d9534f; padding: 4px 10px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { text-align: left; padding: 8px; border-bottom: 1px solid #e3e3e3; }
    .total { font-weight: bold; }
    .error { color: #d9534f; margin: 0 0 10px 0; }
  </style>
</head>
<body>
<div class="box">
  <h1>Personal Expense Tracker</h1>

  <div class="card">
    <h3>Add an expense</h3>
    {% if error %}<p class="error">{{ error }}</p>{% endif %}
    <form class="add" method="post" action="{{ url_for('add') }}">
      <input type="number" step="0.01" name="amount" placeholder="Amount" required>
      <input type="text" name="category" placeholder="Category (food, travel...)" required>
      <input type="text" name="note" placeholder="Note (optional)">
      <input type="date" name="day" value="{{ today }}">
      <button type="submit">Add</button>
    </form>
  </div>

  <div class="card">
    <h3>Total by category</h3>
    {% if summary %}
    <table>
      <tr><th>Category</th><th>Total</th></tr>
      {% for row in summary %}
      <tr><td>{{ row[0] }}</td><td>{{ "%.2f"|format(row[1]) }}</td></tr>
      {% endfor %}
    </table>
    {% else %}<p>No expenses yet.</p>{% endif %}
  </div>

  <div class="card">
    <h3>All expenses</h3>
    {% if expenses %}
    <table>
      <tr><th>ID</th><th>Date</th><th>Amount</th><th>Category</th><th>Note</th><th></th></tr>
      {% for e in expenses %}
      <tr>
        <td>{{ e[0] }}</td><td>{{ e[1] }}</td><td>{{ "%.2f"|format(e[2]) }}</td>
        <td>{{ e[3] }}</td><td>{{ e[4] }}</td>
        <td>
          <form method="post" action="{{ url_for('delete', expense_id=e[0]) }}">
            <button class="del" type="submit">Delete</button>
          </form>
        </td>
      </tr>
      {% endfor %}
      <tr class="total"><td colspan="2">Total spent</td><td colspan="4">{{ "%.2f"|format(total) }}</td></tr>
    </table>
    {% else %}<p>No expenses yet.</p>{% endif %}
  </div>
</div>
</body>
</html>
"""


# ---------- PAGE 1: show everything ----------
@app.route("/")
def home():
    error = request.args.get("error", "")
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id, date, amount, category, note FROM expenses ORDER BY date DESC, id DESC")
    expenses = cursor.fetchall()

    cursor.execute(
        "SELECT category, SUM(amount) FROM expenses GROUP BY category ORDER BY SUM(amount) DESC"
    )
    summary = cursor.fetchall()

    cursor.close()
    conn.close()

    total = sum(float(e[2]) for e in expenses)
    return render_template_string(
        PAGE, expenses=expenses, summary=summary, total=total,
        today=str(date.today()), error=error,
    )


# ---------- ADD an expense (runs when the form is submitted) ----------
@app.route("/add", methods=["POST"])
def add():
    try:
        amount = float(request.form["amount"])
    except ValueError:
        return redirect(url_for("home", error="Amount must be a number."))
    if amount <= 0:
        return redirect(url_for("home", error="Amount must be greater than 0."))

    category = request.form["category"].strip().lower()
    note = request.form.get("note", "")
    day = request.form.get("day") or str(date.today())

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO expenses (date, amount, category, note) VALUES (%s, %s, %s, %s)",
        (day, amount, category, note),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for("home"))


# ---------- DELETE an expense ----------
@app.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
    conn.commit()
    cursor.close()
    conn.close()
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)