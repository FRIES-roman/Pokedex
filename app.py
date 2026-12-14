from pathlib import Path
import click
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash
from data_uzivatele import uzivatele
from models.user import User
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
    pokemons = [
        {"name": "Pikachu", "type": "Electric", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png", "description": "Znaková Pokémon, který uvolňuje elektrické náboje."},
        {"name": "Charmander", "type": "Fire", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/4.png", "description": "Ohnivý ještěrčí Pokémon s plamenem na ocasu."},
        {"name": "Squirtle", "type": "Water", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/7.png", "description": "Vodní želvovitý Pokémon, který stříká proud vody."},
        {"name": "Bulbasaur", "type": "Grass", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/1.png", "description": "Travní Pokémon s cibulí na zádech."},
        {"name": "Eevee", "type": "Normal", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/133.png", "description": "Adaptabilní Pokémon s mnoha možnostmi evoluce."},
        {"name": "Mewtwo", "type": "Psychic", "image": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/150.png", "description": "Mocný psychický Pokémon vytvořený geneticky."},
    ]
    return render_template("katalog.html", pokemons=pokemons)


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
            # Přihlásit se lze e-mailem nebo přezdívkou
            if (u.email == uzivatel or u.nickname == uzivatel) and u.over_heslo(heslo):
                session["user_id"] = u.id
                session["user_name"] = u.nickname
                session["user_role"] = u.role
                flash("Úspěšně jste se přihlásili.", "success")
                return redirect(url_for("index"))

        flash("Nesprávné uživatelské jméno nebo heslo.", "danger")

    return render_template("auth/login.html")


# 6. Registrace
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        jmeno = request.form.get("jmeno", "").strip()
        prijmeni = request.form.get("prijmeni", "").strip()
        email = request.form.get("email", "").strip()
        nickname = request.form.get("nickname", "").strip()
        heslo = request.form.get("password")

        if not all((jmeno, prijmeni, email, nickname, heslo)):
            flash("Všechna pole jsou povinná.", "danger")
            return render_template("auth/register.html")

        # Kontrola duplicity e-mailu
        if any(u.email == email for u in uzivatele):
            flash("Účet s tímto e-mailem už existuje.", "danger")
            return render_template("auth/register.html")

        nove_id = max((u.id for u in uzivatele), default=0) + 1
        novy_uzivatel = User(
            nove_id, jmeno, prijmeni, email, nickname,
            generate_password_hash(heslo)
        )
        uzivatele.append(novy_uzivatel)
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