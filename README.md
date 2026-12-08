# 🔥 Discipline

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Flet](https://img.shields.io/badge/Flet-1.1.2-02569B)
![Plateformes](https://img.shields.io/badge/Windows%20%7C%20Android-4B5563)
![Interface](https://img.shields.io/badge/interface-fran%C3%A7ais-8B5CF6)
[![Télécharger l'APK](https://img.shields.io/badge/T%C3%A9l%C3%A9charger-APK-22C55E?logo=android&logoColor=white)](https://github.com/HommeSeul/Discipline/releases)

**Discipline** est une application de suivi d'habitudes écrite en Python avec
[Flet](https://flet.dev). Tu coches tes habitudes du jour, ta **flamme**
grandit, tu débloques des **badges** et tu relèves des **défis** de 7, 21 ou
30 jours.

Pas de compte, pas de cloud, pas de publicité : tout reste sur ta machine ou
ton téléphone.

---

## 📥 Télécharger l'APK

La version Android est disponible dans les
**[releases GitHub](https://github.com/HommeSeul/Discipline/releases)** : prends
le fichier `Discipline.apk` de la dernière version, transfère-le sur ton
téléphone et installe-le (autorise temporairement les applications inconnues).

Tu peux aussi le compiler toi-même, voir la section
[Compiler l'APK Android](#-compiler-lapk-android).

---

## ✨ Fonctionnalités

- **Suivi quotidien** : ajoute une habitude, choisis les jours de la semaine
  où elle est prévue, coche-la en un clic.
- **Flamme et gels** : chaque jour réussi allume une flamme. Un gel protège
  la série quand un jour prévu est raté ; tu en gagnes un tous les 7 jours de
  série (3 maximum).
- **15 badges** : première coche, 7 jours de flamme, 100 coches, défi de
  30 jours, note écrite…
- **Défis 7 / 21 / 30 jours** : une barre de progression sur la carte de
  l'habitude et un badge à l'arrivée.
- **Statistiques** : graphique des 30 derniers jours, meilleur jour de la
  semaine, journées parfaites et taux de réussite par habitude.
- **Notes du jour** : une note par habitude et par jour, pour garder une
  trace de ce qui t'a aidé.
- **Confettis et son** : une petite fête quand toute la journée est cochée,
  désactivable dans les réglages.
- **6 thèmes** : Violet, Océan, Forêt, Soleil, Rose, Minuit.
- **Réorganisation** des habitudes par flèches.
- **Rappel quotidien** : une bannière s'affiche dans l'application à l'heure
  choisie.
- **Écran de repos** quand aucune habitude n'est prévue aujourd'hui.

---

## 🚀 Installation

### Prérequis

- **Python 3.10 ou plus**
- `pip`

### Mise en place

```bash
git clone https://github.com/HommeSeul/Discipline.git
cd discipline

python -m venv .venv

# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate

pip install flet==1.1.2
```

### Lancer l'application

```bash
python main.py
```

La fenêtre **Discipline** s'ouvre. Les habitudes sont lues au démarrage et
sauvegardées automatiquement à chaque action.

---

## 💾 Données et confidentialité

Les habitudes et les réglages sont stockés dans un unique fichier JSON local :

- **Sur ordinateur** : `donnees.json`, à côté du code.
- **Sur Android** : dans le dossier privé de l'application (le dossier du code
  y est en lecture seule).

Aucune donnée n'est envoyée sur Internet. Le fichier `donnees.json` est exclu
de Git (`.gitignore`) et de l'application empaquetée : ce sont tes données,
elles ne font pas partie du projet.

Pour faire une sauvegarde, copie simplement `donnees.json` ailleurs. Évite de
le modifier pendant que l'application est ouverte.

<details>
<summary>Format du fichier</summary>

```json
{
  "habitudes": [
    {
      "nom": "réviser",
      "coches": ["2026-12-04"],
      "jours": [0, 1, 2, 3, 4],
      "cree_le": "2026-12-04",
      "notes": { "2026-12-04": "Chapitre 3 terminé" },
      "defi": { "jours": 21, "debut": "2026-12-04" }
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

Les champs `notes`, `defi`, `defis_reussis` et `effets_actifs` sont
facultatifs : les anciennes sauvegardes restent lisibles.

</details>

---

## 🗂️ Structure du projet

```text
discipline/
├── main.py          # Interface Flet, dialogues et interactions
├── modele.py        # Habitudes, flamme, gels, défis, badges, statistiques
├── stockage.py      # Lecture / écriture de donnees.json
├── pyproject.toml   # Métadonnées et configuration de build Flet
├── README.md
└── .gitignore
```

Le code est séparé en trois couches :

| Fichier | Rôle |
| --- | --- |
| `modele.py` | Logique pure : séries, gels, défis, badges, stats. Ne dépend ni de Flet ni du JSON. |
| `stockage.py` | Traduction entre les objets Python et le fichier JSON. |
| `main.py` | Construction de l'écran et branchement des événements. |

---

## 🛠️ Stack technique

- **Python 3.14** au quotidien (compatible 3.10+)
- **Flet 1.1.2** (API 1.x : `ft.run`, `page.show_dialog`, `ft.Colors`…)
- Interface 100 % française, thème clair/sombre suivi depuis le système
- Aucune dépendance en dehors de Flet

---

## 📱 Compiler l'APK Android

> Tu veux juste installer l'app ? L'APK est déjà disponible dans les
> [releases](https://github.com/HommeSeul/Discipline/releases). Cette section
> sert uniquement à le reconstruire depuis le code.

Le build Android passe par Flutter et le SDK Android, que Flet installe au
premier lancement (plusieurs centaines de Mo).

```bash
flet build apk --yes
```

L'APK apparaît dans `build/apk/`. Pour l'installer sur un téléphone, autorise
temporairement les applications inconnues.

Compilation d'un exécutable Windows (optionnel) :

```bash
flet build windows
```

Résultat dans `build/windows/`.

---

## 🧰 Personnaliser

- **Ajouter une habitude** : bouton `+` en haut de l'écran.
- **Changer de thème** : roue dentée ⚙️ → Thème.
- **Durées des défis** : constante `DEFIS_POSSIBLES` dans `modele.py`.
- **Liste des badges** : constante `BADGES` dans `modele.py` (icônes et
  couleurs dans `main.py`).
- **Effets visuels et sonores** : Réglages → « Confettis et son ».

---

## ⚠️ Notes techniques

- Le son des confettis utilise `winsound` : il n'est disponible que sous
  **Windows**. Ailleurs, l'application fonctionne sans son.
- Le rappel est une **bannière dans l'application**, pas une notification
  système.
- Sur Android, l'écran occupe toute la fenêtre ; sur ordinateur, la fenêtre
  garde un format vertical fixe.

---

## 🤝 Contribuer

Ce projet est développé à titre personnel. Les retours et suggestions via les
**Issues** sont bienvenus ; les pull requests ne sont pas garanties d'être
acceptées.

---

## 📄 Licence

© 2026 — Tous droits réservés. Aucune licence open source n'est accordée :
le code est publié à titre de vitrine.
