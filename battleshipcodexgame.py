import math
import random
import tkinter as tk


GRID_SIZE = 10
CELL_SIZE = 42
MARGIN = 24
BOARD_GAP = 56
AI_THINK_MS = 700
FIREWORK_DURATION_FRAMES = 180

WATER_COLOR = "#7cc5ff"
GRID_COLOR = "#2a4b6a"
HIT_COLOR = "#e74c3c"
MISS_COLOR = "#ecf0f1"
BG_COLOR = "#0b1d2d"
TEXT_COLOR = "#f5f7fa"
HOVER_COLOR = "#ffe97f"
INVALID_COLOR = "#ff8a8a"

SHIPS = [
    ("Carrier", 5),
    ("Battleship", 4),
    ("Cruiser", 3),
    ("Submarine", 3),
    ("Destroyer", 2),
]

EMPTY = 0
SHIP = 1
HIT = 2
MISS = 3


class Board:
    def __init__(self):
        self.grid = [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        self.ships = []
        self.ship_lookup = {}

    def clear(self):
        self.grid = [[EMPTY for _ in range(GRID_SIZE)] for _ in range(GRID_SIZE)]
        self.ships = []
        self.ship_lookup = {}

    def in_bounds(self, row, col):
        return 0 <= row < GRID_SIZE and 0 <= col < GRID_SIZE

    def can_place_coords(self, coords, ignore_coords=None):
        ignore = set(ignore_coords or [])
        coords_set = set(coords)
        for r, c in coords:
            if not self.in_bounds(r, c):
                return False
            if self.grid[r][c] != EMPTY and (r, c) not in ignore:
                return False

            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if not self.in_bounds(nr, nc):
                        continue
                    if (nr, nc) in coords_set or (nr, nc) in ignore:
                        continue
                    if self.grid[nr][nc] == SHIP:
                        return False
        return True

    def can_place_ship(self, row, col, length, horizontal):
        coords = []
        for i in range(length):
            r = row + (0 if horizontal else i)
            c = col + (i if horizontal else 0)
            coords.append((r, c))
        return self.can_place_coords(coords)

    def place_ship(self, row, col, name, length, horizontal):
        coords = []
        for i in range(length):
            r = row + (0 if horizontal else i)
            c = col + (i if horizontal else 0)
            self.grid[r][c] = SHIP
            self.ship_lookup[(r, c)] = length
            coords.append((r, c))
        self.ships.append(
            {
                "name": name,
                "length": length,
                "coords": coords,
                "hits": set(),
            }
        )

    def randomize_ships(self):
        self.clear()
        for name, length in SHIPS:
            placed = False
            while not placed:
                horizontal = random.choice([True, False])
                row = random.randint(0, GRID_SIZE - 1)
                col = random.randint(0, GRID_SIZE - 1)
                if self.can_place_ship(row, col, length, horizontal):
                    self.place_ship(row, col, name, length, horizontal)
                    placed = True

    def receive_attack(self, row, col):
        cell = self.grid[row][col]
        if cell in (HIT, MISS):
            return "repeat", None, None
        if cell == SHIP:
            self.grid[row][col] = HIT
            sunk_name = None
            sunk_coords = None
            for ship in self.ships:
                if (row, col) in ship["coords"]:
                    ship["hits"].add((row, col))
                    if len(ship["hits"]) == len(ship["coords"]):
                        sunk_name = ship["name"]
                        sunk_coords = list(ship["coords"])
                    break
            return "hit", sunk_name, sunk_coords
        self.grid[row][col] = MISS
        return "miss", None, None

    def all_sunk(self):
        return all(len(ship["hits"]) == len(ship["coords"]) for ship in self.ships)

    def mark_adjacent_as_miss(self, ship_coords):
        ship_set = set(ship_coords)
        for r, c in ship_coords:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if not self.in_bounds(nr, nc):
                        continue
                    if (nr, nc) in ship_set:
                        continue
                    if self.grid[nr][nc] == EMPTY:
                        self.grid[nr][nc] = MISS

    def ship_segment_info(self, row, col):
        for ship in self.ships:
            coords = ship["coords"]
            if (row, col) not in coords:
                continue
            horizontal = len(coords) > 1 and coords[0][0] == coords[1][0]
            ordered = (
                sorted(coords, key=lambda item: item[1])
                if horizontal
                else sorted(coords, key=lambda item: item[0])
            )
            idx = ordered.index((row, col))
            return {
                "length": ship["length"],
                "horizontal": horizontal,
                "index": idx,
                "last_index": len(ordered) - 1,
            }
        return None

    def is_cell_in_sunk_ship(self, row, col):
        for ship in self.ships:
            if (row, col) in ship["coords"] and len(ship["hits"]) == len(ship["coords"]):
                return True
        return False

    def rotate_ship_at(self, row, col):
        target_ship = None
        for ship in self.ships:
            if (row, col) in ship["coords"]:
                target_ship = ship
                break
        if target_ship is None:
            return False

        old_coords = target_ship["coords"]
        length = target_ship["length"]
        if length <= 1:
            return False

        horizontal = len(old_coords) > 1 and old_coords[0][0] == old_coords[1][0]
        new_horizontal = not horizontal
        anchor_r, anchor_c = old_coords[0]
        new_coords = []
        for i in range(length):
            nr = anchor_r + (0 if new_horizontal else i)
            nc = anchor_c + (i if new_horizontal else 0)
            new_coords.append((nr, nc))
        if not self.can_place_coords(new_coords, ignore_coords=old_coords):
            return False

        for old_r, old_c in old_coords:
            self.grid[old_r][old_c] = EMPTY
            self.ship_lookup.pop((old_r, old_c), None)

        for new_r, new_c in new_coords:
            self.grid[new_r][new_c] = SHIP
            self.ship_lookup[(new_r, new_c)] = length
        target_ship["coords"] = new_coords
        return True


class BattleshipGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Battleship Codex Game")
        self.root.configure(bg=BG_COLOR)

        width = MARGIN * 2 + CELL_SIZE * GRID_SIZE * 2 + BOARD_GAP
        height = MARGIN * 2 + CELL_SIZE * GRID_SIZE + 120
        self.canvas = tk.Canvas(
            root, width=width, height=height, bg=BG_COLOR, highlightthickness=0
        )
        self.canvas.pack()

        self.player_board = Board()
        self.computer_board = Board()
        self.player_board.clear()
        self.computer_board.clear()

        self.phase = "menu"
        self.difficulty = None
        self.player_turn = False
        self.game_over = False
        self.hover_cell = None
        self.placement_horizontal = True
        self.placement_index = 0

        self.computer_targets = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)]
        random.shuffle(self.computer_targets)
        self.ai_target_queue = []
        self.ai_shots = set()
        self.ai_bombs_available = 0
        self.ai_forbidden = set()

        self.bombs_available = 0
        self.bomb_mode = False
        self.status_text = ""
        self.popup_text = ""
        self.popup_after_id = None
        self.animations = []
        self.fireworks = []
        self.firework_timer = 0
        self.frame_counter = 0
        self.last_result_text = ""
        self.any_shot_fired = False
        self.remaining_ships = []
        self.ship_palette_hitboxes = []
        self.drag_ship = None

        self.menu_frame = tk.Frame(
            root,
            bg="#0e2b46",
            highlightbackground="#8db6d8",
            highlightthickness=2,
            padx=14,
            pady=12,
        )
        self.menu_label = tk.Label(
            self.menu_frame,
            text="SELECT OPPONENT AI",
            bg="#0e2b46",
            fg=TEXT_COLOR,
            font=("Orbitron", 16, "bold"),
        )
        self.menu_label.pack(pady=(0, 10))
        self.easy_start_button = tk.Button(
            self.menu_frame,
            text="Start vs Easy AI",
            command=lambda: self.start_game("easy"),
            bg="#86d1ff",
            fg="#12293e",
            activebackground="#66c3ff",
            activeforeground="#12293e",
            relief=tk.FLAT,
            padx=16,
            pady=8,
            font=("Orbitron", 11, "bold"),
            width=20,
        )
        self.easy_start_button.pack(pady=(0, 8))
        self.hard_start_button = tk.Button(
            self.menu_frame,
            text="Start vs Hard AI",
            command=lambda: self.start_game("hard"),
            bg="#ffb07c",
            fg="#3a1e10",
            activebackground="#ff9b5d",
            activeforeground="#3a1e10",
            relief=tk.FLAT,
            padx=16,
            pady=8,
            font=("Orbitron", 11, "bold"),
            width=20,
        )
        self.hard_start_button.pack()

        self.button_bar = tk.Frame(root, bg=BG_COLOR)

        self.rotate_button = tk.Button(
            self.button_bar,
            text="Rotate: Horizontal",
            command=self.toggle_orientation,
            bg="#f0c34f",
            fg="#162537",
            activebackground="#d4a835",
            activeforeground="#162537",
            relief=tk.FLAT,
            padx=18,
            pady=10,
            font=("Orbitron", 13, "bold"),
        )
        self.rotate_button.pack(side=tk.LEFT, padx=6)

        self.randomize_button = tk.Button(
            self.button_bar,
            text="Randomize Fleet",
            command=self.randomize_player_fleet,
            bg="#6fb9ff",
            fg="#10253b",
            activebackground="#4ba7ff",
            activeforeground="#10253b",
            relief=tk.FLAT,
            padx=18,
            pady=10,
            font=("Orbitron", 13, "bold"),
        )
        self.randomize_button.pack(side=tk.LEFT, padx=6)

        self.bomb_button = tk.Button(
            self.button_bar,
            text="Use 2x2 Bomb (0)",
            command=self.toggle_bomb_mode,
            bg="#d2e2f3",
            fg="#162537",
            activebackground="#b7cee4",
            activeforeground="#162537",
            relief=tk.FLAT,
            padx=18,
            pady=10,
            font=("Orbitron", 13, "bold"),
            state=tk.DISABLED,
        )
        self.bomb_button.pack(side=tk.LEFT, padx=6)

        self.restart_button = tk.Button(
            self.button_bar,
            text="New Game",
            command=self.reset_game,
            bg="#1f7a8c",
            fg="black",
            activebackground="#145d69",
            activeforeground="black",
            relief=tk.FLAT,
            padx=22,
            pady=10,
            font=("Orbitron", 13, "bold"),
        )
        self.restart_button.pack(side=tk.LEFT, padx=6)

        self.help_button = tk.Button(
            root,
            text="?",
            command=self.show_tutorial,
            bg="#f8fafc",
            fg="#0f2740",
            activebackground="#dbeafe",
            activeforeground="#0f2740",
            relief=tk.FLAT,
            width=2,
            font=("Orbitron", 12, "bold"),
        )
        self.help_button.place(x=12, y=10)

        self.canvas.bind("<Button-1>", self.on_click)
        self.canvas.bind("<Double-Button-1>", self.on_double_click)
        self.canvas.bind("<Motion>", self.on_mouse_move)
        self.canvas.bind("<Leave>", self.on_mouse_leave)

        self.show_menu_screen()
        self.draw()
        self.tick_animation()

    def show_menu_screen(self, celebrate=False, result_text=""):
        self.phase = "menu"
        self.player_turn = False
        self.game_over = False
        self.hover_cell = None
        self.placement_horizontal = True
        self.placement_index = 0
        self.remaining_ships = []
        self.ship_palette_hitboxes = []
        self.drag_ship = None
        self.any_shot_fired = False
        self.computer_targets = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)]
        random.shuffle(self.computer_targets)
        self.ai_target_queue = []
        self.ai_shots = set()
        self.ai_bombs_available = 0
        self.ai_forbidden = set()
        self.bombs_available = 0
        self.bomb_mode = False
        self.fireworks = []
        self.firework_timer = 0
        self.player_board.clear()
        self.computer_board.clear()
        self.animations.clear()
        self.rotate_button.configure(text="Rotate: Horizontal")
        if self.popup_after_id is not None:
            self.root.after_cancel(self.popup_after_id)
            self.popup_after_id = None
        self.popup_text = ""
        if celebrate:
            self.start_fireworks()
        self.last_result_text = result_text
        if result_text:
            self.status_text = result_text + " Choose Easy or Hard AI to start."
        else:
            self.status_text = "Choose Easy or Hard AI to start."
        self.position_menu_panel()
        self.draw()

    def setup_match(self):
        self.player_board.clear()
        self.computer_board.randomize_ships()
        self.phase = "placement"
        self.player_turn = False
        self.game_over = False
        self.hover_cell = None
        self.placement_horizontal = True
        self.placement_index = 0
        self.remaining_ships = list(SHIPS)
        self.ship_palette_hitboxes = []
        self.drag_ship = None
        self.any_shot_fired = False
        self.computer_targets = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE)]
        random.shuffle(self.computer_targets)
        self.ai_target_queue = []
        self.ai_shots = set()
        self.ai_bombs_available = 0
        self.ai_forbidden = set()
        self.bombs_available = 0
        self.bomb_mode = False
        self.fireworks = []
        self.firework_timer = 0
        self.animations.clear()
        self.rotate_button.configure(text="Rotate: Horizontal")
        if self.popup_after_id is not None:
            self.root.after_cancel(self.popup_after_id)
            self.popup_after_id = None
        self.popup_text = ""
        if self.menu_frame.winfo_ismapped():
            self.menu_frame.place_forget()
        self.update_status_for_placement()
        self.draw()

    def start_game(self, difficulty):
        self.difficulty = difficulty
        self.setup_match()
        mode_label = "Easy AI (Random Shots)" if difficulty == "easy" else "Hard AI"
        self.notify(f"{mode_label} selected. Place your fleet.")

    def reset_game(self):
        self.show_menu_screen()

    def finish_game(self, message, player_won=False):
        self.game_over = True
        self.notify(message)
        self.show_menu_screen(celebrate=player_won, result_text=message)

    def show_tutorial(self):
        tutorial = tk.Toplevel(self.root)
        tutorial.title("How To Play")
        tutorial.configure(bg="#0b1d2d")
        tutorial.transient(self.root)
        tutorial.grab_set()

        text = (
            "BATTLESHIP TUTORIAL\n\n"
            "1. Start Screen:\n"
            "Choose Easy AI (random shots) or Hard AI (smart strategy + bombs).\n\n"
            "2. Place Ships:\n"
            "Click a ship below your board to pick it up.\n"
            "Double-click to rotate the selected ship.\n"
            "Click your board to place it.\n"
            "Ships cannot overlap or touch (even diagonally).\n\n"
            "3. Battle:\n"
            "Click enemy waters to fire.\n"
            "Red = hit, White = miss.\n"
            "Sunk ships reveal fully, and surrounding squares are auto-marked misses.\n\n"
            "4. Bombs:\n"
            "When one of your ships is sunk, you gain a 2x2 bomb.\n"
            "Hard AI can gain and use bombs too.\n\n"
            "5. Win:\n"
            "Sink all enemy ships to win."
        )
        label = tk.Label(
            tutorial,
            text=text,
            justify="left",
            anchor="w",
            bg="#0b1d2d",
            fg="#eaf2fb",
            font=("Orbitron", 10),
            padx=16,
            pady=14,
        )
        label.pack()

        close_btn = tk.Button(
            tutorial,
            text="Close",
            command=tutorial.destroy,
            bg="#6fb9ff",
            fg="#10253b",
            activebackground="#4ba7ff",
            activeforeground="#10253b",
            relief=tk.FLAT,
            padx=12,
            pady=6,
            font=("Orbitron", 10, "bold"),
        )
        close_btn.pack(pady=(0, 12))

    def notify(self, text):
        self.status_text = text
        show_popup = "sunk" in text.lower()
        if show_popup:
            self.popup_text = text
            if self.popup_after_id is not None:
                self.root.after_cancel(self.popup_after_id)
            self.popup_after_id = self.root.after(1000, self.clear_popup)
        else:
            if self.popup_after_id is not None:
                self.root.after_cancel(self.popup_after_id)
                self.popup_after_id = None
            self.popup_text = ""
        self.draw()

    def clear_popup(self):
        self.popup_text = ""
        self.popup_after_id = None
        self.draw()

    def board_origin(self, enemy=False):
        x = MARGIN + (CELL_SIZE * GRID_SIZE + BOARD_GAP if enemy else 0)
        y = MARGIN + 56
        return x, y

    def pixel_to_cell(self, x, y, enemy=False):
        ox, oy = self.board_origin(enemy)
        if not (ox <= x < ox + CELL_SIZE * GRID_SIZE and oy <= y < oy + CELL_SIZE * GRID_SIZE):
            return None
        col = int((x - ox) // CELL_SIZE)
        row = int((y - oy) // CELL_SIZE)
        return row, col

    def on_mouse_move(self, event):
        if self.game_over:
            self.hover_cell = None
            self.draw()
            return

        if self.phase == "placement":
            cell = self.pixel_to_cell(event.x, event.y, enemy=False)
        elif self.player_turn:
            cell = self.pixel_to_cell(event.x, event.y, enemy=True)
        else:
            cell = None

        if self.hover_cell != cell:
            self.hover_cell = cell
            self.draw()

    def on_mouse_leave(self, _event):
        if self.hover_cell is not None:
            self.hover_cell = None
            self.draw()

    def on_click(self, event):
        if self.game_over:
            return

        if self.phase == "placement":
            self.handle_placement_click(event.x, event.y)
            return

        if self.phase != "battle" or not self.player_turn:
            return
        cell = self.pixel_to_cell(event.x, event.y, enemy=True)
        if cell is None:
            return
        row, col = cell
        if self.bomb_mode and self.bombs_available > 0:
            self.handle_bomb_attack(row, col)
        else:
            self.handle_single_attack(row, col)
        self.draw()

    def on_double_click(self, event):
        if self.game_over or self.phase != "placement":
            return
        if self.drag_ship is not None:
            if self.place_selected_ship_at(event.x, event.y):
                return
            self.notify("Double-click a valid board square to lock this ship in place.")
            return

        cell = self.pixel_to_cell(event.x, event.y, enemy=False)
        if cell is None:
            self.pick_ship_from_palette(event.x, event.y)
            return

        row, col = cell
        if self.player_board.grid[row][col] == SHIP:
            if self.player_board.rotate_ship_at(row, col):
                self.notify("Rotated placed ship.")
            else:
                self.notify("Can't rotate that ship there.")

    def pick_ship_from_palette(self, x, y):
        if self.phase != "placement":
            return
        for x0, y0, x1, y1, ship in self.ship_palette_hitboxes:
            if x0 <= x <= x1 and y0 <= y <= y1:
                self.drag_ship = ship
                self.hover_cell = self.pixel_to_cell(x, y, enemy=False)
                self.notify(f"Picked up {ship[0]} (length {ship[1]}). Click board to place.")
                self.draw()
                return
        return

    def handle_placement_click(self, x, y):
        if self.phase != "placement":
            return
        if self.drag_ship is None:
            self.pick_ship_from_palette(x, y)
            return
        self.toggle_orientation()
        self.notify("Rotated selected ship. Double-click board to lock it in place.")

    def place_selected_ship_at(self, x, y):
        if self.drag_ship is None:
            return False
        drop_cell = self.pixel_to_cell(x, y, enemy=False)
        if drop_cell is None:
            return False

        name, length = self.drag_ship
        row, col = drop_cell
        if not self.player_board.can_place_ship(row, col, length, self.placement_horizontal):
            self.notify(f"Can't place {name} there. Ships cannot touch.")
            return False

        self.player_board.place_ship(row, col, name, length, self.placement_horizontal)
        self.remaining_ships = [ship for ship in self.remaining_ships if ship[0] != name]
        self.drag_ship = None
        self.hover_cell = None
        self.placement_index = len(SHIPS) - len(self.remaining_ships)
        if not self.remaining_ships:
            self.phase = "battle"
            self.player_turn = True
            self.notify("Fleet ready. Your turn: Click enemy waters.")
        else:
            self.update_status_for_placement()
        self.draw()
        return True

    def handle_single_attack(self, row, col):
        result, sunk_name, _sunk_coords = self.computer_board.receive_attack(row, col)
        if result == "repeat":
            self.notify("You already fired there. Pick another square.")
            return
        self.any_shot_fired = True
        self.add_shot_animation(enemy=True, row=row, col=col, hit=(result == "hit"))

        if result == "hit":
            if sunk_name:
                if _sunk_coords:
                    self.computer_board.mark_adjacent_as_miss(_sunk_coords)
                if self.difficulty == "hard":
                    self.ai_bombs_available += 1
                    self.notify(
                        f"Hit! You sunk enemy {sunk_name}. Enemy gained a 2x2 bomb."
                    )
                else:
                    self.notify(f"Hit! You sunk enemy {sunk_name}.")
            else:
                self.notify("Hit!")
        else:
            self.notify("Miss. Enemy is thinking...")
            self.player_turn = False
            self.root.after(AI_THINK_MS, self.computer_turn)

        if self.computer_board.all_sunk():
            self.finish_game("You win! All enemy ships sunk.", player_won=True)
            return

    def bomb_cells(self, row, col):
        top = min(row, GRID_SIZE - 2)
        left = min(col, GRID_SIZE - 2)
        return [
            (top, left),
            (top, left + 1),
            (top + 1, left),
            (top + 1, left + 1),
        ]

    def handle_bomb_attack(self, row, col):
        cells = self.bomb_cells(row, col)
        fresh = [p for p in cells if self.computer_board.grid[p[0]][p[1]] not in (HIT, MISS)]
        if not fresh:
            self.notify("That 2x2 area was already targeted.")
            return

        self.bombs_available -= 1
        self.bomb_mode = False

        hits = 0
        sunk_names = []
        for r, c in cells:
            result, sunk_name, _sunk_coords = self.computer_board.receive_attack(r, c)
            if result == "repeat":
                continue
            self.any_shot_fired = True
            self.add_shot_animation(enemy=True, row=r, col=c, hit=(result == "hit"))
            if result == "hit":
                hits += 1
                if sunk_name and sunk_name not in sunk_names:
                    sunk_names.append(sunk_name)
                if _sunk_coords:
                    self.computer_board.mark_adjacent_as_miss(_sunk_coords)

        if self.computer_board.all_sunk():
            self.finish_game("Bomb strike! You win! All enemy ships sunk.", player_won=True)
            return

        if hits > 0:
            if sunk_names:
                if len(sunk_names) == 1:
                    if self.difficulty == "hard":
                        self.ai_bombs_available += 1
                        self.notify(
                            f"Bomb hit! You sunk enemy {sunk_names[0]}. Enemy gained a 2x2 bomb."
                        )
                    else:
                        self.notify(f"Bomb hit! You sunk enemy {sunk_names[0]}.")
                else:
                    if self.difficulty == "hard":
                        self.ai_bombs_available += len(sunk_names)
                        self.notify(
                            "Bomb hit! Sunk enemy ships: "
                            + ", ".join(sunk_names)
                            + f". Enemy gained {len(sunk_names)} bomb(s)."
                        )
                    else:
                        self.notify(
                            "Bomb hit! Sunk enemy ships: "
                            + ", ".join(sunk_names)
                            + "."
                        )
            else:
                self.notify(f"Bomb hit {hits} cell(s)!")
        else:
            self.notify("Bomb missed. Enemy is thinking...")
            self.player_turn = False
            self.root.after(AI_THINK_MS, self.computer_turn)

    def computer_turn(self):
        if self.game_over or self.phase != "battle":
            return

        if self.difficulty == "easy":
            single_shot = self.next_ai_random_shot()
        else:
            single_shot = self.next_ai_shot()
        if single_shot is None:
            self.finish_game("Draw: no moves left.", player_won=False)
            return

        bomb_anchors = self.valid_ai_bomb_anchors() if self.difficulty == "hard" else []
        use_bomb = self.difficulty == "hard" and (
            self.ai_bombs_available > 0 and bomb_anchors and random.random() < 0.35
        )
        if use_bomb:
            self.ai_bombs_available -= 1
            row, col = random.choice(bomb_anchors)
            self.handle_ai_bomb_attack(row, col)
        else:
            row, col = single_shot
            self.handle_ai_single_attack(row, col, use_strategy=(self.difficulty == "hard"))

    def handle_ai_single_attack(self, row, col, use_strategy=True):
        self.ai_shots.add((row, col))
        result, sunk_name, sunk_coords = self.player_board.receive_attack(row, col)
        if result != "repeat":
            self.any_shot_fired = True
        self.add_shot_animation(enemy=False, row=row, col=col, hit=(result == "hit"))

        if result == "hit":
            if use_strategy:
                self.enqueue_adjacent_targets(row, col)
            if sunk_name:
                if sunk_coords:
                    self.player_board.mark_adjacent_as_miss(sunk_coords)
                    if use_strategy:
                        self.mark_ai_forbidden_around_sunk_ship(sunk_coords)
                self.bombs_available += 1
                self.notify(
                    f"Enemy sunk your {sunk_name}. You gained a 2x2 bomb. Enemy fires again."
                )
            else:
                self.notify("Enemy hit your ship. Enemy fires again.")
        else:
            self.notify("Enemy missed. Your turn.")

        if self.player_board.all_sunk():
            self.finish_game("You lose! Your fleet is destroyed.", player_won=False)
            return
        elif result == "hit":
            self.player_turn = False
            self.root.after(AI_THINK_MS, self.computer_turn)
        else:
            self.player_turn = True
        self.draw()

    def handle_ai_bomb_attack(self, row, col):
        cells = self.bomb_cells(row, col)
        hits = 0
        sunk_names = []
        for r, c in cells:
            if (r, c) in self.ai_shots:
                continue
            self.ai_shots.add((r, c))
            result, sunk_name, sunk_coords = self.player_board.receive_attack(r, c)
            if result == "repeat":
                continue
            self.any_shot_fired = True
            self.add_shot_animation(enemy=False, row=r, col=c, hit=(result == "hit"))
            if result == "hit":
                hits += 1
                self.enqueue_adjacent_targets(r, c)
                if sunk_name and sunk_name not in sunk_names:
                    sunk_names.append(sunk_name)
                if sunk_coords:
                    self.player_board.mark_adjacent_as_miss(sunk_coords)
                    self.mark_ai_forbidden_around_sunk_ship(sunk_coords)

        if self.player_board.all_sunk():
            self.finish_game("Enemy bombed your fleet. You lose!", player_won=False)
            return

        if sunk_names:
            self.bombs_available += len(sunk_names)
            if len(sunk_names) == 1:
                self.notify(
                    f"Enemy bomb sunk your {sunk_names[0]}. You gained a 2x2 bomb. Enemy fires again."
                )
            else:
                self.notify(
                    "Enemy bomb sunk your ships: "
                    + ", ".join(sunk_names)
                    + f". You gained {len(sunk_names)} bombs. Enemy fires again."
                )
        elif hits > 0:
            self.notify(f"Enemy used a bomb and hit {hits} cell(s). Enemy fires again.")
        else:
            self.notify("Enemy used a bomb but missed. Your turn.")
        if hits > 0:
            self.player_turn = False
            self.root.after(AI_THINK_MS, self.computer_turn)
        else:
            self.player_turn = True
        self.draw()

    def valid_ai_bomb_anchors(self):
        anchors = []
        for r in range(GRID_SIZE - 1):
            for c in range(GRID_SIZE - 1):
                cells = [(r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1)]
                if any(self.player_board.grid[rr][cc] in (HIT, MISS) for rr, cc in cells):
                    continue
                if any((rr, cc) in self.ai_forbidden for rr, cc in cells):
                    continue
                anchors.append((r, c))
        return anchors

    def mark_ai_forbidden_around_sunk_ship(self, sunk_coords):
        sunk_set = set(sunk_coords)
        for r, c in sunk_coords:
            for dr in (-1, 0, 1):
                for dc in (-1, 0, 1):
                    nr, nc = r + dr, c + dc
                    if not (0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE):
                        continue
                    if (nr, nc) in sunk_set:
                        continue
                    self.ai_forbidden.add((nr, nc))
        self.ai_target_queue = [
            (r, c) for (r, c) in self.ai_target_queue if (r, c) not in self.ai_forbidden
        ]

    def next_ai_shot(self):
        line_shot = self.find_line_followup_shot()
        if line_shot is not None:
            return line_shot

        while self.ai_target_queue:
            row, col = self.ai_target_queue.pop(0)
            if (row, col) in self.ai_shots:
                continue
            if (row, col) in self.ai_forbidden:
                continue
            if self.player_board.grid[row][col] in (HIT, MISS):
                continue
            return row, col

        while self.computer_targets:
            row, col = self.computer_targets.pop()
            if (row, col) in self.ai_shots:
                continue
            if (row, col) in self.ai_forbidden:
                continue
            if self.player_board.grid[row][col] in (HIT, MISS):
                continue
            return row, col
        return None

    def next_ai_random_shot(self):
        while self.computer_targets:
            row, col = self.computer_targets.pop()
            if (row, col) in self.ai_shots:
                continue
            if self.player_board.grid[row][col] in (HIT, MISS):
                continue
            return row, col
        return None

    def find_line_followup_shot(self):
        for ship in self.player_board.ships:
            hits = list(ship["hits"])
            if len(hits) < 2 or len(hits) >= len(ship["coords"]):
                continue
            rows = {r for r, _ in hits}
            cols = {c for _, c in hits}
            candidates = []
            if len(rows) == 1:
                row = next(iter(rows))
                hit_cols = sorted(c for _, c in hits)
                candidates = [(row, hit_cols[0] - 1), (row, hit_cols[-1] + 1)]
            elif len(cols) == 1:
                col = next(iter(cols))
                hit_rows = sorted(r for r, _ in hits)
                candidates = [(hit_rows[0] - 1, col), (hit_rows[-1] + 1, col)]

            for r, c in candidates:
                if not (0 <= r < GRID_SIZE and 0 <= c < GRID_SIZE):
                    continue
                if (r, c) in self.ai_shots:
                    continue
                if (r, c) in self.ai_forbidden:
                    continue
                if self.player_board.grid[r][c] in (HIT, MISS):
                    continue
                return r, c
        return None

    def enqueue_adjacent_targets(self, row, col):
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            if 0 <= nr < GRID_SIZE and 0 <= nc < GRID_SIZE:
                if (nr, nc) in self.ai_shots:
                    continue
                if (nr, nc) in self.ai_forbidden:
                    continue
                if self.player_board.grid[nr][nc] in (HIT, MISS):
                    continue
                if (nr, nc) not in self.ai_target_queue:
                    self.ai_target_queue.append((nr, nc))

    def toggle_orientation(self):
        if self.phase != "placement":
            return
        self.placement_horizontal = not self.placement_horizontal
        label = "Horizontal" if self.placement_horizontal else "Vertical"
        self.rotate_button.configure(text=f"Rotate: {label}")
        self.update_status_for_placement()
        self.draw()

    def randomize_player_fleet(self):
        if self.phase != "placement":
            return
        if not self.remaining_ships:
            self.phase = "battle"
            self.player_turn = True
            self.notify("Fleet already complete. Your turn: Click enemy waters.")
            self.draw()
            return

        if not self.randomize_remaining_player_ships():
            self.notify("Couldn't fit all remaining ships. Try rotating/moving ships first.")
            return

        self.remaining_ships = []
        self.placement_index = len(SHIPS)
        self.phase = "battle"
        self.player_turn = True
        self.hover_cell = None
        self.drag_ship = None
        self.notify("Remaining ships randomized. Your turn: Click enemy waters.")
        self.draw()

    def board_snapshot(self, board):
        return {
            "grid": [row[:] for row in board.grid],
            "ships": [
                {
                    "name": ship["name"],
                    "length": ship["length"],
                    "coords": list(ship["coords"]),
                    "hits": set(ship["hits"]),
                }
                for ship in board.ships
            ],
            "ship_lookup": dict(board.ship_lookup),
        }

    def restore_board_snapshot(self, board, snapshot):
        board.grid = [row[:] for row in snapshot["grid"]]
        board.ships = [
            {
                "name": ship["name"],
                "length": ship["length"],
                "coords": list(ship["coords"]),
                "hits": set(ship["hits"]),
            }
            for ship in snapshot["ships"]
        ]
        board.ship_lookup = dict(snapshot["ship_lookup"])

    def randomize_remaining_player_ships(self):
        base = self.board_snapshot(self.player_board)
        remaining = list(self.remaining_ships)
        for _attempt in range(250):
            self.restore_board_snapshot(self.player_board, base)
            ok = True
            for name, length in remaining:
                placed = False
                for _tries in range(300):
                    horizontal = random.choice([True, False])
                    row = random.randint(0, GRID_SIZE - 1)
                    col = random.randint(0, GRID_SIZE - 1)
                    if self.player_board.can_place_ship(row, col, length, horizontal):
                        self.player_board.place_ship(row, col, name, length, horizontal)
                        placed = True
                        break
                if not placed:
                    ok = False
                    break
            if ok:
                return True
        self.restore_board_snapshot(self.player_board, base)
        return False

    def toggle_bomb_mode(self):
        if (
            self.phase != "battle"
            or not self.player_turn
            or self.game_over
            or self.bombs_available <= 0
        ):
            return
        self.bomb_mode = not self.bomb_mode
        if self.bomb_mode:
            self.notify("Bomb mode ON: Click enemy waters for a 2x2 strike.")
        else:
            self.notify("Bomb mode OFF: Normal shot selected.")
        self.draw()

    def update_status_for_placement(self):
        if not self.remaining_ships:
            self.notify("Fleet ready.")
            return
        name, length = self.remaining_ships[0]
        orientation = "horizontal" if self.placement_horizontal else "vertical"
        ship_to_place = self.drag_ship if self.drag_ship is not None else (name, length)
        self.notify(
            f"Click to pick {ship_to_place[0]} (length {ship_to_place[1]}), "
            f"double-click to rotate - {orientation}, then click board to place."
        )

    def update_bomb_button(self):
        if (
            self.phase == "battle"
            and self.player_turn
            and not self.game_over
            and self.bombs_available > 0
        ):
            self.bomb_button.configure(state=tk.NORMAL)
            if self.bomb_mode:
                self.bomb_button.configure(
                    text=f"Bomb Mode: ON ({self.bombs_available})",
                    bg="#ffb86b",
                    activebackground="#f2a14a",
                )
            else:
                self.bomb_button.configure(
                    text=f"Use 2x2 Bomb ({self.bombs_available})",
                    bg="#d2e2f3",
                    activebackground="#b7cee4",
                )
        else:
            self.bomb_button.configure(
                state=tk.DISABLED,
                text=f"Use 2x2 Bomb ({self.bombs_available})",
                bg="#c5d2df",
                activebackground="#c5d2df",
            )

    def update_setup_buttons(self):
        if self.phase == "placement":
            self.rotate_button.configure(state=tk.NORMAL)
            self.randomize_button.configure(state=tk.NORMAL)
        else:
            self.rotate_button.configure(state=tk.DISABLED)
            self.randomize_button.configure(state=tk.DISABLED)

    def update_option_bar_visibility(self):
        if self.phase == "menu":
            if self.button_bar.winfo_ismapped():
                self.button_bar.pack_forget()
        else:
            if not self.button_bar.winfo_ismapped():
                self.button_bar.pack(pady=14)

    def add_shot_animation(self, enemy, row, col, hit):
        ox, oy = self.board_origin(enemy)
        cx = ox + col * CELL_SIZE + CELL_SIZE // 2
        cy = oy + row * CELL_SIZE + CELL_SIZE // 2
        self.animations.append(
            {"cx": cx, "cy": cy, "frame": 0, "max_frames": 12, "hit": hit}
        )

    def start_fireworks(self):
        self.firework_timer = FIREWORK_DURATION_FRAMES + 90
        for _ in range(8):
            self.spawn_firework_burst()

    def spawn_firework_burst(self):
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w <= 1:
            canvas_w = int(self.canvas["width"])
        if canvas_h <= 1:
            canvas_h = int(self.canvas["height"])
        px = random.randint(80, max(81, canvas_w - 80))
        py = random.randint(90, max(91, canvas_h - 110))
        palette = ["#ff6b6b", "#ffd166", "#4cc9f0", "#80ed99", "#f8961e", "#d291ff", "#ffffff"]
        for _ in range(70):
            angle = random.uniform(0, 6.28318)
            speed = random.uniform(2.3, 6.7)
            self.fireworks.append(
                {
                    "x": float(px),
                    "y": float(py),
                    "vx": speed * random.uniform(0.85, 1.15) * math.cos(angle),
                    "vy": speed * random.uniform(0.85, 1.15) * math.sin(angle),
                    "life": random.randint(24, 42),
                    "color": random.choice(palette),
                }
            )

    def tick_animation(self):
        self.frame_counter += 1
        if self.animations:
            for animation in self.animations:
                animation["frame"] += 1
            self.animations = [
                animation
                for animation in self.animations
                if animation["frame"] <= animation["max_frames"]
            ]
        if self.fireworks:
            for particle in self.fireworks:
                particle["x"] += particle["vx"]
                particle["y"] += particle["vy"]
                particle["vy"] += 0.08
                particle["life"] -= 1
            self.fireworks = [p for p in self.fireworks if p["life"] > 0]
        if self.firework_timer > 0:
            self.firework_timer -= 1
            if self.frame_counter % 5 == 0:
                self.spawn_firework_burst()
        if self.animations or self.fireworks or self.firework_timer > 0:
            self.draw()
        self.root.after(33, self.tick_animation)

    def draw_ship_texture(self, x0, y0, x1, y1, length, horizontal, index, last_index):
        hull = {2: "#747787", 3: "#6f7a86", 4: "#6a7d74", 5: "#7b706a"}.get(length, "#6f7a86")
        deck = {2: "#cfd5df", 3: "#d4dbe4", 4: "#dbe4d4", 5: "#ead7cf"}.get(length, "#d4dbe4")
        shadow = "#3b4652"

        self.canvas.create_rectangle(x0, y0, x1, y1, fill=hull, outline="")
        self.canvas.create_line(x0, y1 - 1, x1, y1 - 1, fill=shadow, width=2)

        if horizontal:
            self.canvas.create_rectangle(x0 + 5, y0 + 8, x1 - 5, y1 - 8, fill=deck, outline="")
        else:
            self.canvas.create_rectangle(x0 + 8, y0 + 5, x1 - 8, y1 - 5, fill=deck, outline="")

        if horizontal:
            if index == 0:
                self.canvas.create_rectangle(x0, y0, x0 + 4, y1, fill=shadow, outline="")
            if index == last_index:
                self.canvas.create_polygon(
                    x1, (y0 + y1) / 2, x1 - 8, y0, x1 - 8, y1, fill=deck, outline=""
                )
        else:
            if index == 0:
                self.canvas.create_rectangle(x0, y0, x1, y0 + 4, fill=shadow, outline="")
            if index == last_index:
                self.canvas.create_polygon(
                    (x0 + x1) / 2, y1, x0, y1 - 8, x1, y1 - 8, fill=deck, outline=""
                )

        if 0 < index < last_index:
            if horizontal:
                mid_y = (y0 + y1) / 2
                for px in (x0 + 10, x1 - 10):
                    self.canvas.create_oval(
                        px - 2, mid_y - 2, px + 2, mid_y + 2, fill="#f7f9fb", outline=""
                    )
            else:
                mid_x = (x0 + x1) / 2
                for py in (y0 + 10, y1 - 10):
                    self.canvas.create_oval(
                        mid_x - 2, py - 2, mid_x + 2, py + 2, fill="#f7f9fb", outline=""
                    )

    def draw_board(self, board, enemy, title):
        ox, oy = self.board_origin(enemy)
        self.canvas.create_text(
            ox + CELL_SIZE * GRID_SIZE // 2,
            oy - 28,
            text=title,
            fill=TEXT_COLOR,
            font=("Orbitron", 16, "bold"),
        )

        for r in range(GRID_SIZE):
            for c in range(GRID_SIZE):
                x0 = ox + c * CELL_SIZE
                y0 = oy + r * CELL_SIZE
                x1 = x0 + CELL_SIZE
                y1 = y0 + CELL_SIZE
                self.canvas.create_rectangle(
                    x0, y0, x1, y1, fill=WATER_COLOR, outline=GRID_COLOR, width=2
                )

                cell = board.grid[r][c]
                if cell == SHIP and not enemy:
                    segment = board.ship_segment_info(r, c)
                    if segment:
                        self.draw_ship_texture(
                            x0 + 4,
                            y0 + 4,
                            x1 - 4,
                            y1 - 4,
                            segment["length"],
                            segment["horizontal"],
                            segment["index"],
                            segment["last_index"],
                        )
                elif enemy and cell == HIT and board.is_cell_in_sunk_ship(r, c):
                    segment = board.ship_segment_info(r, c)
                    if segment:
                        self.draw_ship_texture(
                            x0 + 4,
                            y0 + 4,
                            x1 - 4,
                            y1 - 4,
                            segment["length"],
                            segment["horizontal"],
                            segment["index"],
                            segment["last_index"],
                        )
                    self.canvas.create_oval(
                        x0 + 10, y0 + 10, x1 - 10, y1 - 10, fill=HIT_COLOR, outline=""
                    )
                elif cell == HIT:
                    self.canvas.create_oval(
                        x0 + 10, y0 + 10, x1 - 10, y1 - 10, fill=HIT_COLOR, outline=""
                    )
                elif cell == MISS:
                    self.canvas.create_oval(
                        x0 + 12, y0 + 12, x1 - 12, y1 - 12, fill=MISS_COLOR, outline=""
                    )

        if (
            self.phase == "battle"
            and enemy
            and self.hover_cell
            and self.player_turn
            and not self.game_over
        ):
            r, c = self.hover_cell
            if self.bomb_mode and self.bombs_available > 0:
                bomb_cells = self.bomb_cells(r, c)
                can_use = any(board.grid[rr][cc] not in (HIT, MISS) for rr, cc in bomb_cells)
                color = HOVER_COLOR if can_use else INVALID_COLOR
                for rr, cc in bomb_cells:
                    bx0 = ox + cc * CELL_SIZE
                    by0 = oy + rr * CELL_SIZE
                    bx1 = bx0 + CELL_SIZE
                    by1 = by0 + CELL_SIZE
                    self.canvas.create_rectangle(
                        bx0 + 2, by0 + 2, bx1 - 2, by1 - 2, outline=color, width=3
                    )
            elif board.grid[r][c] in (EMPTY, SHIP):
                x0 = ox + c * CELL_SIZE
                y0 = oy + r * CELL_SIZE
                x1 = x0 + CELL_SIZE
                y1 = y0 + CELL_SIZE
                self.canvas.create_rectangle(
                    x0 + 2, y0 + 2, x1 - 2, y1 - 2, outline=HOVER_COLOR, width=3
                )

        if self.phase == "placement" and not enemy and self.hover_cell and not self.game_over:
            r, c = self.hover_cell
            if self.drag_ship is not None:
                _, length = self.drag_ship
                can_place = self.player_board.can_place_ship(
                    r, c, length, self.placement_horizontal
                )
                color = HOVER_COLOR if can_place else INVALID_COLOR
                for i in range(length):
                    rr = r + (0 if self.placement_horizontal else i)
                    cc = c + (i if self.placement_horizontal else 0)
                    if 0 <= rr < GRID_SIZE and 0 <= cc < GRID_SIZE:
                        px0 = ox + cc * CELL_SIZE
                        py0 = oy + rr * CELL_SIZE
                        px1 = px0 + CELL_SIZE
                        py1 = py0 + CELL_SIZE
                        self.canvas.create_rectangle(
                            px0 + 2, py0 + 2, px1 - 2, py1 - 2, outline=color, width=3
                        )

    def draw_animations(self):
        for animation in self.animations:
            progress = animation["frame"] / animation["max_frames"]
            radius = 4 + progress * 26
            width = max(1, int(4 * (1.0 - progress)))
            color = HIT_COLOR if animation["hit"] else MISS_COLOR
            self.canvas.create_oval(
                animation["cx"] - radius,
                animation["cy"] - radius,
                animation["cx"] + radius,
                animation["cy"] + radius,
                outline=color,
                width=width,
            )
            if animation["hit"] and progress > 0.35:
                spark = 8 + progress * 8
                self.canvas.create_line(
                    animation["cx"] - spark,
                    animation["cy"],
                    animation["cx"] + spark,
                    animation["cy"],
                    fill=color,
                    width=2,
                )
                self.canvas.create_line(
                    animation["cx"],
                    animation["cy"] - spark,
                    animation["cx"],
                    animation["cy"] + spark,
                    fill=color,
                    width=2,
                )

    def draw_fireworks(self):
        if self.fireworks:
            canvas_w = self.canvas.winfo_width()
            canvas_h = self.canvas.winfo_height()
            if canvas_w <= 1:
                canvas_w = int(self.canvas["width"])
            if canvas_h <= 1:
                canvas_h = int(self.canvas["height"])
            self.canvas.create_rectangle(
                0, 0, canvas_w, canvas_h, fill="#ffffff", stipple="gray75", outline=""
            )
        for particle in self.fireworks:
            size = 4 if particle["life"] > 18 else 2
            x = particle["x"]
            y = particle["y"]
            self.canvas.create_oval(
                x - size,
                y - size,
                x + size,
                y + size,
                fill=particle["color"],
                outline="",
            )
            if particle["life"] > 22:
                ring = size + 4
                self.canvas.create_oval(
                    x - ring,
                    y - ring,
                    x + ring,
                    y + ring,
                    outline=particle["color"],
                    width=1,
                )

    def draw_legend(self):
        if not self.any_shot_fired:
            return
        y = MARGIN + CELL_SIZE * GRID_SIZE + 86
        x = MARGIN
        for label, color in [("Hit", HIT_COLOR), ("Miss", MISS_COLOR)]:
            self.canvas.create_rectangle(x, y, x + 18, y + 18, fill=color, outline="")
            self.canvas.create_text(
                x + 28, y + 9, text=label, fill=TEXT_COLOR, anchor="w", font=("Orbitron", 11)
            )
            x += 92

    def draw_popup(self):
        if not self.popup_text:
            return
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w <= 1:
            canvas_w = int(self.canvas["width"])
        if canvas_h <= 1:
            canvas_h = int(self.canvas["height"])

        popup_w = min(canvas_w - 60, 900)
        popup_h = 100
        x0 = (canvas_w - popup_w) / 2
        y0 = (canvas_h - popup_h) / 2
        x1 = x0 + popup_w
        y1 = y0 + popup_h
        self.canvas.create_rectangle(
            x0,
            y0,
            x1,
            y1,
            fill="#f7fbff",
            stipple="gray25",
            outline="#35526b",
            width=2,
        )
        self.canvas.create_text(
            (x0 + x1) / 2,
            (y0 + y1) / 2,
            text=self.popup_text,
            fill="#0f2740",
            anchor="center",
            width=popup_w - 40,
            justify="center",
            font=("Orbitron", 24, "bold"),
        )

    def draw_menu_overlay(self):
        if self.phase != "menu":
            return
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w <= 1:
            canvas_w = int(self.canvas["width"])
        if canvas_h <= 1:
            canvas_h = int(self.canvas["height"])

        # Stereotypical navy loading backdrop.
        self.canvas.create_rectangle(0, 0, canvas_w, canvas_h, fill="#061523", outline="")
        self.canvas.create_rectangle(0, canvas_h * 0.58, canvas_w, canvas_h, fill="#0a2f4d", outline="")
        for i in range(12):
            y = 32 + i * 24
            self.canvas.create_line(0, y, canvas_w, y, fill="#12334e", width=1)

        # Left-side battleship drawing.
        sx = 120
        sy = int(canvas_h * 0.60)
        self.canvas.create_polygon(
            sx - 70, sy,
            sx + 220, sy,
            sx + 260, sy - 28,
            sx - 40, sy - 28,
            fill="#5f6f7d",
            outline="#c8d7e5",
            width=2,
        )
        self.canvas.create_rectangle(
            sx + 20, sy - 56, sx + 170, sy - 28,
            fill="#738697",
            outline="#c8d7e5",
            width=2,
        )
        self.canvas.create_rectangle(
            sx + 65, sy - 84, sx + 115, sy - 56,
            fill="#6f8395",
            outline="#c8d7e5",
            width=2,
        )
        self.canvas.create_line(sx + 90, sy - 112, sx + 90, sy - 84, fill="#c8d7e5", width=3)
        self.canvas.create_line(sx + 90, sy - 104, sx + 128, sy - 92, fill="#c8d7e5", width=3)
        for px in (sx - 10, sx + 20, sx + 50, sx + 80, sx + 110, sx + 140):
            self.canvas.create_oval(px, sy - 18, px + 8, sy - 10, fill="#d9e7f4", outline="")
        for i in range(4):
            wx = sx - 100 + i * 70
            self.canvas.create_line(wx, sy + 8, wx + 120, sy + 8, fill="#7fc8ff", width=2)
            self.canvas.create_line(wx + 30, sy + 14, wx + 150, sy + 14, fill="#5ea8df", width=2)

        x0 = 40
        y0 = 40
        x1 = canvas_w - 40
        y1 = canvas_h - 40
        self.canvas.create_rectangle(
            x0,
            y0,
            x1,
            y1,
            outline="#4f7ea8",
            width=2,
        )
        self.canvas.create_text(
            canvas_w / 2,
            78,
            text="BATTLESHIP COMMAND",
            fill=TEXT_COLOR,
            font=("Orbitron", 34, "bold"),
        )
        self.canvas.create_text(
            canvas_w / 2,
            112,
            text="LOADING FLEET SYSTEMS . . .",
            fill="#cbe6ff",
            font=("Orbitron", 14, "bold"),
        )
        if self.last_result_text:
            self.canvas.create_text(
                canvas_w / 2,
                144,
                text=self.last_result_text,
                fill="#ffd166",
                font=("Orbitron", 15, "bold"),
            )

    def position_menu_panel(self):
        if self.phase != "menu":
            return
        canvas_w = self.canvas.winfo_width()
        canvas_h = self.canvas.winfo_height()
        if canvas_w <= 1:
            canvas_w = int(self.canvas["width"])
        if canvas_h <= 1:
            canvas_h = int(self.canvas["height"])
        panel_w = 320
        panel_h = 170
        x = canvas_w - panel_w - 80
        y = (canvas_h - panel_h) // 2
        self.menu_frame.place(x=x, y=y, width=panel_w, height=panel_h)

    def draw_turn_banner(self):
        if self.phase == "battle":
            text = "YOUR TURN" if self.player_turn else "ENEMY TURN"
            color = "#86efac" if self.player_turn else "#ffd166"
        elif self.phase == "placement":
            text = "PLACE YOUR FLEET (DRAG SHIPS ONTO YOUR BOARD)"
            color = "#93c5fd"
        else:
            text = "LOADING SCREEN"
            color = "#cbd5e1"

        canvas_w = self.canvas.winfo_width()
        if canvas_w <= 1:
            canvas_w = int(self.canvas["width"])
        self.canvas.create_text(
            canvas_w / 2,
            22,
            text=text,
            fill=color,
            font=("Orbitron", 16, "bold"),
        )

    def draw_ship_palette(self):
        if self.phase != "placement":
            self.ship_palette_hitboxes = []
            return
        ox, oy = self.board_origin(enemy=False)
        start_x = ox
        y0 = oy + CELL_SIZE * GRID_SIZE + 14
        self.ship_palette_hitboxes = []
        cursor_x = start_x
        for ship in self.remaining_ships:
            name, length = ship
            seg = 22
            ship_w = length * seg
            card_w = ship_w + 24
            x0 = cursor_x
            x1 = x0 + card_w
            y1 = y0 + 44
            selected = self.drag_ship is not None and self.drag_ship[0] == name
            self.canvas.create_rectangle(
                x0,
                y0,
                x1,
                y1,
                fill="#dce9f7" if not selected else "#fff4c2",
                outline="#28425f",
                width=3 if selected else 2,
            )
            sx0 = x0 + 10
            sy0 = y0 + 11
            for i in range(length):
                px0 = sx0 + i * seg
                py0 = sy0
                px1 = px0 + seg - 2
                py1 = py0 + 18
                self.draw_ship_texture(
                    px0,
                    py0,
                    px1,
                    py1,
                    length,
                    True,
                    i,
                    length - 1,
                )
            self.canvas.create_text(
                x0 + card_w / 2,
                y1 - 7,
                text=name,
                fill="#14283d",
                anchor="center",
                font=("Orbitron", 9, "bold"),
            )
            self.ship_palette_hitboxes.append((x0, y0, x1, y1, ship))
            cursor_x = x1 + 10

    def draw(self):
        self.canvas.delete("all")
        self.update_option_bar_visibility()
        self.update_setup_buttons()
        self.update_bomb_button()
        self.draw_turn_banner()
        if self.phase != "menu":
            left_title = "Place Your Fleet" if self.phase == "placement" else "Your Fleet"
            self.draw_board(self.player_board, enemy=False, title=left_title)
            self.draw_board(self.computer_board, enemy=True, title="Enemy Waters")
            self.draw_ship_palette()
            self.draw_legend()
        else:
            self.ship_palette_hitboxes = []
        self.draw_animations()
        self.draw_menu_overlay()
        self.draw_fireworks()
        if self.phase == "menu":
            self.position_menu_panel()
        self.draw_popup()


def main():
    root = tk.Tk()
    _game = BattleshipGame(root)
    root.minsize(
        MARGIN * 2 + CELL_SIZE * GRID_SIZE * 2 + BOARD_GAP,
        MARGIN * 2 + CELL_SIZE * GRID_SIZE + 180,
    )
    root.mainloop()


if __name__ == "__main__":
    main()
