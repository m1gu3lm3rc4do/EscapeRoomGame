import math
import os
import sys
import time
import traceback

import pygame
import pygame.gfxdraw
from OpenGL.GL import (
    GL_BLEND, GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST,
    GL_LEQUAL, GL_MODELVIEW, GL_ONE_MINUS_SRC_ALPHA, GL_PROJECTION,
    GL_QUADS, GL_RGBA, GL_SRC_ALPHA, GL_TEXTURE_2D, GL_TRIANGLES,
    GL_UNSIGNED_BYTE, GL_LINEAR, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER,
    glBegin, glBindTexture, glBlendFunc, glClear, glClearColor, glClearDepth,
    glColor3f, glColor4f, glDeleteTextures, glDepthFunc, glDisable, glEnable,
    glEnd, glGenTextures, glLoadIdentity, glMatrixMode, glOrtho,
    glPopMatrix, glPushMatrix, glTexImage2D, glTexParameteri,
    glTexCoord2f, glVertex2f, glVertex3f, glViewport,
)
from OpenGL.GLU import gluLookAt, gluPerspective

from api_client import EscapeAPI

# ---------------------------------------------------------------------------
# Preguntas estáticas (compatibilidad hacia atrás)
# ---------------------------------------------------------------------------
QUESTIONS = [
    {"q": "¿Cuántos bytes tiene un int en C?",
     "options": ["2 bytes", "4 bytes", "8 bytes", "16 bytes"], "ans": 1},
    {"q": "¿En qué lenguaje está escrito Django?",
     "options": ["Ruby", "PHP", "Python", "JavaScript"], "ans": 2},
    {"q": "¿Cuál es el puerto por defecto de HTTP?",
     "options": ["Puerto 21", "Puerto 80", "Puerto 443", "Puerto 8080"], "ans": 1},
    {"q": "¿Qué significa SQL?",
     "options": ["Structured Query Language", "Simple Query Logic",
                 "System Query Layer", "Secure Query Link"], "ans": 0},
    {"q": "¿Cuál es la complejidad de búsqueda binaria?",
     "options": ["O(n)", "O(n²)", "O(log n)", "O(1)"], "ans": 2},
]

WIDTH, HEIGHT = 900, 650
MIN_CORRECT   = 3

# ---------------------------------------------------------------------------
# Colores 2D — paleta RPG (task 9.4)
# ---------------------------------------------------------------------------
C_WHITE      = (255, 255, 255)
C_GRAY       = (180, 180, 190)
C_PARCHMENT  = (232, 216, 160)          # texto preguntas y opciones
C_DARK_BG    = ( 10,  10,  20, 210)     # fondos de panel
C_PANEL      = ( 10,  10,  20, 210)     # igual que C_DARK_BG
C_ACCENT     = (255, 200,  50)          # dorado (antes azul)
C_GOLD       = (255, 200,  50)
C_GREEN      = ( 60, 220, 120)
C_RED        = (220,  70,  70)
C_OPT_NORMAL = ( 30,  40,  60, 200)
C_BORDER     = ( 80, 130, 220, 180)

# ---------------------------------------------------------------------------
# Helpers 2D pygame
# ---------------------------------------------------------------------------

def rr(surf, color, rect, radius=12):
    pygame.draw.rect(surf, color, rect, border_radius=radius)


def rr_border(surf, color, rect, radius=12, width=2):
    pygame.draw.rect(surf, color, rect, width=width, border_radius=radius)


def shadow_text(surf, font, text, color, pos):
    surf.blit(font.render(text, True, (0, 0, 0)),
              (pos[0]+2, pos[1]+2))
    surf.blit(font.render(text, True, color), pos)


def progress_bar(surf, x, y, w, h, val, maxv, cfill, cbg):
    rr(surf, cbg,   pygame.Rect(x, y, w, h), radius=h//2)
    fw = int(w * val / maxv) if maxv else 0
    if fw > 0:
        rr(surf, cfill, pygame.Rect(x, y, fw, h), radius=h//2)
    rr_border(surf, C_BORDER, pygame.Rect(x, y, w, h), radius=h//2, width=1)


# ---------------------------------------------------------------------------
# OpenGL — inicialización
# ---------------------------------------------------------------------------

def init_opengl():
    glViewport(0, 0, WIDTH, HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(65.0, WIDTH / HEIGHT, 0.1, 100.0)
    glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LEQUAL)
    glClearColor(0.04, 0.04, 0.08, 1.0)
    glClearDepth(1.0)


# ---------------------------------------------------------------------------
# Textura HUD (pygame surface → OpenGL texture con blending)
# ---------------------------------------------------------------------------

def create_hud_texture() -> int:
    tex_id = int(glGenTextures(1))
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    return tex_id


def upload_hud_texture(tex_id: int, surface: pygame.Surface):
    """Sube la superficie pygame como textura RGBA."""
    data = pygame.image.tostring(surface, "RGBA", True)
    glBindTexture(GL_TEXTURE_2D, tex_id)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, WIDTH, HEIGHT,
                 0, GL_RGBA, GL_UNSIGNED_BYTE, data)


def draw_hud_texture(tex_id: int):
    """Dibuja la textura HUD sobre un quad 2D con alpha blending."""
    glDisable(GL_DEPTH_TEST)
    glEnable(GL_TEXTURE_2D)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, WIDTH, 0, HEIGHT, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    glBindTexture(GL_TEXTURE_2D, tex_id)
    glColor4f(1, 1, 1, 1)
    glBegin(GL_QUADS)
    glTexCoord2f(0, 0); glVertex2f(0,     0)
    glTexCoord2f(1, 0); glVertex2f(WIDTH, 0)
    glTexCoord2f(1, 1); glVertex2f(WIDTH, HEIGHT)
    glTexCoord2f(0, 1); glVertex2f(0,     HEIGHT)
    glEnd()

    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)

    glDisable(GL_BLEND)
    glDisable(GL_TEXTURE_2D)
    glEnable(GL_DEPTH_TEST)


# ---------------------------------------------------------------------------
# OpenGL — sala 3D
# ---------------------------------------------------------------------------

def _quad(x0,y0,z0, x1,y1,z1, x2,y2,z2, x3,y3,z3):
    glVertex3f(x0,y0,z0); glVertex3f(x1,y1,z1)
    glVertex3f(x2,y2,z2); glVertex3f(x3,y3,z3)


def draw_character(x: float, z: float, t: float,
                   walking: bool, facing_door: bool):
    """Personaje 3D con animación de caminar."""
    cycle     = t * 6.0 if walking else 0.0
    leg_swing = math.sin(cycle) * 0.28
    arm_swing = -math.sin(cycle) * 0.22
    d         = 1 if facing_door else -1

    SKIN  = (0.95, 0.78, 0.60)
    SHIRT = (0.20, 0.45, 0.85)
    PANTS = (0.15, 0.20, 0.35)
    SHOE  = (0.12, 0.10, 0.08)
    yb    = -1.8

    # Cabeza
    glColor3f(*SKIN)
    glBegin(GL_QUADS)
    for dz in (+0.13, -0.13):
        _quad(x-.13, yb+1.55, z+dz, x+.13, yb+1.55, z+dz,
              x+.13, yb+1.90, z+dz, x-.13, yb+1.90, z+dz)
    for dx in (-0.13, +0.13):
        _quad(x+dx, yb+1.55, z-.13, x+dx, yb+1.55, z+.13,
              x+dx, yb+1.90, z+.13, x+dx, yb+1.90, z-.13)
    _quad(x-.13, yb+1.90, z-.13, x+.13, yb+1.90, z-.13,
          x+.13, yb+1.90, z+.13, x-.13, yb+1.90, z+.13)
    glEnd()

    # Torso
    glColor3f(*SHIRT)
    glBegin(GL_QUADS)
    for dz in (+0.10, -0.10):
        _quad(x-.18, yb+.80, z+dz, x+.18, yb+.80, z+dz,
              x+.18, yb+1.50, z+dz, x-.18, yb+1.50, z+dz)
    for dx in (-0.18, +0.18):
        _quad(x+dx, yb+.80, z-.10, x+dx, yb+.80, z+.10,
              x+dx, yb+1.50, z+.10, x+dx, yb+1.50, z-.10)
    glEnd()

    # Brazos
    for side, sign in ((-1, 1), (1, -1)):
        az = arm_swing * d * sign
        bx0 = x + side * 0.18
        bx1 = x + side * 0.28
        glColor3f(*SHIRT)
        glBegin(GL_QUADS)
        _quad(bx0, yb+1.45, z+az-.06, bx1, yb+1.45, z+az-.06,
              bx1, yb+0.85, z+az+.06, bx0, yb+0.85, z+az+.06)
        glEnd()

    # Piernas y zapatos
    for side, sign in ((-1, 1), (1, -1)):
        lz = leg_swing * d * sign
        lx0 = x + side * 0.02
        lx1 = x + side * 0.14
        glColor3f(*PANTS)
        glBegin(GL_QUADS)
        _quad(lx0, yb+.80, z+lz-.07, lx1, yb+.80, z+lz-.07,
              lx1, yb+.00, z+lz+.07, lx0, yb+.00, z+lz+.07)
        glEnd()
        glColor3f(*SHOE)
        glBegin(GL_QUADS)
        _quad(lx0-.01, yb+.00, z+lz-.09, lx1+.01, yb+.00, z+lz-.09,
              lx1+.01, yb+.10, z+lz+.09, lx0-.01, yb+.10, z+lz+.09)
        glEnd()


def draw_room(t: float, char_z: float, char_walking: bool,
              char_facing_door: bool):
    """Sala 3D completa con personaje."""
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    gluLookAt(0, 0.5, 5.5,  0, -0.2, 0,  0, 1, 0)

    # Suelo
    glColor3f(0.10, 0.14, 0.22)
    glBegin(GL_QUADS)
    _quad(-5,-1.8,-7, 5,-1.8,-7, 5,-1.8,5, -5,-1.8,5)
    glEnd()

    # Techo
    glColor3f(0.07, 0.09, 0.15)
    glBegin(GL_QUADS)
    _quad(-5,2.8,-7, 5,2.8,-7, 5,2.8,5, -5,2.8,5)
    glEnd()

    # Pared fondo
    glColor3f(0.12, 0.16, 0.24)
    glBegin(GL_QUADS)
    _quad(-5,-1.8,-7, 5,-1.8,-7, 5,2.8,-7, -5,2.8,-7)
    glEnd()

    # Paredes laterales
    glColor3f(0.10, 0.13, 0.20)
    glBegin(GL_QUADS)
    _quad(-5,-1.8,-7, -5,-1.8,5, -5,2.8,5, -5,2.8,-7)
    _quad( 5,-1.8,-7,  5,-1.8,5,  5,2.8,5,  5,2.8,-7)
    glEnd()

    # Puerta verde
    glColor3f(0.1, 0.85, 0.3)
    glBegin(GL_QUADS)
    _quad(-0.6,-1.8,-6.9, 0.6,-1.8,-6.9, 0.6,0.9,-6.9, -0.6,0.9,-6.9)
    glEnd()

    # Marco dorado
    glColor3f(0.7, 0.55, 0.15)
    glBegin(GL_QUADS)
    _quad(-0.75,-1.8,-6.85, -0.6,-1.8,-6.85, -0.6,1.0,-6.85, -0.75,1.0,-6.85)
    _quad( 0.6,-1.8,-6.85,  0.75,-1.8,-6.85,  0.75,1.0,-6.85,  0.6,1.0,-6.85)
    _quad(-0.75,0.9,-6.85,  0.75,0.9,-6.85,   0.75,1.05,-6.85,-0.75,1.05,-6.85)
    glEnd()

    # Antorchas — efecto mejorado (task 9.6)
    # Oscila entre naranja (255,140,0) y amarillo (255,215,0) a ~8 Hz
    for ax, phase in ((-2.35, 1.0), (2.35, 2.5)):
        f = 0.5 + 0.5 * math.sin(t * 8.0 + phase)   # 0..1
        # Interpolar naranja→amarillo: r=1, g=0.549+0.294*f, b=0
        r_c = 1.0
        g_c = 0.549 + 0.294 * f
        b_c = 0.0

        # Llama principal
        glColor3f(r_c, g_c, b_c)
        glBegin(GL_TRIANGLES)
        glVertex3f(ax - 0.15, 0.5,  -6.8)
        glVertex3f(ax + 0.15, 0.5,  -6.8)
        glVertex3f(ax,        1.1 + 0.15 * f, -6.8)
        glEnd()

        # Segunda llama con desfase de fase (task 9.6 — segundo triángulo)
        f2 = 0.5 + 0.5 * math.sin(t * 8.0 + phase + 1.5)
        g_c2 = 0.549 + 0.294 * f2
        glColor3f(r_c, g_c2 * 0.85, b_c)
        glBegin(GL_TRIANGLES)
        glVertex3f(ax - 0.09, 0.55, -6.79)
        glVertex3f(ax + 0.09, 0.55, -6.79)
        glVertex3f(ax + 0.04, 0.95 + 0.10 * f2, -6.79)
        glEnd()

        # Soporte de antorcha
        glColor3f(0.4, 0.3, 0.1)
        glBegin(GL_QUADS)
        _quad(ax-.12, 0.0, -6.75, ax+.12, 0.0, -6.75,
              ax+.12, 0.5, -6.75, ax-.12, 0.5, -6.75)
        glEnd()

    # Baldosas
    glColor3f(0.13, 0.17, 0.26)
    glBegin(GL_QUADS)
    for gx in range(-4, 5):
        for gz in range(-6, 4):
            _quad(gx+.05,-1.79,gz+.05, gx+.95,-1.79,gz+.05,
                  gx+.95,-1.79,gz+.95, gx+.05,-1.79,gz+.95)
    glEnd()

    # Personaje
    draw_character(0.0, char_z, t, char_walking, char_facing_door)


# ---------------------------------------------------------------------------
# HUD 2D
# ---------------------------------------------------------------------------

def _option_box(surf, font, idx, text, x, y, w, h):
    box = pygame.Surface((w, h), pygame.SRCALPHA)
    box.fill(C_OPT_NORMAL)
    surf.blit(box, (x, y))
    rr_border(surf, C_BORDER, pygame.Rect(x, y, w, h), radius=8, width=2)
    k = font.render(f"[{idx+1}]", True, C_ACCENT)
    surf.blit(k, (x+10, y+h//2-k.get_height()//2))
    t = font.render(text, True, C_PARCHMENT)
    surf.blit(t, (x+48, y+h//2-t.get_height()//2))


def render_hud(surf: pygame.Surface, fonts: dict, state: dict,
               room_title: str = None, creator_name: str = None,
               min_correct: int = None):
    """Renderiza el HUD 2D con paleta RPG, barra de vida y bordes pergamino."""
    surf.fill((0, 0, 0, 0))

    qi      = state["q_index"]
    fb      = state["feedback"]
    fbt     = state["fb_timer"]
    elapsed = state["elapsed"]
    correct = state["correct"]
    questions = state.get("questions", QUESTIONS)
    total   = len(questions)
    ft      = fonts["title"]
    fo      = fonts["opt"]
    fs      = fonts["small"]
    ftimer  = fonts["timer"]

    if min_correct is None:
        min_correct = state.get("min_correct", MIN_CORRECT)

    # ── Barra superior ──────────────────────────────────────────────────────
    bar = pygame.Surface((WIDTH, 46), pygame.SRCALPHA)
    bar.fill((8, 8, 18, 210))
    surf.blit(bar, (0, 0))

    # Título de sala o texto por defecto (task 9.2)
    if room_title:
        title_str = f"🏰 {room_title}"
        if creator_name:
            title_str += f"  by {creator_name}"
    else:
        title_str = "ESCAPE ROOM 3D"
    shadow_text(surf, fs, title_str, C_ACCENT, (14, 13))

    shadow_text(surf, fs, f"Pregunta {min(qi+1, total)}/{total}", C_GRAY,
                (WIDTH//2 - 55, 13))
    progress_bar(surf, WIDTH//2 + 55, 17, 190, 12, qi, total,
                 C_ACCENT, (25, 25, 45))
    mins, secs = divmod(int(elapsed), 60)
    shadow_text(surf, ftimer, f"{mins:02d}:{secs:02d}", C_GOLD,
                (WIDTH - 100, 9))

    # Barra de vida / HP (task 9.5)
    hp_x = WIDTH - 260
    hp_y = 13
    hp_w = 80
    hp_h = 10
    if min_correct > 0:
        ratio = correct / min_correct
    else:
        ratio = 1.0
    ratio = min(ratio, 1.0)
    if correct >= min_correct:
        hp_color = C_GREEN
    elif correct >= min_correct * 0.5:
        hp_color = C_GOLD
    else:
        hp_color = C_RED
    shadow_text(surf, fs, "❤", hp_color, (hp_x - 18, hp_y - 2))
    progress_bar(surf, hp_x, hp_y, hp_w, hp_h, correct, max(min_correct, 1),
                 hp_color, (40, 10, 10))

    shadow_text(surf, fs, f"OK {correct}", C_GREEN, (WIDTH - 160, 13))

    if qi >= total:
        return

    q = questions[qi]

    # ── Panel pregunta ──────────────────────────────────────────────────────
    ph = 235
    py = HEIGHT - ph - 8
    ps = pygame.Surface((WIDTH - 20, ph), pygame.SRCALPHA)
    ps.fill(C_PANEL)
    surf.blit(ps, (10, py))
    rr_border(surf, C_BORDER, pygame.Rect(10, py, WIDTH - 20, ph), radius=14, width=2)
    pygame.draw.line(surf, C_ACCENT, (10, py), (WIDTH - 10, py), 2)
    shadow_text(surf, ft, q["q"], C_PARCHMENT, (22, py + 14))

    # Esquinas decorativas estilo pergamino (task 9.7)
    corner_len = 14
    corner_w   = 2
    px_panel, py_panel = 10, py
    pw_panel, ph_panel = WIDTH - 20, ph
    # Esquina superior-izquierda
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + 4, py_panel + 4),
                     (px_panel + 4 + corner_len, py_panel + 4), corner_w)
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + 4, py_panel + 4),
                     (px_panel + 4, py_panel + 4 + corner_len), corner_w)
    # Esquina superior-derecha
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + pw_panel - 4, py_panel + 4),
                     (px_panel + pw_panel - 4 - corner_len, py_panel + 4), corner_w)
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + pw_panel - 4, py_panel + 4),
                     (px_panel + pw_panel - 4, py_panel + 4 + corner_len), corner_w)
    # Esquina inferior-izquierda
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + 4, py_panel + ph_panel - 4),
                     (px_panel + 4 + corner_len, py_panel + ph_panel - 4), corner_w)
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + 4, py_panel + ph_panel - 4),
                     (px_panel + 4, py_panel + ph_panel - 4 - corner_len), corner_w)
    # Esquina inferior-derecha
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + pw_panel - 4, py_panel + ph_panel - 4),
                     (px_panel + pw_panel - 4 - corner_len, py_panel + ph_panel - 4), corner_w)
    pygame.draw.line(surf, C_GOLD,
                     (px_panel + pw_panel - 4, py_panel + ph_panel - 4),
                     (px_panel + pw_panel - 4, py_panel + ph_panel - 4 - corner_len), corner_w)

    ow = (WIDTH - 40) // 2 - 8
    oh = 46
    for i, opt in enumerate(q["options"]):
        col, row = i % 2, i // 2
        _option_box(surf, fo, i, opt,
                    14 + col * (ow + 16), py + 64 + row * (oh + 10), ow, oh)

    # ── Feedback ────────────────────────────────────────────────────────────
    if fb and fbt > 0:
        alpha = min(255, fbt * 4)
        ok = fb.startswith("✓")
        fc = (*C_GREEN, alpha) if ok else (*C_RED, alpha)
        bg = (0, 55, 15, min(170, alpha)) if ok else (55, 0, 0, min(170, alpha))
        fbs = pygame.Surface((380, 46), pygame.SRCALPHA)
        fbs.fill(bg)
        surf.blit(fbs, (WIDTH//2 - 190, py - 56))
        rr_border(surf, fc[:3],
                  pygame.Rect(WIDTH//2 - 190, py - 56, 380, 46), radius=10, width=2)
        ft2 = fo.render(fb, True, fc[:3])
        surf.blit(ft2, (WIDTH//2 - ft2.get_width()//2, py - 45))

    # ── Hint ────────────────────────────────────────────────────────────────
    hint = fs.render(
        f"1·2·3·4 para responder  |  necesitas {min_correct}/{total}  |  ESC salir",
        True, (90, 100, 120))
    surf.blit(hint, (WIDTH//2 - hint.get_width()//2, HEIGHT - 16))


def render_end_screen(surf: pygame.Surface, fonts: dict,
                      elapsed: float, correct: int, victory: bool,
                      total: int = None, min_correct: int = None):
    """Pantalla de fin de partida."""
    surf.fill((0, 0, 0, 0))
    if total is None:
        total = len(QUESTIONS)
    if min_correct is None:
        min_correct = MIN_CORRECT

    ov = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    ov.fill((0,0,0,170))
    surf.blit(ov, (0,0))

    pw, ph = 540, 210
    px, py = (WIDTH-pw)//2, (HEIGHT-ph)//2
    bg_col = (8,18,35,235) if victory else (28,6,6,235)
    border_col = C_ACCENT if victory else C_RED
    ps = pygame.Surface((pw, ph), pygame.SRCALPHA)
    ps.fill(bg_col)
    surf.blit(ps, (px, py))
    rr_border(surf, border_col, pygame.Rect(px,py,pw,ph), radius=16, width=3)

    if victory:
        title_txt = "ESCAPASTE!"
        title_col = C_GOLD
    else:
        title_txt = "ATRAPADO — No escapaste"
        title_col = C_RED

    title = fonts["title"].render(title_txt, True, title_col)
    surf.blit(title, (WIDTH//2-title.get_width()//2, py+26))

    mins, secs = divmod(int(elapsed), 60)
    s1 = fonts["opt"].render(f"Tiempo:  {mins:02d}:{secs:02d}", True, C_WHITE)
    s2_col = C_GREEN if victory else (220,110,110)
    s2_txt = (f"Correctas: {correct}/{total}"
              if victory
              else f"Correctas: {correct}/{total}  (minimo: {min_correct})")
    s2 = fonts["opt"].render(s2_txt, True, s2_col)
    surf.blit(s1, (WIDTH//2-s1.get_width()//2, py+88))
    surf.blit(s2, (WIDTH//2-s2.get_width()//2, py+130))

    cl = fonts["small"].render("Cerrando en 4 segundos...", True, C_GRAY)
    surf.blit(cl, (WIDTH//2-cl.get_width()//2, py+175))


# ---------------------------------------------------------------------------
# Pantalla de título RPG (task 9.9)
# ---------------------------------------------------------------------------

def render_title_screen(surf: pygame.Surface, fonts: dict,
                        room_title: str = None, creator_name: str = None):
    """Pantalla de título estilo RPG con efecto de brillo dorado."""
    surf.fill((0, 0, 0, 0))

    # Fondo oscuro
    bg = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    bg.fill((10, 10, 20, 255))
    surf.blit(bg, (0, 0))

    # Bordes decorativos dorados
    border_margin = 12
    border_w = 2
    pygame.draw.rect(surf, C_GOLD,
                     pygame.Rect(border_margin, border_margin,
                                 WIDTH - 2*border_margin, HEIGHT - 2*border_margin),
                     border_w, border_radius=8)
    # Línea interior
    inner_m = border_margin + 6
    pygame.draw.rect(surf, (*C_GOLD[:3], 80),
                     pygame.Rect(inner_m, inner_m,
                                 WIDTH - 2*inner_m, HEIGHT - 2*inner_m),
                     1, border_radius=6)

    title_str = room_title if room_title else "ESCAPE ROOM 3D"
    ft_big = fonts["title"]

    # Efecto de brillo: texto en dorado oscuro ligeramente desplazado
    glow_col = (160, 120, 20)
    for dx, dy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
        glow = ft_big.render(title_str, True, glow_col)
        surf.blit(glow, (WIDTH//2 - glow.get_width()//2 + dx,
                         HEIGHT//2 - 80 + dy))
    # Texto principal en dorado brillante
    title_surf = ft_big.render(title_str, True, C_GOLD)
    surf.blit(title_surf, (WIDTH//2 - title_surf.get_width()//2, HEIGHT//2 - 80))

    # "by creator_name" en pergamino
    if creator_name:
        by_surf = fonts["opt"].render(f"by {creator_name}", True, C_PARCHMENT)
        surf.blit(by_surf, (WIDTH//2 - by_surf.get_width()//2, HEIGHT//2 - 40))

    # Instrucción
    prompt = fonts["small"].render(
        "Presiona cualquier tecla para comenzar...", True, C_GRAY)
    surf.blit(prompt, (WIDTH//2 - prompt.get_width()//2, HEIGHT - 80))


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _build_fonts() -> dict:
    pygame.font.init()
    candidates = ["segoeui", "calibri", "arial", None]
    base = next((c for c in candidates
                 if c is None or pygame.font.match_font(c)), None)
    def sf(sz, bold=False):
        return pygame.font.SysFont(base, sz, bold=bold)
    return {"title": sf(24, True), "opt": sf(20),
            "small": sf(16), "timer": sf(22, True)}


def _handle_answer(key, qi: int, correct: int, questions: list):
    """Procesa una tecla de respuesta y retorna (ans, correct, feedback)."""
    km = {pygame.K_1: 0, pygame.K_2: 1, pygame.K_3: 2, pygame.K_4: 3}
    ans = km.get(key)
    if ans is None:
        return None, correct, ""
    q = questions[qi]
    if q["ans"] == ans:
        return ans, correct + 1, "✓  ¡Correcto!"
    return ans, correct, f"✗  Era:  {q['options'][q['ans']]}"


def _main_inner():
    token      = sys.argv[1] if len(sys.argv) > 1 else None
    username   = sys.argv[2] if len(sys.argv) > 2 else None
    difficulty = sys.argv[3] if len(sys.argv) > 3 else "medium"
    room_id    = sys.argv[4] if len(sys.argv) > 4 else None   # task 9.1

    api = EscapeAPI()
    if token:
        api.token    = token
        api.username = username or "jugador"
    else:
        logged = api.login(input("Usuario: "), input("Contraseña: "))
        if not logged:
            print("Login fallido"); sys.exit()

    # ── Carga dinámica de preguntas (task 9.1) ───────────────────────────────
    room_title   = None
    creator_name = None
    load_error   = False

    if room_id is not None:
        room_data = api.get_room(room_id)
        raw_questions = api.get_room_questions(room_id)

        if room_data is None or raw_questions is None:
            load_error = True
            questions  = []
        else:
            room_title   = room_data.get("title", "")
            creator_name = room_data.get("creator", "")
            min_correct  = room_data.get("min_correct", MIN_CORRECT)
            # Convertir formato API → formato interno
            questions = [
                {
                    "q":       q["text"],
                    "options": [q["option_0"], q["option_1"],
                                q["option_2"], q["option_3"]],
                    "ans":     q["correct_index"],
                }
                for q in raw_questions
            ]
    else:
        questions   = QUESTIONS
        min_correct = MIN_CORRECT

    pygame.init()
    pygame.display.set_mode((WIDTH, HEIGHT), pygame.DOUBLEBUF | pygame.OPENGL)
    pygame.display.set_caption("Escape Room 3D")
    init_opengl()

    fonts      = _build_fonts()
    hud_surf   = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    hud_tex    = create_hud_texture()
    clock      = pygame.time.Clock()
    start_time = time.time()

    # ── Manejo de error de carga (task 9.1) ──────────────────────────────────
    if load_error:
        error_end = time.time() + 3.0
        while time.time() < error_end:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    glDeleteTextures([hud_tex])
                    pygame.quit()
                    return
            glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
            hud_surf.fill((0, 0, 0, 0))
            err_bg = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            err_bg.fill((10, 10, 20, 240))
            hud_surf.blit(err_bg, (0, 0))
            msg = fonts["title"].render(
                "Error: no se pudo cargar la sala.", True, C_RED)
            sub = fonts["small"].render(
                "Cerrando en 3 segundos...", True, C_GRAY)
            hud_surf.blit(msg, (WIDTH//2 - msg.get_width()//2, HEIGHT//2 - 30))
            hud_surf.blit(sub, (WIDTH//2 - sub.get_width()//2, HEIGHT//2 + 20))
            upload_hud_texture(hud_tex, hud_surf)
            draw_hud_texture(hud_tex)
            pygame.display.flip()
            clock.tick(60)
        glDeleteTextures([hud_tex])
        pygame.quit()
        return

    # ── Pantalla de título RPG (task 9.9) ────────────────────────────────────
    title_running = True
    while title_running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                glDeleteTextures([hud_tex])
                pygame.quit()
                return
            elif event.type == pygame.KEYDOWN:
                title_running = False
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        render_title_screen(hud_surf, fonts, room_title, creator_name)
        upload_hud_texture(hud_tex, hud_surf)
        draw_hud_texture(hud_tex)
        pygame.display.flip()
        clock.tick(60)

    start_time = time.time()   # reiniciar timer tras pantalla de título

    current_q        = 0
    correct          = 0
    feedback         = ""
    fb_timer         = 0
    game_over        = False
    victory          = False
    end_time         = 0.0

    # Flash effects (task 9.8)
    flash_timer = 0
    flash_color = (0, 0, 0, 0)

    # Personaje — recorre la sala de z=2.5 (cerca cámara) a z=-5.5 (puerta)
    CHAR_START       =  2.5
    CHAR_DOOR        = -5.5
    char_z           = CHAR_START
    char_z_target    = CHAR_START
    char_walking     = False
    char_facing_door = True
    step = (CHAR_DOOR - CHAR_START) / max(len(questions), 1)

    running = True
    while running:
        t       = time.time()
        elapsed = t - start_time

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif not game_over and current_q < len(questions):
                    _, correct, feedback = _handle_answer(
                        event.key, current_q, correct, questions)
                    if feedback:
                        fb_timer = 100
                        if feedback.startswith("✓"):
                            # Flash dorado (task 9.8)
                            flash_timer = 30
                            flash_color = (255, 200, 50, 80)
                            char_z_target = max(CHAR_DOOR,
                                                char_z_target + step)
                            char_facing_door = True
                        else:
                            # Flash rojo (task 9.8)
                            flash_timer = 30
                            flash_color = (220, 50, 50, 80)
                            char_z_target = min(CHAR_START,
                                                char_z_target - step * 0.5)
                            char_facing_door = False
                        current_q += 1
                        if current_q >= len(questions):
                            game_over = True
                            victory   = correct >= min_correct
                            end_time  = elapsed
                            # Enviar sesión (task 9.3)
                            if room_id is not None:
                                api.submit_room_session(
                                    room_id, elapsed,
                                    len(questions), correct, victory)
                            else:
                                api.submit_session(
                                    difficulty, elapsed,
                                    len(questions), correct, victory)

        if fb_timer > 0:
            fb_timer -= 1

        # Interpolar personaje
        diff = char_z_target - char_z
        if abs(diff) > 0.01:
            char_z      += math.copysign(min(0.06, abs(diff)), diff)
            char_walking = True
        else:
            char_z       = char_z_target
            char_walking = False

        if game_over and (time.time() - start_time - end_time) > 4.0:
            break

        # ── 3D ──────────────────────────────────────────────────────────────
        draw_room(t, char_z, char_walking, char_facing_door)

        # ── HUD 2D → textura → quad con blending ────────────────────────────
        if game_over:
            render_end_screen(hud_surf, fonts, end_time, correct, victory,
                              total=len(questions), min_correct=min_correct)
        else:
            render_hud(hud_surf, fonts, {
                "q_index":     current_q,
                "feedback":    feedback,
                "fb_timer":    fb_timer,
                "elapsed":     elapsed,
                "correct":     correct,
                "questions":   questions,
                "min_correct": min_correct,
            }, room_title=room_title, creator_name=creator_name,
               min_correct=min_correct)

        upload_hud_texture(hud_tex, hud_surf)
        draw_hud_texture(hud_tex)

        # ── Flash effect (task 9.8) ──────────────────────────────────────────
        if flash_timer > 0:
            alpha = int(80 * flash_timer / 30)
            flash_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            flash_surf.fill((*flash_color[:3], alpha))
            flash_tex_id = create_hud_texture()
            upload_hud_texture(flash_tex_id, flash_surf)
            draw_hud_texture(flash_tex_id)
            glDeleteTextures([flash_tex_id])
            flash_timer -= 1

        pygame.display.flip()
        clock.tick(60)

    glDeleteTextures([hud_tex])
    pygame.quit()


def main():
    log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                            "game_error.log")
    try:
        _main_inner()
    except Exception:
        with open(log_path, "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
        traceback.print_exc()
        input("\nError — revisa game_error.log\nEnter para cerrar...")


if __name__ == "__main__":
    main()
