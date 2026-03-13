"""
scraper.py — Robot de collecte de prix
Visite les sites cibles et extrait : nom, prix, disponibilité.

IMPORTANT : Chaque site a une structure HTML différente.
Ce fichier contient des exemples pour Jumia et un site générique.
Pour ajouter un nouveau site, il suffit d'ajouter une fonction scrape_NOM().
"""

import requests
from bs4 import BeautifulSoup
import time
import re

# En-têtes pour se faire passer pour un navigateur normal
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.8",
}


# ─────────────────────────────────────────────
#  UTILITAIRES
# ─────────────────────────────────────────────

def nettoyer_prix(texte):
    """
    Extrait un nombre depuis un texte de prix.
    Ex : '125 000 FCFA' → 125000.0
         '1.200,50 F'   → 1200.5
    """
    if not texte:
        return None
    texte = texte.replace("\xa0", "").replace(" ", "").replace("\u202f", "")
    chiffres = re.sub(r"[^\d,.]", "", texte)
    chiffres = chiffres.replace(",", ".")
    # Si plusieurs points, garder seulement le dernier comme décimal
    if chiffres.count(".") > 1:
        parties = chiffres.split(".")
        chiffres = "".join(parties[:-1]) + "." + parties[-1]
    try:
        return float(chiffres)
    except ValueError:
        return None


def get_page(url, timeout=10):
    """Télécharge une page web et retourne un objet BeautifulSoup."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=timeout)
        response.raise_for_status()
        return BeautifulSoup(response.text, "lxml")
    except requests.exceptions.RequestException as e:
        print(f"  [ERREUR] Impossible d'accéder à {url} : {e}")
        return None


# ─────────────────────────────────────────────
#  SCRAPER JUMIA (Afrique de l'Ouest)
# ─────────────────────────────────────────────

def scrape_jumia(url):
    """
    Extrait le prix et la disponibilité d'une page produit Jumia.
    Fonctionne sur jumia.sn, jumia.ci, jumia.cm, etc.
    """
    soup = get_page(url)
    if not soup:
        return None

    resultat = {
        "concurrent": "Jumia",
        "url": url,
        "nom": None,
        "prix": None,
        "disponible": False,
        "erreur": None,
    }

    # Nom du produit
    nom_tag = soup.find("h1", class_="-fs20")
    if not nom_tag:
        nom_tag = soup.find("h1")
    if nom_tag:
        resultat["nom"] = nom_tag.get_text(strip=True)

    # Prix
    prix_tag = soup.find("span", class_="-b -ltr -tal -fs24")
    if not prix_tag:
        prix_tag = soup.find("span", class_=re.compile(r"price|prix", re.I))
    if prix_tag:
        resultat["prix"] = nettoyer_prix(prix_tag.get_text())

    # Disponibilité
    rupture = soup.find(string=re.compile(r"rupture|out of stock|épuisé", re.I))
    resultat["disponible"] = rupture is None

    return resultat


# ─────────────────────────────────────────────
#  SCRAPER GÉNÉRIQUE (configurable)
# ─────────────────────────────────────────────

def scrape_generique(url, nom_concurrent, selecteur_prix, selecteur_nom=None, selecteur_stock=None):
    """
    Scraper universel : tu fournis les sélecteurs CSS du site cible.

    Paramètres :
    - url              : URL de la page produit
    - nom_concurrent   : ex. "ExpatsShop"
    - selecteur_prix   : sélecteur CSS du prix, ex. ".product-price"
    - selecteur_nom    : sélecteur CSS du nom produit (optionnel)
    - selecteur_stock  : sélecteur CSS de la dispo (optionnel)

    Exemple d'utilisation :
    scrape_generique(
        url="https://monsite.sn/produit/telephone-x",
        nom_concurrent="MonSite",
        selecteur_prix=".price-box span",
        selecteur_nom="h1.product-name",
    )
    """
    soup = get_page(url)
    if not soup:
        return None

    resultat = {
        "concurrent": nom_concurrent,
        "url": url,
        "nom": None,
        "prix": None,
        "disponible": True,
        "erreur": None,
    }

    # Nom
    if selecteur_nom:
        tag = soup.select_one(selecteur_nom)
        if tag:
            resultat["nom"] = tag.get_text(strip=True)

    # Prix
    if selecteur_prix:
        tag = soup.select_one(selecteur_prix)
        if tag:
            resultat["prix"] = nettoyer_prix(tag.get_text())
        else:
            resultat["erreur"] = f"Sélecteur prix '{selecteur_prix}' introuvable"

    # Stock
    if selecteur_stock:
        tag = soup.select_one(selecteur_stock)
        if tag:
            texte = tag.get_text(strip=True).lower()
            resultat["disponible"] = "rupture" not in texte and "stock" not in texte

    return resultat


# ─────────────────────────────────────────────
#  SCRAPER DEMO (données simulées pour tests)
# ─────────────────────────────────────────────

def scrape_demo(produit):
    """
    Génère des données simulées pour tester l'appli sans accès internet.
    Remplace par de vrais scrapers en production.
    """
    import random

    concurrents = [
        {"concurrent": "Jumia SN",    "base": 185000},
        {"concurrent": "Expat-Dakar", "base": 192000},
        {"concurrent": "CoinAfrique",  "base": 178000},
        {"concurrent": "SenShop",     "base": 199000},
    ]

    resultats = []
    for c in concurrents:
        variation = random.randint(-15000, 15000)
        prix = c["base"] + variation
        dispo = random.random() > 0.2  # 80% chance d'être en stock
        resultats.append({
            "concurrent": c["concurrent"],
            "url": f"https://{c['concurrent'].lower().replace(' ', '')}.com/produit",
            "nom": f"{produit} — {c['concurrent']}",
            "prix": prix,
            "disponible": dispo,
            "erreur": None,
        })
        time.sleep(0.1)  # Pause polie entre les requêtes

    return resultats


# ─────────────────────────────────────────────
#  FONCTION PRINCIPALE
# ─────────────────────────────────────────────

def lancer_scan(produit, cibles, mode_demo=False):
    """
    Lance le scan sur toutes les cibles.

    cibles = liste de dicts :
    [
        {"url": "...", "concurrent": "Jumia", "type": "jumia"},
        {"url": "...", "concurrent": "MonSite", "type": "generique",
         "selecteur_prix": ".price", "selecteur_nom": "h1"},
    ]
    """
    if mode_demo:
        print(f"  [DEMO] Scan simulé pour : {produit}")
        return scrape_demo(produit)

    resultats = []
    for cible in cibles:
        print(f"  → Scraping {cible['concurrent']}...")
        try:
            if cible.get("type") == "jumia":
                r = scrape_jumia(cible["url"])
            else:
                r = scrape_generique(
                    url=cible["url"],
                    nom_concurrent=cible["concurrent"],
                    selecteur_prix=cible.get("selecteur_prix", ""),
                    selecteur_nom=cible.get("selecteur_nom"),
                    selecteur_stock=cible.get("selecteur_stock"),
                )
            if r:
                resultats.append(r)
        except Exception as e:
            print(f"  [ERREUR] {cible['concurrent']} : {e}")
        time.sleep(1)  # Pause polie : 1 seconde entre chaque site

    return resultats