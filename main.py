"""
KOCEILA BRAIKI
"""

import pygame
import sys
import math
import random
from pygame.math import Vector2

W, H  = 900, 650
FPS   = 60
TITLE = "Stellar Assault"

BG_COL   = (4, 2, 18)
C_PLAYER = (0, 220, 255)
C_LASER  = (0, 255, 180)
C_E1     = (255, 60,  120)   # ennemi basic   — rose
C_E2     = (255, 160, 0)     # ennemi zigzag  — orange
C_E3     = (190, 0,   255)   # ennemi tireur  — violet
C_ELASER = (255, 80,  80)    # laser ennemi
C_BOSS   = (255, 20,  70)
C_SHIELD = (80,  170, 255)
C_SCORE  = (0,   255, 200)
C_WHITE  = (255, 255, 255)
C_GRAY   = (110, 110, 140)
C_PU_RF  = (255, 230, 0)     # rapidfire
C_PU_SH  = (80,  160, 255)   # shield
C_PU_HP  = (255, 80,  120)   # health



def draw_glow(dest: pygame.Surface, color: tuple, cx: int, cy: int,
              radius: int, layers: int = 5) -> None:

    size  = (radius * 2 + 4, radius * 2 + 4)
    gsurf = pygame.Surface(size, pygame.SRCALPHA)
    for i in range(layers, 0, -1):
        alpha = int(45 * i / layers)
        r     = max(1, int(radius * i / layers))
        pygame.draw.circle(gsurf, (*color[:3], alpha), (radius + 2, radius + 2), r)
    dest.blit(gsurf, (cx - radius - 2, cy - radius - 2),
              special_flags=pygame.BLEND_ADD)


def draw_text(surf: pygame.Surface, text: str, font: pygame.font.Font,
              color: tuple, center: tuple, glow_col: tuple = None) -> pygame.Rect:

    rendered = font.render(text, True, color)
    rect     = rendered.get_rect(center=center)
    if glow_col:
        shadow_col = tuple(min(255, c // 2) for c in glow_col)
        shadow     = font.render(text, True, shadow_col)
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-2, -2), (2, 2)):
            surf.blit(shadow, (rect.x + dx, rect.y + dy))
    surf.blit(rendered, rect)
    return rect




class Particle:

    __slots__ = ('pos', 'vel', 'color', 'life', 'max_life', 'size')

    def __init__(self, x: float, y: float, color: tuple,
                 vel: Vector2 = None, life: int = None, size: float = None):
        self.pos      = Vector2(x, y)
        self.max_life = life or random.randint(20, 55)
        self.life     = self.max_life
        self.color    = color
        self.size     = size or random.uniform(1.5, 4.0)
        if vel is not None:
            self.vel = vel
        else:
            a = random.uniform(0, math.tau)
            s = random.uniform(1.0, 5.5)
            self.vel = Vector2(math.cos(a) * s, math.sin(a) * s)

    def update(self) -> bool:
        self.pos += self.vel
        self.vel *= 0.93
        self.life -= 1
        return self.life > 0

    def draw(self, surf: pygame.Surface) -> None:
        ratio = self.life / self.max_life
        r     = max(1, int(self.size * ratio))
        col   = tuple(int(c * ratio) for c in self.color)
        pygame.draw.circle(surf, col, (int(self.pos.x), int(self.pos.y)), r)


class ParticleSystem:

    def __init__(self):
        self._pool: list = []

    def burst(self, x: float, y: float, color: tuple,
              count: int = 14, speed: tuple = (1.5, 7.0),
              life: int = None, size: float = None) -> None:
        for _ in range(count):
            a   = random.uniform(0, math.tau)
            spd = random.uniform(*speed)
            vel = Vector2(math.cos(a) * spd, math.sin(a) * spd)
            self._pool.append(Particle(x, y, color, vel=vel, life=life, size=size))

    def trail(self, x: float, y: float, color: tuple,
              direction: Vector2, spread: float = 0.5, count: int = 2) -> None:
        base_angle = math.atan2(direction.y, direction.x)
        for _ in range(count):
            a   = base_angle + random.uniform(-spread, spread)
            spd = random.uniform(0.4, 2.5)
            vel = Vector2(math.cos(a) * spd, math.sin(a) * spd)
            self._pool.append(
                Particle(x, y, color, vel=vel,
                         life=random.randint(8, 22), size=random.uniform(1, 3))
            )

    def update_and_draw(self, surf: pygame.Surface) -> None:
        self._pool = [p for p in self._pool if p.update()]
        for p in self._pool:
            p.draw(surf)


class StarField:

    def __init__(self, count: int = 200):
        self._stars = []
        for _ in range(count):
            depth = random.choice([1, 2, 3])
            b     = 70 + depth * 55
            self._stars.append({
                'x': random.uniform(0, W),
                'y': random.uniform(0, H),
                'speed': depth * 0.55,
                'size':  depth,
                'color': (b, b, int(b * 0.9)),
            })

    def update_and_draw(self, surf: pygame.Surface) -> None:
        for s in self._stars:
            s['y'] += s['speed']
            if s['y'] > H:
                s['y'] = 0.0
                s['x'] = random.uniform(0, W)
            pygame.draw.circle(surf, s['color'],
                               (int(s['x']), int(s['y'])), s['size'])



class Player(pygame.sprite.Sprite):

    SPEED       = 5
    SHOOT_DELAY = 230   # ms entre deux tirs normaux

    def __init__(self, laser_group: pygame.sprite.Group, ps: 'ParticleSystem'):
        super().__init__()
        self._laser_group = laser_group
        self._ps          = ps

        self.image = self._make_surface()
        self.rect  = self.image.get_rect(center=(W // 2, H - 85))
        self.mask  = pygame.mask.from_surface(self.image)

        self.health      = 3
        self.max_health  = 3
        self.shoot_delay = self.SHOOT_DELAY
        self._last_shot  = 0
        self.shield_timer = 0   # frames de bouclier actif
        self.invincible   = 0   # frames d'invincibilité

    @staticmethod
    def _make_surface() -> pygame.Surface:
        surf = pygame.Surface((54, 50), pygame.SRCALPHA)
        # Ailes
        pygame.draw.polygon(surf, C_PLAYER, [(0, 42), (20, 16), (27, 42)])
        pygame.draw.polygon(surf, C_PLAYER, [(54, 42), (34, 16), (27, 42)])
        # Corps central
        pygame.draw.polygon(surf, C_PLAYER, [(20, 42), (27, 0), (34, 42)])
        # Lignes de détail ailes
        pygame.draw.line(surf, (0, 140, 200), (3, 40), (19, 17), 2)
        pygame.draw.line(surf, (0, 140, 200), (51, 40), (35, 17), 2)
        # Cockpit
        pygame.draw.ellipse(surf, (180, 235, 255), (21, 8, 12, 18))
        pygame.draw.ellipse(surf, (0, 150, 200),   (21, 8, 12, 18), 1)
        # Réacteurs
        pygame.draw.rect(surf, (0, 80, 160), (10, 40, 8, 10))
        pygame.draw.rect(surf, (0, 80, 160), (36, 40, 8, 10))
        return surf

    def update(self) -> None:
        keys = pygame.key.get_pressed()
        dx = dy = 0
        if keys[pygame.K_LEFT]  or keys[pygame.K_a]: dx -= 1
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]: dx += 1
        if keys[pygame.K_UP]    or keys[pygame.K_w]: dy -= 1
        if keys[pygame.K_DOWN]  or keys[pygame.K_s]: dy += 1

        # Normalise le vecteur diagonal pour éviter la vitesse x1.41
        if dx and dy:
            dx *= 0.707
            dy *= 0.707

        self.rect.x = int(max(0, min(W - self.rect.w, self.rect.x + dx * self.SPEED)))
        self.rect.y = int(max(0, min(H - self.rect.h, self.rect.y + dy * self.SPEED)))

        now = pygame.time.get_ticks()
        if (keys[pygame.K_SPACE] or keys[pygame.K_z]) \
                and now - self._last_shot >= self.shoot_delay:
            self._last_shot = now
            self._fire()

        # Sillage moteur (deux réacteurs)
        for ox in (-10, 10):
            self._ps.trail(
                self.rect.centerx + ox, self.rect.bottom - 4,
                color=random.choice([C_PLAYER, (0, 100, 210), (0, 180, 255)]),
                direction=Vector2(0, 1), spread=0.3, count=1
            )

        if self.shield_timer > 0: self.shield_timer -= 1
        if self.invincible   > 0: self.invincible   -= 1

    def _fire(self) -> None:
        cx, top = self.rect.centerx, self.rect.top
        self._laser_group.add(Laser(cx, top, self._ps))
        if self.shoot_delay < 130:
            self._laser_group.add(Laser(cx - 14, top + 10, self._ps))
            self._laser_group.add(Laser(cx + 14, top + 10, self._ps))

    def take_damage(self) -> bool:
    
        if self.invincible > 0:
            return False
        if self.shield_timer > 0:
            self.shield_timer = 0
            self.invincible   = 90
            return False
        self.health  -= 1
        self.invincible = 90       
        return self.health <= 0

    def draw_extras(self, surf: pygame.Surface) -> None:

        cx, cy = self.rect.centerx, self.rect.centery
        draw_glow(surf, C_PLAYER, cx, cy, 32, layers=3)

        if self.shield_timer > 0:
            t = pygame.time.get_ticks() / 280
            r = 42 + int(math.sin(t) * 4)
            pygame.draw.circle(surf, C_SHIELD, (cx, cy), r, 2)
            draw_glow(surf, C_SHIELD, cx, cy, r + 8, layers=2)

        if self.invincible > 0 and (self.invincible // 7) % 2 == 0:
            flash = self.image.copy()
            flash.set_alpha(110)
            surf.blit(flash, self.rect)


class Laser(pygame.sprite.Sprite):
    SPEED = 13

    def __init__(self, x: int, y: int, ps: 'ParticleSystem'):
        super().__init__()
        self._ps   = ps
        self.image = pygame.Surface((5, 24), pygame.SRCALPHA)
        pygame.draw.rect(self.image, C_LASER,         (1, 3, 3, 21))
        pygame.draw.rect(self.image, (200, 255, 240), (1, 0, 3, 6))
        self.rect = self.image.get_rect(midbottom=(x, y))
        self.mask = pygame.mask.from_surface(self.image)

    def update(self) -> None:
        self.rect.y -= self.SPEED
        if random.random() < 0.35:
            self._ps.trail(self.rect.centerx, self.rect.bottom + 2,
                           C_LASER, Vector2(0, 1), spread=0.25, count=1)
        if self.rect.bottom < 0:
            self.kill()

    def draw_glow(self, surf: pygame.Surface) -> None:
        draw_glow(surf, C_LASER, self.rect.centerx, self.rect.centery, 9, layers=3)



class EnemyBase(pygame.sprite.Sprite):
    def __init__(self, hp: int, speed: float, points: int, color: tuple):
        super().__init__()
        self.color  = color
        self.hp     = hp
        self.max_hp = hp
        self.speed  = speed
        self.points = points
        self._t     = 0.0

    def take_hit(self, dmg: int = 1) -> bool:
        self.hp -= dmg
        return self.hp <= 0

    def draw_hp_bar(self, surf: pygame.Surface) -> None:
        if self.hp == self.max_hp:
            return
        bx = self.rect.left
        by = self.rect.top - 8
        bw = self.rect.width
        pygame.draw.rect(surf, (55, 10, 10), (bx, by, bw, 5))
        pygame.draw.rect(surf, (255, 50, 50),
                         (bx, by, int(bw * self.hp / self.max_hp), 5))


class EnemyBasic(EnemyBase):


    def __init__(self):
        size   = random.randint(24, 50)
        speed  = random.uniform(1.8, 4.5)
        hp     = 1 + size // 26
        points = max(10, 75 - size)
        super().__init__(hp, speed, points, C_E1)

        self._rot_speed = random.uniform(-2.8, 2.8)
        self._rot       = random.uniform(0, 360)
        self._base_img  = self._make_asteroid(size)

        self.image = self._base_img
        self.rect  = self.image.get_rect(
            centerx=random.randint(size, W - size),
            centery=-size
        )
        self.mask  = pygame.mask.from_surface(self.image)

    @staticmethod
    def _make_asteroid(size: int) -> pygame.Surface:
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        mid  = size // 2
        pts  = []
        for i in range(9):
            a = math.tau * i / 9
            r = random.randint(size // 3, mid - 2)
            pts.append((mid + math.cos(a) * r, mid + math.sin(a) * r))
        pygame.draw.polygon(surf, C_E1, pts)
        pygame.draw.polygon(surf, (180, 25, 70), pts, 2)
        for _ in range(3):
            cr  = random.randint(2, 6)
            pcx = random.randint(cr, size - cr)
            pcy = random.randint(cr, size - cr)
            pygame.draw.circle(surf, (195, 45, 80), (pcx, pcy), cr)
        return surf

    def update(self) -> None:
        self._rot  = (self._rot + self._rot_speed) % 360
        old_center = self.rect.center
        self.image = pygame.transform.rotate(self._base_img, self._rot)
        self.rect  = self.image.get_rect(center=old_center)
        self.rect.y += int(self.speed)
        if self.rect.top > H:
            self.kill()


class EnemyZigzag(EnemyBase):

    _SIZE = 36

    def __init__(self):
        super().__init__(2, 2.8, 90, C_E2)
        self._phase = random.uniform(0, math.tau)
        self._amp   = random.uniform(55, 130)
        self.image  = self._make_surface()
        self.rect   = self.image.get_rect(
            centerx=random.randint(40, W - 40),
            centery=-self._SIZE
        )
        self.mask   = pygame.mask.from_surface(self.image)

    @staticmethod
    def _make_surface() -> pygame.Surface:
        s   = EnemyZigzag._SIZE
        mid = s // 2
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        pygame.draw.polygon(surf, C_E2, [(mid, 0), (s, mid), (mid, s), (0, mid)])
        pygame.draw.polygon(surf, (255, 200, 80), [(mid,0),(s,mid),(mid,s),(0,mid)], 2)
        pygame.draw.circle(surf, (255, 245, 180), (mid, mid), 7)
        return surf

    def update(self) -> None:
        self._t    += 0.05
        self.rect.y += int(self.speed)
        self.rect.x += int(math.sin(self._phase + self._t) * 3.2)
        self.rect.clamp_ip(pygame.Rect(0, -60, W, H + 60))
        if self.rect.top > H:
            self.kill()


class EnemyShooter(EnemyBase):

    _SIZE       = 46
    _SHOOT_DELAY = 2100

    def __init__(self, e_laser_group: pygame.sprite.Group):
        super().__init__(4, 1.0, 160, C_E3)
        self._elg       = e_laser_group
        self._last_shot  = pygame.time.get_ticks()
        self._target_y   = random.randint(55, 180)
        self._entry      = True
        self.image = self._make_surface()
        self.rect  = self.image.get_rect(
            centerx=random.randint(60, W - 60),
            centery=-self._SIZE
        )
        self.mask  = pygame.mask.from_surface(self.image)

    @staticmethod
    def _make_surface() -> pygame.Surface:
        s   = EnemyShooter._SIZE
        mid = s // 2
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        pygame.draw.polygon(surf, C_E3, [(0, 0), (s, 0), (mid, s)])
        pygame.draw.polygon(surf, (230, 100, 255), [(0,0),(s,0),(mid,s)], 2)
        pygame.draw.ellipse(surf, (255, 200, 255), (mid - 10, 8, 20, 16))
        pygame.draw.rect(surf, (160, 0, 220), (2,    mid - 4, 12, 8))
        pygame.draw.rect(surf, (160, 0, 220), (s-14, mid - 4, 12, 8))
        return surf

    def update(self) -> None:
        now = pygame.time.get_ticks()
        if self._entry:
            if self.rect.centery < self._target_y:
                self.rect.y += 2
            else:
                self._entry = False
        else:
            self._t   += 0.025
            self.rect.x += int(math.sin(self._t) * 1.8)

        if not self._entry and now - self._last_shot >= self._SHOOT_DELAY:
            self._last_shot = now
            for angle_offset in (-25, 0, 25):
                rad = math.radians(90 + angle_offset)
                self._elg.add(EnemyLaser(
                    self.rect.centerx, self.rect.bottom,
                    vx=math.cos(rad) * 2.5, vy=math.sin(rad) * 3.5
                ))
        if self.rect.top > H:
            self.kill()


class Boss(EnemyBase):

    _SIZE       = 100
    _SHOOT_DELAY = 1100

    def __init__(self, e_laser_group: pygame.sprite.Group):
        super().__init__(30, 0.7, 1000, C_BOSS)
        self._elg       = e_laser_group
        self._last_shot  = pygame.time.get_ticks()
        self._target_y   = 110
        self._entry      = True
        self._dir        = 1
        self.image = self._make_surface()
        self.rect  = self.image.get_rect(midtop=(W // 2, -self._SIZE))
        self.mask  = pygame.mask.from_surface(self.image)

    @staticmethod
    def _make_surface() -> pygame.Surface:
        s   = Boss._SIZE
        mid = s // 2
        surf = pygame.Surface((s, s), pygame.SRCALPHA)
        pygame.draw.ellipse(surf, C_BOSS, (8, 12, s - 16, s - 24))
        pygame.draw.ellipse(surf, (255, 80, 110), (8, 12, s - 16, s - 24), 3)
        pygame.draw.polygon(surf, (200, 0, 50), [(0, 15), (22, mid), (0, s-15)])
        pygame.draw.polygon(surf, (200, 0, 50), [(s, 15), (s-22, mid), (s, s-15)])
        pygame.draw.ellipse(surf, (255, 180, 200), (mid - 18, 18, 36, 24))
        for cx in [10, 28, mid, s - 28, s - 10]:
            pygame.draw.rect(surf, (140, 0, 40), (cx - 4, s - 18, 8, 18))
        return surf

    def update(self) -> None:
        now = pygame.time.get_ticks()
        if self._entry:
            if self.rect.centery < self._target_y:
                self.rect.y += 2
            else:
                self._entry = False
        else:
            self.rect.x += int(self._dir * 1.5)
            if self.rect.right >= W or self.rect.left <= 0:
                self._dir *= -1

        if not self._entry and now - self._last_shot >= self._SHOOT_DELAY:
            self._last_shot = now
            for angle in range(-60, 61, 30):           # éventail 5 lasers
                rad = math.radians(angle + 90)
                self._elg.add(EnemyLaser(
                    self.rect.centerx, self.rect.bottom,
                    vx=math.cos(rad) * 3.0, vy=math.sin(rad) * 3.5
                ))

    def draw_boss_bar(self, surf: pygame.Surface) -> None:
        bw, bh = 400, 14
        bx = W // 2 - bw // 2
        by = 14
        pygame.draw.rect(surf, (60, 5, 15), (bx-2, by-2, bw+4, bh+4), border_radius=5)
        fill = int(bw * self.hp / self.max_hp)
        pygame.draw.rect(surf, C_BOSS, (bx, by, fill, bh), border_radius=4)
        draw_glow(surf, C_BOSS, bx + fill // 2, by + bh // 2, 20, layers=2)
        font = pygame.font.SysFont("monospace", 12, bold=True)
        lbl  = font.render(f"BOSS  {self.hp}/{self.max_hp}", True, C_WHITE)
        surf.blit(lbl, lbl.get_rect(center=(W // 2, by + bh // 2)))


class EnemyLaser(pygame.sprite.Sprite):

    def __init__(self, x: int, y: int, vx: float = 0.0, vy: float = 4.0):
        super().__init__()
        self.vx = vx
        self.vy = vy
        self.image = pygame.Surface((6, 20), pygame.SRCALPHA)
        pygame.draw.rect(self.image, C_ELASER,         (1, 0, 4, 20))
        pygame.draw.rect(self.image, (255, 200, 200), (2, 0, 2, 5))
        self.rect = self.image.get_rect(midtop=(x, y))
        self.mask = pygame.mask.from_surface(self.image)

    def update(self) -> None:
        self.rect.x += self.vx
        self.rect.y += self.vy
        if self.rect.top > H or self.rect.right < 0 or self.rect.left > W:
            self.kill()

    def draw_glow(self, surf: pygame.Surface) -> None:
        draw_glow(surf, C_ELASER, self.rect.centerx, self.rect.centery, 8, layers=2)



class PowerUp(pygame.sprite.Sprite):

    _KINDS  = ['shield', 'rapidfire', 'health']
    _COLORS = {'shield': C_PU_SH, 'rapidfire': C_PU_RF, 'health': C_PU_HP}
    _LABELS = {'shield': 'S', 'rapidfire': 'R', 'health': u'\u2665'}

    def __init__(self, x: int, y: int):
        super().__init__()
        self.kind  = random.choice(self._KINDS)
        self.color = self._COLORS[self.kind]
        self._base_y = float(y)
        self._t      = 0.0
        self.image   = self._make_surface()
        self.rect    = self.image.get_rect(center=(x, y))

    def _make_surface(self) -> pygame.Surface:
        surf = pygame.Surface((34, 34), pygame.SRCALPHA)
        pygame.draw.circle(surf, self.color, (17, 17), 16)
        pygame.draw.circle(surf, C_WHITE,    (17, 17), 16, 2)
        font = pygame.font.SysFont("monospace", 15, bold=True)
        lbl  = font.render(self._LABELS[self.kind], True, C_WHITE)
        surf.blit(lbl, lbl.get_rect(center=(17, 17)))
        return surf

    def update(self) -> None:
        self._t       += 0.06
        self._base_y  += 0.8         # descend lentement
        self.rect.centery = int(self._base_y + math.sin(self._t) * 6)
        if self.rect.top > H:
            self.kill()

    def apply(self, player: 'Player') -> None:
        if   self.kind == 'shield':
            player.shield_timer = 300
        elif self.kind == 'rapidfire':
            player.shoot_delay  = 80
        elif self.kind == 'health':
            player.health = min(player.max_health, player.health + 1)


class HUD:


    def __init__(self):
        self._f_big   = pygame.font.SysFont("monospace", 40, bold=True)
        self._f_med   = pygame.font.SysFont("monospace", 26, bold=True)
        self._f_small = pygame.font.SysFont("monospace", 17)
        self._displayed = 0      # score "affiché" qui rattrape le vrai score

    def draw(self, surf: pygame.Surface, player: 'Player',
             score: int, wave: int, combo: int, combo_frames: int) -> None:

        gap = score - self._displayed
        if gap > 0:
            self._displayed += max(1, gap // 6)

        draw_text(surf, f"{self._displayed:08d}", self._f_big,
                  C_SCORE, (W // 2, 28), glow_col=C_SCORE)

        # Numéro de vague
        draw_text(surf, f"VAGUE {wave}", self._f_small, C_GRAY, (W - 70, 18))

        # Combo (visible seulement si combo >= 2 et timer actif)
        if combo >= 2 and combo_frames > 0:
            ratio = combo_frames / 180
            col   = (255, int(200 * ratio + 55), 0)
            draw_text(surf, f"x{combo} COMBO !", self._f_med, col,
                      (W // 2, 68), glow_col=col)

        # Cœurs de vie
        for i in range(player.max_health):
            col = C_PU_HP if i < player.health else (55, 15, 25)
            pygame.draw.polygon(surf, col, self._heart_pts(22 + i * 36, H - 22))

        # Indicateur rapid-fire
        if player.shoot_delay < 150:
            draw_text(surf, "⚡ RAPID FIRE", self._f_small, C_PU_RF, (W - 75, H - 20))

    @staticmethod
    def _heart_pts(cx: int, cy: int, s: int = 12) -> list:
        return [(cx, cy + s//3), (cx - s, cy - s//3),
                (cx, cy - s),    (cx + s, cy - s//3)]


class UIScreens:


    def __init__(self):
        self._f_title = pygame.font.SysFont("monospace", 74, bold=True)
        self._f_big   = pygame.font.SysFont("monospace", 36, bold=True)
        self._f_med   = pygame.font.SysFont("monospace", 25, bold=True)
        self._f_small = pygame.font.SysFont("monospace", 18)
        self._f_wave  = pygame.font.SysFont("monospace", 46, bold=True)
        self._t       = 0.0

    def draw_menu(self, surf: pygame.Surface) -> None:
        self._t += 0.025
        pulse  = abs(math.sin(self._t))

        # Ligne de scan CRT animée
        scan_y = int(self._t * 40) % H
        pygame.draw.line(surf, (0, 28, 40), (0, scan_y), (W, scan_y), 2)

        # Titre en deux lignes avec halo pulsant
        c1 = (int(pulse * 50), int(200 + pulse * 55), int(230 + pulse * 25))
        draw_text(surf, "STELLAR", self._f_title, c1,    (W//2, 145), glow_col=C_PLAYER)
        draw_text(surf, "ASSAULT", self._f_title, (255, 60, 120), (W//2, 232), glow_col=(200, 0, 80))

        blink = (int(180 + pulse * 75), 255, int(180 + pulse * 75))
        draw_text(surf, "[ ENTRÉE ]  pour jouer", self._f_big, blink, (W//2, 340))

        controls = [
            "Flèches / WASD  →  Déplacer le vaisseau",
            "ESPACE / Z       →  Tirer",
            "Collecte les orbes pour des power-ups !",
        ]
        for i, line in enumerate(controls):
            draw_text(surf, line, self._f_small, C_GRAY, (W//2, 418 + i * 32))

        draw_text(surf, "v2.0  —  Portfolio Project  —  Python + Pygame",
                  self._f_small, (38, 38, 62), (W//2, H - 18))

    def draw_gameover(self, surf: pygame.Surface,
                      score: int, wave: int, high_score: int) -> None:
        self._t += 0.035
        pulse   = abs(math.sin(self._t))

        draw_text(surf, "GAME  OVER", self._f_title,
                  (255, 35, 75), (W//2, 148), glow_col=(200, 0, 40))

        draw_text(surf, f"Score      :  {score:,}",      self._f_big, C_WHITE,  (W//2, 272))
        draw_text(surf, f"Vague      :  {wave}",          self._f_med, C_GRAY,   (W//2, 323))
        draw_text(surf, f"Meilleur   :  {high_score:,}",  self._f_big, C_SCORE,  (W//2, 378))

        col = (int(180 + pulse * 75), 255, int(180 + pulse * 75))
        draw_text(surf, "[ R ]  Rejouer      [ ÉCHAP ]  Menu",
                  self._f_med, col, (W//2, 455))

    def draw_wave_banner(self, surf: pygame.Surface, wave: int, alpha: int) -> None:
        overlay  = pygame.Surface((W, 80), pygame.SRCALPHA)
        overlay.set_alpha(alpha)
        is_boss  = (wave % 5 == 0)
        txt      = f"⚠  BOSS  WAVE  {wave}  ⚠" if is_boss else f"━━  VAGUE  {wave}  ━━"
        col      = C_BOSS if is_boss else C_SCORE
        rendered = self._f_wave.render(txt, True, col)
        overlay.blit(rendered, rendered.get_rect(center=(W//2, 40)))
        surf.blit(overlay, (0, H//2 - 40))


class Game:


    _BASE_COUNT = 5     # ennemis normaux à la vague 1 (croît de +2 par vague)

    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        self._surf  = pygame.display.set_mode((W, H))
        self._clock = pygame.time.Clock()

        self._ps   = ParticleSystem()
        self._stars = StarField()
        self._ui   = UIScreens()
        self._hud  = HUD()

        self.state      = "menu"
        self.high_score = 0

        self._shake_intensity = 0
        self._shake_frames    = 0


    def _init_game(self) -> None:
        self._lasers   = pygame.sprite.Group()
        self._enemies  = pygame.sprite.Group()
        self._e_lasers = pygame.sprite.Group()
        self._powerups = pygame.sprite.Group()
        self._player   = Player(self._lasers, self._ps)

        self.score          = 0
        self.wave           = 0
        self._combo         = 0
        self._combo_frames  = 0
        self._rf_frames     = 0

        self._wave_alpha    = 0
        self._boss_ref      = None

        self._spawn_queue    : list  = []
        self._spawn_timer    : float = 0.0
        self._spawn_interval : float = 1200.0

        self._start_wave()


    def _start_wave(self) -> None:
        self.wave       += 1
        self._wave_alpha = 255

        if self.wave % 5 == 0:               # boss toutes les 5 vagues
            boss = Boss(self._e_lasers)
            self._enemies.add(boss)
            self._boss_ref  = boss
            self._spawn_queue = []
        else:
            self._boss_ref = None
            count = self._BASE_COUNT + (self.wave - 1) * 2
            self._spawn_queue    = self._build_queue(count)
            self._spawn_interval = max(380.0, 1200.0 - self.wave * 55)
            self._spawn_timer    = 0.0

    def _build_queue(self, count: int) -> list:

        queue = []
        elg   = self._e_lasers
        for _ in range(count):
            r = random.random()
            if   r < 0.55: queue.append(lambda: EnemyBasic())
            elif r < 0.83: queue.append(lambda: EnemyZigzag())
            else:          queue.append(lambda g=elg: EnemyShooter(g))
        random.shuffle(queue)
        return queue

    def _tick_spawn(self, dt: float) -> None:
        if not self._spawn_queue:
            return
        self._spawn_timer += dt
        if self._spawn_timer >= self._spawn_interval:
            self._spawn_timer -= self._spawn_interval
            self._enemies.add(self._spawn_queue.pop(0)())

    def _wave_done(self) -> bool:
        return len(self._enemies) == 0 and len(self._spawn_queue) == 0


    def _trigger_shake(self, intensity: int, frames: int) -> None:
        self._shake_intensity = intensity
        self._shake_frames    = frames

    def _get_shake_offset(self) -> tuple:
        if self._shake_frames > 0:
            self._shake_frames -= 1
            i = self._shake_intensity * (self._shake_frames / 20)
            return (random.uniform(-i, i), random.uniform(-i, i))
        return (0.0, 0.0)


    def run(self) -> None:
        while True:
            dt = self._clock.tick(FPS)
            self._handle_events()

            if   self.state == "menu":     self._loop_menu()
            elif self.state == "playing":  self._loop_game(dt)
            elif self.state == "gameover": self._loop_gameover()

            pygame.display.flip()

    def _handle_events(self) -> None:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN:
                if self.state == "menu" \
                        and ev.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    self._init_game()
                    self.state = "playing"
                elif self.state == "gameover":
                    if ev.key == pygame.K_r:
                        self._init_game()
                        self.state = "playing"
                    elif ev.key == pygame.K_ESCAPE:
                        self.state = "menu"


    def _loop_menu(self) -> None:
        self._surf.fill(BG_COL)
        self._stars.update_and_draw(self._surf)
        self._ps.update_and_draw(self._surf)
        self._ui.draw_menu(self._surf)


    def _loop_game(self, dt: float) -> None:
        self._player.update()
        self._lasers.update()
        self._e_lasers.update()
        self._powerups.update()
        for e in self._enemies:
            e.update()

        self._tick_spawn(dt)
        self._check_collisions()
        self._tick_timers(dt)

        if self._wave_done():
            self._on_wave_clear()

        canvas = pygame.Surface((W, H))
        canvas.fill(BG_COL)

        self._stars.update_and_draw(canvas)
        self._ps.update_and_draw(canvas)

        for laser in self._lasers:
            laser.draw_glow(canvas)
        for el in self._e_lasers:
            el.draw_glow(canvas)

        self._enemies.draw(canvas)
        self._lasers.draw(canvas)
        self._e_lasers.draw(canvas)
        self._powerups.draw(canvas)
        canvas.blit(self._player.image, self._player.rect)

        self._player.draw_extras(canvas)

        for e in self._enemies:
            if not isinstance(e, Boss):
                e.draw_hp_bar(canvas)

        if self._boss_ref and self._boss_ref.alive():
            self._boss_ref.draw_boss_bar(canvas)

        self._hud.draw(canvas, self._player,
                       self.score, self.wave, self._combo, self._combo_frames)

        if self._wave_alpha > 0:
            self._ui.draw_wave_banner(canvas, self.wave, self._wave_alpha)
            self._wave_alpha = max(0, self._wave_alpha - 3)

        ox, oy = self._get_shake_offset()
        self._surf.blit(canvas, (int(ox), int(oy)))


    def _check_collisions(self) -> None:
        hits = pygame.sprite.groupcollide(
            self._enemies, self._lasers,
            dokilla=False, dokillb=True,
            collided=pygame.sprite.collide_mask
        )
        for enemy in hits:
            if enemy.take_hit(1):
                self._on_enemy_killed(enemy)
            else:
                self._ps.burst(enemy.rect.centerx, enemy.rect.centery,
                               C_WHITE, count=4, speed=(1, 3))

       
        if self._player.invincible <= 0:
            e_hits = pygame.sprite.spritecollide(
                self._player, self._e_lasers, dokill=True,
                collided=pygame.sprite.collide_mask
            )
            if e_hits:
                self._damage_player()

     
        if self._player.invincible <= 0:
            contacts = pygame.sprite.spritecollide(
                self._player, self._enemies, dokill=False,
                collided=pygame.sprite.collide_mask
            )
            for e in contacts:
                self._on_enemy_killed(e)
                self._damage_player()

        
        collected = pygame.sprite.spritecollide(self._player, self._powerups, dokill=True)
        for pu in collected:
            pu.apply(self._player)
            self._ps.burst(pu.rect.centerx, pu.rect.centery,
                           pu.color, count=18, speed=(1.5, 6))

    def _on_enemy_killed(self, enemy: 'EnemyBase') -> None:
        cx, cy = enemy.rect.centerx, enemy.rect.centery
        self._ps.burst(cx, cy, enemy.color, count=22, speed=(2, 9))
        self._ps.burst(cx, cy, C_WHITE,     count=8,  speed=(1, 4), life=14)
        if random.random() < 0.15:
            self._powerups.add(PowerUp(cx, cy))
        enemy.kill()
        self._add_score(enemy.points)

    def _damage_player(self) -> None:
        dead = self._player.take_damage()
        self._trigger_shake(12, 22)
        self._ps.burst(self._player.rect.centerx, self._player.rect.centery,
                       C_PLAYER, count=28, speed=(2, 10))
        self._combo       = 0
        self._combo_frames = 0
        if dead:
            self.high_score = max(self.high_score, self.score)
            self.state      = "gameover"


    def _add_score(self, base_pts: int) -> None:
        self._combo       += 1
        self._combo_frames = 180     # 3 s à 60 fps
        multiplier         = min(self._combo, 8)
        self.score        += base_pts * multiplier

    def _tick_timers(self, dt: float) -> None:
        if self._combo_frames > 0:
            self._combo_frames -= 1
        else:
            self._combo = 0

        if self._player.shoot_delay < Player.SHOOT_DELAY:
            self._rf_frames += dt
            if self._rf_frames >= 10_000:     # 10 s de rapid-fire
                self._player.shoot_delay = Player.SHOOT_DELAY
                self._rf_frames          = 0

    def _on_wave_clear(self) -> None:
        self.score += self.wave * 250
        for _ in range(6):
            self._ps.burst(
                random.randint(80, W - 80), random.randint(60, H - 200),
                random.choice([C_SCORE, C_PLAYER, C_PU_RF, C_PU_SH]),
                count=22, speed=(2, 8)
            )
        self._e_lasers.empty()     # supprime les lasers résiduels
        self._start_wave()


    def _loop_gameover(self) -> None:
        self._surf.fill(BG_COL)
        self._stars.update_and_draw(self._surf)
        self._ps.update_and_draw(self._surf)
        self._ui.draw_gameover(self._surf, self.score, self.wave, self.high_score)


if __name__ == "__main__":
    Game().run()
