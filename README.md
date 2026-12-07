# 🔥 Discipline

Une application **Windows et Android** en **Python + Flet** pour suivre ses
habitudes au quotidien, garder sa **flamme** allumée et relever des
**défis**.

L'interface est en français, pensée pour être simple et rapide : une seule
liste d'habitudes à cocher chaque jour.

---

## ✨ Ce que tu peux faire

### Les bases
- **Cocher une habitude** en cliquant sur son cercle.
- **Choisir les jours** où chaque habitude est prévue (lundi → dimanche).
- **Flamme et gels** : une série de jours réussis allume une flamme. Un gel
  protège la flamme quand un jour prévu est raté, et on gagne un gel tous les
  7 jours de série (3 maximum).
- **6 thèmes de couleur** (Violet, Océan, Forêt, Soleil, Rose, Minuit).
- **Rappel quotidien** : une bannière dans l'appli à l'heure choisie.
- **Écran de repos** quand aucune habitude n'est prévue aujourd'hui.

### Les nouveautés
- 🏆 **Badges et trophées** : 15 badges à débloquer (première coche, 7 jours de
  flamme, 100 coches, défi 30 jours, note écrite…). Le compteur est en bas à
  droite de l'écran.
- 📊 **Stats et graphiques** : clique sur « Meilleure flamme » ou
  « Réussite 30 jours » pour voir le graphique des 30 derniers jours, ton
  meilleur jour de la semaine et le taux de chaque habitude.
- 📝 **Notes du jour** : une petite note par habitude et par jour (ce qui t'a
  aidé, ce qui t'a bloqué).
- 🎉 **Confettis et son** : une fête quand toute la journée est cochée, et un
  dialogue « Bravo ! » quand un badge ou un défi se débloque. Désactivable
  dans les réglages.
- ↕️ **Réorganiser les habitudes** : le bouton en haut à droite affiche des
  flèches pour monter ou descendre une habitude.
- 🚩 **Défis 7 / 21 / 30 jours** : lance un défi sur une habitude, suis ta
  progression sur la carte et gagne un badge à la fin.

---

## 🚀 Installation (Windows)

Il faut **Python 3.10 ou plus** (le projet tourne avec Python 3.14).

```powershell
cd C:\Users\cotlo\PycharmProjects\Discipline
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install flet==1.1.2
```

> Le dossier `.venv` existe déjà dans le projet : tu peux sauter la création
> de l'environnement et aller directement à l'installation de Flet.

## ▶️ Lancer l'application

```powershell
.\.venv\Scripts\python.exe main.py
```

La fenêtre **Discipline** s'ouvre. Tes données sont lues au démarrage et
sauvegardées automatiquement à chaque action.

## 📱 Version Android

```powershell
.\.venv\Scripts\flet.exe build apk --yes
```

- L'APK est créé dans `build\apk\`.
- Transfère-le sur ton téléphone et installe-le (autorise les applications
  inconnues le temps de l'installation).
- Sur Android, `donnees.json` est enregistré dans le dossier privé de
  l'application (le dossier du code est en lecture seule). Il n'est donc pas
  visible depuis un explorateur de fichiers classique.
- La première compilation installe Flutter et le SDK Android : elle peut
  prendre plusieurs minutes et télécharger plusieurs centaines de Mo.

Pour publier sur le Play Store, il faudra un compte développeur Google
(25 $ une fois) et un build **AAB** :

```powershell
.\.venv\Scripts\flet.exe build aab --yes
```

---

## 💾 Tes données

Tout est enregistré dans **`donnees.json`**, à côté du code :

```json
{
  "habitudes": [
    {
      "nom": "faire mes devoirs",
      "coches": ["2026-12-03"],
      "jours": [0, 1, 2, 3, 4],
      "cree_le": "2026-12-03",
      "notes": { "2026-12-03": "Bien avancé !" },
      "defi": { "jours": 21, "debut": "2026-12-03" }
    }
  ],
  "reglages": {
    "rappel_actif": false,
    "rappel_heure": "20:00",
    "dernier_rappel": "",
    "theme": "violet",
    "defis_reussis": [],
    "effets_actifs": true
  }
}
```

Quelques règles simples :

- **Ne modifie pas** `donnees.json` pendant que l'appli est ouverte.
- Pour faire une **sauvegarde**, copie simplement `donnees.json` ailleurs.
- Les champs `notes`, `defi`, `defis_reussis` et `effets_actifs` sont
  facultatifs : les anciennes sauvegardes fonctionnent quand même.
- `taches.json` est l'ancienne sauvegarde : elle est conservée mais **plus
  utilisée** par l'application.

---

## 🗂️ Structure du projet

```text
Discipline/
├── main.py          # L'interface Flet et les interactions
├── modele.py        # Les habitudes, la flamme, les badges, les stats
├── stockage.py      # Lecture / écriture de donnees.json
├── donnees.json     # Tes habitudes et tes réglages
├── taches.json      # Ancienne sauvegarde (non utilisée)
├── pyproject.toml   # Métadonnées et configuration Flet
├── README.md        # Ce fichier
├── MARKETING.md     # Plan de lancement Instagram
└── .venv/           # L'environnement Python (Flet 1.1.2)
```

Le code est découpé en trois morceaux :

- **`modele.py`** ne dépend ni de Flet ni du JSON : il calcule les séries,
  les gels, les défis et les badges.
- **`stockage.py`** traduit entre les objets Python et le fichier JSON.
- **`main.py`** construit l'écran et branche les boutons.

---

## 🧰 Personnaliser

- **Ajouter une habitude** : bouton `+` en haut de l'écran.
- **Changer de thème** : roue dentée ⚙️ → Thème.
- **Durées des défis** : `DEFIS_POSSIBLES` dans `modele.py`.
- **Liste des badges** : `BADGES` dans `modele.py` (les icônes et couleurs
  sont dans `main.py`).
- **Effets** : Réglages → « Confettis et son ».

---

## 📦 Créer un exécutable Windows (optionnel)

```powershell
flet build windows
```

Le résultat apparaît dans le dossier `build/windows`. Cette étape n'est pas
nécessaire pour utiliser l'application au quotidien.

---

## ⚠️ Bon à savoir

- Le son des confettis utilise `winsound` : il fonctionne sous **Windows**
  uniquement. Sur les autres systèmes, l'appli reste utilisable sans son.
- Le projet utilise **Flet 1.x** (API `ft.run`, `page.show_dialog`,
  `ft.Colors`…), pas l'ancienne API Flet 0.x.
- L'application suit le thème clair/sombre de Windows.

---

Projet personnel — amuse-toi bien et garde ta flamme allumée 🔥
