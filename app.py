from pathlib import Path
import click
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash
from data_uzivatele import uzivatele
from db.db import init_db, close_db, get_db

# Nastaví cestu ke složce 'instance' přímo vedle app.py
INSTANCE_SLOZKA = Path(__file__).resolve().parent / "instance"

app = Flask(__name__, instance_path=str(INSTANCE_SLOZKA))
app.secret_key = "tajny_klic_pokedex"


# 1. Úvodní stránka
@app.route("/")
def index():
    return render_template("index.html")


# 2. Katalog Pokémonů
@app.route("/katalog")
def katalog():
    return render_template("katalog.html")


# 3. Typy Pokémonů
@app.route("/typy")
def typy():
    return render_template("typy.html")


# 4. O aplikaci
@app.route("/about")
def about():
    return render_template("about.html")


# 5. Přihlášení
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        uzivatel = request.form.get("username")
        heslo = request.form.get("password")

        for u in uzivatele:
            if u.get("username") == uzivatel and u.get("password") == heslo:
                session["user"] = uzivatel
                flash("Úspěšně jste se přihlásili.", "success")
                return redirect(url_for("index"))

        flash("Nesprávné uživatelské jméno nebo heslo.", "danger")

    return render_template("auth/login.html")


# 6. Registrace
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        uzivatel = request.form.get("username")
        heslo = request.form.get("password")
        uzivatele.append({"username": uzivatel, "password": heslo})
        flash("Registrace proběhla úspěšně, nyní se přihlaste.", "success")
        return redirect(url_for("login"))

    return render_template("auth/register.html")


# 7. Administrace
@app.route("/admin")
def admin():
    return render_template("admin.html", uzivatele=uzivatele)


# 8. Odhlášení
@app.route("/logout")
def logout():
    session.clear()
    flash("Byli jste odhlášeni.", "info")
    return redirect(url_for("login"))


# Automatické uzavření databáze po dokončení požadavku
@app.teardown_appcontext
def teardown_db(exception):
    close_db(exception)


# Příkaz pro inicializaci databáze z terminálu
@app.cli.command("initdb")
def initdb():
    init_db()
    print("Databáze je připravena")


# Příkaz pro vytvoření administrátora z terminálu
@app.cli.command("create-admin")
def create_admin():
    db = get_db()

    email = click.prompt("E-mail administrátora").strip()
    if not email:
        raise click.ClickException("E-mail musí být vyplněný.")

    existujici = db.execute(
        "SELECT id FROM uzivatele WHERE email = ?",
        (email,)
    ).fetchone()

    if existujici is not None:
        raise click.ClickException("Účet s tímto e-mailem už existuje.")

    jmeno = click.prompt("Jméno").strip()
    prijmeni = click.prompt("Příjmení").strip()
    nickname = click.prompt("Přezdívka").strip()
    if not all((jmeno, prijmeni, nickname)):
        raise click.ClickException("Jméno, příjmení a přezdívka musí být vyplněné.")

    heslo = click.prompt(
        "Heslo",
        hide_input=True,
        confirmation_prompt="Zopakuj heslo"
    )

    sql = """
        INSERT INTO uzivatele
            (jmeno, prijmeni, email, nickname, role, password_hash)
        VALUES (?, ?, ?, ?, 'admin', ?)
        ON CONFLICT(email) DO NOTHING
    """

    with db:
        kurzor = db.execute(sql, (
            jmeno, prijmeni, email, nickname, generate_password_hash(heslo)
        ))

    if kurzor.rowcount == 0:
        raise click.ClickException("Účet s tímto e-mailem už existuje.")

    click.echo(f"Administrátor {email} byl vytvořen. ID: {kurzor.lastrowid}")


if __name__ == "__main__":
    app.run(debug=True)