import math
import sys
import time

import pygame
import pygame.gfxdraw
from OpenGL.GL import (
    GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, GL_DEPTH_TEST,
    GL_LEQUAL, GL_MODELVIEW, GL_PROJECTION, GL_QUADS, GL_TRIANGLES,
    GL_UNSIGNED_BYTE, GL_RGBA,
    glBegin, glClear, glClearColor, glClearDepth, glColor3f, glColor4f,
    glDepthFunc, glDisable, glDrawPixels, glEnable, glEnd,
    glLoadIdentity, glMatrixMode, glOrtho, glPixelZoom,
    glPopMatrix, glPushMatrix, glVertex3f, glViewport, glWindowPos2i,
)
from OpenGL.GLU import gluLookAt, gluPerspective

from api_client import EscapeAPI

# ---------------------------------------------------------------------------
# Preguntas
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

# ---------------------------------------------------------------------------
# Paleta de colores
# ---------------------------------------------------------------------------
C_WHITE      = (255, 255, 255)
C_GRAY       = (180, 180, 190)
C_DARK       = ( 18,  18,  28)
C_PANEL      = ( 15,  15,  25, 210)
C_ACCENT     = ( 80, 160, 255)        # azul neón
C_GOLD       = (255, 200,  50)
C_GREEN      = ( 60, 220, 120)
C_RED        = (220,  70,  70)
C_OPT_NORMAL = ( 30,  40,  60, 200)
C_OPT_HOVER  = ( 50,  80, 140, 230)
C_BORDER     = ( 80, 130, 220, 180)

# ---------------------------------------------------------------------------
# Helpers de dibujo 2D
# ---------------------------------------------------------------------------

def draw_rounded_rect(surf: pygame.Surface, color, rect, radius: int = 12):
    """Dibuja un rectángulo con esquinas redondeadas."""
    pygame.draw.rect(surf, color, rect, border_radius=radius)


def draw_rounded_rect_border(surf: pygame.Surface, color, rect,
                              radius: int = 12, width: int = 2):
    pygame.draw.rect(surf, color, rect, width=width, border_radius=radius)


def draw_text_shadow(surf, font, text, color, pos, shadow_offset=(2, 2)):
    """Texto con sombra para mejor legibilidad."""
    shadow = font.render(text, True, (0, 0, 0))
    surf.blit(shadow, (pos[0] + shadow_offset[0], pos[1] + shadow_offset[1]))
    rendered = font.render(text, True, color)
    surf.blit(rendered, pos)
    return rendered.get_width()


def draw_progress_bar(surf, x, y, w, h, value, maximum, color_fill, color_bg):
    """Barra de progreso con bordes redondeados."""
    bg_rect = pygame.Rect(x, y, w, h)
    draw_rounded_rect(surf, color_bg, bg_rect, radius=h // 2)
    fill_w = int(w * value / maximum) if maximum else 0
    if fill_w > 0:
        fill_rect = pygame.Rect(x, y, fill_w, h)
        draw_rounded_rect(surf, color_fill, fill_rect, radius=h // 2)
    draw_rounded_rect_border(surf, C_BORDER, bg_rect, radius=h // 2, width=1)


# ---------------------------------------------------------------------------
# OpenGL — sala 3D
# ---------------------------------------------------------------------------

def init_opengl():
    """Configura proyección y estado inicial de OpenGL."""
    glViewport(0, 0, WIDTH, HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(65.0, WIDTH / HEIGHT, 0.1, 100.0)
    glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)
    glDepthFunc(GL_LEQUAL)
    glClearColor(0.04, 0.04, 0.08, 1.0)
    glClearDepth(1.0)


def _quad(x0, y0, z0, x1, y1, z1, x2, y2, z2, x3, y3, z3):
    glVertex3f(x0, y0, z0)
    glVertex3f(x1, y1, z1)
    glVertex3f(x2, y2, z2)
    glVertex3f(x3, y3, z3)


def draw_room(t: float):
    """Dibuja la sala 3D con animación sutil de antorcha."""
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    glLoadIdentity()
    gluLookAt(0, 0.3, 4.5,  0, 0, 0,  0, 1, 0)

    # --- Suelo (azul oscuro) ---
    glColor3f(0.10, 0.14, 0.22)
    glBegin(GL_QUADS)
    _quad(-5, -1.8, -7,  5, -1.8, -7,  5, -1.8, 5,  -5, -1.8, 5)
    glEnd()

    # --- Techo ---
    glColor3f(0.08, 0.10, 0.16)
    glBegin(GL_QUADS)
    _quad(-5, 2.8, -7,  5, 2.8, -7,  5, 2.8, 5,  -5, 2.8, 5)
    glEnd()

    # --- Pared del fondo ---
    glColor3f(0.12, 0.16, 0.24)
    glBegin(GL_QUADS)
    _quad(-5, -1.8, -7,  5, -1.8, -7,  5, 2.8, -7,  -5, 2.8, -7)
    glEnd()

    # --- Paredes laterales ---
    glColor3f(0.10, 0.13, 0.20)
    glBegin(GL_QUADS)
    _quad(-5, -1.8, -7, -5, -1.8, 5, -5, 2.8, 5, -5, 2.8, -7)
    _quad( 5, -1.8, -7,  5, -1.8, 5,  5, 2.8, 5,  5, 2.8, -7)
    glEnd()

    # --- Puerta de salida (verde brillante) ---
    glColor3f(0.1, 0.8, 0.3)
    glBegin(GL_QUADS)
    _quad(-0.6, -1.8, -6.9,  0.6, -1.8, -6.9,
           0.6,  0.9, -6.9, -0.6,  0.9, -6.9)
    glEnd()

    # Marco de la puerta
    glColor3f(0.6, 0.5, 0.2)
    glBegin(GL_QUADS)
    # izquierda
    _quad(-0.75, -1.8, -6.85, -0.6, -1.8, -6.85,
          -0.6,  1.0, -6.85, -0.75, 1.0, -6.85)
    # derecha
    _quad( 0.6, -1.8, -6.85,  0.75, -1.8, -6.85,
           0.75, 1.0, -6.85,  0.6,  1.0, -6.85)
    # arriba
    _quad(-0.75, 0.9, -6.85,  0.75, 0.9, -6.85,
           0.75, 1.05, -6.85, -0.75, 1.05, -6.85)
    glEnd()

    # --- Antorcha izquierda (parpadeo con sin) ---
    flicker = 0.7 + 0.3 * math.sin(t * 8.0 + 1.0)
    glColor3f(1.0 * flicker, 0.55 * flicker, 0.05 * flicker)
    glBegin(GL_TRIANGLES)
    glVertex3f(-2.5, 0.5, -6.8)
    glVertex3f(-2.2, 0.5, -6.8)
    glVertex3f(-2.35, 1.1 + 0.15 * flicker, -6.8)
    glEnd()

    # Soporte antorcha izquierda
    glColor3f(0.4, 0.3, 0.1)
    glBegin(GL_QUADS)
    _quad(-2.45, 0.0, -6.75, -2.25, 0.0, -6.75,
          -2.25, 0.5, -6.75, -2.45, 0.5, -6.75)
    glEnd()

    # --- Antorcha derecha ---
    flicker2 = 0.7 + 0.3 * math.sin(t * 7.3 + 2.5)
    glColor3f(1.0 * flicker2, 0.55 * flicker2, 0.05 * flicker2)
    glBegin(GL_TRIANGLES)
    glVertex3f(2.2, 0.5, -6.8)
    glVertex3f(2.5, 0.5, -6.8)
    glVertex3f(2.35, 1.1 + 0.15 * flicker2, -6.8)
    glEnd()

    glColor3f(0.4, 0.3, 0.1)
    glBegin(GL_QUADS)
    _quad(2.25, 0.0, -6.75, 2.45, 0.0, -6.75,
          2.45, 0.5, -6.75, 2.25, 0.5, -6.75)
    glEnd()

    # --- Baldosas en el suelo ---
    glColor3f(0.13, 0.17, 0.26)
    glBegin(GL_QUADS)
    for gx in range(-4, 5):
        for gz in range(-6, 4):
            _quad(gx + 0.05, -1.79, gz + 0.05,
                  gx + 0.95, -1.79, gz + 0.05,
                  gx + 0.95, -1.79, gz + 0.95,
                  gx + 0.05, -1.79, gz + 0.95)
    glEnd()


# ---------------------------------------------------------------------------
# HUD 2D
# ---------------------------------------------------------------------------

def _draw_option_box(surf, font, index, text, x, y, w, h, is_hover=False):
    """Dibuja una caja de opción con número y texto."""
    bg_color = C_OPT_HOVER if is_hover else C_OPT_NORMAL
    box = pygame.Surface((w, h), pygame.SRCALPHA)
    box.fill(bg_color)
    surf.blit(box, (x, y))
    draw_rounded_rect_border(surf, C_BORDER if not is_hover else C_ACCENT,
                              pygame.Rect(x, y, w, h), radius=8, width=2)

    # Número de tecla
    key_surf = font.render(f"[{index + 1}]", True, C_ACCENT)
    surf.blit(key_surf, (x + 10, y + h // 2 - key_surf.get_height() // 2))

    # Texto opción
    txt_surf = font.render(text, True, C_WHITE)
    surf.blit(txt_surf, (x + 48, y + h // 2 - txt_surf.get_height() // 2))


def render_hud(surf: pygame.Surface, fonts: dict, state: dict):
    """Renderiza el HUD completo sobre la superficie SRCALPHA."""
    surf.fill((0, 0, 0, 0))

    q_index       = state["q_index"]
    feedback      = state["feedback"]
    fb_timer      = state["fb_timer"]
    elapsed       = state["elapsed"]
    correct       = state["correct"]
    total         = len(QUESTIONS)

    font_title  = fonts["title"]
    font_opt    = fonts["opt"]
    font_small  = fonts["small"]
    font_timer  = fonts["timer"]

    # ── Barra superior ──────────────────────────────────────────────────────
    top_bar = pygame.Surface((WIDTH, 44), pygame.SRCALPHA)
    top_bar.fill((10, 10, 20, 200))
    surf.blit(top_bar, (0, 0))

    # Título
    draw_text_shadow(surf, font_small, "🔐  ESCAPE ROOM 3D", C_ACCENT, (14, 12))

    # Progreso (texto)
    prog_txt = f"Pregunta  {min(q_index + 1, total)} / {total}"
    draw_text_shadow(surf, font_small, prog_txt, C_GRAY,
                     (WIDTH // 2 - 60, 12))

    # Barra de progreso
    draw_progress_bar(surf, WIDTH // 2 + 60, 16, 200, 12,
                      q_index, total,
                      C_ACCENT, (30, 30, 50))

    # Tiempo
    mins, secs = divmod(int(elapsed), 60)
    timer_str = f"⏱  {mins:02d}:{secs:02d}"
    draw_text_shadow(surf, font_timer, timer_str, C_GOLD,
                     (WIDTH - 110, 8))

    # Puntaje
    score_str = f"✓ {correct}"
    draw_text_shadow(surf, font_small, score_str, C_GREEN,
                     (WIDTH - 170, 12))

    if q_index >= total:
        return

    q = QUESTIONS[q_index]

    # ── Panel de pregunta ───────────────────────────────────────────────────
    panel_h = 230
    panel_y = HEIGHT - panel_h - 10
    panel_rect = pygame.Rect(10, panel_y, WIDTH - 20, panel_h)

    panel_surf = pygame.Surface((WIDTH - 20, panel_h), pygame.SRCALPHA)
    panel_surf.fill(C_PANEL)
    surf.blit(panel_surf, (10, panel_y))
    draw_rounded_rect_border(surf, C_BORDER, panel_rect, radius=14, width=2)

    # Línea decorativa superior del panel
    pygame.draw.line(surf, C_ACCENT,
                     (10, panel_y), (WIDTH - 10, panel_y), 2)

    # Texto de la pregunta
    draw_text_shadow(surf, font_title, q["q"], C_WHITE,
                     (24, panel_y + 14))

    # Opciones en grid 2×2
    opt_w = (WIDTH - 40) // 2 - 8
    opt_h = 44
    for i, opt in enumerate(q["options"]):
        col = i % 2
        row = i // 2
        ox = 14 + col * (opt_w + 16)
        oy = panel_y + 62 + row * (opt_h + 10)
        _draw_option_box(surf, font_opt, i, opt, ox, oy, opt_w, opt_h)

    # ── Feedback ────────────────────────────────────────────────────────────
    if feedback and fb_timer > 0:
        alpha = min(255, fb_timer * 4)
        is_correct = feedback.startswith("✓")
        fb_color = (*C_GREEN, alpha) if is_correct else (*C_RED, alpha)
        fb_bg    = (0, 60, 20, min(180, alpha)) if is_correct else (60, 0, 0, min(180, alpha))

        fb_surf = pygame.Surface((360, 44), pygame.SRCALPHA)
        fb_surf.fill(fb_bg)
        surf.blit(fb_surf, (WIDTH // 2 - 180, panel_y - 54))
        draw_rounded_rect_border(
            surf, fb_color[:3],
            pygame.Rect(WIDTH // 2 - 180, panel_y - 54, 360, 44),
            radius=10, width=2
        )
        fb_text = font_opt.render(feedback, True, fb_color[:3])
        surf.blit(fb_text,
                  (WIDTH // 2 - fb_text.get_width() // 2, panel_y - 44))

    # Hint teclas
    hint = font_small.render("Presiona  1 · 2 · 3 · 4  para responder  |  ESC salir",
                              True, (100, 110, 130))
    surf.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT - 18))


def render_end_screen(surf: pygame.Surface, fonts: dict,
                      elapsed: float, correct: int):
    """Pantalla de victoria al terminar todas las preguntas."""
    surf.fill((0, 0, 0, 0))
    total = len(QUESTIONS)

    # Overlay oscuro
    overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    overlay.fill((0, 0, 0, 160))
    surf.blit(overlay, (0, 0))

    # Panel central
    pw, ph = 520, 200
    px, py = (WIDTH - pw) // 2, (HEIGHT - ph) // 2
    panel = pygame.Surface((pw, ph), pygame.SRCALPHA)
    panel.fill((10, 15, 30, 230))
    surf.blit(panel, (px, py))
    draw_rounded_rect_border(surf, C_ACCENT,
                              pygame.Rect(px, py, pw, ph), radius=16, width=3)

    # Título
    title = fonts["title"].render("🏆  ¡ESCAPASTE!", True, C_GOLD)
    surf.blit(title, (WIDTH // 2 - title.get_width() // 2, py + 28))

    # Estadísticas
    mins, secs = divmod(int(elapsed), 60)
    stat1 = fonts["opt"].render(f"⏱  Tiempo:  {mins:02d}:{secs:02d}", True, C_WHITE)
    stat2 = fonts["opt"].render(
        f"✓  Correctas:  {correct} / {total}", True, C_GREEN
    )
    surf.blit(stat1, (WIDTH // 2 - stat1.get_width() // 2, py + 90))
    surf.blit(stat2, (WIDTH // 2 - stat2.get_width() // 2, py + 130))

    closing = fonts["small"].render("Cerrando en 4 segundos…", True, C_GRAY)
    surf.blit(closing, (WIDTH // 2 - closing.get_width() // 2, py + 170))


# ---------------------------------------------------------------------------
# Volcar superficie pygame → OpenGL
# ---------------------------------------------------------------------------

def blit_hud_to_gl(surface: pygame.Surface):
    """Vuelca la superficie RGBA sobre el framebuffer OpenGL."""
    data = pygame.image.tostring(surface, "RGBA", True)
    glDisable(GL_DEPTH_TEST)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, WIDTH, 0, HEIGHT, -1, 1)
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    glPixelZoom(1, 1)
    glWindowPos2i(0, 0)
    glDrawPixels(WIDTH, HEIGHT, GL_RGBA, GL_UNSIGNED_BYTE, data)
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
    glMatrixMode(GL_MODELVIEW)
    glEnable(GL_DEPTH_TEST)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _build_fonts() -> dict:
    pygame.font.init()
    def sf(name, size, bold=False):
        return pygame.font.SysFont(name, size, bold=bold)
    candidates = ["segoeui", "calibri", "arial", "freesansbold", None]
    base = next((c for c in candidates if c is None or
                 pygame.font.match_font(c)), None)
    return {
        "title": sf(base, 24, bold=True),
        "opt":   sf(base, 20),
        "small": sf(base, 16),
        "timer": sf(base, 22, bold=True),
    }


def _handle_answer(key, current_q: int, correct: int):
    """Devuelve (nueva_respuesta_idx, nuevo_correct, feedback)."""
    key_map = {
        pygame.K_1: 0, pygame.K_2: 1,
        pygame.K_3: 2, pygame.K_4: 3,
    }
    answer = key_map.get(key)
    if answer is None:
        return None, correct, ""

    q = QUESTIONS[current_q]
    if q["ans"] == answer:
        return answer, correct + 1, "✓  ¡Correcto!"
    correct_opt = q["options"][q["ans"]]
    return answer, correct, f"✗  Era:  {correct_opt}"


def main():
    """Bucle principal del juego."""
    token      = sys.argv[1] if len(sys.argv) > 1 else None
    username   = sys.argv[2] if len(sys.argv) > 2 else None
    difficulty = sys.argv[3] if len(sys.argv) > 3 else "medium"

    api = EscapeAPI()
    if token:
        api.token    = token
        api.username = username or "jugador"
    else:
        logged = api.login(input("Usuario: "), input("Contraseña: "))
        if not logged:
            print("Login fallido")
            sys.exit()

    pygame.init()
    pygame.display.set_mode((WIDTH, HEIGHT), pygame.DOUBLEBUF | pygame.OPENGL)
    pygame.display.set_caption("🔐 Escape Room 3D")
    init_opengl()

    fonts       = _build_fonts()
    hud         = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    clock       = pygame.time.Clock()
    start_time  = time.time()
    current_q   = 0
    correct     = 0
    feedback    = ""
    fb_timer    = 0
    game_over   = False
    end_time    = 0.0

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

                elif not game_over and current_q < len(QUESTIONS):
                    _, correct, feedback = _handle_answer(
                        event.key, current_q, correct
                    )
                    if feedback:
                        fb_timer   = 100
                        current_q += 1
                        if current_q >= len(QUESTIONS):
                            game_over = True
                            end_time  = elapsed
                            api.submit_session(
                                difficulty, elapsed,
                                len(QUESTIONS), correct, True
                            )

        if fb_timer > 0:
            fb_timer -= 1

        # Cerrar automáticamente 4 s después del fin
        if game_over and (time.time() - start_time - end_time) > 4.0:
            break

        # ── Render ──────────────────────────────────────────────────────────
        draw_room(t)

        if game_over:
            render_end_screen(hud, fonts, end_time, correct)
        else:
            state = {
                "q_index": current_q,
                "feedback": feedback,
                "fb_timer": fb_timer,
                "elapsed": elapsed,
                "correct": correct,
            }
            render_hud(hud, fonts, state)

        blit_hud_to_gl(hud)
        pygame.display.flip()
        clock.tick(60)

    pygame.quit()


if __name__ == "__main__":
    main()
