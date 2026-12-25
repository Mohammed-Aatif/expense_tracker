# ---------------------------------------------------------------
#  PERSONAL EXPENSE TRACKER  (Python + MySQL, menu based)
# ---------------------------------------------------------------
#  What it does:
#    1. Add an expense
#    2. View all expenses
#    3. Show total spending by category
#    4. Delete an expense
#    5. Exit
# ---------------------------------------------------------------

import mysql.connector          # lets Python talk to MySQL
from datetime import date       # used to get today's date

# ---------- SETTINGS: change the password to your own ----------
HOST = "localhost"
USER = "root"
PASSWORD = "password"
DATABASE = "expense_db"


# ---------- STEP 1: connect to MySQL and prepare the table ----------
def connect_db():
    # First connect to the MySQL server (no database yet)
    server = mysql.connector.connect(host=HOST, user=USER, password=PASSWORD)
    cursor = server.cursor()
    # Create our database if it does not exist yet
    cursor.execute("CREATE DATABASE IF NOT EXISTS " + DATABASE)
    cursor.close()
    server.close()

    # Now connect to our database
    conn = mysql.connector.connect(
        host=HOST, user=USER, password=PASSWORD, database=DATABASE
    )
    cursor = conn.cursor()
    # Create the table if it does not exist yet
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


# ---------- OPTION 1: add an expense ----------
def add_expense(conn):
    try:
        amount = float(input("Amount: "))
    except ValueError:
        print("Please enter a number for the amount.")
        return
    if amount <= 0:
        print("Amount must be greater than 0.")
        return

    category = input("Category (food, travel, bills...): ").lower()
    note = input("Note (optional): ")
    day = input("Date YYYY-MM-DD (press Enter for today): ")
    if day == "":
        day = str(date.today())

    cursor = conn.cursor()
    # %s are placeholders: MySQL fills them in safely with our values
    cursor.execute(
        "INSERT INTO expenses (date, amount, category, note) VALUES (%s, %s, %s, %s)",
        (day, amount, category, note),
    )
    conn.commit()          # commit = save the change permanently
    cursor.close()
    print("Expense added!")


# ---------- OPTION 2: view all expenses ----------
def view_expenses(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT id, date, amount, category, note FROM expenses ORDER BY date DESC")
    rows = cursor.fetchall()       # get all the rows
    cursor.close()

    if len(rows) == 0:
        print("No expenses yet.")
        return

    print("\nID   Date        Amount     Category     Note")
    print("-" * 55)
    total = 0
    for row in rows:
        print(f"{row[0]:<4} {str(row[1]):<11} {float(row[2]):<10.2f} {row[3]:<12} {row[4]}")
        total = total + float(row[2])
    print("-" * 55)
    print(f"Total spent: {total:.2f}")


# ---------- OPTION 3: total by category ----------
def show_summary(conn):
    cursor = conn.cursor()
    # SUM adds up the amounts; GROUP BY does it once for each category
    cursor.execute(
        "SELECT category, SUM(amount) FROM expenses GROUP BY category ORDER BY SUM(amount) DESC"
    )
    rows = cursor.fetchall()
    cursor.close()

    if len(rows) == 0:
        print("No expenses yet.")
        return

    print("\nCategory        Total")
    print("-" * 25)
    for row in rows:
        print(f"{row[0]:<15} {float(row[1]):.2f}")


# ---------- OPTION 4: delete an expense ----------
def delete_expense(conn):
    try:
        expense_id = int(input("Enter the ID to delete: "))
    except ValueError:
        print("Please enter a number.")
        return

    cursor = conn.cursor()
    cursor.execute("DELETE FROM expenses WHERE id = %s", (expense_id,))
    conn.commit()
    if cursor.rowcount > 0:
        print("Deleted.")
    else:
        print("No expense with that ID.")
    cursor.close()


# ---------- MAIN PROGRAM: show the menu again and again ----------
def main():
    try:
        conn = connect_db()
    except mysql.connector.Error as error:
        print("Could not connect to MySQL:", error)
        print("Check that MySQL is running and the password is correct.")
        return

    while True:
        print("\n===== EXPENSE TRACKER =====")
        print("1. Add expense")
        print("2. View all expenses")
        print("3. Total by category")
        print("4. Delete an expense")
        print("5. Exit")
        choice = input("Enter your choice (1-5): ")

        if choice == "1":
            add_expense(conn)
        elif choice == "2":
            view_expenses(conn)
        elif choice == "3":
            show_summary(conn)
        elif choice == "4":
            delete_expense(conn)
        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Please enter 1 to 5.")

    conn.close()


main()