"""
analyseur.py — Cerveau analytique
Transforme les données brutes en insights actionnables pour l'entreprise.
"""

import csv
import os
from datetime import datetime


# ─────────────────────────────────────────────
#  ANALYSE PRINCIPALE
# ─────────────────────────────────────────────

def analyser(resultats, prix_entreprise, nom_entreprise="Vous"):
    """
    Compare les prix des concurrents avec le prix de l'entreprise cliente.

    Retourne un dict complet avec :
    - classement des prix
    - prix moyen du marché
    - alertes générées
    - opportunités détectées
    """

    # Filtrer les résultats valides (prix non nul)
    valides = [r for r in resultats if r.get("prix") is not None]

    if not valides:
        return {"erreur": "Aucun prix récupéré. Vérifiez les URLs ou activez le mode démo."}

    # Ajouter l'entreprise cliente dans la liste pour comparaison
    tous = valides + [{
        "concurrent": nom_entreprise,
        "prix": prix_entreprise,
        "disponible": True,
        "url": "#",
        "nom": f"Votre produit",
        "est_client": True,
    }]

    prix_valides = [r["prix"] for r in tous if r.get("prix")]
    prix_moyen   = round(sum(prix_valides) / len(prix_valides))
    prix_min     = min(prix_valides)
    prix_max     = max(prix_valides)

    # Classer du moins cher au plus cher
    classement = sorted(tous, key=lambda x: x.get("prix") or float("inf"))
    rang_client = next((i+1 for i, r in enumerate(classement) if r.get("est_client")), None)

    # Écart avec le marché
    ecart_moyen = round(((prix_entreprise - prix_moyen) / prix_moyen) * 100, 1)
    ecart_min   = round(((prix_entreprise - prix_min)   / prix_min)   * 100, 1)

    # ── ALERTES ──────────────────────────────
    alertes = []

    # Alerte : trop cher par rapport au marché
    if ecart_moyen > 10:
        alertes.append({
            "type": "danger",
            "icone": "↑",
            "message": f"Votre prix est {ecart_moyen}% au-dessus de la moyenne du marché ({prix_moyen:,} FCFA)."
        })
    elif ecart_moyen > 5:
        alertes.append({
            "type": "warn",
            "icone": "⚠",
            "message": f"Votre prix est légèrement au-dessus de la moyenne ({ecart_moyen}%). Surveillez la situation."
        })

    # Alerte : concurrent moins cher
    moins_chers = [r for r in valides if r["prix"] < prix_entreprise]
    if moins_chers:
        meilleur = min(moins_chers, key=lambda x: x["prix"])
        diff = prix_entreprise - meilleur["prix"]
        alertes.append({
            "type": "danger",
            "icone": "↓",
            "message": f"{meilleur['concurrent']} est moins cher de {diff:,} FCFA ({round(diff/prix_entreprise*100, 1)}%)."
        })

    # Alerte : vous êtes le moins cher
    if rang_client == 1:
        alertes.append({
            "type": "ok",
            "icone": "★",
            "message": "Vous êtes le moins cher du marché. C'est un avantage concurrentiel fort."
        })

    # ── OPPORTUNITÉS ─────────────────────────
    opportunites = []

    # Rupture de stock chez un concurrent
    en_rupture = [r for r in valides if not r.get("disponible")]
    if en_rupture:
        noms = ", ".join(r["concurrent"] for r in en_rupture)
        opportunites.append({
            "type": "ok",
            "icone": "→",
            "message": f"{noms} est en rupture de stock. C'est le moment de lancer une promotion pour capter leurs clients."
        })

    # Concurrent très cher = marge possible
    tres_chers = [r for r in valides if r.get("prix") and r["prix"] > prix_entreprise * 1.15]
    if tres_chers:
        opportunites.append({
            "type": "blue",
            "icone": "→",
            "message": f"{len(tres_chers)} concurrent(s) pratiquent des prix 15%+ au-dessus du vôtre. Vous pouvez valoriser votre rapport qualité/prix."
        })

    # ── POSITIONNEMENT ────────────────────────
    if rang_client == 1:
        position_label = "Le moins cher"
        position_cls   = "ok"
    elif rang_client == len(tous):
        position_label = "Le plus cher"
        position_cls   = "bad"
    else:
        position_label = f"#{rang_client} sur {len(tous)}"
        position_cls   = "warn"

    return {
        "classement":      classement,
        "prix_moyen":      prix_moyen,
        "prix_min":        prix_min,
        "prix_max":        prix_max,
        "ecart_moyen":     ecart_moyen,
        "ecart_min":       ecart_min,
        "rang_client":     rang_client,
        "nb_concurrents":  len(valides),
        "alertes":         alertes,
        "opportunites":    opportunites,
        "position_label":  position_label,
        "position_cls":    position_cls,
        "en_rupture":      en_rupture,
        "prix_entreprise": prix_entreprise,
        "nom_entreprise":  nom_entreprise,
    }


# ─────────────────────────────────────────────
#  EXPORT CSV
# ─────────────────────────────────────────────

def exporter_csv(produit, resultats, analyse, dossier="exports"):
    """Génère un fichier CSV avec les résultats et l'analyse."""
    os.makedirs(dossier, exist_ok=True)
    date_str  = datetime.now().strftime("%Y%m%d_%H%M")
    nom_fichier = f"{dossier}/veille_{produit.replace(' ', '_')}_{date_str}.csv"

    with open(nom_fichier, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f, delimiter=";")

        # En-têtes
        writer.writerow(["Concurrent", "Prix (FCFA)", "Disponibilité", "Écart vs vous", "URL"])

        # Données
        for r in analyse["classement"]:
            prix   = r.get("prix", "N/A")
            dispo  = "En stock" if r.get("disponible") else "Rupture"
            if r.get("est_client"):
                ecart = "— (votre prix)"
            else:
                ecart = f"{round((r['prix'] - analyse['prix_entreprise']) / analyse['prix_entreprise'] * 100, 1)}%"
            writer.writerow([r["concurrent"], prix, dispo, ecart, r.get("url", "")])

        # Séparateur
        writer.writerow([])
        writer.writerow(["ANALYSE DU MARCHÉ"])
        writer.writerow(["Prix moyen",      analyse["prix_moyen"]])
        writer.writerow(["Prix minimum",    analyse["prix_min"]])
        writer.writerow(["Prix maximum",    analyse["prix_max"]])
        writer.writerow(["Votre position",  analyse["position_label"]])
        writer.writerow(["Écart / marché",  f"{analyse['ecart_moyen']}%"])

        writer.writerow([])
        writer.writerow(["ALERTES"])
        for a in analyse["alertes"]:
            writer.writerow([a["message"]])

        writer.writerow(["OPPORTUNITÉS"])
        for o in analyse["opportunites"]:
            writer.writerow([o["message"]])

    return nom_fichier