import pygame
import sys
import random

# Настройки экрана
WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 768
ZOOM = 2 
LOGICAL_W = WINDOW_WIDTH // ZOOM
LOGICAL_H = WINDOW_HEIGHT // ZOOM
TILE_SIZE = 32
FPS = 60
VIEW_DISTANCE = 8

class Item:
    def __init__(self, name, x, y):
        self.name = name.lower()
        try: 
            self.image = pygame.image.load(f"{self.name}.png").convert_alpha()
        except:
            self.image = pygame.Surface((32, 32), pygame.SRCALPHA)
            pygame.draw.rect(self.image, (200, 0, 200), (8, 8, 16, 16))
        self.pos = [x, y]

class Player:
    def __init__(self, x, y):
        try: self.full_sprite = pygame.image.load("human.png").convert_alpha()
        except:
            self.full_sprite = pygame.Surface((64, 64), pygame.SRCALPHA); self.full_sprite.fill((200, 200, 200))
        
        self.pos = [x, y]
        self.real_pos = [float(x * TILE_SIZE), float(y * TILE_SIZE)]
        self.move_speed = 0.2
        self.hands = [None, None]
        self.pockets = [None, None]
        self.suit = None
        self.active_hand = 0
        self.direction = "DOWN"

    def get_frame_rect(self):
        coords = {"DOWN": (0, 0), "UP": (32, 0), "RIGHT": (0, 32), "LEFT": (32, 32)}
        cx, cy = coords.get(self.direction, (0,0))
        return pygame.Rect(cx, cy, 32, 32)

    def update_smooth_pos(self):
        target_x, target_y = self.pos[0] * TILE_SIZE, self.pos[1] * TILE_SIZE
        self.real_pos[0] += (target_x - self.real_pos[0]) * self.move_speed
        self.real_pos[1] += (target_y - self.real_pos[1]) * self.move_speed

    def move(self, dx, dy, walls, doors, windows):
        if dx > 0: self.direction = "RIGHT"
        elif dx < 0: self.direction = "LEFT"
        elif dy > 0: self.direction = "DOWN"
        elif dy < 0: self.direction = "UP"
        target = (self.pos[0] + dx, self.pos[1] + dy)
        if target not in walls and target not in windows and not (target in doors and not doors[target]):
            self.pos = [target[0], target[1]]

def is_visible(p1, p2, walls, doors):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = abs(x2 - x1), abs(y2 - y1)
    if dx > VIEW_DISTANCE or dy > VIEW_DISTANCE: return False
    x, y = x1, y1
    n = 1 + dx + dy
    x_inc, y_inc = (1 if x2 > x1 else -1), (1 if y2 > y1 else -1)
    error = dx - dy
    dx *= 2; dy *= 2
    for _ in range(n):
        if (x, y) in walls or ((x, y) in doors and not doors[(x, y)]):
            if (x, y) != p2: return False
        if x == x2 and y == y2: return True
        if error > 0: x += x_inc; error -= dy
        else: y += y_inc; error += dx
    return True

def main():
    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    canvas = pygame.Surface((LOGICAL_W, LOGICAL_H))
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 10)

    def load_t(n, alpha=True, op=255):
        try:
            img = pygame.image.load(f"{n}.png").convert_alpha()
            if op < 255: img.set_alpha(op)
            return img
        except:
            s = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA); s.fill((80,80,80,op))
            return s

    wall_tex = load_t("wall")
    door_cl = load_t("door_closed")
    door_op = load_t("door_open")
    window_tex = load_t("window", True, 120)
    floor_tex = load_t("steel", False)
    ui_tex = load_t("ui1") 

    player = Player(15, 15)
    walls, doors, windows = set(), {}, set()
    items_on_floor = [Item("suit1", 14, 15), Item("wrench", 15, 16)]
    
    chat_active, chat_input = False, ""
    hammer_mode, selected_build = False, None
    messages = ["LMB: Drag Suit to slot / Build", "RMB with Wrench: Deconstruct"]

    while True:
        player.update_smooth_pos()
        off_x = LOGICAL_W // 2 - player.real_pos[0] - 16
        off_y = LOGICAL_H // 2 - player.real_pos[1] - 16
        
        mx, my = pygame.mouse.get_pos()
        lx, ly = mx // ZOOM, my // ZOOM
        world_mx = int((lx - off_x) // TILE_SIZE)
        world_my = int((ly - off_y) // TILE_SIZE)

        for event in pygame.event.get():
            if event.type == pygame.QUIT: pygame.quit(); sys.exit()

            if chat_active:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_RETURN:
                        if chat_input.lower() == "/hammer": hammer_mode = not hammer_mode
                        elif chat_input.startswith("/spawn "):
                            name = chat_input.split(" ")[1]
                            items_on_floor.append(Item(name, player.pos[0], player.pos[1]))
                        chat_input, chat_active = "", False
                    elif event.key == pygame.K_BACKSPACE: chat_input = chat_input[:-1]
                    else: chat_input += event.unicode
                continue

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN: chat_active = True
                if event.key in (pygame.K_w, pygame.K_s, pygame.K_a, pygame.K_d):
                    keys = {pygame.K_w:(0,-1), pygame.K_s:(0,1), pygame.K_a:(-1,0), pygame.K_d:(1,0)}
                    player.move(*keys[event.key], walls, doors, windows)
                if event.key == pygame.K_z: player.active_hand = 1 - player.active_hand
                if event.key == pygame.K_TAB:
                    h = player.active_hand
                    player.hands[h], player.pockets[h] = player.pockets[h], player.hands[h]
                if event.key == pygame.K_q:
                    it = player.hands[player.active_hand]
                    if it: it.pos = list(player.pos); items_on_floor.append(it); player.hands[player.active_hand] = None

            if event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:
                    # Клик по слоту одежды
                    if 10 < lx < 42 and LOGICAL_H - 42 < ly < LOGICAL_H - 10:
                        hand_item = player.hands[player.active_hand]
                        if hand_item and "suit" in hand_item.name:
                            player.hands[player.active_hand], player.suit = player.suit, hand_item
                        elif not hand_item and player.suit:
                            player.hands[player.active_hand], player.suit = player.suit, None
                    
                    # Меню строительства (Иконки справа)
                    elif hammer_mode and lx > LOGICAL_W - 45:
                        steps = [20, 60, 100, 140]; types = ["wall", "window", "door", "delete"]
                        for i, sy in enumerate(steps):
                            if sy < ly < sy + 36: selected_build = types[i]
                    
                    # Стройка или взаимодействие
                    elif hammer_mode and selected_build:
                        pos = (world_mx, world_my)
                        if selected_build == "delete":
                            walls.discard(pos); windows.discard(pos); doors.pop(pos, None)
                        elif selected_build == "wall": walls.add(pos)
                        elif selected_build == "window": windows.add(pos)
                        elif selected_build == "door": doors[pos] = False
                    else:
                        pos = (world_mx, world_my)
                        if abs(world_mx - player.pos[0]) <= 1 and abs(world_my - player.pos[1]) <= 1:
                            if pos in doors: doors[pos] = not doors[pos]
                            elif not player.hands[player.active_hand]:
                                for it in items_on_floor[:]:
                                    if it.pos == [world_mx, world_my]:
                                        player.hands[player.active_hand] = it
                                        items_on_floor.remove(it); break

                if event.button == 3:
                    pos = (world_mx, world_my)
                    act = player.hands[player.active_hand]
                    if act and act.name == "wrench" and pos in walls:
                        walls.remove(pos); items_on_floor.append(Item("steelsheet", *pos))

        # --- ОТРИСОВКА ---
        canvas.fill((0, 0, 8))
        # Мир с туманом войны
        for tx in range(player.pos[0]-VIEW_DISTANCE, player.pos[0]+VIEW_DISTANCE+1):
            for ty in range(player.pos[1]-VIEW_DISTANCE, player.pos[1]+VIEW_DISTANCE+1):
                draw_p = (tx*TILE_SIZE+off_x, ty*TILE_SIZE+off_y)
                if is_visible(player.pos, (tx, ty), walls, doors):
                    canvas.blit(floor_tex, draw_p)
                    if (tx, ty) in walls: canvas.blit(wall_tex, draw_p)
                    elif (tx, ty) in windows: canvas.blit(window_tex, draw_p)
                    elif (tx, ty) in doors: canvas.blit(door_op if doors[(tx, ty)] else door_cl, draw_p)
                else:
                    # За пределами видимости рисуем тьму
                    pygame.draw.rect(canvas, (2, 2, 12), (draw_p[0], draw_p[1], TILE_SIZE, TILE_SIZE))

        for it in items_on_floor:
            if is_visible(player.pos, (it.pos[0], it.pos[1]), walls, doors):
                img = it.image.subsurface((0,0,32,32)) if it.image.get_width() >= 64 else it.image
                canvas.blit(img, (it.pos[0]*TILE_SIZE+off_x, it.pos[1]*TILE_SIZE+off_y))

        # Персонаж
        px, py = player.real_pos[0]+off_x, player.real_pos[1]+off_y
        fr = player.get_frame_rect()
        canvas.blit(player.full_sprite.subsurface(fr), (px, py))
        if player.suit: canvas.blit(player.suit.image.subsurface(fr), (px, py))

        # --- UI ---
        # Слот одежды
        canvas.blit(pygame.transform.scale(ui_tex, (32, 32)), (10, LOGICAL_H - 42))
        if player.suit:
            icon = player.suit.image.subsurface((0,0,32,32))
            canvas.blit(pygame.transform.scale(icon, (24, 24)), (14, LOGICAL_H - 38))

        # Руки и Карманы
        mid = LOGICAL_W // 2
        for i in range(2):
            # Карманы
            px_p = mid - 70 + i*30
            canvas.blit(pygame.transform.scale(ui_tex, (24, 24)), (px_p, LOGICAL_H - 34))
            if player.pockets[i]:
                it_img = player.pockets[i].image
                img = it_img.subsurface((0,0,32,32)) if it_img.get_width()>=64 else it_img
                canvas.blit(pygame.transform.scale(img, (18, 18)), (px_p+3, LOGICAL_H-31))
            # Руки
            px_h = mid + 10 + i*40
            canvas.blit(pygame.transform.scale(ui_tex, (32, 32)), (px_h, LOGICAL_H - 42))
            if player.active_hand == i: pygame.draw.rect(canvas, (255, 255, 255), (px_h, LOGICAL_H-42, 32, 32), 1)
            if player.hands[i]:
                it_img = player.hands[i].image
                img = it_img.subsurface((0,0,32,32)) if it_img.get_width()>=64 else it_img
                canvas.blit(pygame.transform.scale(img, (24, 24)), (px_h+4, LOGICAL_H-38))

        # Меню хаммера (Справа, иконками)
        if hammer_mode:
            steps = [20, 60, 100, 140]; icons = [wall_tex, window_tex, door_cl, None]
            for i, sy in enumerate(steps):
                bx = LOGICAL_W - 40
                canvas.blit(pygame.transform.scale(ui_tex, (36, 36)), (bx-2, sy-2))
                if icons[i]: canvas.blit(pygame.transform.scale(icons[i], (32, 32)), (bx, sy))
                else: pygame.draw.line(canvas, (255,0,0), (bx+5, sy+5), (bx+27, sy+27), 3)
                if selected_build == ["wall", "window", "door", "delete"][i]:
                    pygame.draw.rect(canvas, (255,255,0), (bx-2, sy-2, 36, 36), 1)

        # Чат (Право-Верх)
        cx = LOGICAL_W - 160
        for i, m in enumerate(messages[-5:]):
            canvas.blit(font.render(m, True, (160,160,160)), (cx, 10 + i*12))
        if chat_active:
            pygame.draw.rect(canvas, (10,10,10), (cx, 75, 150, 14))
            canvas.blit(font.render(f"> {chat_input}", True, (255,255,0)), (cx+2, 77))

        screen.blit(pygame.transform.scale(canvas, (WINDOW_WIDTH, WINDOW_HEIGHT)), (0, 0))
        pygame.display.flip()
        clock.tick(FPS)

if __name__ == "__main__": main()
