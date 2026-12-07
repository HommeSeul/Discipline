"""Le modèle : une habitude et les calculs de discipline.

Ce module ne dépend ni de Flet ni du JSON : il décrit seulement ce qu'est
une habitude et comment calculer une série de jours.
"""

from datetime import date, timedelta

# Les jours de la semaine vont de 0 (lundi) à 6 (dimanche).
TOUS_LES_JOURS = set(range(7))

# Une habitude commence avec 2 gels. Un gel protège la flamme quand un jour
# prévu est raté. On peut en gagner un tous les 7 jours de série, sans
# dépasser 3 gels.
GELS_DEPART = 2
GELS_MAX = 3

# Les défis proposés (en nombre de jours réussis).
DEFIS_POSSIBLES = (7, 21, 30)

# La liste des badges. "mesure" indique quelle statistique on compare à
# "cible" : coches, flamme, parfaits, habitudes, defis, notes...
BADGES = [
    {
        "cle": "premiere_coche",
        "nom": "Premier pas",
        "description": "Cocher une habitude pour la première fois.",
        "mesure": "coches",
        "cible": 1,
    },
    {
        "cle": "coches_10",
        "nom": "Sur la lancée",
        "description": "Cocher 10 fois au total.",
        "mesure": "coches",
        "cible": 10,
    },
    {
        "cle": "coches_50",
        "nom": "Machine à habitudes",
        "description": "Cocher 50 fois au total.",
        "mesure": "coches",
        "cible": 50,
    },
    {
        "cle": "coches_100",
        "nom": "Centurion",
        "description": "Cocher 100 fois au total.",
        "mesure": "coches",
        "cible": 100,
    },
    {
        "cle": "flamme_3",
        "nom": "Petite flamme",
        "description": "Atteindre 3 jours de flamme.",
        "mesure": "flamme",
        "cible": 3,
    },
    {
        "cle": "flamme_7",
        "nom": "Une semaine de feu",
        "description": "Atteindre 7 jours de flamme.",
        "mesure": "flamme",
        "cible": 7,
    },
    {
        "cle": "flamme_14",
        "nom": "Flamme solide",
        "description": "Atteindre 14 jours de flamme.",
        "mesure": "flamme",
        "cible": 14,
    },
    {
        "cle": "flamme_30",
        "nom": "Un mois de feu",
        "description": "Atteindre 30 jours de flamme.",
        "mesure": "flamme",
        "cible": 30,
    },
    {
        "cle": "flamme_100",
        "nom": "Légende",
        "description": "Atteindre 100 jours de flamme.",
        "mesure": "flamme",
        "cible": 100,
    },
    {
        "cle": "journee_parfaite",
        "nom": "Journée parfaite",
        "description": "Tout cocher sur une journée.",
        "mesure": "parfaits",
        "cible": 1,
    },
    {
        "cle": "cinq_habitudes",
        "nom": "Organisé",
        "description": "Suivre 5 habitudes en même temps.",
        "mesure": "habitudes",
        "cible": 5,
    },
    {
        "cle": "premier_defi",
        "nom": "Challenger",
        "description": "Réussir un défi, quelle que soit sa durée.",
        "mesure": "defis",
        "cible": 1,
    },
    {
        "cle": "defi_21",
        "nom": "Marathon",
        "description": "Réussir un défi de 21 jours.",
        "mesure": "defis21",
        "cible": 1,
    },
    {
        "cle": "defi_30",
        "nom": "Invincible",
        "description": "Réussir un défi de 30 jours.",
        "mesure": "defis30",
        "cible": 1,
    },
    {
        "cle": "journal",
        "nom": "Journaliste",
        "description": "Écrire une note sur une habitude.",
        "mesure": "notes",
        "cible": 1,
    },
]


class Habitude:
  """Une habitude : un nom, les jours réussis et les jours prévus."""

  def __init__(
      self,
      nom,
      coches=None,
      jours=None,
      cree_le=None,
      notes=None,
      defi_jours=0,
      defi_debut=None,
  ):
    self.nom = nom
    # On copie la liste reçue pour que deux habitudes ne partagent jamais
    # la même liste de jours.
    self.coches = list(coches) if coches else []

    # Les jours de la semaine où l'habitude est prévue (0 = lundi).
    if jours:
      self.jours = {jour for jour in jours if 0 <= jour <= 6}
    else:
      self.jours = set(TOUS_LES_JOURS)

    # La date de création sert à ne pas compter des jours qui n'existaient
    # pas encore dans les statistiques.
    self.cree_le = cree_le or date.today()

    # Une petite note par jour (facultative), pour se souvenir de ce qui a
    # aidé ou bloqué.
    self.notes = {}
    for texte_jour, contenu in (notes or {}).items():
      if not (isinstance(contenu, str) and contenu.strip()):
        continue
      if isinstance(texte_jour, str):
        try:
          texte_jour = date.fromisoformat(texte_jour)
        except ValueError:
          continue
      self.notes[texte_jour] = contenu

    # Un défi en cours : combien de jours réussir et depuis quand.
    try:
      self.defi_jours = int(defi_jours) if defi_jours else 0
    except (TypeError, ValueError):
      self.defi_jours = 0
    self.defi_debut = defi_debut
    if self.defi_jours not in DEFIS_POSSIBLES or self.defi_debut is None:
      self.defi_jours = 0
      self.defi_debut = None

  def est_faite(self, jour):
    """Vrai si l'habitude a été faite ce jour-là."""
    return jour in self.coches

  def est_prevue(self, jour):
    """Vrai si l'habitude doit être faite ce jour de la semaine."""
    return jour.weekday() in self.jours

  def cocher(self, jour, fait=True):
    """Ajoute ou retire un jour de la liste."""
    if fait and jour not in self.coches:
      self.coches.append(jour)
    elif not fait and jour in self.coches:
      self.coches.remove(jour)

  def serie(self, aujourd_hui):
    """Nombre de jours prévus consécutifs réussis.

    Les jours ratés peuvent être protégés par un gel : la flamme reste
    alors allumée (mais gelée) au lieu de repartir de zéro.
    """
    return etat_flamme(self, aujourd_hui).serie

  def note(self, jour):
    """La note écrite pour ce jour (ou une chaîne vide)."""
    return self.notes.get(jour, "")

  def noter(self, jour, texte):
    """Enregistre ou efface la note d'un jour."""
    texte = (texte or "").strip()
    if texte:
      self.notes[jour] = texte
    else:
      self.notes.pop(jour, None)

  def lancer_defi(self, jours, debut=None):
    """Démarre un défi de 7, 21 ou 30 jours réussis."""
    if jours not in DEFIS_POSSIBLES:
      return
    self.defi_jours = jours
    self.defi_debut = debut or date.today()

  def abandonner_defi(self):
    """Arrête le défi en cours sans le compter comme réussi."""
    self.defi_jours = 0
    self.defi_debut = None

  def progression_defi(self, aujourd_hui):
    """Avancement du défi, ou None s'il n'y en a pas.

    On compte seulement les jours prévus et réussis depuis le début du
    défi. Le défi est terminé quand le nombre de jours réussis atteint
    la durée choisie.
    """
    if not self.defi_jours or self.defi_debut is None:
      return None

    reussis = 0
    jour = self.defi_debut
    while jour <= aujourd_hui:
      if self.est_prevue(jour) and self.est_faite(jour):
        reussis += 1
      jour = jour + timedelta(days=1)

    return {
        "jours": self.defi_jours,
        "debut": self.defi_debut,
        "reussis": min(reussis, self.defi_jours),
        "brut": reussis,
        "restant": max(0, self.defi_jours - reussis),
        "termine": reussis >= self.defi_jours,
    }

  def vers_dict(self):
    """Version dictionnaire, pour l'écrire dans le JSON."""
    donnees = {
        "nom": self.nom,
        "coches": [jour.isoformat() for jour in sorted(self.coches)],
        "jours": sorted(self.jours),
        "cree_le": self.cree_le.isoformat(),
    }

    # On n'écrit les champs facultatifs que s'ils servent, pour garder un
    # fichier lisible.
    if self.notes:
      donnees["notes"] = {
          jour.isoformat(): texte
          for jour, texte in sorted(self.notes.items())
          if texte
      }
    if self.defi_jours and self.defi_debut:
      donnees["defi"] = {
          "jours": self.defi_jours,
          "debut": self.defi_debut.isoformat(),
      }
    return donnees

  @classmethod
  def depuis_dict(cls, donnees):
    """Reconstruit une habitude à partir d'un dictionnaire du JSON."""
    coches = []
    for texte in donnees.get("coches", []):
      try:
        coches.append(date.fromisoformat(texte))
      except ValueError:
        print(f"Date illisible ignorée : {texte}")

    # Les anciennes sauvegardes n'ont ni "jours" ni "cree_le" : on prend
    # tous les jours et la date du jour pour rester compatible.
    jours = donnees.get("jours")
    if jours is None:
      jours = TOUS_LES_JOURS

    cree_le = None
    texte_creation = donnees.get("cree_le")
    if texte_creation:
      try:
        cree_le = date.fromisoformat(texte_creation)
      except ValueError:
        print(f"Date de création illisible ignorée : {texte_creation}")

    # Les notes et le défi sont facultatifs : les vieilles sauvegardes
    # n'en ont pas, et c'est très bien.
    notes = {}
    for texte_jour, contenu in (donnees.get("notes") or {}).items():
      try:
        notes[date.fromisoformat(texte_jour)] = contenu
      except (ValueError, TypeError):
        print(f"Date de note illisible ignorée : {texte_jour}")

    defi = donnees.get("defi") or {}
    defi_jours = defi.get("jours", 0)
    defi_debut = None
    if defi.get("debut"):
      try:
        defi_debut = date.fromisoformat(defi["debut"])
      except (ValueError, TypeError):
        print(f"Date de défi illisible ignorée : {defi['debut']}")

    return cls(
        donnees["nom"],
        coches,
        jours,
        cree_le,
        notes=notes,
        defi_jours=defi_jours,
        defi_debut=defi_debut,
    )

  def __repr__(self):
    return f"Habitude({self.nom!r}, {len(self.coches)} jour(s))"


class EtatFlamme:
  """Tout ce qu'il faut savoir sur la flamme d'une habitude.

  - serie : les jours d'affilée encore vivants.
  - record : la plus longue série jamais atteinte.
  - gels : les gels encore disponibles.
  - gele : vrai si la flamme est actuellement gelée (un jour a été protégé).
  - jours_geles : les jours sauvés par un gel dans la série actuelle.
  """

  def __init__(self, serie, record, gels, gele, jours_geles):
    self.serie = serie
    self.record = record
    self.gels = gels
    self.gele = gele
    self.jours_geles = jours_geles

  def __repr__(self):
    return (
        f"EtatFlamme(serie={self.serie}, gels={self.gels}, "
        f"gele={self.gele})"
    )


def etat_flamme(habitude, aujourd_hui):
  """Calcule la flamme en avançant du premier jour jusqu'à aujourd'hui.

  Avancer dans le temps (plutôt que reculer) permet de savoir combien de
  gels ont été utilisés et dans quel ordre. Un jour raté consomme un gel
  seulement si une série est déjà en cours. Sans gel, la flamme s'éteint
  et repart de zéro avec deux nouveaux gels.
  """
  gels = GELS_DEPART
  serie = 0
  record = 0
  gele = False
  jours_geles = []

  jour = habitude.cree_le
  while jour <= aujourd_hui:
    if habitude.est_prevue(jour):
      if habitude.est_faite(jour):
        serie += 1
        gele = False

        # Tous les 7 jours de flamme, on gagne un gel (dans la limite).
        if serie % 7 == 0:
          gels = min(GELS_MAX, gels + 1)
        record = max(record, serie)
      elif jour != aujourd_hui:
        # Aujourd'hui n'est pas encore terminé : on ne le compte pas raté.
        if serie > 0 and gels > 0:
          gels -= 1
          gele = True
          jours_geles.append(jour)
        elif serie > 0:
          # Plus de gel : la flamme s'éteint et on repart de zéro.
          serie = 0
          gele = False
          jours_geles = []
          gels = GELS_DEPART
    jour = jour + timedelta(days=1)

  return EtatFlamme(serie, record, gels, gele, jours_geles)


def habitudes_prevues(habitudes, jour):
  """Les habitudes qui doivent être faites ce jour-là."""
  return [
      habitude
      for habitude in habitudes
      if habitude.est_prevue(jour) and habitude.cree_le <= jour
  ]


def nombre_faites(habitudes, jour):
  """Combien d'habitudes ont été faites ce jour-là."""
  total = 0
  for habitude in habitudes:
    if habitude.est_faite(jour):
      total += 1
  return total


def meilleure_serie(habitude, aujourd_hui):
  """La plus longue série jamais atteinte par une habitude."""
  return etat_flamme(habitude, aujourd_hui).record


def taux_reussite(habitudes, aujourd_hui, nb_jours=30):
  """Part des jours prévus réussis sur les nb_jours derniers.

  Renvoie un nombre entre 0 et 1, ou None si aucune habitude n'était
  prévue sur la période.
  """
  debut = aujourd_hui - timedelta(days=nb_jours - 1)
  prevues = 0
  faites = 0

  for habitude in habitudes:
    # On ne compte pas les jours d'avant la création de l'habitude.
    jour = max(debut, habitude.cree_le)
    while jour <= aujourd_hui:
      if habitude.est_prevue(jour):
        prevues += 1
        if habitude.est_faite(jour):
          faites += 1
      jour = jour + timedelta(days=1)

  if prevues == 0:
    return None
  return faites / prevues


def total_coches(habitudes):
  """Le nombre total de jours cochés, toutes habitudes confondues."""
  return sum(len(habitude.coches) for habitude in habitudes)


def jours_recents(habitudes, aujourd_hui, nb_jours=30):
  """Le bilan de chaque jour sur les nb_jours derniers.

  Chaque élément contient : jour, faites, prevues et taux (None si aucune
  habitude n'était prévue ce jour-là).
  """
  resultat = []
  debut = aujourd_hui - timedelta(days=nb_jours - 1)

  for i in range(nb_jours):
    jour = debut + timedelta(days=i)
    prevues = habitudes_prevues(habitudes, jour)
    faites = sum(1 for habitude in prevues if habitude.est_faite(jour))
    resultat.append(
        {
            "jour": jour,
            "faites": faites,
            "prevues": len(prevues),
            "taux": (faites / len(prevues)) if prevues else None,
        }
    )
  return resultat


def taux_par_habitude(habitudes, aujourd_hui, nb_jours=30):
  """Le taux de réussite de chaque habitude sur les nb_jours derniers."""
  debut = aujourd_hui - timedelta(days=nb_jours - 1)
  resultat = []

  for habitude in habitudes:
    prevues = 0
    faites = 0
    jour = max(debut, habitude.cree_le)
    while jour <= aujourd_hui:
      if habitude.est_prevue(jour):
        prevues += 1
        if habitude.est_faite(jour):
          faites += 1
      jour = jour + timedelta(days=1)

    resultat.append(
        {
            "habitude": habitude,
            "faites": faites,
            "prevues": prevues,
            "taux": (faites / prevues) if prevues else None,
        }
    )
  return resultat


def meilleur_jour_semaine(habitudes, aujourd_hui):
  """Le jour de la semaine où l'on réussit le mieux (ou None)."""
  if not habitudes:
    return None

  # Pour chaque jour de la semaine : [réussis, prévus].
  totaux = {numero: [0, 0] for numero in range(7)}
  jour = min(habitude.cree_le for habitude in habitudes)
  while jour <= aujourd_hui:
    for habitude in habitudes_prevues(habitudes, jour):
      totaux[jour.weekday()][1] += 1
      if habitude.est_faite(jour):
        totaux[jour.weekday()][0] += 1
    jour = jour + timedelta(days=1)

  meilleur = None
  for numero, (faites, prevues) in totaux.items():
    if prevues == 0:
      continue
    taux = faites / prevues
    if meilleur is None or taux > meilleur["taux"]:
      meilleur = {
          "jour": numero,
          "faites": faites,
          "prevues": prevues,
          "taux": taux,
      }
  return meilleur


def jours_parfaits(habitudes, aujourd_hui):
  """Combien de journées ont été entièrement cochées."""
  if not habitudes:
    return 0

  total = 0
  jour = min(habitude.cree_le for habitude in habitudes)
  while jour <= aujourd_hui:
    prevues = habitudes_prevues(habitudes, jour)
    if prevues and all(habitude.est_faite(jour) for habitude in prevues):
      total += 1
    jour = jour + timedelta(days=1)
  return total


def _nombre_defi(defi):
  """Lit la durée d'un défi enregistré, sans planter si elle est bizarre."""
  try:
    return int(defi.get("jours", 0) or 0)
  except (TypeError, ValueError):
    return 0


def etat_badges(habitudes, aujourd_hui, defis_reussis=None):
  """La liste des badges avec leur avancement.

  Chaque badge contient : cle, nom, description, cible, valeur, obtenu.
  """
  defis = [defi for defi in (defis_reussis or []) if isinstance(defi, dict)]

  mesures = {
      "coches": total_coches(habitudes),
      "flamme": max(
          (meilleure_serie(habitude, aujourd_hui) for habitude in habitudes),
          default=0,
      ),
      "parfaits": jours_parfaits(habitudes, aujourd_hui),
      "habitudes": len(habitudes),
      "defis": len(defis),
      "defis21": sum(
          1 for defi in defis if _nombre_defi(defi) >= 21
      ),
      "defis30": sum(
          1 for defi in defis if _nombre_defi(defi) >= 30
      ),
      "notes": sum(
          1
          for habitude in habitudes
          for texte in habitude.notes.values()
          if texte
      ),
  }

  resultat = []
  for modele in BADGES:
    valeur = mesures[modele["mesure"]]
    resultat.append(
        {
            **modele,
            "valeur": valeur,
            "obtenu": valeur >= modele["cible"],
        }
    )
  return resultat
