import pygame
import random
import sys
import os
import json
import copy
import math

SCREEN_W, SCREEN_H = 680, 820
GRID_COLS, GRID_ROWS = 8, 8
CELL = 60
GRID_X = (SCREEN_W - GRID_COLS * CELL) // 2
GRID_Y = 110
FPS = 60

SAVE_FILE = os.path.join(os.path.dirname(__file__), "save.json")

THEMES = {
    "Dark": {
        "BG":         (18,  18,  38),
        "GRID_BG":    (30,  30,  55),
        "GRID_LINE":  (50,  50,  80),
        "TEXT":       (220, 220, 255),
        "SCORE":      (255, 220,  80),
        "BUTTON":     (70,  70, 130),
        "BUTTON_HOV": (100, 100, 180),
        "PANEL":      (25,  25,  50),
    },
    "Light": {
        "BG":         (230, 230, 245),
        "GRID_BG":    (200, 200, 220),
        "GRID_LINE":  (160, 160, 190),
        "TEXT":       (30,  30,  60),
        "SCORE":      (180, 100,  10),
        "BUTTON":     (100, 120, 200),
        "BUTTON_HOV": (130, 150, 230),
        "PANEL":      (210, 210, 235),
    },
    "Neon": {
        "BG":         (5,    5,  15),
        "GRID_BG":    (10,  10,  30),
        "GRID_LINE":  (0,   60,  80),
        "TEXT":       (0,  255, 200),
        "SCORE":      (255,  50, 200),
        "BUTTON":     (0,   80, 120),
        "BUTTON_HOV": (0,  130, 180),
        "PANEL":      (5,    5,  20),
    },
}

# Палитра фигур
SHAPE_COLORS = [
    ((235,  77,  77), (180,  40,  40)),
    (( 77, 180, 235), ( 40, 130, 180)),
    ((235, 190,  50), (180, 140,  20)),
    (( 80, 220, 120), ( 40, 160,  70)),
    ((180,  80, 235), (130,  40, 180)),
    ((235, 130,  50), (180,  85,  20)),
    (( 50, 200, 200), ( 20, 150, 150)),
    ((230,  80, 150), (180,  40, 100)),
]

# Все формы фигур
SHAPES = [
    [[0,0]],
    [[0,0],[0,1]],
    [[0,0],[0,1],[0,2]],
    [[0,0],[0,1],[0,2],[0,3]],
    [[0,0],[1,0]],
    [[0,0],[1,0],[2,0]],
    [[0,0],[1,0],[2,0],[3,0]],
    [[0,0],[0,1],[1,0],[1,1]],
    [[0,0],[0,1],[0,2],[1,0],[1,1],[1,2],[2,0],[2,1],[2,2]],
    [[0,0],[1,0],[2,0],[2,1]],
    [[0,1],[1,1],[2,0],[2,1]],
    [[0,0],[0,1],[0,2],[1,1]],
    [[0,1],[0,2],[1,0],[1,1]],
    [[0,0],[0,1],[1,1],[1,2]],
    [[0,0],[1,0],[1,1]],
    [[0,0],[0,1],[1,0]],
    [[0,1],[1,0],[1,1],[1,2],[2,1]],
    [[0,0],[0,1],[0,2],[1,0],[1,1],[1,2]],
]

class FloatingText:
    def __init__(self, text, x, y, color):
        self.text  = text
        self.x     = float(x)
        self.y     = float(y)
        self.color = color
        self.alpha = 255
        self.life  = 80

    def update(self):
        self.y    -= 0.8
        self.life -= 1
        self.alpha = max(0, int(255 * self.life / 80))

    @property
    def alive(self):
        return self.life > 0


class Particle:
    def __init__(self, x, y, color):
        self.x   = float(x)
        self.y   = float(y)
        self.vx  = random.uniform(-4, 4)
        self.vy  = random.uniform(-6, 0)
        self.color = color
        self.size  = random.randint(4, 9)
        self.life  = random.randint(30, 60)
        self.alpha = 255

    def update(self):
        self.x    += self.vx
        self.y    += self.vy
        self.vy   += 0.3
        self.life -= 1
        self.alpha = max(0, int(255 * self.life / 60))

    @property
    def alive(self):
        return self.life > 0


class ClearFlash:
    def __init__(self, cells):
        self.cells = cells
        self.life  = 20

    def update(self):
        self.life -= 1

    @property
    def alive(self):
        return self.life > 0

    def alpha(self):
        return int(255 * self.life / 20)


class Shape:
    def __init__(self, cells=None, color=None, border=None):
        if cells is None:
            self.cells = list(map(list, random.choice(SHAPES)))
        else:
            self.cells = cells
        if color is None:
            self.color, self.border = random.choice(SHAPE_COLORS)
        else:
            self.color, self.border = color, border
        self._calc_size()

    def _calc_size(self):
        rows = [c[0] for c in self.cells]
        cols = [c[1] for c in self.cells]
        self.rows = max(rows) + 1
        self.cols = max(cols) + 1

    def clone(self):
        return Shape(copy.deepcopy(self.cells), self.color, self.border)

    def draw(self, surface, px, py, cell_size, alpha=255, scale=1.0):
        cs = int(cell_size * scale)
        for r, c in self.cells:
            bx = int(px + c * cell_size * scale)
            by = int(py + r * cell_size * scale)
            surf = pygame.Surface((cs - 2, cs - 2), pygame.SRCALPHA)
            surf.fill((*self.color, alpha))
            pygame.draw.rect(surf, (*self.border, alpha),
                             surf.get_rect(), 2, border_radius=4)
            surface.blit(surf, (bx, by))


class Grid:
    def __init__(self):
        self.cells = [[None] * GRID_COLS for _ in range(GRID_ROWS)]

    def snapshot(self):
        return copy.deepcopy(self.cells)

    def restore(self, snap):
        self.cells = snap

    def is_empty(self, row, col):
        return (0 <= row < GRID_ROWS and 0 <= col < GRID_COLS
                and self.cells[row][col] is None)

    def can_place(self, shape, row, col):
        for dr, dc in shape.cells:
            if not self.is_empty(row + dr, col + dc):
                return False
        return True

    def place(self, shape, row, col):
        for dr, dc in shape.cells:
            self.cells[row + dr][col + dc] = (shape.color, shape.border)

    def clear_lines(self):
        rows_to_clear = [r for r in range(GRID_ROWS)
                         if all(self.cells[r][c] is not None for c in range(GRID_COLS))]
        cols_to_clear = [c for c in range(GRID_COLS)
                         if all(self.cells[r][c] is not None for r in range(GRID_ROWS))]

        flash_cells = []
        particle_sources = []

        for r in rows_to_clear:
            for c in range(GRID_COLS):
                flash_cells.append((r, c))
                particle_sources.append((
                    GRID_X + c * CELL + CELL // 2,
                    GRID_Y + r * CELL + CELL // 2,
                    self.cells[r][c][0] if self.cells[r][c] else (255, 255, 255)
                ))
                self.cells[r][c] = None

        for c in cols_to_clear:
            for r in range(GRID_ROWS):
                if (r, c) not in [(fc[0], fc[1]) for fc in flash_cells]:
                    flash_cells.append((r, c))
                    particle_sources.append((
                        GRID_X + c * CELL + CELL // 2,
                        GRID_Y + r * CELL + CELL // 2,
                        self.cells[r][c][0] if self.cells[r][c] else (255, 255, 255)
                    ))
                self.cells[r][c] = None

        return len(rows_to_clear) + len(cols_to_clear), flash_cells, particle_sources

    def any_shape_fits(self, shapes):
        for shape in shapes:
            if shape is None:
                continue
            for r in range(GRID_ROWS):
                for c in range(GRID_COLS):
                    if self.can_place(shape, r, c):
                        return True
        return False

    def get_completing_lines(self, shape, row, col):
        tmp = [list(row_) for row_ in self.cells]
        for dr, dc in shape.cells:
            r2, c2 = row + dr, col + dc
            if 0 <= r2 < GRID_ROWS and 0 <= c2 < GRID_COLS:
                tmp[r2][c2] = True
        rows_ = [r for r in range(GRID_ROWS) if all(tmp[r][c] is not None and tmp[r][c] for c in range(GRID_COLS))]
        cols_ = [c for c in range(GRID_COLS) if all(tmp[r][c] is not None and tmp[r][c] for r in range(GRID_ROWS))]
        return rows_, cols_

    def draw(self, surface, theme, highlight_rows=None, highlight_cols=None):
        T = theme
        bg_rect = pygame.Rect(GRID_X - 4, GRID_Y - 4,
                              GRID_COLS * CELL + 8, GRID_ROWS * CELL + 8)
        pygame.draw.rect(surface, T["GRID_BG"], bg_rect, border_radius=8)

        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                rect = pygame.Rect(GRID_X + c * CELL, GRID_Y + r * CELL, CELL - 1, CELL - 1)
                val = self.cells[r][c]

                if highlight_rows is not None and (r in highlight_rows or c in highlight_cols):
                    hl_surf = pygame.Surface((CELL - 1, CELL - 1), pygame.SRCALPHA)
                    hl_surf.fill((255, 255, 100, 40))
                    surface.blit(hl_surf, rect.topleft)

                if val:
                    pygame.draw.rect(surface, val[0], rect, border_radius=4)
                    pygame.draw.rect(surface, val[1], rect, 2, border_radius=4)
                else:
                    pygame.draw.rect(surface, T["GRID_LINE"], rect, 1, border_radius=2)



class DragManager:
    DRAG_SCALE = 1.15

    def __init__(self):
        self.dragging   = None
        self.drag_index = -1
        self.offset_x   = 0
        self.offset_y   = 0
        self.mouse_x    = 0
        self.mouse_y    = 0

    def start_drag(self, shape, index, mx, my, shape_px, shape_py):
        self.dragging   = shape
        self.drag_index = index
        self.offset_x   = mx - shape_px
        self.offset_y   = my - shape_py
        self.mouse_x    = mx
        self.mouse_y    = my

    def update(self, mx, my):
        self.mouse_x = mx
        self.mouse_y = my

    def stop_drag(self):
        self.dragging   = None
        self.drag_index = -1

    def get_draw_pos(self):
        return self.mouse_x - self.offset_x, self.mouse_y - self.offset_y

    def get_grid_pos(self):
        px, py = self.get_draw_pos()
        col = round((px - GRID_X) / CELL)
        row = round((py - GRID_Y) / CELL)
        return row, col



class Button:
    def __init__(self, rect, text, font):
        self.rect  = pygame.Rect(rect)
        self.text  = text
        self.font  = font

    def draw(self, surface, theme, hovered=False):
        color = theme["BUTTON_HOV"] if hovered else theme["BUTTON"]
        pygame.draw.rect(surface, color, self.rect, border_radius=10)
        txt = self.font.render(self.text, True, (255, 255, 255))
        surface.blit(txt, (self.rect.centerx - txt.get_width() // 2,
                           self.rect.centery - txt.get_height() // 2))

    def is_hovered(self, pos):
        return self.rect.collidepoint(pos)



class Stats:
    def __init__(self):
        self.best_score    = 0
        self.best_timed    = 0
        self.total_pieces  = 0
        self.total_lines   = 0
        self.max_combo     = 0
        self._load()

    def _load(self):
        if os.path.exists(SAVE_FILE):
            try:
                with open(SAVE_FILE, "r") as f:
                    d = json.load(f)
                self.best_score   = d.get("best_score",   0)
                self.best_timed   = d.get("best_timed",   0)
                self.total_pieces = d.get("total_pieces", 0)
                self.total_lines  = d.get("total_lines",  0)
                self.max_combo    = d.get("max_combo",    0)
            except Exception:
                pass

    def save(self):
        d = {
            "best_score":   self.best_score,
            "best_timed":   self.best_timed,
            "total_pieces": self.total_pieces,
            "total_lines":  self.total_lines,
            "max_combo":    self.max_combo,
        }
        try:
            with open(SAVE_FILE, "w") as f:
                json.dump(d, f)
        except Exception:
            pass

    def update(self, score, lines, pieces, combo, timed=False):
        if timed:
            self.best_timed = max(self.best_timed, score)
        else:
            self.best_score = max(self.best_score, score)
        self.total_pieces += pieces
        self.total_lines  += lines
        self.max_combo     = max(self.max_combo, combo)
        self.save()


class GameState:
    TIMED_SECONDS = 60

    def __init__(self, mode="classic", challenge=False):
        self.mode      = mode
        self.challenge = challenge
        self.grid      = Grid()
        self.score     = 0
        self.level     = 1
        self.combo     = 0
        self.max_combo = 0
        self.pieces_placed = 0
        self.total_lines   = 0
        self.game_over = False
        self.paused    = False

        self._undo_snap    = None
        self._undo_queue   = None
        self._undo_score   = 0
        self.undo_available = False

        self.time_left = self.TIMED_SECONDS * 1000

        self.queue = [Shape(), Shape(), Shape()]

        if challenge:
            self._fill_challenge()

    def _fill_challenge(self):
        for r in range(GRID_ROWS):
            for c in range(GRID_COLS):
                if random.random() < 0.35:
                    col_pair = random.choice(SHAPE_COLORS)
                    self.grid.cells[r][c] = col_pair

    def _refill_queue(self):
        if all(s is None for s in self.queue):
            pool = SHAPES if self.level < 5 else [s for s in SHAPES if len(s) > 1]
            self.queue = [Shape(list(map(list, random.choice(pool)))) for _ in range(3)]

    def _calc_score(self, lines, combo):
        base = lines * (10 + (self.level - 1) * 2)
        combo_bonus = combo * 15 if combo > 1 else 0
        return base + combo_bonus

    def _check_level(self):
        thresholds = [0, 100, 250, 450, 700, 1000, 1400, 1900, 2500, 3200]
        for i, t in enumerate(reversed(thresholds)):
            if self.score >= t:
                self.level = len(thresholds) - i
                break

    def save_undo(self):
        self._undo_snap  = self.grid.snapshot()
        self._undo_queue = [s.clone() if s else None for s in self.queue]
        self._undo_score = self.score
        self.undo_available = True

    def undo(self):
        if not self.undo_available:
            return
        self.grid.restore(self._undo_snap)
        self.queue = self._undo_queue
        self.score = self._undo_score
        self.undo_available = False
        self.game_over = False

    def place_shape(self, shape, idx, row, col):
        self.save_undo()
        self.grid.place(shape, row, col)
        self.queue[idx] = None
        self.pieces_placed += 1

        lines, flash_cells, psrc = self.grid.clear_lines()
        self.total_lines += lines

        if lines > 0:
            self.combo += 1
            self.max_combo = max(self.max_combo, self.combo)
        else:
            self.combo = 0

        gained = self._calc_score(lines, self.combo)
        self.score += gained
        self._check_level()
        self._refill_queue()
        return lines, flash_cells, psrc, gained

    def check_game_over(self):
        active = [s for s in self.queue if s is not None]
        if not self.grid.any_shape_fits(active):
            self.game_over = True

    def update_timer(self, dt):
        if self.mode == "timed" and not self.paused:
            self.time_left -= dt
            if self.time_left <= 0:
                self.time_left = 0
                self.game_over = True


class Game:
    def __init__(self, screen):
        self.screen = screen
        self.clock  = pygame.time.Clock()

        self.font_big    = pygame.font.SysFont("segoeui", 38, bold=True)
        self.font_med    = pygame.font.SysFont("segoeui", 26)
        self.font_small  = pygame.font.SysFont("segoeui", 19)
        self.font_tiny   = pygame.font.SysFont("segoeui", 15)

        self.theme_name  = "Dark"
        self.stats       = Stats()

        self.screen_state = "menu"
        self.gs = None
        self.drag = DragManager()

        self.particles   = []
        self.float_texts = []
        self.flashes     = []

        self.shape_slots = []
        self._rebuild_slots()
        self._build_menu_buttons()
        self._build_settings_buttons()

    @property
    def T(self):
        return THEMES[self.theme_name]

    def _rebuild_slots(self):
        slot_y = GRID_Y + GRID_ROWS * CELL + 35
        slot_w = SCREEN_W // 3
        self.shape_slots = [pygame.Rect(i * slot_w + slot_w // 2 - 60,
                                        slot_y, 120, 120) for i in range(3)]
        self.slot_y = slot_y

    def _build_menu_buttons(self):
        cx = SCREEN_W // 2
        self.btn_classic   = Button((cx - 110, 260, 220, 50), "Classic",     self.font_med)
        self.btn_timed     = Button((cx - 110, 325, 220, 50), "Timed (60s)", self.font_med)
        self.btn_challenge = Button((cx - 110, 390, 220, 50), "Challenge",   self.font_med)
        self.btn_stats     = Button((cx - 110, 455, 220, 50), "Statistics",  self.font_med)
        self.btn_settings  = Button((cx - 110, 520, 220, 50), "Settings",    self.font_med)
        self.btn_quit      = Button((cx - 110, 585, 220, 50), "Quit",        self.font_med)
        self.menu_buttons  = [self.btn_classic, self.btn_timed, self.btn_challenge,
                               self.btn_stats, self.btn_settings, self.btn_quit]

    def _build_settings_buttons(self):
        cx = SCREEN_W // 2
        self.btn_theme_dark  = Button((cx - 110, 250, 220, 46), "Dark",  self.font_med)
        self.btn_theme_light = Button((cx - 110, 310, 220, 46), "Light", self.font_med)
        self.btn_theme_neon  = Button((cx - 110, 370, 220, 46), "Neon",  self.font_med)
        self.btn_back        = Button((cx - 110, 450, 220, 46), "Back",  self.font_med)
        self.settings_buttons = [self.btn_theme_dark, self.btn_theme_light,
                                  self.btn_theme_neon, self.btn_back]

    def run(self):
        while True:
            dt = self.clock.tick(FPS)
            self._handle_events()
            self._update(dt)
            self._draw()

    def _handle_events(self):
        mx, my = pygame.mouse.get_pos()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self._save_and_quit()
            elif self.screen_state == "menu":
                self._handle_menu(event, mx, my)
            elif self.screen_state == "playing":
                self._handle_playing(event, mx, my)
            elif self.screen_state == "paused":
                self._handle_paused(event, mx, my)
            elif self.screen_state == "stats":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    self.screen_state = "menu"
                elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    self.screen_state = "menu"
            elif self.screen_state == "settings":
                self._handle_settings(event, mx, my)
            elif self.screen_state == "gameover":
                self._handle_gameover(event, mx, my)

    def _update(self, dt):
        self.particles   = [p for p in self.particles   if p.alive]
        self.float_texts = [f for f in self.float_texts if f.alive]
        self.flashes     = [f for f in self.flashes     if f.alive]
        for p in self.particles:   p.update()
        for f in self.float_texts: f.update()
        for f in self.flashes:     f.update()

        if self.screen_state == "playing" and self.gs:
            self.gs.update_timer(dt)
            if self.gs.game_over:
                self._on_game_over()

    def _handle_menu(self, event, mx, my):
        if event.type != pygame.MOUSEBUTTONDOWN:
            return
        if self.btn_classic.is_hovered((mx, my)):
            self._start_game("classic", False)
        elif self.btn_timed.is_hovered((mx, my)):
            self._start_game("timed", False)
        elif self.btn_challenge.is_hovered((mx, my)):
            self._start_game("classic", True)
        elif self.btn_stats.is_hovered((mx, my)):
            self.screen_state = "stats"
        elif self.btn_settings.is_hovered((mx, my)):
            self.screen_state = "settings"
        elif self.btn_quit.is_hovered((mx, my)):
            self._save_and_quit()

    def _handle_settings(self, event, mx, my):
        if event.type != pygame.MOUSEBUTTONDOWN:
            return
        if self.btn_theme_dark.is_hovered((mx, my)):
            self.theme_name = "Dark"
        elif self.btn_theme_light.is_hovered((mx, my)):
            self.theme_name = "Light"
        elif self.btn_theme_neon.is_hovered((mx, my)):
            self.theme_name = "Neon"
        elif self.btn_back.is_hovered((mx, my)):
            self.screen_state = "menu"

    def _handle_playing(self, event, mx, my):
        gs = self.gs
        if gs.paused:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                gs.paused = True
                self.screen_state = "paused"
            elif event.key == pygame.K_u:
                gs.undo()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            self._try_start_drag(mx, my)
        elif event.type == pygame.MOUSEMOTION:
            self.drag.update(mx, my)
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self._try_drop(mx, my)

    def _handle_paused(self, event, mx, my):
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            self.gs.paused = False
            self.screen_state = "playing"
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if self._pause_resume_rect().collidepoint(mx, my):
                self.gs.paused = False
                self.screen_state = "playing"
            elif self._pause_menu_rect().collidepoint(mx, my):
                self.screen_state = "menu"

    def _handle_gameover(self, event, mx, my):
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self._go_restart_rect().collidepoint(mx, my):
                self._start_game(self.gs.mode, self.gs.challenge)
            elif self._go_menu_rect().collidepoint(mx, my):
                self.screen_state = "menu"

    def _start_game(self, mode, challenge):
        self.gs = GameState(mode, challenge)
        self.drag = DragManager()
        self.particles.clear()
        self.float_texts.clear()
        self.flashes.clear()
        self.screen_state = "playing"

    def _try_start_drag(self, mx, my):
        gs = self.gs
        preview_cell = 36
        slot_w = SCREEN_W // 3
        for i, shape in enumerate(gs.queue):
            if shape is None:
                continue
            if self.shape_slots[i].collidepoint(mx, my):
                cx = i * slot_w + slot_w // 2
                px = cx - shape.cols * preview_cell // 2
                py = self.slot_y + (120 - shape.rows * preview_cell) // 2
                self.drag.start_drag(shape, i, mx, my, px, py)
                break

    def _try_drop(self, mx, my):
        if self.drag.dragging is None:
            return
        gs = self.gs
        shape = self.drag.dragging
        row, col = self.drag.get_grid_pos()

        if gs.grid.can_place(shape, row, col):
            lines, flash_cells, psrc, gained = gs.place_shape(
                shape, self.drag.drag_index, row, col)
            if lines > 0:
                self.flashes.append(ClearFlash(flash_cells))
                for px, py, color in psrc:
                    for _ in range(8):
                        self.particles.append(Particle(px, py, color))
                cx = GRID_X + GRID_COLS * CELL // 2
                cy = GRID_Y + GRID_ROWS * CELL // 2
                label = f"+{gained}"
                if gs.combo > 1:
                    label += f"  x{gs.combo} COMBO!"
                self.float_texts.append(
                    FloatingText(label, cx, cy, THEMES[self.theme_name]["SCORE"]))
            gs.check_game_over()
            if gs.game_over:
                self._on_game_over()
        self.drag.stop_drag()

    def _on_game_over(self):
        gs = self.gs
        self.stats.update(gs.score, gs.total_lines, gs.pieces_placed,
                          gs.max_combo, timed=(gs.mode == "timed"))
        self.screen_state = "gameover"

    def _save_and_quit(self):
        self.stats.save()
        pygame.quit()
        sys.exit()

    def _draw(self):
        T = self.T
        self.screen.fill(T["BG"])
        if self.screen_state == "menu":
            self._draw_menu()
        elif self.screen_state in ("playing", "paused"):
            self._draw_game()
            if self.screen_state == "paused":
                self._draw_pause_overlay()
        elif self.screen_state == "stats":
            self._draw_stats()
        elif self.screen_state == "settings":
            self._draw_settings()
        elif self.screen_state == "gameover":
            self._draw_game()
            self._draw_gameover_overlay()
        pygame.display.flip()

    def _draw_menu(self):
        T = self.T
        mx, my = pygame.mouse.get_pos()
        title = self.font_big.render("BLOCK BLAST", True, T["SCORE"])
        sub   = self.font_small.render("Choose a mode to play", True, T["TEXT"])
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 140))
        self.screen.blit(sub,   (SCREEN_W // 2 - sub.get_width()   // 2, 195))
        best = self.font_small.render(
            f"Best Classic: {self.stats.best_score}   Best Timed: {self.stats.best_timed}",
            True, T["TEXT"])
        self.screen.blit(best, (SCREEN_W // 2 - best.get_width() // 2, 222))
        for btn in self.menu_buttons:
            btn.draw(self.screen, T, btn.is_hovered((mx, my)))

    def _draw_game(self):
        T = self.T
        gs = self.gs
        hl_rows, hl_cols = [], []
        if self.drag.dragging:
            r, c = self.drag.get_grid_pos()
            if gs.grid.can_place(self.drag.dragging, r, c):
                hl_rows, hl_cols = gs.grid.get_completing_lines(
                    self.drag.dragging, r, c)
        gs.grid.draw(self.screen, T, hl_rows, hl_cols)
        self._draw_flashes()
        self._draw_particles()
        self._draw_ghost()
        self._draw_hud()
        self._draw_queue()
        self._draw_float_texts()
        if self.drag.dragging:
            px, py = self.drag.get_draw_pos()
            self.drag.dragging.draw(self.screen, int(px), int(py),
                                    CELL, scale=DragManager.DRAG_SCALE)

    def _draw_hud(self):
        T  = self.T
        gs = self.gs
        mx, my = pygame.mouse.get_pos()
        title = self.font_big.render("BLOCK BLAST", True, T["SCORE"])
        self.screen.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 10))
        best = self.stats.best_timed if gs.mode == "timed" else self.stats.best_score
        score_txt = self.font_med.render(f"Score: {gs.score}   Best: {best}", True, T["TEXT"])
        self.screen.blit(score_txt, (SCREEN_W // 2 - score_txt.get_width() // 2, 55))
        lvl_txt = self.font_small.render(
            f"Level {gs.level}   Combo x{gs.combo}", True, T["TEXT"])
        self.screen.blit(lvl_txt, (SCREEN_W // 2 - lvl_txt.get_width() // 2, 83))
        if gs.mode == "timed":
            secs = math.ceil(gs.time_left / 1000)
            color = (255, 80, 80) if secs <= 10 else T["SCORE"]
            timer_txt = self.font_med.render(f"Time: {secs}s", True, color)
            self.screen.blit(timer_txt, (SCREEN_W - timer_txt.get_width() - 12, 10))
        pause_r = pygame.Rect(10, 10, 80, 34)
        undo_r  = pygame.Rect(10, 52, 80, 34)
        ph = pause_r.collidepoint(mx, my)
        uh = undo_r.collidepoint(mx, my)
        pygame.draw.rect(self.screen, T["BUTTON_HOV"] if ph else T["BUTTON"], pause_r, border_radius=8)
        pygame.draw.rect(self.screen, T["BUTTON_HOV"] if uh else T["BUTTON"], undo_r,  border_radius=8)
        pt = self.font_small.render("Pause",    True, (255,255,255))
        ut = self.font_small.render("Undo [U]", True,
                                    (255,255,255) if gs.undo_available else (130,130,130))
        self.screen.blit(pt, (pause_r.centerx - pt.get_width()//2, pause_r.centery - pt.get_height()//2))
        self.screen.blit(ut, (undo_r.centerx  - ut.get_width()//2, undo_r.centery  - ut.get_height()//2))

    def _draw_ghost(self):
        if self.drag.dragging is None:
            return
        shape = self.drag.dragging
        row, col = self.drag.get_grid_pos()
        can = self.gs.grid.can_place(shape, row, col)
        ghost_color = (80, 200, 80, 120) if can else (200, 60, 60, 120)
        for dr, dc in shape.cells:
            r, c = row + dr, col + dc
            if 0 <= r < GRID_ROWS and 0 <= c < GRID_COLS:
                rect = pygame.Rect(GRID_X + c * CELL, GRID_Y + r * CELL, CELL - 1, CELL - 1)
                s = pygame.Surface((CELL - 1, CELL - 1), pygame.SRCALPHA)
                s.fill(ghost_color)
                self.screen.blit(s, rect.topleft)

    def _draw_queue(self):
        T  = self.T
        gs = self.gs
        preview_cell = 36
        slot_w = SCREEN_W // 3
        lbl = self.font_small.render("Next pieces", True, T["TEXT"])
        self.screen.blit(lbl, (SCREEN_W//2 - lbl.get_width()//2, self.slot_y - 22))
        for i, shape in enumerate(gs.queue):
            cx = i * slot_w + slot_w // 2
            r = self.shape_slots[i]
            pygame.draw.rect(self.screen, T["GRID_BG"], r, border_radius=10)
            pygame.draw.rect(self.screen, T["GRID_LINE"], r, 1, border_radius=10)
            if shape is None or (self.drag.dragging is not None and self.drag.drag_index == i):
                continue
            px = cx - shape.cols * preview_cell // 2
            py = self.slot_y + (120 - shape.rows * preview_cell) // 2
            shape.draw(self.screen, px, py, preview_cell)

    def _draw_flashes(self):
        for fl in self.flashes:
            a = fl.alpha()
            for r, c in fl.cells:
                rect = pygame.Rect(GRID_X + c * CELL, GRID_Y + r * CELL, CELL - 1, CELL - 1)
                s = pygame.Surface((CELL - 1, CELL - 1), pygame.SRCALPHA)
                s.fill((255, 255, 255, a))
                self.screen.blit(s, rect.topleft)

    def _draw_particles(self):
        for p in self.particles:
            s = pygame.Surface((p.size, p.size), pygame.SRCALPHA)
            s.fill((*p.color, p.alpha))
            self.screen.blit(s, (int(p.x), int(p.y)))

    def _draw_float_texts(self):
        for ft in self.float_texts:
            surf = self.font_med.render(ft.text, True, ft.color)
            surf.set_alpha(ft.alpha)
            self.screen.blit(surf, (int(ft.x) - surf.get_width() // 2, int(ft.y)))

    def _draw_pause_overlay(self):
        T  = self.T
        mx, my = pygame.mouse.get_pos()
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 150))
        self.screen.blit(ov, (0, 0))
        txt = self.font_big.render("PAUSED", True, T["SCORE"])
        self.screen.blit(txt, (SCREEN_W//2 - txt.get_width()//2, 270))
        rr = self._pause_resume_rect()
        mr = self._pause_menu_rect()
        pygame.draw.rect(self.screen, T["BUTTON_HOV"] if rr.collidepoint(mx,my) else T["BUTTON"], rr, border_radius=10)
        pygame.draw.rect(self.screen, T["BUTTON_HOV"] if mr.collidepoint(mx,my) else T["BUTTON"], mr, border_radius=10)
        rt = self.font_med.render("Resume",    True, (255,255,255))
        mt = self.font_med.render("Main Menu", True, (255,255,255))
        self.screen.blit(rt, (rr.centerx - rt.get_width()//2, rr.centery - rt.get_height()//2))
        self.screen.blit(mt, (mr.centerx - mt.get_width()//2, mr.centery - mt.get_height()//2))
        hint = self.font_tiny.render("Press ESC to resume", True, T["TEXT"])
        self.screen.blit(hint, (SCREEN_W//2 - hint.get_width()//2, 430))

    def _pause_resume_rect(self): return pygame.Rect(SCREEN_W//2 - 100, 340, 200, 46)
    def _pause_menu_rect(self):   return pygame.Rect(SCREEN_W//2 - 100, 400, 200, 46)

    def _draw_gameover_overlay(self):
        T  = self.T
        gs = self.gs
        mx, my = pygame.mouse.get_pos()
        ov = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        ov.fill((0, 0, 0, 175))
        self.screen.blit(ov, (0, 0))
        go = self.font_big.render("GAME OVER", True, (255, 80, 80))
        self.screen.blit(go, (SCREEN_W//2 - go.get_width()//2, 220))
        lines = [
            f"Score: {gs.score}",
            f"Level: {gs.level}",
            f"Pieces placed: {gs.pieces_placed}",
            f"Lines cleared: {gs.total_lines}",
            f"Best combo: x{gs.max_combo}",
        ]
        for i, line in enumerate(lines):
            s = self.font_small.render(line, True, T["TEXT"])
            self.screen.blit(s, (SCREEN_W//2 - s.get_width()//2, 280 + i * 26))
        rr = self._go_restart_rect()
        mr = self._go_menu_rect()
        for r, label in ((rr, "Play Again"), (mr, "Main Menu")):
            color = T["BUTTON_HOV"] if r.collidepoint(mx, my) else T["BUTTON"]
            pygame.draw.rect(self.screen, color, r, border_radius=10)
            t = self.font_med.render(label, True, (255,255,255))
            self.screen.blit(t, (r.centerx - t.get_width()//2, r.centery - t.get_height()//2))

    def _go_restart_rect(self): return pygame.Rect(SCREEN_W//2 - 110, 440, 200, 48)
    def _go_menu_rect(self):    return pygame.Rect(SCREEN_W//2 - 110, 502, 200, 48)

    def _draw_stats(self):
        T  = self.T
        mx, my = pygame.mouse.get_pos()
        st = self.stats
        title = self.font_big.render("STATISTICS", True, T["SCORE"])
        self.screen.blit(title, (SCREEN_W//2 - title.get_width()//2, 120))
        rows = [
            ("Best Classic Score", str(st.best_score)),
            ("Best Timed Score",   str(st.best_timed)),
            ("Total Pieces",       str(st.total_pieces)),
            ("Total Lines Cleared",str(st.total_lines)),
            ("Best Combo",         f"x{st.max_combo}"),
        ]
        for i, (k, v) in enumerate(rows):
            ks = self.font_med.render(k + ":", True, T["TEXT"])
            vs = self.font_med.render(v, True, T["SCORE"])
            y = 200 + i * 50
            self.screen.blit(ks, (SCREEN_W//2 - 180, y))
            self.screen.blit(vs, (SCREEN_W//2 + 80,  y))
        back = pygame.Rect(SCREEN_W//2 - 90, 500, 180, 46)
        pygame.draw.rect(self.screen,
                         T["BUTTON_HOV"] if back.collidepoint(mx,my) else T["BUTTON"],
                         back, border_radius=10)
        bt = self.font_med.render("Back", True, (255,255,255))
        self.screen.blit(bt, (back.centerx - bt.get_width()//2,
                              back.centery - bt.get_height()//2))

    def _draw_settings(self):
        T  = self.T
        mx, my = pygame.mouse.get_pos()
        title = self.font_big.render("SETTINGS", True, T["SCORE"])
        self.screen.blit(title, (SCREEN_W//2 - title.get_width()//2, 150))
        lbl = self.font_med.render("Color Theme:", True, T["TEXT"])
        self.screen.blit(lbl, (SCREEN_W//2 - lbl.get_width()//2, 205))
        for btn in self.settings_buttons:
            hov = btn.is_hovered((mx, my))
            if btn.text == self.theme_name:
                pygame.draw.rect(self.screen, T["SCORE"],
                                 btn.rect.inflate(4, 4), border_radius=12)
            btn.draw(self.screen, T, hov)


def main():
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
    pygame.display.set_caption("Block Blast")
    game = Game(screen)
    game.run()


if __name__ == "__main__":
    main()
