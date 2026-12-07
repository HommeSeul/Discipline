"""Sauvegarde des habitudes et des réglages dans donnees.json.

Ce module fait la traduction entre les objets Python (Habitude, dict de
réglages) et le fichier JSON (texte).
"""

import copy
import json
import os
from pathlib import Path

from modele import Habitude


def _dossier_donnees():
  """Choisit le dossier où enregistrer donnees.json.

  Sur ordinateur, on garde le fichier à côté du code, comme avant.
  Dans une application Android ou iOS, le dossier du code est en lecture
  seule : Flet fournit alors un dossier de données accessible en écriture.
  """
  if os.environ.get("FLET_PLATFORM") in ("android", "ios"):
    dossier = os.environ.get("FLET_APP_STORAGE_DATA")
    if dossier:
      chemin = Path(dossier)
      chemin.mkdir(parents=True, exist_ok=True)
      return chemin
    # Repli très rare : si Flet ne fournit pas le dossier, on utilise un
    # sous-dossier du dossier personnel.
    return Path.home() / "Discipline"

  return Path(__file__).parent


FICHIER = _dossier_donnees() / "donnees.json"

REGLAGES_DEFAUT = {
    "rappel_actif": False,
    "rappel_heure": "20:00",
    "dernier_rappel": "",
    "theme": "violet",
    "defis_reussis": [],
    "effets_actifs": True,
}


def reglages_defaut():
  """Une copie neuve des réglages par défaut.

  On copie en profondeur pour que la liste des défis réussis ne soit
  jamais partagée entre deux chargements.
  """
  return copy.deepcopy(REGLAGES_DEFAUT)


def charger_tout():
  """Relit les habitudes et les réglages (ou renvoie les valeurs par défaut)."""
  if not FICHIER.exists():
    return [], reglages_defaut()

  try:
    # "utf-8-sig" lit l'UTF-8 avec ou sans BOM (un marqueur invisible que
    # certains éditeurs Windows ajoutent au début du fichier).
    with open(FICHIER, "r", encoding="utf-8-sig") as fichier:
      donnees = json.load(fichier)
  except json.JSONDecodeError:
    print("donnees.json est abîmé : on repart de zéro.")
    return [], reglages_defaut()

  habitudes = []
  for donnees_habitude in donnees.get("habitudes", []):
    habitudes.append(Habitude.depuis_dict(donnees_habitude))

  # On part des valeurs par défaut puis on applique ce qui est enregistré :
  # ainsi une vieille sauvegarde sans "reglages" fonctionne quand même.
  reglages = reglages_defaut()
  reglages.update(donnees.get("reglages", {}))

  return habitudes, reglages


def sauvegarder_tout(habitudes, reglages):
  """Écrit les habitudes et les réglages dans le fichier JSON."""
  donnees = {
      "habitudes": [habitude.vers_dict() for habitude in habitudes],
      "reglages": dict(reglages),
  }

  with open(FICHIER, "w", encoding="utf-8") as fichier:
    json.dump(donnees, fichier, ensure_ascii=False, indent=2)
