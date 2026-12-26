"""
Snake Game (Python / Tkinter)
-----------------------------
A clean, single-file classic Snake game built with Python's standard library
(tkinter). No external packages are required.

Controls:
    - Move: Arrow Keys or W / A / S / D
    - Start / Restart: Enter or Space
    - Pause / Resume: P
    - Quit: Esc
"""

from collections import deque
import random
import tkinter as tk


# Game Configuration
CELL_SIZE = 24
GRID_WIDTH = 25
GRID_HEIGHT = 20
BOARD_WIDTH = CELL_SIZE * GRID_WIDTH
BOARD_HEIGHT = CELL_SIZE * GRID_HEIGHT

INITIAL_SPEED_MS = 130
MIN_SPEED_MS = 60
SPEED_STEP_MS = 4

# Color Palette (Modern Dark Theme)
BG_COLOR = "#111827"
HEADER_BG = "#0f172a"
GRID_LINE_COLOR = "#1f2937"
SNAKE_HEAD_COLOR = "#10b981"
SNAKE_BODY_COLOR = "#34d399"
SNAKE_OUTLINE_COLOR = "#064e3b"
FOOD_COLOR = "#f43f5e"
FOOD_HIGHLIGHT_COLOR = "#fda4af"
TEXT_COLOR = "#f9fafb"
MUTED_TEXT_COLOR = "#9ca3af"
ACCENT_COLOR = "#38bdf8"
OVERLAY_BG = "#0f172a"

DIRECTIONS = {
    "Up": (0, -1),
    "Down": (0, 1),
    "Left": (-1, 0),
    "Right": (1, 0),
}

OPPOSITE_DIRECTIONS = {
    "Up": "Down",
    "Down": "Up",
    "Left": "Right",
    "Right": "Left",
}

KEY_TO_DIRECTION = {
    "Up": "Up",
    "Down": "Down",
    "Left": "Left",
    "Right": "Right",
    "w": "Up",
    "W": "Up",
    "s": "Down",
    "S": "Down",
    "a": "Left",
    "A": "Left",
    "d": "Right",
    "D": "Right",
}


class SnakeGame:
    """Main controller and renderer for the Tkinter Snake game."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Snake Game")
        self.root.resizable(False, False)
        self.root.configure(bg=HEADER_BG)

        # Game state
        self.state = "READY"  # READY | PLAYING | PAUSED | GAME_OVER
        self.score = 0
        self.high_score = 0
        self.speed_ms = INITIAL_SPEED_MS
        self.direction = "Right"
        self.direction_queue: deque[str] = deque()
        self.snake: deque[tuple[int, int]] = deque()
        self.food: tuple[int, int] = (0, 0)
        self.after_id: str | None = None

        self._build_ui()
        self._bind_events()
        self._init_board_state()
        self._render()

    def _build_ui(self) -> None:
        """Create header scoreboard and main game canvas."""
        header = tk.Frame(self.root, bg=HEADER_BG, padx=16, pady=10)
        header.pack(fill=tk.X)

        self.score_label = tk.Label(
            header,
            text="Score: 0",
            font=("Segoe UI", 13, "bold"),
            fg=TEXT_COLOR,
            bg=HEADER_BG,
        )
        self.score_label.pack(side=tk.LEFT)

        self.status_label = tk.Label(
            header,
            text="Press Enter / Space to Play",
            font=("Segoe UI", 10),
            fg=MUTED_TEXT_COLOR,
            bg=HEADER_BG,
        )
        self.status_label.pack(side=tk.LEFT, expand=True)

        self.high_score_label = tk.Label(
            header,
            text="Best: 0",
            font=("Segoe UI", 13, "bold"),
            fg=ACCENT_COLOR,
            bg=HEADER_BG,
        )
        self.high_score_label.pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(
            self.root,
            width=BOARD_WIDTH,
            height=BOARD_HEIGHT,
            bg=BG_COLOR,
            highlightthickness=1,
            highlightbackground=GRID_LINE_COLOR,
        )
        self.canvas.pack(padx=12, pady=(0, 12))

    def _bind_events(self) -> None:
        """Bind keyboard controls to the root window."""
        self.root.bind("<KeyPress>", self._on_key_press)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    def _init_board_state(self) -> None:
        """Reset snake position, score, speed, and food placement."""
        start_x = GRID_WIDTH // 2
        start_y = GRID_HEIGHT // 2
        self.snake = deque(
            [
                (start_x, start_y),
                (start_x - 1, start_y),
                (start_x - 2, start_y),
            ]
        )
        self.direction = "Right"
        self.direction_queue.clear()
        self.score = 0
        self.speed_ms = INITIAL_SPEED_MS
        self.food = self._spawn_food()
        self._update_hud()

    def _spawn_food(self) -> tuple[int, int]:
        """Place food on a random empty cell."""
        occupied = set(self.snake)
        empty_cells = [
            (x, y)
            for x in range(GRID_WIDTH)
            for y in range(GRID_HEIGHT)
            if (x, y) not in occupied
        ]
        if not empty_cells:
            return (-1, -1)
        return random.choice(empty_cells)

    def _on_key_press(self, event: tk.Event) -> None:
        """Handle directional and state-control key presses."""
        key = event.keysym

        if key == "Escape":
            self._on_close()
            return

        if key in ("Return", "space"):
            if self.state in ("READY", "GAME_OVER"):
                self.start_game()
            elif self.state == "PAUSED":
                self.toggle_pause()
            return

        if key in ("p", "P"):
            if self.state in ("PLAYING", "PAUSED"):
                self.toggle_pause()
            return

        if key in ("r", "R") and self.state in ("PLAYING", "PAUSED", "GAME_OVER"):
            self.start_game()
            return

        if key in KEY_TO_DIRECTION and self.state == "PLAYING":
            new_dir = KEY_TO_DIRECTION[key]
            reference_dir = (
                self.direction_queue[-1] if self.direction_queue else self.direction
            )
            if (
                new_dir != reference_dir
                and new_dir != OPPOSITE_DIRECTIONS[reference_dir]
                and len(self.direction_queue) < 2
            ):
                self.direction_queue.append(new_dir)

    def start_game(self) -> None:
        """Start or restart the game loop."""
        self._cancel_loop()
        self._init_board_state()
        self.state = "PLAYING"
        self._update_hud()
        self._render()
        self._schedule_next_tick()

    def toggle_pause(self) -> None:
        """Pause or resume active gameplay."""
        if self.state == "PLAYING":
            self.state = "PAUSED"
            self._cancel_loop()
        elif self.state == "PAUSED":
            self.state = "PLAYING"
            self._schedule_next_tick()
        self._update_hud()
        self._render()

    def _schedule_next_tick(self) -> None:
        """Schedule the next movement step."""
        self._cancel_loop()
        self.after_id = self.root.after(self.speed_ms, self._game_tick)

    def _cancel_loop(self) -> None:
        """Cancel any pending game-loop callback."""
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def _game_tick(self) -> None:
        """Advance game state by one frame."""
        if self.state != "PLAYING":
            return

        if self.direction_queue:
            self.direction = self.direction_queue.popleft()

        dx, dy = DIRECTIONS[self.direction]
        head_x, head_y = self.snake[0]
        new_head = (head_x + dx, head_y + dy)

        # Check wall collision
        if not (0 <= new_head[0] < GRID_WIDTH and 0 <= new_head[1] < GRID_HEIGHT):
            self._game_over()
            return

        # Moving into the current tail cell is safe when not growing
        growing = new_head == self.food
        body_to_check = set(self.snake) if growing else set(list(self.snake)[:-1])
        if new_head in body_to_check:
            self._game_over()
            return

        self.snake.appendleft(new_head)

        if growing:
            self.score += 10
            if self.score > self.high_score:
                self.high_score = self.score
            self.speed_ms = max(
                MIN_SPEED_MS,
                INITIAL_SPEED_MS - (self.score // 30) * SPEED_STEP_MS,
            )
            self.food = self._spawn_food()
            if self.food == (-1, -1):
                self._game_over(won=True)
                return
            self._update_hud()
        else:
            self.snake.pop()

        self._render()
        self._schedule_next_tick()

    def _game_over(self, won: bool = False) -> None:
        """Transition into Game Over (or Victory) state."""
        self._cancel_loop()
        self.state = "GAME_OVER"
        self.won = won
        self._update_hud()
        self._render()

    def _update_hud(self) -> None:
        """Refresh scoreboard labels."""
        self.score_label.config(text=f"Score: {self.score}")
        self.high_score_label.config(text=f"Best: {self.high_score}")

        if self.state == "READY":
            self.status_label.config(text="Press Enter / Space to Play")
        elif self.state == "PLAYING":
            self.status_label.config(text="Arrows/WASD: Move  |  P: Pause  |  R: Restart")
        elif self.state == "PAUSED":
            self.status_label.config(text="Paused  |  Press P or Space to Resume")
        else:
            self.status_label.config(text="Game Over  |  Press Enter / Space to Replay")

    def _draw_grid(self) -> None:
        """Draw subtle grid lines across the playfield."""
        for x in range(0, BOARD_WIDTH, CELL_SIZE):
            self.canvas.create_line(
                x, 0, x, BOARD_HEIGHT, fill=GRID_LINE_COLOR, width=1
            )
        for y in range(0, BOARD_HEIGHT, CELL_SIZE):
            self.canvas.create_line(
                0, y, BOARD_WIDTH, y, fill=GRID_LINE_COLOR, width=1
            )

    def _draw_food(self) -> None:
        """Draw the food pellet with a small highlight."""
        fx, fy = self.food
        if fx < 0 or fy < 0:
            return
        pad = 3
        x1 = fx * CELL_SIZE + pad
        y1 = fy * CELL_SIZE + pad
        x2 = (fx + 1) * CELL_SIZE - pad
        y2 = (fy + 1) * CELL_SIZE - pad
        self.canvas.create_oval(x1, y1, x2, y2, fill=FOOD_COLOR, outline="")
        self.canvas.create_oval(
            x1 + 4,
            y1 + 3,
            x1 + 8,
            y1 + 7,
            fill=FOOD_HIGHLIGHT_COLOR,
            outline="",
        )

    def _draw_snake(self) -> None:
        """Draw snake segments with a distinct head and eyes."""
        for idx, (sx, sy) in enumerate(self.snake):
            pad = 1 if idx == 0 else 2
            x1 = sx * CELL_SIZE + pad
            y1 = sy * CELL_SIZE + pad
            x2 = (sx + 1) * CELL_SIZE - pad
            y2 = (sy + 1) * CELL_SIZE - pad
            fill = SNAKE_HEAD_COLOR if idx == 0 else SNAKE_BODY_COLOR
            self.canvas.create_rectangle(
                x1, y1, x2, y2, fill=fill, outline=SNAKE_OUTLINE_COLOR, width=1
            )

            if idx == 0:
                self._draw_eyes(x1, y1, x2, y2)

    def _draw_eyes(self, x1: int, y1: int, x2: int, y2: int) -> None:
        """Draw small directional eyes on the snake's head."""
        eye_size = 3
        cx = (x1 + x2) // 2
        cy = (y1 + y2) // 2
        offset = 5

        if self.direction == "Right":
            eyes = [(x2 - 6, cy - offset), (x2 - 6, cy + offset)]
        elif self.direction == "Left":
            eyes = [(x1 + 6, cy - offset), (x1 + 6, cy + offset)]
        elif self.direction == "Up":
            eyes = [(cx - offset, y1 + 6), (cx + offset, y1 + 6)]
        else:  # Down
            eyes = [(cx - offset, y2 - 6), (cx + offset, y2 - 6)]

        for ex, ey in eyes:
            self.canvas.create_oval(
                ex - eye_size // 2,
                ey - eye_size // 2,
                ex + eye_size // 2 + 1,
                ey + eye_size // 2 + 1,
                fill="#0b1220",
                outline="",
            )

    def _draw_overlay(self, title: str, subtitle: str, title_color: str = TEXT_COLOR) -> None:
        """Draw a centered message panel over the board."""
        cx = BOARD_WIDTH // 2
        cy = BOARD_HEIGHT // 2
        panel_w = 340
        panel_h = 130

        self.canvas.create_rectangle(
            cx - panel_w // 2,
            cy - panel_h // 2,
            cx + panel_w // 2,
            cy + panel_h // 2,
            fill=OVERLAY_BG,
            outline=ACCENT_COLOR,
            width=2,
        )
        self.canvas.create_text(
            cx,
            cy - 22,
            text=title,
            fill=title_color,
            font=("Segoe UI", 22, "bold"),
        )
        self.canvas.create_text(
            cx,
            cy + 20,
            text=subtitle,
            fill=MUTED_TEXT_COLOR,
            font=("Segoe UI", 11),
            justify=tk.CENTER,
        )

    def _render(self) -> None:
        """Redraw the entire game board."""
        self.canvas.delete("all")
        self._draw_grid()
        self._draw_food()
        self._draw_snake()

        if self.state == "READY":
            self._draw_overlay(
                "SNAKE GAME",
                "Use Arrow Keys or WASD to move\nPress Enter or Space to start",
                title_color=SNAKE_HEAD_COLOR,
            )
        elif self.state == "PAUSED":
            self._draw_overlay(
                "PAUSED",
                "Press P or Space to resume\nPress R to restart",
                title_color=ACCENT_COLOR,
            )
        elif self.state == "GAME_OVER":
            won = getattr(self, "won", False)
            title = "YOU WIN!" if won else "GAME OVER"
            color = SNAKE_HEAD_COLOR if won else FOOD_COLOR
            self._draw_overlay(
                title,
                f"Final Score: {self.score}  |  Best: {self.high_score}\nPress Enter or Space to play again",
                title_color=color,
            )

    def _on_close(self) -> None:
        """Cleanly cancel timers and close the window."""
        self._cancel_loop()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    SnakeGame(root)
    root.mainloop()


if __name__ == "__main__":
    main()
