import asyncio
import random
import threading
from datetime import date, datetime, timedelta

import flet as ft

from modele import (
    DEFIS_POSSIBLES,
    GELS_MAX,
    Habitude,
    etat_badges,
    etat_flamme,
    habitudes_prevues,
    jours_parfaits,
    jours_recents,
    meilleure_serie,
    meilleur_jour_semaine,
    nombre_faites,
    taux_par_habitude,
    taux_reussite,
    total_coches,
)
from stockage import charger_tout, sauvegarder_tout

# ---------- Les thèmes ----------
# Chaque thème donne une couleur de départ à Flet : les boutons, l'anneau,
# les cases cochées et le dégradé du haut s'adaptent automatiquement.
THEMES = [
    {
        "cle": "violet",
        "nom": "Violet",
        "couleur": ft.Colors.DEEP_PURPLE,
        "apercu": [ft.Colors.DEEP_PURPLE, ft.Colors.PINK],
    },
    {
        "cle": "ocean",
        "nom": "Océan",
        "couleur": ft.Colors.BLUE,
        "apercu": [ft.Colors.BLUE, ft.Colors.CYAN],
    },
    {
        "cle": "foret",
        "nom": "Forêt",
        "couleur": ft.Colors.GREEN,
        "apercu": [ft.Colors.GREEN, ft.Colors.TEAL],
    },
    {
        "cle": "soleil",
        "nom": "Soleil",
        "couleur": ft.Colors.ORANGE,
        "apercu": [ft.Colors.ORANGE, ft.Colors.AMBER],
    },
    {
        "cle": "rose",
        "nom": "Rose",
        "couleur": ft.Colors.PINK,
        "apercu": [ft.Colors.PINK, ft.Colors.DEEP_ORANGE],
    },
    {
        "cle": "minuit",
        "nom": "Minuit",
        "couleur": ft.Colors.INDIGO,
        "apercu": [ft.Colors.INDIGO, ft.Colors.BLUE_GREY],
    },
]
THEMES_PAR_CLE = {theme["cle"]: theme for theme in THEMES}
THEME_DEFAUT = "violet"

# Les icônes et couleurs des badges (le modèle ne connaît pas Flet).
BADGES_ICONES = {
    "premiere_coche": ft.Icons.FLAG,
    "coches_10": ft.Icons.BOLT,
    "coches_50": ft.Icons.LOCAL_FIRE_DEPARTMENT,
    "coches_100": ft.Icons.WHATSHOT,
    "flamme_3": ft.Icons.LOCAL_FIRE_DEPARTMENT,
    "flamme_7": ft.Icons.LOCAL_FIRE_DEPARTMENT,
    "flamme_14": ft.Icons.LOCAL_FIRE_DEPARTMENT,
    "flamme_30": ft.Icons.LOCAL_FIRE_DEPARTMENT,
    "flamme_100": ft.Icons.LOCAL_FIRE_DEPARTMENT,
    "journee_parfaite": ft.Icons.AUTO_AWESOME,
    "cinq_habitudes": ft.Icons.STACKED_BAR_CHART,
    "premier_defi": ft.Icons.MILITARY_TECH,
    "defi_21": ft.Icons.MILITARY_TECH,
    "defi_30": ft.Icons.MILITARY_TECH,
    "journal": ft.Icons.EDIT_NOTE,
}
BADGES_COULEURS = {
    "premiere_coche": ft.Colors.TEAL,
    "coches_10": ft.Colors.BLUE,
    "coches_50": ft.Colors.INDIGO,
    "coches_100": ft.Colors.DEEP_PURPLE,
    "flamme_3": ft.Colors.ORANGE,
    "flamme_7": ft.Colors.ORANGE,
    "flamme_14": ft.Colors.DEEP_ORANGE,
    "flamme_30": ft.Colors.RED,
    "flamme_100": ft.Colors.AMBER,
    "journee_parfaite": ft.Colors.PINK,
    "cinq_habitudes": ft.Colors.CYAN,
    "premier_defi": ft.Colors.GREEN,
    "defi_21": ft.Colors.GREEN,
    "defi_30": ft.Colors.GREEN,
    "journal": ft.Colors.PURPLE,
}

JOURS = [
    "lundi", "mardi", "mercredi", "jeudi",
    "vendredi", "samedi", "dimanche",
]
MOIS = [
    "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]
JOURS_COURTS = ["L", "Ma", "Me", "J", "V", "S", "D"]
JOURS_ABREGES = ["lun", "mar", "mer", "jeu", "ven", "sam", "dim"]

# Une heure de rappel toutes les 30 minutes.
HEURES = [f"{heure:02d}:{minute:02d}" for heure in range(24) for minute in (0, 30)]


def date_en_francais(jour):
  """Exemple : 'mercredi 2 décembre'."""
  return f"{JOURS[jour.weekday()]} {jour.day} {MOIS[jour.month - 1]}"


def rappel_a_afficher(reglages, maintenant):
  """Renvoie un marqueur si le rappel doit s'afficher, sinon None.

  Le marqueur contient la date et l'heure : il permet de ne pas afficher
  deux fois le même rappel.
  """
  if not reglages.get("rappel_actif"):
    return None

  if maintenant.strftime("%H:%M") != reglages.get("rappel_heure"):
    return None

  marqueur = maintenant.strftime("%Y-%m-%d %H:%M")
  if reglages.get("dernier_rappel") == marqueur:
    return None
  return marqueur


def texte_jours(habitude):
  """Résumé lisible du planning : 'lun · mer · ven' ou 'tous les jours'."""
  if len(habitude.jours) == 7:
    return "tous les jours"
  return " · ".join(JOURS_ABREGES[jour] for jour in sorted(habitude.jours))


def main(page: ft.Page):
  # ---------- 1. La fenêtre ----------
  page.title = "Discipline"
  page.theme_mode = ft.ThemeMode.SYSTEM
  page.padding = 0
  page.bgcolor = ft.Colors.SURFACE
  page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

  # Sur téléphone, l'application prend tout l'écran : on ne fixe pas la
  # taille de la fenêtre. Sur ordinateur, on garde le format vertical.
  est_mobile = getattr(page, "platform", None) in (
      ft.PagePlatform.ANDROID,
      ft.PagePlatform.IOS,
  )
  if not est_mobile:
    page.window.width = 480
    page.window.height = 800
    page.window.min_width = 400
    page.window.min_height = 560

  # ---------- 2. Les données ----------
  habitudes, reglages = charger_tout()

  # On applique le thème choisi (ou le violet par défaut).
  theme_actif = reglages.get("theme", THEME_DEFAUT)
  if theme_actif not in THEMES_PAR_CLE:
    theme_actif = THEME_DEFAUT
  reglages["theme"] = theme_actif
  page.theme = ft.Theme(
      color_scheme_seed=THEMES_PAR_CLE[theme_actif]["couleur"]
  )

  # Petits raccourcis pour garder le code lisible.
  def opacite(valeur, couleur):
    return ft.Colors.with_opacity(valeur, couleur)

  def bordure_douce():
    return ft.Border.all(1, opacite(0.06, ft.Colors.ON_SURFACE))

  # ---------- 3. Le grand en-tête ----------
  date_texte = ft.Text(
      "",
      size=11,
      color=opacite(0.78, ft.Colors.ON_PRIMARY),
  )
  hero_statut = ft.Text(
      "",
      key="hero_statut",
      size=12,
      color=ft.Colors.ON_PRIMARY,
      max_lines=2,
      overflow=ft.TextOverflow.ELLIPSIS,
  )
  pill_parfait = ft.Container(
      key="pill_parfait",
      content=ft.Row(
          [
              ft.Icon(
                  ft.Icons.AUTO_AWESOME,
                  size=12,
                  color=ft.Colors.ON_SURFACE,
              ),
              ft.Text(
                  "Journée parfaite",
                  size=10,
                  weight=ft.FontWeight.W_600,
                  color=ft.Colors.ON_SURFACE,
              ),
          ],
          spacing=4,
          tight=True,
      ),
      bgcolor=ft.Colors.SURFACE,
      border_radius=20,
      padding=ft.Padding(left=8, right=10, top=3, bottom=3),
      visible=False,
  )

  bouton_nouveau = ft.IconButton(
      key="nouveau",
      icon=ft.Icons.ADD,
      icon_size=20,
      icon_color=ft.Colors.ON_PRIMARY,
      tooltip="Nouvelle habitude",
      bgcolor=opacite(0.16, ft.Colors.ON_PRIMARY),
      width=34,
      height=34,
      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=11)),
  )
  bouton_reglages = ft.IconButton(
      key="reglages",
      icon=ft.Icons.SETTINGS,
      icon_size=18,
      icon_color=ft.Colors.ON_PRIMARY,
      tooltip="Réglages",
      bgcolor=opacite(0.16, ft.Colors.ON_PRIMARY),
      width=34,
      height=34,
      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=11)),
  )
  bouton_ordre = ft.IconButton(
      key="ordre",
      icon=ft.Icons.SWAP_VERT,
      icon_size=18,
      icon_color=ft.Colors.ON_PRIMARY,
      tooltip="Réorganiser les habitudes",
      bgcolor=opacite(0.16, ft.Colors.ON_PRIMARY),
      width=34,
      height=34,
      style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=11)),
  )

  anneau = ft.ProgressRing(
      value=0,
      width=74,
      height=74,
      stroke_width=7,
      color=ft.Colors.ON_PRIMARY,
      bgcolor=opacite(0.20, ft.Colors.ON_PRIMARY),
  )
  hero_score = ft.Text(
      "—",
      key="hero_score",
      size=15,
      weight=ft.FontWeight.BOLD,
      color=ft.Colors.ON_PRIMARY,
  )
  hero_ring = ft.Stack(
      [
          anneau,
          ft.Container(
              content=hero_score,
              alignment=ft.Alignment.CENTER,
              width=74,
              height=74,
          ),
      ],
      width=74,
      height=74,
  )

  hero = ft.Container(
      border_radius=26,
      padding=20,
      clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
      gradient=ft.LinearGradient(
          colors=[ft.Colors.PRIMARY, ft.Colors.TERTIARY],
          begin=ft.Alignment.TOP_LEFT,
          end=ft.Alignment.BOTTOM_RIGHT,
      ),
      content=ft.Stack(
          [
              # Deux cercles translucides pour donner du relief.
              ft.Container(
                  width=160,
                  height=160,
                  border_radius=80,
                  bgcolor=opacite(0.10, ft.Colors.ON_PRIMARY),
                  right=-55,
                  top=-70,
              ),
              ft.Container(
                  width=110,
                  height=110,
                  border_radius=55,
                  bgcolor=opacite(0.08, ft.Colors.ON_PRIMARY),
                  left=-45,
                  bottom=-55,
              ),
              ft.Row(
                  [
                      ft.Column(
                          [
                              ft.Row(
                                  [
                                      ft.Text(
                                          "Discipline",
                                          size=28,
                                          weight=ft.FontWeight.BOLD,
                                          color=ft.Colors.ON_PRIMARY,
                                      ),
                                      bouton_nouveau,
                                      bouton_reglages,
                                      bouton_ordre,
                                  ],
                                  spacing=2,
                                  vertical_alignment=ft.CrossAxisAlignment.CENTER,
                              ),
                              date_texte,
                              hero_statut,
                              pill_parfait,
                          ],
                          spacing=4,
                          expand=True,
                      ),
                      hero_ring,
                  ],
                  alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                  vertical_alignment=ft.CrossAxisAlignment.CENTER,
                  spacing=12,
              ),
          ]
      ),
  )

  # ---------- 4. La bannière de rappel ----------
  bouton_fermer_banniere = ft.IconButton(
      icon=ft.Icons.CLOSE,
      icon_size=15,
      icon_color=ft.Colors.ON_SECONDARY_CONTAINER,
      tooltip="Fermer",
  )
  banniere = ft.Container(
      key="banniere",
      content=ft.Row(
          [
              ft.Container(
                  content=ft.Icon(
                      ft.Icons.NOTIFICATIONS_ACTIVE,
                      size=16,
                      color=ft.Colors.ON_SECONDARY_CONTAINER,
                  ),
                  width=34,
                  height=34,
                  border_radius=11,
                  bgcolor=opacite(0.14, ft.Colors.ON_SECONDARY_CONTAINER),
                  alignment=ft.Alignment.CENTER,
              ),
              ft.Column(
                  [
                      ft.Text(
                          "C'est l'heure !",
                          size=12,
                          weight=ft.FontWeight.BOLD,
                          color=ft.Colors.ON_SECONDARY_CONTAINER,
                      ),
                      ft.Text(
                          "Pense à cocher tes habitudes.",
                          size=10,
                          color=ft.Colors.ON_SECONDARY_CONTAINER,
                      ),
                  ],
                  spacing=0,
                  expand=True,
              ),
              bouton_fermer_banniere,
          ],
          spacing=10,
          vertical_alignment=ft.CrossAxisAlignment.CENTER,
      ),
      bgcolor=ft.Colors.SECONDARY_CONTAINER,
      border_radius=16,
      padding=ft.Padding(left=12, right=4, top=8, bottom=8),
      shadow=ft.BoxShadow(
          blur_radius=18,
          color=opacite(0.18, ft.Colors.BLACK),
          offset=ft.Offset(0, 6),
      ),
      visible=False,
  )

  # ---------- 5. Les statistiques ----------
  valeur_record = ft.Text(
      "0",
      key="record",
      size=20,
      weight=ft.FontWeight.BOLD,
  )
  valeur_taux = ft.Text(
      "—",
      key="taux",
      size=20,
      weight=ft.FontWeight.BOLD,
  )

  def carte_statistique(icone, couleur, valeur, libelle, cle):
    return ft.Container(
        key=cle,
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(icone, size=18, color=couleur),
                    width=38,
                    height=38,
                    border_radius=13,
                    bgcolor=opacite(0.12, couleur),
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(
                    [
                        valeur,
                        ft.Text(
                            libelle,
                            size=10,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    spacing=0,
                    expand=True,
                ),
                ft.Icon(
                    ft.Icons.CHEVRON_RIGHT,
                    size=15,
                    color=opacite(0.40, ft.Colors.ON_SURFACE_VARIANT),
                ),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border_radius=18,
        padding=12,
        border=bordure_douce(),
        expand=True,
        tooltip="Voir les statistiques",
        on_hover=None,
    )

  carte_record = carte_statistique(
      ft.Icons.LOCAL_FIRE_DEPARTMENT,
      ft.Colors.ORANGE,
      valeur_record,
      "Meilleure flamme",
      "carte_record",
  )
  carte_taux = carte_statistique(
      ft.Icons.INSIGHTS,
      ft.Colors.TEAL,
      valeur_taux,
      "Réussite 30 jours",
      "carte_taux",
  )
  zone_stats = ft.Row(
      [carte_record, carte_taux],
      key="stats",
      spacing=10,
      visible=False,
  )

  # ---------- 6. La semaine ----------
  semaine = ft.Row(alignment=ft.MainAxisAlignment.SPACE_BETWEEN)

  compteur_badges = ft.Text(
      "0/15",
      size=9,
      weight=ft.FontWeight.W_600,
      color=ft.Colors.ON_SURFACE_VARIANT,
  )
  bouton_badges = ft.TextButton(
      key="boutons_badges",
      content=ft.Row(
          [
              ft.Icon(
                  ft.Icons.WORKSPACE_PREMIUM,
                  size=14,
                  color=ft.Colors.AMBER,
              ),
              ft.Text(
                  "Badges",
                  size=10,
                  weight=ft.FontWeight.W_600,
              ),
              compteur_badges,
          ],
          spacing=4,
          tight=True,
      ),
      tooltip="Voir mes badges",
  )

  zone_semaine = ft.Container(
      key="zone_semaine",
      content=ft.Column(
          [
              ft.Row(
                  [
                      ft.Row(
                          [
                              ft.Icon(
                                  ft.Icons.CALENDAR_MONTH,
                                  size=14,
                                  color=ft.Colors.ON_SURFACE_VARIANT,
                              ),
                              ft.Text(
                                  "7 derniers jours",
                                  size=11,
                                  weight=ft.FontWeight.W_600,
                                  color=ft.Colors.ON_SURFACE_VARIANT,
                              ),
                          ],
                          spacing=6,
                      ),
                      bouton_badges,
                  ],
                  alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                  vertical_alignment=ft.CrossAxisAlignment.CENTER,
              ),
              semaine,
          ],
          spacing=10,
      ),
      bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
      border_radius=18,
      padding=14,
      border=bordure_douce(),
      visible=False,
  )

  # ---------- 7. La liste ----------
  liste = ft.ListView(
      key="liste",
      spacing=8,
      padding=0,
      expand=True,
  )

  bouton_vide = ft.FilledButton(
      key="bouton_vide",
      content="Ajouter ma première habitude",
      icon=ft.Icons.ADD,
      style=ft.ButtonStyle(
          bgcolor=ft.Colors.PRIMARY,
          color=ft.Colors.ON_PRIMARY,
          shape=ft.RoundedRectangleBorder(radius=12),
      ),
  )

  zone_vide = ft.Container(
      key="zone_vide",
      content=ft.Column(
          [
              ft.Container(
                  content=ft.Icon(
                      ft.Icons.SELF_IMPROVEMENT,
                      size=38,
                      color=ft.Colors.PRIMARY,
                  ),
                  width=86,
                  height=86,
                  border_radius=43,
                  bgcolor=opacite(0.12, ft.Colors.PRIMARY),
                  alignment=ft.Alignment.CENTER,
              ),
              ft.Text(
                  "C'est parti !",
                  size=20,
                  weight=ft.FontWeight.BOLD,
              ),
              ft.Text(
                  "Ajoute ta première habitude avec le bouton +\n"
                  "en haut pour commencer ta série.",
                  size=12,
                  color=ft.Colors.ON_SURFACE_VARIANT,
                  text_align=ft.TextAlign.CENTER,
              ),
              bouton_vide,
          ],
          spacing=10,
          horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          tight=True,
      ),
      alignment=ft.Alignment.CENTER,
      expand=True,
  )

  zone_repos = ft.Container(
      key="zone_repos",
      content=ft.Column(
          [
              ft.Container(
                  content=ft.Icon(
                      ft.Icons.BEDTIME,
                      size=36,
                      color=ft.Colors.PRIMARY,
                  ),
                  width=86,
                  height=86,
                  border_radius=43,
                  bgcolor=opacite(0.12, ft.Colors.PRIMARY),
                  alignment=ft.Alignment.CENTER,
              ),
              ft.Text(
                  "Jour de repos",
                  size=20,
                  weight=ft.FontWeight.BOLD,
              ),
              ft.Text(
                  "Aucune habitude prévue aujourd'hui.\n"
                  "Repose-toi bien, la série continue demain.",
                  size=12,
                  color=ft.Colors.ON_SURFACE_VARIANT,
                  text_align=ft.TextAlign.CENTER,
              ),
          ],
          spacing=10,
          horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          tight=True,
      ),
      alignment=ft.Alignment.CENTER,
      expand=True,
  )

  repos_autres = ft.Text(
      "",
      key="repos_autres",
      size=10,
      color=ft.Colors.ON_SURFACE_VARIANT,
      visible=False,
  )

  banniere_ordre = ft.Container(
      key="banniere_ordre",
      content=ft.Row(
          [
              ft.Icon(
                  ft.Icons.SWAP_VERT,
                  size=14,
                  color=ft.Colors.ON_SECONDARY_CONTAINER,
              ),
              ft.Text(
                  "Mode réorganisation : utilise les flèches ↑ ↓.",
                  size=10,
                  color=ft.Colors.ON_SECONDARY_CONTAINER,
                  expand=True,
              ),
          ],
          spacing=8,
      ),
      bgcolor=ft.Colors.SECONDARY_CONTAINER,
      border_radius=12,
      padding=ft.Padding(left=10, right=10, top=6, bottom=6),
      visible=False,
  )

  zone_contenu = ft.Column(key="zone_contenu", expand=True, spacing=0)

  # Les flammes affichées, pour pouvoir les faire vibrer ou briller.
  # La liste est reconstruite à chaque rafraîchissement.
  flammes = []

  # Vrai quand on réorganise les habitudes avec les flèches.
  mode_ordre = {"actif": False}

  # ---------- 8. La fenêtre d'ajout ----------
  champ = ft.TextField(
      key="champ",
      label="Nouvelle habitude",
      hint_text="ex. 30 min de sport",
      filled=True,
      fill_color=ft.Colors.SURFACE_CONTAINER_HIGHEST,
      border=ft.OutlineInputBorder(
          border_radius=ft.BorderRadius.all(14),
          side=ft.BorderSide(0, ft.Colors.TRANSPARENT),
      ),
      content_padding=ft.Padding(left=14, right=14, top=14, bottom=14),
      autofocus=True,
  )
  selecteur_jours = ft.SegmentedButton(
      key="jours",
      segments=[
          ft.Segment(value=str(i), label=ft.Text(JOURS_COURTS[i], size=11))
          for i in range(7)
      ],
      selected=[str(i) for i in range(7)],
      allow_multiple_selection=True,
      allow_empty_selection=False,
      show_selected_icon=False,
      style=ft.ButtonStyle(
          bgcolor={
              ft.ControlState.SELECTED: ft.Colors.PRIMARY,
              ft.ControlState.DEFAULT: ft.Colors.SURFACE_CONTAINER_HIGHEST,
          },
          color={
              ft.ControlState.SELECTED: ft.Colors.ON_PRIMARY,
              ft.ControlState.DEFAULT: ft.Colors.ON_SURFACE_VARIANT,
          },
      ),
  )
  bouton_annuler_ajout = ft.TextButton("Annuler")
  bouton_valider = ft.FilledButton(
      key="valider_ajout",
      content="Ajouter",
      icon=ft.Icons.CHECK,
      style=ft.ButtonStyle(
          bgcolor=ft.Colors.PRIMARY,
          color=ft.Colors.ON_PRIMARY,
          shape=ft.RoundedRectangleBorder(radius=12),
      ),
  )
  dialogue_ajout = ft.AlertDialog(
      key="dialogue_ajout",
      shape=ft.RoundedRectangleBorder(radius=24),
      title=ft.Row(
          [
              ft.Icon(ft.Icons.ADD_CIRCLE, size=18, color=ft.Colors.PRIMARY),
              ft.Text(
                  "Nouvelle habitude",
                  size=18,
                  weight=ft.FontWeight.BOLD,
              ),
          ],
          spacing=8,
      ),
      content=ft.Column(
          [
              champ,
              ft.Text(
                  "Jours de la semaine",
                  size=10,
                  weight=ft.FontWeight.W_600,
                  color=ft.Colors.ON_SURFACE_VARIANT,
              ),
              selecteur_jours,
          ],
          spacing=10,
          tight=True,
          width=300,
      ),
      actions=[bouton_annuler_ajout, bouton_valider],
      actions_alignment=ft.MainAxisAlignment.END,
  )

  # ---------- 9. Les réglages ----------
  rappel_switch = ft.Switch(
      key="rappel_switch",
      label="Rappel quotidien",
      value=bool(reglages.get("rappel_actif")),
      active_color=ft.Colors.PRIMARY,
  )
  effets_switch = ft.Switch(
      key="effets_switch",
      value=bool(reglages.get("effets_actifs", True)),
      active_color=ft.Colors.PRIMARY,
  )
  heure_dropdown = ft.Dropdown(
      key="heure",
      label="Heure",
      width=120,
      value=reglages.get("rappel_heure", "20:00"),
      options=[ft.DropdownOption(key=heure, text=heure) for heure in HEURES],
      filled=True,
      fill_color=ft.Colors.SURFACE_CONTAINER_HIGHEST,
      border=ft.OutlineInputBorder(border_radius=ft.BorderRadius.all(12)),
  )
  def creer_pastille_theme(theme):
    """Une petite bulle colorée pour choisir le thème."""
    choisi = reglages.get("theme") == theme["cle"]
    return ft.Container(
        key=f"theme_{theme['cle']}",
        width=34,
        height=34,
        border_radius=17,
        gradient=ft.LinearGradient(
            colors=theme["apercu"],
            begin=ft.Alignment.TOP_LEFT,
            end=ft.Alignment.BOTTOM_RIGHT,
        ),
        border=ft.Border.all(
            2.5 if choisi else 0,
            ft.Colors.ON_SURFACE if choisi else ft.Colors.TRANSPARENT,
        ),
        content=(
            ft.Icon(ft.Icons.CHECK, size=16, color=ft.Colors.WHITE)
            if choisi
            else None
        ),
        alignment=ft.Alignment.CENTER,
        on_click=lambda e, cle=theme["cle"]: choisir_theme(cle),
        ink=True,
        tooltip=theme["nom"],
        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
    )

  pastilles_theme = ft.Row(
      [creer_pastille_theme(theme) for theme in THEMES],
      alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
  )
  carte_theme = ft.Container(
      content=ft.Column(
          [
              ft.Row(
                  [
                      ft.Icon(
                          ft.Icons.PALETTE,
                          size=14,
                          color=ft.Colors.PRIMARY,
                      ),
                      ft.Text(
                          "Thème",
                          size=12,
                          weight=ft.FontWeight.W_600,
                      ),
                  ],
                  spacing=6,
              ),
              pastilles_theme,
          ],
          spacing=10,
      ),
      bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
      border_radius=16,
      padding=12,
  )

  bouton_fermer_reglages = ft.TextButton("Fermer")
  dialogue_reglages = ft.AlertDialog(
      key="dialogue",
      shape=ft.RoundedRectangleBorder(radius=24),
      title=ft.Row(
          [
              ft.Icon(ft.Icons.SETTINGS, size=18, color=ft.Colors.PRIMARY),
              ft.Text("Réglages", size=18, weight=ft.FontWeight.BOLD),
          ],
          spacing=8,
      ),
      content=ft.Column(
          [
              carte_theme,
              ft.Container(
                  content=ft.Column(
                      [
                          ft.Text(
                              "Reçois une bannière dans l'appli pour "
                              "penser à cocher.",
                              size=11,
                              color=ft.Colors.ON_SURFACE_VARIANT,
                          ),
                          rappel_switch,
                          ft.Divider(
                              height=1,
                              color=opacite(0.08, ft.Colors.ON_SURFACE),
                          ),
                          ft.Row(
                              [
                                  ft.Text("Heure du rappel", size=12),
                                  heure_dropdown,
                              ],
                              alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                              vertical_alignment=ft.CrossAxisAlignment.CENTER,
                          ),
                      ],
                      spacing=8,
                  ),
                  bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                  border_radius=16,
                  padding=12,
              ),
              ft.Container(
                  content=ft.Row(
                      [
                          ft.Icon(
                              ft.Icons.AC_UNIT,
                              size=16,
                              color=ft.Colors.LIGHT_BLUE,
                          ),
                          ft.Text(
                              "Un gel protège ta flamme quand tu rates un "
                              "jour. Tu en gagnes un tous les 7 jours "
                              "(3 maximum).",
                              size=10,
                              color=ft.Colors.ON_SURFACE_VARIANT,
                              expand=True,
                          ),
                      ],
                      spacing=8,
                      vertical_alignment=ft.CrossAxisAlignment.START,
                  ),
                  bgcolor=opacite(0.08, ft.Colors.LIGHT_BLUE),
                  border_radius=14,
                  padding=10,
              ),
              ft.Container(
                  content=ft.Row(
                      [
                          ft.Container(
                              content=ft.Icon(
                                  ft.Icons.CELEBRATION,
                                  size=16,
                                  color=ft.Colors.AMBER,
                              ),
                              width=34,
                              height=34,
                              border_radius=11,
                              bgcolor=opacite(0.14, ft.Colors.AMBER),
                              alignment=ft.Alignment.CENTER,
                          ),
                          ft.Column(
                              [
                                  ft.Text(
                                      "Confettis et son",
                                      size=12,
                                      weight=ft.FontWeight.W_600,
                                  ),
                                  ft.Text(
                                      "Une petite fête quand tu coches tout.",
                                      size=9,
                                      color=ft.Colors.ON_SURFACE_VARIANT,
                                  ),
                              ],
                              spacing=0,
                              expand=True,
                          ),
                          effets_switch,
                      ],
                      spacing=8,
                      vertical_alignment=ft.CrossAxisAlignment.CENTER,
                  ),
                  bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
                  border_radius=16,
                  padding=12,
              ),
          ],
          spacing=12,
          tight=True,
          width=300,
      ),
      actions=[bouton_fermer_reglages],
  )

  # ---------- 9b. La note du jour ----------
  note_cible = {"habitude": None}
  titre_note = ft.Text("Note", size=16, weight=ft.FontWeight.BOLD)
  champ_note = ft.TextField(
      key="champ_note",
      hint_text="Ce qui t'a aidé, ce qui t'a bloqué...",
      multiline=True,
      min_lines=3,
      max_lines=5,
      filled=True,
      fill_color=ft.Colors.SURFACE_CONTAINER_HIGHEST,
      border=ft.OutlineInputBorder(
          border_radius=ft.BorderRadius.all(14),
          side=ft.BorderSide(0, ft.Colors.TRANSPARENT),
      ),
      content_padding=ft.Padding(left=14, right=14, top=12, bottom=12),
  )
  bouton_effacer_note = ft.TextButton("Effacer")
  bouton_annuler_note = ft.TextButton("Annuler")
  bouton_enregistrer_note = ft.FilledButton("Enregistrer")
  dialogue_note = ft.AlertDialog(
      key="dialogue_note",
      shape=ft.RoundedRectangleBorder(radius=24),
      title=ft.Row(
          [
              ft.Icon(ft.Icons.EDIT_NOTE, size=18, color=ft.Colors.PRIMARY),
              titre_note,
          ],
          spacing=8,
      ),
      content=ft.Column([champ_note], width=300, tight=True),
      actions=[
          bouton_effacer_note,
          bouton_annuler_note,
          bouton_enregistrer_note,
      ],
  )

  # ---------- 9c. Le défi ----------
  defi_cible = {"habitude": None}
  defi_titre = ft.Text("Défi", size=16, weight=ft.FontWeight.BOLD)
  defi_texte = ft.Text(
      "",
      size=11,
      color=ft.Colors.ON_SURFACE_VARIANT,
  )
  defi_avancement = ft.Text(
      "",
      key="defi_avancement",
      size=11,
      weight=ft.FontWeight.W_600,
  )
  defi_barre = ft.ProgressBar(
      key="defi_barre",
      value=0,
      bar_height=8,
      color=ft.Colors.PRIMARY,
      bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
      border_radius=4,
  )
  defi_bloc = ft.Container(
      key="defi_bloc",
      content=ft.Column([defi_avancement, defi_barre], spacing=6),
      bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
      border_radius=14,
      padding=12,
      visible=False,
  )
  selecteur_defi = ft.SegmentedButton(
      key="defi_jours",
      segments=[
          ft.Segment(value=str(jours), label=ft.Text(f"{jours} j", size=11))
          for jours in DEFIS_POSSIBLES
      ],
      selected=["7"],
      allow_multiple_selection=False,
      allow_empty_selection=False,
      show_selected_icon=False,
      style=ft.ButtonStyle(
          bgcolor={
              ft.ControlState.SELECTED: ft.Colors.PRIMARY,
              ft.ControlState.DEFAULT: ft.Colors.SURFACE_CONTAINER_HIGHEST,
          },
          color={
              ft.ControlState.SELECTED: ft.Colors.ON_PRIMARY,
              ft.ControlState.DEFAULT: ft.Colors.ON_SURFACE_VARIANT,
          },
      ),
  )
  defi_choix = ft.Column(
      [
          ft.Text(
              "Durée du défi",
              size=10,
              weight=ft.FontWeight.W_600,
              color=ft.Colors.ON_SURFACE_VARIANT,
          ),
          selecteur_defi,
      ],
      spacing=6,
      tight=True,
  )
  bouton_lancer_defi = ft.FilledButton(
      key="lancer_defi",
      content="Lancer le défi",
      icon=ft.Icons.FLAG,
  )
  bouton_abandonner_defi = ft.TextButton("Abandonner")
  bouton_fermer_defi = ft.TextButton("Fermer")
  dialogue_defi = ft.AlertDialog(
      key="dialogue_defi",
      shape=ft.RoundedRectangleBorder(radius=24),
      title=ft.Row(
          [
              ft.Icon(
                  ft.Icons.MILITARY_TECH,
                  size=18,
                  color=ft.Colors.PRIMARY,
              ),
              defi_titre,
          ],
          spacing=8,
      ),
      content=ft.Column(
          [defi_texte, defi_bloc, defi_choix],
          width=300,
          spacing=12,
          tight=True,
      ),
      actions=[bouton_fermer_defi, bouton_abandonner_defi, bouton_lancer_defi],
  )

  # ---------- 9d. Les statistiques ----------
  contenu_stats = ft.Column(
      key="contenu_stats",
      spacing=12,
      scroll=ft.ScrollMode.AUTO,
      width=310,
      height=430,
  )
  bouton_fermer_stats = ft.TextButton("Fermer")
  dialogue_stats = ft.AlertDialog(
      key="dialogue_stats",
      shape=ft.RoundedRectangleBorder(radius=24),
      title=ft.Row(
          [
              ft.Icon(ft.Icons.BAR_CHART, size=18, color=ft.Colors.PRIMARY),
              ft.Text(
                  "Statistiques",
                  size=18,
                  weight=ft.FontWeight.BOLD,
              ),
          ],
          spacing=8,
      ),
      content=contenu_stats,
      actions=[bouton_fermer_stats],
  )

  # ---------- 9e. Les badges ----------
  contenu_badges = ft.Column(
      key="contenu_badges",
      spacing=12,
      scroll=ft.ScrollMode.AUTO,
      width=310,
      height=430,
  )
  bouton_fermer_badges = ft.TextButton("Fermer")
  dialogue_badges = ft.AlertDialog(
      key="dialogue_badges",
      shape=ft.RoundedRectangleBorder(radius=24),
      title=ft.Row(
          [
              ft.Icon(
                  ft.Icons.WORKSPACE_PREMIUM,
                  size=18,
                  color=ft.Colors.AMBER,
              ),
              ft.Text(
                  "Mes badges",
                  size=18,
                  weight=ft.FontWeight.BOLD,
              ),
          ],
          spacing=8,
      ),
      content=contenu_badges,
      actions=[bouton_fermer_badges],
  )

  # ---------- 10. Les fonctions ----------
  def sauvegarder():
    sauvegarder_tout(habitudes, reglages)

  def choisir_theme(cle):
    """Applique le thème tout de suite et le retient pour la prochaine fois."""
    reglages["theme"] = cle
    sauvegarder()
    page.theme = ft.Theme(
        color_scheme_seed=THEMES_PAR_CLE[cle]["couleur"]
    )
    pastilles_theme.controls = [
        creer_pastille_theme(theme) for theme in THEMES
    ]
    page.update()

  def cles_badges():
    """Les clés des badges déjà débloqués."""
    badges = etat_badges(
        habitudes, date.today(), reglages.get("defis_reussis") or []
    )
    return {badge["cle"] for badge in badges if badge["obtenu"]}

  def est_tout_coche():
    """Vrai si toutes les habitudes prévues aujourd'hui sont cochées."""
    prevues = habitudes_prevues(habitudes, date.today())
    return bool(prevues) and all(
        habitude.est_faite(date.today()) for habitude in prevues
    )

  # ---------- Les notes ----------
  def ouvrir_note(habitude):
    note_cible["habitude"] = habitude
    champ_note.value = habitude.note(date.today())
    titre_note.value = f"Note · {habitude.nom}"
    page.show_dialog(dialogue_note)
    page.update()

  def fermer_note(e):
    page.pop_dialog()
    page.update()

  def enregistrer_note(e):
    habitude = note_cible["habitude"]
    if habitude is not None:
      habitude.noter(date.today(), champ_note.value)
      sauvegarder()
      rafraichir()
    page.pop_dialog()
    page.update()

  def effacer_note(e):
    habitude = note_cible["habitude"]
    if habitude is not None:
      habitude.noter(date.today(), "")
      sauvegarder()
      rafraichir()
    page.pop_dialog()
    page.update()

  # ---------- Les défis ----------
  def ouvrir_defi(habitude):
    defi_cible["habitude"] = habitude
    defi_titre.value = f"Défi · {habitude.nom}"
    progression = habitude.progression_defi(date.today())

    if progression is not None:
      defi_texte.value = (
          "Continue ! Chaque jour prévu coché te rapproche du badge."
      )
      defi_bloc.visible = True
      defi_avancement.value = (
          f"{progression['reussis']} / {progression['jours']} "
          "jours réussis"
      )
      defi_barre.value = progression["reussis"] / progression["jours"]
      defi_choix.visible = False
      bouton_lancer_defi.visible = False
      bouton_abandonner_defi.visible = True
    else:
      defi_texte.value = (
          "Choisis une durée. Tu dois cocher l'habitude ce nombre de "
          "fois, uniquement les jours prévus."
      )
      defi_bloc.visible = False
      defi_choix.visible = True
      bouton_lancer_defi.visible = True
      bouton_abandonner_defi.visible = False

    page.show_dialog(dialogue_defi)
    page.update()

  def fermer_defi(e):
    page.pop_dialog()
    page.update()

  def lancer_defi(e):
    habitude = defi_cible["habitude"]
    if habitude is not None and selecteur_defi.selected:
      habitude.lancer_defi(int(selecteur_defi.selected[0]))
      sauvegarder()
      rafraichir()
    page.pop_dialog()
    page.update()

  def abandonner_defi(e):
    habitude = defi_cible["habitude"]
    if habitude is not None:
      habitude.abandonner_defi()
      sauvegarder()
      rafraichir()
    page.pop_dialog()
    page.update()

  def verifier_defi_termine(habitude):
    """Enregistre un défi fini et renvoie son avancement, sinon None."""
    progression = habitude.progression_defi(date.today())
    if progression is None or not progression["termine"]:
      return None

    defis = reglages.get("defis_reussis")
    if not isinstance(defis, list):
      defis = []
    defis.append(
        {
            "jours": progression["jours"],
            "date": date.today().isoformat(),
            "habitude": habitude.nom,
        }
    )
    reglages["defis_reussis"] = defis
    habitude.abandonner_defi()
    return progression

  # ---------- Les statistiques ----------
  def mini_stat(libelle, valeur, couleur):
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(
                    str(valeur),
                    size=16,
                    weight=ft.FontWeight.BOLD,
                    color=couleur,
                ),
                ft.Text(
                    libelle,
                    size=8,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    text_align=ft.TextAlign.CENTER,
                ),
            ],
            spacing=0,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border_radius=12,
        padding=8,
        expand=True,
    )

  def construire_stats():
    jour = date.today()

    # Le petit graphique en barres des 30 derniers jours.
    barres = []
    for info in jours_recents(habitudes, jour, 30):
      taux = info["taux"]
      if taux is None:
        hauteur = 3
        couleur = opacite(0.15, ft.Colors.ON_SURFACE_VARIANT)
        aide = f"{date_en_francais(info['jour'])} : repos"
      else:
        hauteur = max(4, round(taux * 86))
        if taux >= 1:
          couleur = ft.Colors.PRIMARY
        elif taux > 0:
          couleur = ft.Colors.PRIMARY_CONTAINER
        else:
          couleur = opacite(0.20, ft.Colors.ON_SURFACE_VARIANT)
        aide = (
            f"{date_en_francais(info['jour'])} : "
            f"{info['faites']}/{info['prevues']}"
        )
      barres.append(
          ft.Container(
              width=6,
              height=hauteur,
              border_radius=3,
              bgcolor=couleur,
              tooltip=aide,
          )
      )

    graphique = ft.Row(
        barres,
        height=92,
        spacing=2,
        vertical_alignment=ft.CrossAxisAlignment.END,
    )
    carte_graphique = ft.Container(
        content=ft.Column(
            [
                ft.Text(
                    "30 derniers jours",
                    size=10,
                    weight=ft.FontWeight.W_600,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                graphique,
                ft.Row(
                    [
                        ft.Text(
                            "il y a 30 j",
                            size=8,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Text(
                            "aujourd'hui",
                            size=8,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
            ],
            spacing=6,
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border_radius=14,
        padding=12,
    )

    resume = ft.Row(
        [
            mini_stat("Coches", total_coches(habitudes), ft.Colors.TEAL),
            mini_stat(
                "Flamme",
                max(
                    (
                        meilleure_serie(habitude, jour)
                        for habitude in habitudes
                    ),
                    default=0,
                ),
                ft.Colors.ORANGE,
            ),
            mini_stat(
                "Parfaites",
                jours_parfaits(habitudes, jour),
                ft.Colors.PINK,
            ),
        ],
        spacing=8,
    )

    meilleur = meilleur_jour_semaine(habitudes, jour)
    if meilleur is None:
      texte_meilleur = "Pas encore assez de données."
    else:
      texte_meilleur = (
          f"{JOURS[meilleur['jour']].capitalize()} · "
          f"{round(meilleur['taux'] * 100)} %"
      )
    carte_jour = ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(
                        ft.Icons.CALENDAR_MONTH,
                        size=18,
                        color=ft.Colors.CYAN,
                    ),
                    width=38,
                    height=38,
                    border_radius=13,
                    bgcolor=opacite(0.12, ft.Colors.CYAN),
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(
                    [
                        ft.Text(
                            "Meilleur jour",
                            size=9,
                            color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Text(
                            texte_meilleur,
                            size=13,
                            weight=ft.FontWeight.W_600,
                        ),
                    ],
                    spacing=0,
                    expand=True,
                ),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border_radius=14,
        padding=12,
    )

    lignes = []
    for info in taux_par_habitude(habitudes, jour, 30):
      habitude = info["habitude"]
      taux = info["taux"] or 0
      lignes.append(
          ft.Column(
              [
                  ft.Row(
                      [
                          ft.Text(
                              habitude.nom,
                              size=10,
                              weight=ft.FontWeight.W_600,
                              expand=True,
                              max_lines=1,
                              overflow=ft.TextOverflow.ELLIPSIS,
                          ),
                          ft.Text(
                              (
                                  f"{info['faites']}/{info['prevues']}"
                                  if info["prevues"]
                                  else "—"
                              ),
                              size=9,
                              color=ft.Colors.ON_SURFACE_VARIANT,
                          ),
                      ],
                      spacing=6,
                  ),
                  ft.ProgressBar(
                      value=taux,
                      bar_height=5,
                      color=ft.Colors.PRIMARY,
                      bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                      border_radius=3,
                  ),
              ],
              spacing=3,
          )
      )
    carte_habitudes = ft.Container(
        content=ft.Column(
            [
                ft.Text(
                    "Par habitude (30 j)",
                    size=10,
                    weight=ft.FontWeight.W_600,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                ),
                *lignes,
            ],
            spacing=8,
        ),
        bgcolor=ft.Colors.SURFACE_CONTAINER_HIGH,
        border_radius=14,
        padding=12,
    )

    contenu_stats.controls = [
        resume,
        carte_graphique,
        carte_jour,
        carte_habitudes,
    ]

  def ouvrir_stats(e):
    construire_stats()
    page.show_dialog(dialogue_stats)
    page.update()

  def fermer_stats(e):
    page.pop_dialog()
    page.update()

  # ---------- Les badges ----------
  def carte_badge(badge):
    obtenu = badge["obtenu"]
    icone = BADGES_ICONES.get(badge["cle"], ft.Icons.EMOJI_EVENTS)
    couleur = (
        BADGES_COULEURS.get(badge["cle"], ft.Colors.PRIMARY)
        if obtenu
        else ft.Colors.ON_SURFACE_VARIANT
    )
    return ft.Container(
        key=f"badge_{badge['cle']}",
        width=142,
        padding=10,
        border_radius=14,
        bgcolor=(
            opacite(0.10, couleur)
            if obtenu
            else ft.Colors.SURFACE_CONTAINER_HIGH
        ),
        border=ft.Border.all(
            1,
            (
                opacite(0.35, couleur)
                if obtenu
                else opacite(0.06, ft.Colors.ON_SURFACE)
            ),
        ),
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Icon(icone, size=18, color=couleur),
                    width=36,
                    height=36,
                    border_radius=12,
                    bgcolor=opacite(0.15, couleur),
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Text(
                    badge["nom"],
                    size=10,
                    weight=ft.FontWeight.W_600,
                    text_align=ft.TextAlign.CENTER,
                    max_lines=1,
                    overflow=ft.TextOverflow.ELLIPSIS,
                ),
                ft.Text(
                    badge["description"],
                    size=8,
                    color=ft.Colors.ON_SURFACE_VARIANT,
                    text_align=ft.TextAlign.CENTER,
                    max_lines=2,
                ),
                ft.Text(
                    (
                        "Débloqué"
                        if obtenu
                        else f"{badge['valeur']} / {badge['cible']}"
                    ),
                    size=8,
                    weight=ft.FontWeight.W_600,
                    color=couleur,
                ),
            ],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            tight=True,
        ),
    )

  def construire_badges():
    badges = etat_badges(
        habitudes, date.today(), reglages.get("defis_reussis") or []
    )
    obtenus = sum(1 for badge in badges if badge["obtenu"])
    entete = ft.Column(
        [
            ft.Text(
                f"{obtenus} badge(s) sur {len(badges)}",
                size=12,
                weight=ft.FontWeight.W_600,
            ),
            ft.ProgressBar(
                value=obtenus / len(badges) if badges else 0,
                bar_height=6,
                color=ft.Colors.AMBER,
                bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                border_radius=3,
            ),
        ],
        spacing=5,
    )
    contenu_badges.controls = [
        entete,
        ft.Row(
            [carte_badge(badge) for badge in badges],
            wrap=True,
            spacing=8,
            run_spacing=8,
        ),
    ]

  def ouvrir_badges(e):
    construire_badges()
    page.show_dialog(dialogue_badges)
    page.update()

  def fermer_badges(e):
    page.pop_dialog()
    page.update()

  # ---------- La réorganisation ----------
  def deplacer(habitude, direction):
    prevues = habitudes_prevues(habitudes, date.today())
    if habitude not in prevues:
      return
    position = prevues.index(habitude)
    cible = position + direction
    if cible < 0 or cible >= len(prevues):
      return

    autre = prevues[cible]
    i = habitudes.index(habitude)
    j = habitudes.index(autre)
    habitudes[i], habitudes[j] = habitudes[j], habitudes[i]
    sauvegarder()
    rafraichir()
    page.update()

  def basculer_ordre(e):
    mode_ordre["actif"] = not mode_ordre["actif"]
    actif = mode_ordre["actif"]
    bouton_ordre.icon = ft.Icons.CHECK if actif else ft.Icons.SWAP_VERT
    bouton_ordre.tooltip = (
        "Terminer la réorganisation"
        if actif
        else "Réorganiser les habitudes"
    )
    bouton_ordre.bgcolor = opacite(
        0.32 if actif else 0.16, ft.Colors.ON_PRIMARY
    )
    rafraichir()
    page.update()

  # ---------- Les confettis et le son ----------
  def jouer_son():
    """Joue une petite mélodie (Windows uniquement)."""
    try:
      import winsound
    except ImportError:
      return

    def melodie():
      try:
        for frequence, duree in ((784, 90), (988, 90), (1175, 160)):
          winsound.Beep(frequence, duree)
      except Exception:
        pass

    threading.Thread(target=melodie, daemon=True).start()

  def lancer_confettis():
    overlay = getattr(page, "overlay", None)
    if overlay is None:
      return

    largeur = page.width or 480
    hauteur = page.height or 800
    couleurs = [
        ft.Colors.PRIMARY,
        ft.Colors.TERTIARY,
        ft.Colors.AMBER,
        ft.Colors.PINK,
        ft.Colors.CYAN,
        ft.Colors.GREEN,
    ]
    pieces = []
    for _ in range(40):
      pieces.append(
          ft.Container(
              width=random.choice([6, 8, 10]),
              height=random.choice([6, 8, 10]),
              bgcolor=random.choice(couleurs),
              border_radius=2,
              left=random.uniform(0, max(10, largeur - 12)),
              top=-20 - random.uniform(0, 240),
              rotate=random.uniform(-1, 1),
              animate_position=ft.Animation(
                  int(1400 + random.uniform(0, 700)),
                  ft.AnimationCurve.EASE_IN,
              ),
              animate_rotation=ft.Animation(
                  1300, ft.AnimationCurve.EASE_IN_OUT
              ),
          )
      )

    calque = ft.Container(
        width=largeur,
        height=hauteur,
        ignore_interactions=True,
        content=ft.Stack(pieces, width=largeur, height=hauteur),
    )
    overlay.append(calque)
    page.update()

    async def tomber():
      await asyncio.sleep(0.03)
      for piece in pieces:
        piece.top = hauteur + 30
        piece.rotate = random.uniform(-5, 5)
      page.update()
      await asyncio.sleep(2.4)
      if calque in overlay:
        overlay.remove(calque)
      page.update()

    page.run_task(tomber)

  def afficher_recompenses(cles_nouvelles, defi_termine):
    badges = etat_badges(
        habitudes, date.today(), reglages.get("defis_reussis") or []
    )
    par_cle = {badge["cle"]: badge for badge in badges}
    lignes = []

    if defi_termine is not None:
      lignes.append(
          ft.Row(
              [
                  ft.Icon(
                      ft.Icons.MILITARY_TECH,
                      size=20,
                      color=ft.Colors.GREEN,
                  ),
                  ft.Text(
                      f"Défi {defi_termine['jours']} jours réussi !",
                      size=13,
                      weight=ft.FontWeight.W_600,
                  ),
              ],
              spacing=8,
          )
      )

    for cle in sorted(cles_nouvelles):
      badge = par_cle.get(cle)
      if badge is None:
        continue
      lignes.append(
          ft.Row(
              [
                  ft.Icon(
                      BADGES_ICONES.get(cle, ft.Icons.EMOJI_EVENTS),
                      size=18,
                      color=BADGES_COULEURS.get(cle, ft.Colors.PRIMARY),
                  ),
                  ft.Column(
                      [
                          ft.Text(
                              badge["nom"],
                              size=11,
                              weight=ft.FontWeight.W_600,
                          ),
                          ft.Text(
                              badge["description"],
                              size=9,
                              color=ft.Colors.ON_SURFACE_VARIANT,
                          ),
                      ],
                      spacing=0,
                      expand=True,
                  ),
              ],
              spacing=8,
          )
      )

    if not lignes:
      return

    def fermer(e):
      page.pop_dialog()
      page.update()

    dialogue = ft.AlertDialog(
        key="dialogue_recompense",
        shape=ft.RoundedRectangleBorder(radius=24),
        title=ft.Row(
            [
                ft.Icon(
                    ft.Icons.AUTO_AWESOME,
                    size=20,
                    color=ft.Colors.AMBER,
                ),
                ft.Text(
                    "Bravo !",
                    size=18,
                    weight=ft.FontWeight.BOLD,
                ),
            ],
            spacing=8,
        ),
        content=ft.Column(lignes, spacing=10, width=290, tight=True),
        actions=[ft.TextButton("Merci !", on_click=fermer)],
    )
    page.show_dialog(dialogue)
    page.update()

  async def feter(cles_nouvelles, defi_termine, parfait):
    if reglages.get("effets_actifs", True):
      jouer_son()
      lancer_confettis()
    await asyncio.sleep(0.35)
    if cles_nouvelles or defi_termine is not None:
      afficher_recompenses(cles_nouvelles, defi_termine)

  def creer_ligne(habitude):
    """Une carte d'habitude avec sa pastille, sa série et sa suppression."""
    jour = date.today()
    fait = habitude.est_faite(jour)
    etat = etat_flamme(habitude, jour)
    serie = etat.serie
    gele = etat.gele and serie > 0
    initiale = (habitude.nom.strip()[:1] or "?").upper()
    note_du_jour = habitude.note(jour)
    progression = habitude.progression_defi(jour)

    # Position dans la liste visible, pour activer les bonnes flèches.
    prevues_du_jour = habitudes_prevues(habitudes, jour)
    position = (
        prevues_du_jour.index(habitude)
        if habitude in prevues_du_jour
        else -1
    )
    peut_monter = position > 0
    peut_descendre = 0 <= position < len(prevues_du_jour) - 1

    def changer_etat(e):
      avant_parfait = est_tout_coche()
      avant_badges = cles_badges()

      habitude.cocher(jour, not fait)
      defi_termine = verifier_defi_termine(habitude)
      sauvegarder()
      rafraichir()
      page.update()
      page.run_task(pop_flamme, habitude.nom)

      apres_parfait = est_tout_coche()
      nouveaux = cles_badges() - avant_badges
      if (
          (not avant_parfait and apres_parfait)
          or nouveaux
          or defi_termine is not None
      ):
        page.run_task(
            feter,
            nouveaux,
            defi_termine,
            not avant_parfait and apres_parfait,
        )

    def supprimer(e):
      habitudes.remove(habitude)
      sauvegarder()
      rafraichir()
      page.update()

    cercle = ft.Container(
        key=f"coche_{habitude.nom}",
        data="coche",
        width=42,
        height=42,
        border_radius=21,
        bgcolor=(
            ft.Colors.PRIMARY if fait
            else ft.Colors.SURFACE_CONTAINER_HIGHEST
        ),
        border=ft.Border.all(
            1.5,
            ft.Colors.PRIMARY if fait else ft.Colors.OUTLINE_VARIANT,
        ),
        content=(
            ft.Icon(ft.Icons.CHECK, size=20, color=ft.Colors.ON_PRIMARY)
            if fait
            else ft.Text(
                initiale,
                size=15,
                weight=ft.FontWeight.BOLD,
                color=ft.Colors.ON_SURFACE_VARIANT,
            )
        ),
        alignment=ft.Alignment.CENTER,
        on_click=changer_etat,
        ink=True,
        tooltip="Décocher" if fait else "Cocher",
        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
    )

    couleur_flamme = (
        ft.Colors.LIGHT_BLUE if gele else ft.Colors.ORANGE
    )
    icone_flamme = ft.Icon(
        ft.Icons.LOCAL_FIRE_DEPARTMENT,
        size=14,
        color=couleur_flamme,
        scale=1.0,
        rotate=0.0,
        animate_scale=ft.Animation(700, ft.AnimationCurve.EASE_IN_OUT),
        animate_rotation=ft.Animation(700, ft.AnimationCurve.EASE_IN_OUT),
    )
    flammes.append(
        {"nom": habitude.nom, "icone": icone_flamme, "gele": gele}
    )

    # Trois emplacements de gel : les pleins sont disponibles, les pâles
    # ont déjà été utilisés.
    flocons = ft.Row(
        [
            ft.Icon(
                ft.Icons.AC_UNIT,
                size=8,
                color=(
                    ft.Colors.LIGHT_BLUE
                    if numero < etat.gels
                    else opacite(0.22, ft.Colors.ON_SURFACE_VARIANT)
                ),
            )
            for numero in range(GELS_MAX)
        ],
        spacing=1,
        tight=True,
    )

    badge = ft.Container(
        key=f"flamme_{habitude.nom}",
        content=ft.Column(
            [
                ft.Row(
                    [
                        icone_flamme,
                        ft.Text(
                            str(serie),
                            size=11,
                            weight=ft.FontWeight.BOLD,
                            color=couleur_flamme,
                        ),
                    ],
                    spacing=2,
                    tight=True,
                ),
                flocons,
            ],
            spacing=0,
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=opacite(0.12, couleur_flamme),
        border_radius=10,
        padding=ft.Padding(left=7, right=7, top=3, bottom=3),
        visible=serie > 0,
        tooltip=(
            f"Flamme gelée · {etat.gels} gel(s) restant(s). "
            "Coche aujourd'hui pour la rallumer."
            if gele
            else (
                f"{serie} jour d'affilée · {etat.gels} gel(s) restant(s)"
                if serie == 1
                else f"{serie} jours d'affilée · "
                f"{etat.gels} gel(s) restant(s)"
            )
        ),
    )

    def petit_bouton(icone, cle, aide, action, couleur=None, actif=True):
      return ft.IconButton(
          key=cle,
          icon=icone,
          icon_size=16,
          icon_color=(
              couleur
              if couleur
              else opacite(0.55, ft.Colors.ON_SURFACE_VARIANT)
          ),
          width=30,
          height=30,
          padding=0,
          tooltip=aide,
          on_click=action,
          disabled=not actif,
      )

    if mode_ordre["actif"]:
      actions = [
          petit_bouton(
              ft.Icons.ARROW_UPWARD,
              f"monter_{habitude.nom}",
              "Monter",
              lambda e, h=habitude: deplacer(h, -1),
              actif=peut_monter,
          ),
          petit_bouton(
              ft.Icons.ARROW_DOWNWARD,
              f"descendre_{habitude.nom}",
              "Descendre",
              lambda e, h=habitude: deplacer(h, 1),
              actif=peut_descendre,
          ),
          petit_bouton(
              ft.Icons.DELETE_OUTLINE,
              f"supprimer_{habitude.nom}",
              "Supprimer",
              supprimer,
          ),
      ]
    else:
      actions = [
          petit_bouton(
              ft.Icons.EDIT_NOTE,
              f"note_{habitude.nom}",
              "Note du jour",
              lambda e, h=habitude: ouvrir_note(h),
              couleur=ft.Colors.PRIMARY if note_du_jour else None,
          ),
          petit_bouton(
              ft.Icons.FLAG if progression else ft.Icons.OUTLINED_FLAG,
              f"defi_{habitude.nom}",
              "Défi",
              lambda e, h=habitude: ouvrir_defi(h),
              couleur=ft.Colors.PRIMARY if progression else None,
          ),
          petit_bouton(
              ft.Icons.DELETE_OUTLINE,
              f"supprimer_{habitude.nom}",
              "Supprimer",
              supprimer,
          ),
      ]

    infos = [
        ft.Text(
            habitude.nom,
            key=f"nom_{habitude.nom}",
            size=15,
            weight=ft.FontWeight.W_600,
            color=ft.Colors.ON_SURFACE,
            max_lines=1,
            overflow=ft.TextOverflow.ELLIPSIS,
        ),
        ft.Text(
            texte_jours(habitude),
            size=10,
            color=ft.Colors.ON_SURFACE_VARIANT,
        ),
    ]
    if note_du_jour:
      infos.append(
          ft.Text(
              note_du_jour,
              key=f"apercu_note_{habitude.nom}",
              size=9,
              italic=True,
              color=ft.Colors.PRIMARY,
              max_lines=1,
              overflow=ft.TextOverflow.ELLIPSIS,
          )
      )
    if progression:
      infos.append(
          ft.Column(
              key=f"defi_info_{habitude.nom}",
              controls=[
                  ft.Text(
                      f"Défi {progression['jours']} j · "
                      f"{progression['reussis']}/{progression['jours']}",
                      size=9,
                      weight=ft.FontWeight.W_600,
                      color=ft.Colors.PRIMARY,
                  ),
                  ft.ProgressBar(
                      value=(
                          progression["reussis"] / progression["jours"]
                      ),
                      bar_height=3,
                      color=ft.Colors.PRIMARY,
                      bgcolor=ft.Colors.SURFACE_CONTAINER_HIGHEST,
                      border_radius=2,
                  ),
              ],
              spacing=2,
          )
      )

    carte = ft.Container(
        content=ft.Row(
            [
                cercle,
                ft.Column(infos, spacing=1, expand=True),
                badge,
                *actions,
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        ),
        bgcolor=(
            opacite(0.10, ft.Colors.LIGHT_BLUE)
            if gele
            else ft.Colors.SURFACE_CONTAINER_HIGH
        ),
        border_radius=18,
        padding=ft.Padding(left=12, right=4, top=8, bottom=8),
        border=(
            ft.Border.all(1, opacite(0.40, ft.Colors.LIGHT_BLUE))
            if gele
            else bordure_douce()
        ),
        animate=ft.Animation(180, ft.AnimationCurve.EASE_OUT),
    )

    def survol(e):
      survole = str(e.data).lower() == "true"
      if gele:
        carte.bgcolor = opacite(
            0.16 if survole else 0.10, ft.Colors.LIGHT_BLUE
        )
      else:
        carte.bgcolor = (
            ft.Colors.SURFACE_CONTAINER_HIGHEST
            if survole
            else ft.Colors.SURFACE_CONTAINER_HIGH
        )
      carte.update()

    carte.on_hover = survol
    return carte

  def creer_semaine():
    """Sept mini-cartes : une par jour, avec la date et la réussite."""
    points = []
    aujourd_hui = date.today()

    # Les jours où au moins une flamme a été sauvée par un gel.
    jours_geles = set()
    for habitude in habitudes:
      jours_geles.update(etat_flamme(habitude, aujourd_hui).jours_geles)

    for i in range(6, -1, -1):
      jour = aujourd_hui - timedelta(days=i)
      prevues = habitudes_prevues(habitudes, jour)
      faites = nombre_faites(prevues, jour)
      est_aujourd_hui = jour == aujourd_hui

      if not prevues:
        fond = ft.Colors.TRANSPARENT
        bordure = ft.Border.all(1, ft.Colors.OUTLINE_VARIANT)
        contenu = ft.Text(
            "–",
            size=12,
            color=opacite(0.45, ft.Colors.ON_SURFACE_VARIANT),
        )
        bulle = f"{date_en_francais(jour)} : repos"
      elif faites == len(prevues):
        fond = ft.Colors.PRIMARY
        bordure = None
        contenu = ft.Text(
            str(jour.day),
            size=11,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ON_PRIMARY,
        )
        bulle = f"{date_en_francais(jour)} : {faites}/{len(prevues)}"
      elif faites > 0:
        fond = ft.Colors.PRIMARY_CONTAINER
        bordure = None
        contenu = ft.Text(
            str(jour.day),
            size=11,
            weight=ft.FontWeight.BOLD,
            color=ft.Colors.ON_PRIMARY_CONTAINER,
        )
        bulle = f"{date_en_francais(jour)} : {faites}/{len(prevues)}"
      else:
        fond = ft.Colors.SURFACE_CONTAINER_HIGHEST
        bordure = None
        contenu = ft.Text(
            str(jour.day),
            size=11,
            color=ft.Colors.ON_SURFACE_VARIANT,
        )
        bulle = f"{date_en_francais(jour)} : 0/{len(prevues)}"

      # Le jour actuel est entouré, sauf s'il est déjà plein.
      if est_aujourd_hui and fond != ft.Colors.PRIMARY:
        bordure = ft.Border.all(1.5, ft.Colors.PRIMARY)

      # Un petit flocon signale qu'un gel a sauvé la flamme ce jour-là.
      if jour in jours_geles:
        contenu = ft.Stack(
            [
                ft.Container(
                    content=contenu,
                    alignment=ft.Alignment.CENTER,
                    width=30,
                    height=30,
                ),
                ft.Icon(
                    ft.Icons.AC_UNIT,
                    size=9,
                    color=(
                        ft.Colors.ON_PRIMARY
                        if fond == ft.Colors.PRIMARY
                        else ft.Colors.PRIMARY
                    ),
                    right=-1,
                    bottom=-1,
                ),
            ],
            width=30,
            height=30,
        )
        bulle = f"{bulle} · flamme gelée"

      points.append(
          ft.Column(
              [
                  ft.Text(
                      JOURS_COURTS[jour.weekday()],
                      size=9,
                      weight=(
                          ft.FontWeight.BOLD if est_aujourd_hui
                          else ft.FontWeight.NORMAL
                      ),
                      color=(
                          ft.Colors.PRIMARY if est_aujourd_hui
                          else ft.Colors.ON_SURFACE_VARIANT
                      ),
                  ),
                  ft.Container(
                      width=30,
                      height=30,
                      border_radius=10,
                      bgcolor=fond,
                      border=bordure,
                      content=contenu,
                      alignment=ft.Alignment.CENTER,
                      tooltip=bulle,
                  ),
              ],
              spacing=4,
              tight=True,
              horizontal_alignment=ft.CrossAxisAlignment.CENTER,
          )
      )
    return points

  def rafraichir():
    """Recalcule tout l'écran à partir des données."""
    jour = date.today()
    prevues = habitudes_prevues(habitudes, jour)
    faites = nombre_faites(prevues, jour)
    total = len(prevues)

    date_texte.value = date_en_francais(jour)

    if not habitudes:
      hero_statut.value = "Ajoute ta première habitude"
    elif total == 0:
      hero_statut.value = "Jour de repos aujourd'hui"
    elif faites == total:
      hero_statut.value = "Tout est coché, bravo !"
    else:
      hero_statut.value = f"{faites} sur {total} aujourd'hui"

    anneau.value = faites / total if total else 0
    hero_score.value = f"{faites}/{total}" if total else "—"
    pill_parfait.visible = total > 0 and faites == total

    liste.controls.clear()
    flammes.clear()
    for habitude in prevues:
      liste.controls.append(creer_ligne(habitude))

    if not habitudes:
      zone_contenu.controls = [zone_vide]
    elif total == 0:
      zone_contenu.controls = [zone_repos]
    else:
      zone_contenu.controls = [liste]

    en_repos = len(habitudes) - total
    if en_repos == 1:
      repos_autres.value = "1 habitude en repos aujourd'hui."
    else:
      repos_autres.value = f"{en_repos} habitudes en repos aujourd'hui."
    repos_autres.visible = total > 0 and en_repos > 0

    zone_stats.visible = len(habitudes) > 0
    record = 0
    for habitude in habitudes:
      record = max(record, meilleure_serie(habitude, jour))
    valeur_record.value = str(record)

    taux = taux_reussite(habitudes, jour)
    valeur_taux.value = f"{round(taux * 100)} %" if taux is not None else "—"

    zone_semaine.visible = len(habitudes) > 0
    semaine.controls = creer_semaine()

    # Le mode réorganisation et le compteur de badges.
    banniere_ordre.visible = mode_ordre["actif"]
    bouton_ordre.icon = (
        ft.Icons.CHECK if mode_ordre["actif"] else ft.Icons.SWAP_VERT
    )
    bouton_ordre.bgcolor = opacite(
        0.32 if mode_ordre["actif"] else 0.16, ft.Colors.ON_PRIMARY
    )
    badges = etat_badges(
        habitudes, jour, reglages.get("defis_reussis") or []
    )
    obtenus = sum(1 for badge in badges if badge["obtenu"])
    compteur_badges.value = f"{obtenus}/{len(badges)}"

  def ajouter(e):
    nom = champ.value.strip()

    if nom == "":
      champ.error = "Écris le nom d'une habitude."
      page.update()
      return

    for habitude in habitudes:
      if habitude.nom.lower() == nom.lower():
        champ.error = "Cette habitude existe déjà."
        page.update()
        return

    jours = {int(valeur) for valeur in selecteur_jours.selected}
    if not jours:
      champ.error = "Choisis au moins un jour."
      page.update()
      return

    habitudes.append(Habitude(nom, jours=jours, cree_le=date.today()))
    sauvegarder()

    champ.value = ""
    champ.error = None
    selecteur_jours.selected = [str(i) for i in range(7)]
    rafraichir()
    page.pop_dialog()
    page.update()

  def ouvrir_ajout(e):
    champ.error = None
    page.show_dialog(dialogue_ajout)

  def fermer_ajout(e):
    page.pop_dialog()

  def verifier_rappel():
    marqueur = rappel_a_afficher(reglages, datetime.now())
    if marqueur is None:
      return
    reglages["dernier_rappel"] = marqueur
    sauvegarder()
    banniere.visible = True
    page.update()

  async def boucle_rappel():
    while True:
      try:
        verifier_rappel()
      except Exception as erreur:
        print(f"Rappel : {erreur}")
      await asyncio.sleep(20)

  async def pop_flamme(nom):
    """Petit rebond de la flamme quand on coche une habitude."""
    await asyncio.sleep(0.05)
    for entree in list(flammes):
      if entree["nom"] == nom:
        entree["icone"].scale = 1.5
        entree["icone"].update()
        await asyncio.sleep(0.18)
        entree["icone"].scale = 1.0
        entree["icone"].update()
        break

  async def boucle_flammes():
    """Fait respirer les flammes actives et frissonner les flammes gelées."""
    grand = False
    while True:
      await asyncio.sleep(0.9)
      grand = not grand
      for entree in list(flammes):
        icone = entree["icone"]
        try:
          if entree["gele"]:
            icone.rotate = -0.09 if grand else 0.09
          else:
            icone.scale = 1.12 if grand else 1.0
          icone.update()
        except Exception:
          # La flamme a pu être retirée entre-temps : on ignore.
          pass

  def ouvrir_reglages(e):
    rappel_switch.value = bool(reglages.get("rappel_actif"))
    heure_dropdown.value = reglages.get("rappel_heure", "20:00")
    effets_switch.value = bool(reglages.get("effets_actifs", True))
    page.show_dialog(dialogue_reglages)

  def fermer_reglages(e):
    page.pop_dialog()

  def changer_rappel(e):
    reglages["rappel_actif"] = rappel_switch.value
    sauvegarder()
    page.update()

  def changer_heure(e):
    if heure_dropdown.value:
      reglages["rappel_heure"] = heure_dropdown.value
      sauvegarder()
    page.update()

  def changer_effets(e):
    reglages["effets_actifs"] = bool(effets_switch.value)
    sauvegarder()
    page.update()

  def fermer_banniere(e):
    banniere.visible = False
    page.update()

  # ---------- 11. Branchement des boutons ----------
  bouton_reglages.on_click = ouvrir_reglages
  bouton_nouveau.on_click = ouvrir_ajout
  bouton_vide.on_click = ouvrir_ajout
  bouton_ordre.on_click = basculer_ordre
  bouton_badges.on_click = ouvrir_badges
  carte_record.on_click = ouvrir_stats
  carte_taux.on_click = ouvrir_stats
  bouton_annuler_ajout.on_click = fermer_ajout
  bouton_fermer_banniere.on_click = fermer_banniere
  bouton_fermer_reglages.on_click = fermer_reglages
  bouton_effacer_note.on_click = effacer_note
  bouton_annuler_note.on_click = fermer_note
  bouton_enregistrer_note.on_click = enregistrer_note
  bouton_fermer_defi.on_click = fermer_defi
  bouton_lancer_defi.on_click = lancer_defi
  bouton_abandonner_defi.on_click = abandonner_defi
  bouton_fermer_stats.on_click = fermer_stats
  bouton_fermer_badges.on_click = fermer_badges
  rappel_switch.on_change = changer_rappel
  heure_dropdown.on_change = changer_heure
  effets_switch.on_change = changer_effets
  bouton_valider.on_click = ajouter
  champ.on_submit = ajouter

  # ---------- 12. L'écran ----------
  rafraichir()

  page.add(
      ft.Container(
          content=ft.Column(
              [
                  hero,
                  banniere,
                  zone_stats,
                  banniere_ordre,
                  zone_contenu,
                  repos_autres,
                  zone_semaine,
              ],
              spacing=12,
              expand=True,
          ),
          # Un peu moins de marge sur un petit écran de téléphone.
          padding=16 if est_mobile else 20,
          expand=True,
      )
  )

  # ---------- 13. Le rappel et les flammes en arrière-plan ----------
  page.run_task(boucle_rappel)
  page.run_task(boucle_flammes)


# Lancement de l'application Flet
ft.run(main)
