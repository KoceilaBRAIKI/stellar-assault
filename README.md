<div align="center">

# 🚀 STELLAR ASSAULT

**Space Shooter 2D — Python + Pygame**

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=flat-square&logo=python&logoColor=white)
![Pygame](https://img.shields.io/badge/Pygame-2.x-00B140?style=flat-square&logo=python&logoColor=white)
![Lines](https://img.shields.io/badge/Lines-1173-0066CC?style=flat-square)
![Classes](https://img.shields.io/badge/Classes-15-FF3C78?style=flat-square)
![License](https://img.shields.io/badge/License-MIT-yellow?style=flat-square)

<br/>

![Menu](screen_menu.png)

</div>

---

## À propos

Jeu de tir spatial 2D développé en Python avec Pygame dans le cadre de ma L2 Informatique.

Tout est dessiné de manière procédurale — aucun asset externe, aucune image importée.
Le projet démontre une maîtrise de la **POO**, du **rendu temps réel** et d'une **architecture propre**.

---

## Fonctionnalités

| | Fonctionnalité | Description |
|---|---|---|
| 🎆 | **Système de particules** | Explosions, sillage moteur, étincelles laser avec friction et fade-out |
| 💡 | **Effets de glow** | Halos additifs `BLEND_ADD` — rendu néon sans GPU ni shader |
| 📳 | **Screen-shake** | Feedback visuel paramétrable déclenché à chaque dégât |
| 👾 | **3 ennemis + Boss** | Astéroïde, drone zigzag, vaisseau tireur + Boss toutes les 5 vagues |
| 🔥 | **Combo x1–x8** | Multiplicateur de score avec fenêtre de 3 secondes |
| ⚡ | **Power-Ups** | Bouclier, Rapid Fire, Soin — drop aléatoire à 15% |

---

## Captures d'écran

<div align="center">

| Menu Principal | En Jeu | Game Over |
|:---:|:---:|:---:|
| ![Menu](screen_menu.png) | ![Jeu](screen_game.png) | ![GameOver](screen_gameover.png) |

</div>

---

## Installation

```bash
git clone https://github.com/KoceilaBRAIKI/stellar-assault.git
cd stellar-assault
pip install pygame
python main.py
```

---

## Contrôles

| Touche | Action |
|:---:|---|
| `Flèches` / `WASD` | Déplacer le vaisseau |
| `Espace` / `Z` | Tirer |
| `Entrée` | Démarrer |
| `R` | Rejouer |
| `ÉCHAP` | Menu |

---

## Architecture

**15 classes**, machine à états finie à 3 états.

```
Game
 │
 ├── FSM :  "menu"  ──►  "playing"  ──►  "gameover"
 │
 ├── pygame.sprite.Sprite
 │    ├── Player          # Vaisseau joueur, glow, bouclier animé
 │    ├── Laser           # Projectile joueur avec étincelles
 │    ├── EnemyLaser      # Projectile ennemi directionnel
 │    ├── PowerUp         # Collectible flottant
 │    └── EnemyBase
 │         ├── EnemyBasic    # Astéroïde polygonal rotatif
 │         ├── EnemyZigzag   # Drone sinusoïdal
 │         ├── EnemyShooter  # Vaisseau tireur en éventail
 │         └── Boss          # 30 PV, 5 lasers / 1.1s
 │
 ├── ParticleSystem       # Pool de particules, physique légère
 ├── StarField            # Fond parallaxe 3 couches
 ├── HUD                  # Score animé, coeurs, indicateurs
 └── UIScreens            # Menu, Game Over, bandeau de vague
```

---

## Stack

| Technologie | Version | Rôle |
|---|:---:|---|
| Python | ≥ 3.10 | Langage principal — POO, typing |
| Pygame | ≥ 2.1 | Rendu 2D, événements, sprites |
| pygame.math | inclus | Vector2 pour la physique |
| math / random | stdlib | Sinusoïdes, génération procédurale |

---

## Roadmap

- [ ] Sons et musique (`pygame.mixer`)
- [ ] Sprites PNG
- [ ] Sauvegarde du high-score (JSON)
- [ ] Séparation en modules

---

BRAIKI Koceila | `python`
