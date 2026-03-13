"""
app.py — Interface Flask du Scraper de Veille Concurrentielle
"""

from flask import Flask, render_template, request, send_file
import os

from database  import init_db, sauvegarder, tous_les_prix
from scraper   import lancer_scan
from analyseur import analyser, exporter_csv

app = Flask(__name__)
init_db()  # Crée la base SQLite au démarrage


# ─────────────────────────────────────────────
#  ROUTES
# ─────────────────────────────────────────────

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html", resultat=None, erreur=None)


@app.route("/scanner", methods=["POST"])
def scanner():
    produit        = request.form.get("produit", "").strip()
    prix_client    = request.form.get("prix_client", "").strip()
    nom_entreprise = request.form.get("nom_entreprise", "Vous").strip()
    mode_demo      = request.form.get("mode_demo") == "on"

    # Validation
    if not produit:
        return render_template("index.html", erreur="Merci d'entrer un nom de produit.", resultat=None)
    try:
        prix_client = float(prix_client)
    except ValueError:
        return render_template("index.html", erreur="Le prix doit être un nombre.", resultat=None)

    # Lancer le scan
    cibles = []  # En mode réel, l'utilisateur fournirait des URLs ici
    resultats_bruts = lancer_scan(produit, cibles, mode_demo=mode_demo)

    if not resultats_bruts:
        return render_template("index.html", erreur="Aucun résultat. Activez le mode démo pour tester.", resultat=None)

    # Analyse
    analyse = analyser(resultats_bruts, prix_client, nom_entreprise)

    if "erreur" in analyse:
        return render_template("index.html", erreur=analyse["erreur"], resultat=None)

    # Sauvegarder dans SQLite
    for r in resultats_bruts:
        if r.get("prix"):
            sauvegarder(
                produit    = produit,
                concurrent = r["concurrent"],
                url        = r.get("url", ""),
                prix       = r["prix"],
                disponible = r.get("disponible", True),
                note       = ""
            )

    # Générer le CSV
    chemin_csv = exporter_csv(produit, resultats_bruts, analyse)

    return render_template(
        "index.html",
        resultat       = analyse,
        produit        = produit,
        prix_client    = prix_client,
        nom_entreprise = nom_entreprise,
        chemin_csv     = chemin_csv,
        erreur         = None,
    )


@app.route("/historique/<produit>")
def historique(produit):
    lignes = tous_les_prix(produit)
    return render_template("index.html", historique=lignes, produit_hist=produit, resultat=None, erreur=None)


@app.route("/telecharger/<path:nom_fichier>")
def telecharger(nom_fichier):
    chemin = os.path.join("exports", nom_fichier)
    if os.path.exists(chemin):
        return send_file(chemin, as_attachment=True)
    return "Fichier introuvable", 404


# ─────────────────────────────────────────────
#  LANCEMENT
# ─────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, port=5001)