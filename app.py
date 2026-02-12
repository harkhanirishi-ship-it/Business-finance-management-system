import sqlite3
from flask import Flask, render_template, request
from flask_sqlalchemy import SQLAlchemy
from config import Config
from flask import redirect


app = Flask(__name__)
app.config.from_object(Config)

db = SQLAlchemy(app)

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_tables():
    db = get_db()

    db.execute("DROP TABLE IF EXISTS clients")
    db.execute("DROP TABLE IF EXISTS invoices")
    db.execute("DROP TABLE IF EXISTS expenses")

    db.execute("""
        CREATE TABLE clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            company TEXT
        )
    """)

    db.execute("""
        CREATE TABLE invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER,
            amount REAL,
            date TEXT,
            status TEXT DEFAULT 'Unpaid',
            FOREIGN KEY (client_id) REFERENCES clients(id)
        )
    """)

    db.execute("""
        CREATE TABLE expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            amount REAL,
            date TEXT
        )
    """)

    db.commit()

create_tables()


@app.route("/")
def dashboard():
    db = get_db()

    total_clients = db.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    total_invoices = db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]

    revenue_received = db.execute(
        "SELECT SUM(amount) FROM invoices WHERE status='Paid'"
    ).fetchone()[0]

    pending_amount = db.execute(
        "SELECT SUM(amount) FROM invoices WHERE status='Unpaid'"
    ).fetchone()[0]

    total_expenses = db.execute(
        "SELECT SUM(amount) FROM expenses"
    ).fetchone()[0]

    revenue_received = revenue_received or 0
    pending_amount = pending_amount or 0
    total_expenses = total_expenses or 0

    net_profit = revenue_received - total_expenses

    return render_template(
        "dashboard.html",
        total_clients=total_clients,
        total_invoices=total_invoices,
        revenue_received=revenue_received,
        pending_amount=pending_amount,
        total_expenses=total_expenses,
        net_profit=net_profit)

@app.route("/clients", methods=["GET", "POST"])
def clients():
    db = get_db()

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        company = request.form["company"]

        db.execute(
            "INSERT INTO clients (name, email, company) VALUES (?, ?, ?)",
            (name, email, company)
        )
        db.commit()

    clients = db.execute("SELECT * FROM clients").fetchall()
    return render_template("clients.html", clients=clients)

@app.route("/delete_client/<int:id>")
def delete_client(id):
    db = get_db()
    db.execute("DELETE FROM clients WHERE id = ?", (id,))
    db.commit()
    return redirect("/clients")

@app.route("/edit_client/<int:id>", methods=["GET", "POST"])
def edit_client(id):
    db = get_db()

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        company = request.form["company"]

        db.execute(
            "UPDATE clients SET name=?, email=?, company=? WHERE id=?",
            (name, email, company, id)
        )
        db.commit()
        return redirect("/clients")

    client = db.execute("SELECT * FROM clients WHERE id=?", (id,)).fetchone()
    return render_template("edit_client.html", client=client)

@app.route("/invoices", methods=["GET", "POST"])
def invoices():
    db = get_db()

    if request.method == "POST":
        client_id = request.form["client_id"]
        amount = request.form["amount"]
        date = request.form["date"]
        status = request.form["status"]

        db.execute(
            "INSERT INTO invoices (client_id, amount, date,status) VALUES (?, ?, ?,?)",
            (client_id, amount, date, status)
        )
        db.commit()

    invoices = db.execute("""
        SELECT invoices.id, clients.name, invoices.amount, invoices.date, invoices.status
        FROM invoices
        JOIN clients ON invoices.client_id = clients.id
    """).fetchall()

    clients = db.execute("SELECT * FROM clients").fetchall()

    return render_template("invoices.html", invoices=invoices, clients=clients)

@app.route("/expenses", methods=["GET", "POST"])
def expenses():
    db = get_db()

    if request.method == "POST":
        title = request.form["title"]
        amount = request.form["amount"]
        date = request.form["date"]

        db.execute(
            "INSERT INTO expenses (title, amount, date) VALUES (?, ?, ?)",
            (title, amount, date)
        )
        db.commit()

    expenses = db.execute("SELECT * FROM expenses").fetchall()

    total_expense = db.execute(
        "SELECT SUM(amount) FROM expenses"
    ).fetchone()[0]

    total_expense = total_expense or 0

    return render_template(
        "expenses.html",
        expenses=expenses,
        total_expense=total_expense
    )

@app.route("/reports")
def reports():
    db = get_db()

    total_clients = db.execute("SELECT COUNT(*) FROM clients").fetchone()[0]
    total_invoices = db.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]

    revenue_received = db.execute(
        "SELECT SUM(amount) FROM invoices WHERE status = 'Paid'"
    ).fetchone()[0] or 0

    pending_revenue = db.execute(
        "SELECT SUM(amount) FROM invoices WHERE status = 'Unpaid'"
    ).fetchone()[0] or 0

    total_expenses = db.execute(
        "SELECT SUM(amount) FROM expenses"
    ).fetchone()[0] or 0

    net_profit = revenue_received - total_expenses

    recent_invoices = db.execute(
        "SELECT * FROM invoices ORDER BY date DESC LIMIT 5"
    ).fetchall()

    recent_expenses = db.execute(
        "SELECT * FROM expenses ORDER BY date DESC LIMIT 5"
    ).fetchall()

    profit_color = "green" if net_profit >= 0 else "red"


    return render_template(
        "reports.html",
        total_clients=total_clients,
        total_invoices=total_invoices,
        revenue_received=revenue_received,
        pending_revenue=pending_revenue,
        total_expenses=total_expenses,
        net_profit=net_profit,
        recent_invoices=recent_invoices,
        recent_expenses=recent_expenses
    )


if __name__ == "__main__":
    app.run(debug=True)




