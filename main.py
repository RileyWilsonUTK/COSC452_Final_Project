import os
import sys
import math
import random
import logging
import moderngl

# TODO: Clean up these imports or rewrite main to only have the absolute essentials
from moderngl_window import WindowConfig, run_window_config
from imgui_bundle import imgui, ImVec2, ImVec4
from engine.imgui_renderer import ImGuiRenderer
from engine.camera import Camera
from engine.tile import TileGenerator
from engine.sky import Sky
from engine.time_of_day import TimeOfDay
from engine.picking import pick_tile, pick_tile_by_plane_id
from engine.economy import Economy
from engine.ui.hud import draw_hud, draw_mode_bar, draw_event_box
from engine.ui.widgets import text_colored
from engine.ui.popup import price_tag, single_tile_popup, multi_tile_popup, crop_status_tag
from engine.ui.menu import draw_main_menu
from engine.gamestate import GameState
from engine.obj_model import ObjModel, ModelInstance
from engine.expansion import ExpansionController
from engine.crops import Crop, CROP_DATA
from engine.run import Run
from engine import savegame
from engine import events
from engine import leaderboard
from engine.ui.leaderboard import draw_leaderboard, draw_leaderboard_confirm

# Write console log if the game crashes
def _log_path():
    base = os.path.abspath(os.path.dirname(sys.argv[0]))
    return os.path.join(base, "log.txt")


def setup_logging():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(_log_path(), mode="w", encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )
    sys.excepthook = lambda *exc_info: logging.critical(
        "Unhandled exception", exc_info=exc_info
    )


class App(WindowConfig):
    gl_version = (3, 3)
    title = "One Week Farmer"
    window_size = (1920, 1080)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
        self.base_dir = base

        self.ctx.enable(moderngl.DEPTH_TEST)
        self.ctx.depth_func = '<='

        shaders_path = os.path.join(base, "engine", "shaders")
        self.tile_prog = self.ctx.program(
            vertex_shader=open(os.path.join(shaders_path, "tile.vert")).read(),
            fragment_shader=open(os.path.join(shaders_path, "tile.frag")).read(),
        )
        self.tile_prog["outlineColor"].value = (0.0, 0.0, 0.0)
        self.tile_prog["outlineWidth"].value = 0.04

        self.time_of_day = TimeOfDay("Daytime")
        self.sky = Sky(self.ctx, shaders_dir=shaders_path)

        self._load_shaders_and_templates(base)

        self.camera = Camera()
        self.keys = set()
        self.mouse_pan = False
        self.mouse_prev = (0.0, 0.0)
        self.mouse_x = 0.0
        self.mouse_y = 0.0
        self._frametime = 1.0 / 60.0

        self.state = GameState.MENU
        self._reset_world_state()

        imgui.create_context()
        self.imgui = ImGuiRenderer(self.wnd)

    def _reset_world_state(self):
        self.economy = Economy()
        self.generator = TileGenerator(self.ctx, self.tile_prog)
        self.generator.circle_grid(5, owned_radius=1)
        self.models = []
        self.placed = {}
        self.hovered_tile = None
        self.selected_tiles = []
        self.multi_origin = None
        self.drag_selecting = False
        self.drag_rect_start = None
        self.drag_rect_end = None
        self._pressed_tile = None
        self._drag_moved = False
        self.mode = "plot"
        self.selected_crop = "pumpkin"
        self.pending_buy = None
        self.plant_prompt = None
        self.expansion = ExpansionController(radius=1)
        self.status_message = ""
        self.run = Run()
        self.day_summary = None
        self.seed = random.randint(0, 2**31 - 1)
        self.rng = random.Random(self.seed)
        self.active_event = None
        self.used_events = set()
        self._confirming_clear = False

    def _start_new_game(self):
        self._reset_world_state()
        self.time_of_day = TimeOfDay("Daytime")
        self.state = GameState.PLAYING
        self._save_game()

    def _load_shaders_and_templates(self, base):
        shaders_path = os.path.join(base, "engine", "shaders")
        self.model_prog = self.ctx.program(
            vertex_shader=open(os.path.join(shaders_path, "model.vert")).read(),
            fragment_shader=open(os.path.join(shaders_path, "model.frag")).read(),
        )
        self.model_prog["lightDir"].value = (0.4, 1.0, 0.5)
        self.model_prog["ambientStrength"].value = 0.5

        models_dir = os.path.join(base, "assets", "models")
        materials_dir = os.path.join(base, "assets", "materials")

        self.crop_models = {}
        for crop_id, data in CROP_DATA.items():
            self.crop_models[crop_id] = ObjModel(
                os.path.join(models_dir, f"{data['model']}.obj"),
                materials_dir,
                scale=1.0,
                base_y=0.5,
            )
        self.crop_template = self.crop_models["pumpkin"]
        self.soil_template = ObjModel(
            os.path.join(models_dir, "Soil Patch.obj"),
            materials_dir,
            scale=1.5,
            base_y=0.5,
        )
        self._crop_vbo_cache = {}

    def _plant_visuals(self, tile, yaw=None):
        if tile.tile_id in self.placed:
            return None
        if yaw is None:
            yaw = random.uniform(0.0, 2.0 * math.pi)
        crop_id = tile.crop.id if tile.crop is not None else "pumpkin"
        crop_model = self.crop_models.get(crop_id, self.crop_template)
        soil = ModelInstance(
            self.ctx,
            self.model_prog,
            self.soil_template,
            position=(tile.x, 0.0, tile.z),
            yaw=0.0,
        )
        crop = ModelInstance(
            self.ctx,
            self.model_prog,
            crop_model,
            position=(tile.x, 0.06, tile.z),
            yaw=random.uniform(0.0, 2.0 * math.pi),
        )
        crop.set_scale(tile.crop.scale if tile.crop is not None else 1.0)
        self.placed[tile.tile_id] = (soil, crop)
        self.models.append(soil)
        self.models.append(crop)
        return soil, crop

    def _remove_crop_visuals(self, tile):
        pair = self.placed.pop(tile.tile_id, None)
        if pair is None:
            return
        for instance in pair:
            if instance in self.models:
                self.models.remove(instance)

    def _center_tile(self):
        return min(
            self.generator.tiles,
            key=lambda t: t.x * t.x + t.z * t.z,
        )

    def _render_models(self, mvp):
        for model in self.models:
            model.render(mvp)

    def on_key_event(self, key, action, modifiers):
        self.imgui.key_event(key, action, modifiers)
        keys = self.wnd.keys
        if action == keys.ACTION_PRESS and key == keys.ESCAPE:
            if self.state == GameState.PLAYING:
                self.state = GameState.PAUSED
            elif self.state == GameState.PAUSED:
                self.state = GameState.PLAYING
            return
        if self.state != GameState.PLAYING:
            return
        if action == keys.ACTION_PRESS:
            self.keys.add(key)
            if key == keys.E:
                self.time_of_day.next()
                self.sky.set_time(self.time_of_day.current)
            elif key == keys.Q:
                self.time_of_day.prev()
                self.sky.set_time(self.time_of_day.current)
            elif key == keys.NUMBER_1:
                self._set_mode("plot")
            elif key == keys.NUMBER_2:
                self._set_mode("plant")
            elif key == keys.NUMBER_3:
                self._set_mode("harvest")
        elif action == keys.ACTION_RELEASE:
            self.keys.discard(key)

    def on_mouse_press_event(self, x, y, button):
        self.imgui.mouse_press_event(x, y, button)
        if self.state != GameState.PLAYING:
            return
        if imgui.get_io().want_capture_mouse:
            return
        if button in (2, 3):
            self.mouse_pan = True
            self.mouse_prev = (x, y)
            if button == 2:
                self.pending_buy = None
                self._clear_selection()
        elif button == 1:
            if self.mode == "plot":
                # Plot mode: no rectangle multi-select — handle click directly.
                if self.hovered_tile is not None:
                    self._handle_expand_click(self.hovered_tile)
                else:
                    self.pending_buy = None
                    self._clear_selection()
                return
            self.drag_selecting = True
            self.drag_rect_start = (x, y)
            self.drag_rect_end = (x, y)
            self._drag_moved = False
            self._pressed_tile = self.hovered_tile
            self.pending_buy = None
            self.plant_prompt = None

    def _screen_to_world_hit(self, sx, sy):
        w, h = self.wnd.size
        aspect = w / h
        nx = (2.0 * sx / w) - 1.0
        ny = 1.0 - (2.0 * sy / h)
        origin, direction = self.camera.ray_from_screen(nx, ny, aspect)
        return pick_tile_by_plane_id(origin, direction, self.generator.tiles_by_id)

    def _update_drag_select(self, x, y):
        if not self.drag_selecting:
            return
        self.drag_rect_end = (x, y)
        if abs(x - self.drag_rect_start[0]) > 3 or abs(y - self.drag_rect_start[1]) > 3:
            self._drag_moved = True

    def _rect_select_screen(self):
        """Select all visible tiles whose top-center projects inside the pixel rect."""
        x0, y0 = self.drag_rect_start
        x1, y1 = self.drag_rect_end
        rx0, rx1 = sorted((x0, x1))
        ry0, ry1 = sorted((y0, y1))

        w, h = self.wnd.size
        aspect = w / h
        mvp = self.camera.mvp(aspect)

        from engine.ui.popup import world_to_screen

        for t in self.selected_tiles:
            t.set_selected(False)
        self.selected_tiles.clear()

        for tile in self.generator.tiles:
            if not (tile.owned or tile.expand_candidate):
                continue
            pos = world_to_screen((tile.x, 0.5, tile.z), mvp, w, h)
            if pos is None:
                continue
            sx, sy = pos
            if rx0 <= sx <= rx1 and ry0 <= sy <= ry1:
                tile.set_selected(True)
                self.selected_tiles.append(tile)

    def _finish_drag_select(self):
        if not self.drag_selecting:
            return
        moved = self._drag_moved
        start = self.drag_rect_start
        self.drag_selecting = False
        self._drag_moved = False

        if moved:
            self._rect_select_screen()
            self.drag_rect_start = None
            self.drag_rect_end = None
            if self.selected_tiles:
                self.multi_origin = self.selected_tiles[0]
                if self.mode == "plant":
                    self.plant_prompt = {"tiles": list(self.selected_tiles)}
                elif self.mode == "harvest":
                    self._harvest_selected()
            return

        self.drag_rect_start = None
        self.drag_rect_end = None
        # Treated as a click at the press location.
        tile = self._pressed_tile
        if tile is None:
            tile = self._screen_to_world_hit(*start)
        self._pressed_tile = None
        if tile is None:
            self._clear_selection()
            return
        if self.mode == "plot":
            self._handle_expand_click(tile)
        elif self.mode == "plant":
            self._handle_plant_select(tile)
        elif self.mode == "harvest":
            self._select_tile(tile)
            self._handle_harvest_click(tile)

    def _handle_plant_select(self, tile, shift=False):
        """Single-tile plant selection; opens the crop picker."""
        if not tile.owned:
            self.status_message = "You can only plant on owned tiles"
            return
        self._clear_selection()
        tile.set_selected(True)
        self.selected_tiles = [tile]
        self.plant_prompt = {"tiles": list(self.selected_tiles)}
        self.status_message = ""

    def _harvest_selected(self):
        """Harvest all mature crops in the current selection."""
        mature = [t for t in self.selected_tiles
                  if t.owned and t.crop is not None and t.crop.is_mature]
        if not mature:
            self.status_message = "No ready crops in selection"
            return
        total_items = 0
        total_money = 0
        for tile in mature:
            crop = tile.crop
            tile.crop = None
            self._remove_crop_visuals(tile)
            if not self._crop_survives():
                continue
            items = crop.yield_amount
            payout = crop.value(self._sell_multiplier())
            self.economy.earn(payout)
            self.run.record_harvested(items, payout)
            total_items += items
            total_money += payout
        self._clear_selection()
        self.status_message = f"Harvested {total_items} items for ${total_money}"

    def _plant_selected(self, crop_id):
        tiles = [t for t in self.selected_tiles if t.owned and t.crop is None]
        if not tiles:
            self.status_message = "No empty owned tiles to plant"
            return
        data = CROP_DATA[crop_id]
        total = data["cost"] * len(tiles)
        if not self.economy.can_afford(total):
            self.status_message = f"Need ${total} to plant {len(tiles)}x {data['name']}"
            return
        self.economy.spend(total)
        for tile in tiles:
            tile.crop = Crop(crop_id)
            self._plant_visuals(tile)
        self.run.record_planted(len(tiles))
        self.status_message = f"Planted {len(tiles)}x {data['name']} (${total})"
        self.plant_prompt = None
        self._clear_selection()
        self._save_game()

    def _set_mode(self, mode):
        self.mode = mode
        self.pending_buy = None
        self.plant_prompt = None
        self.drag_selecting = False
        self.drag_rect_start = None
        self.drag_rect_end = None
        self._pressed_tile = None
        self._drag_moved = False
        self._clear_selection()
        self.expansion.clear()
        self.status_message = ""

    def _handle_expand_click(self, tile):
        if not self.expansion.is_allowed(tile):
            self.pending_buy = None
            if tile.owned:
                self._select_tile(tile)
                self.status_message = f"Selected {tile.tile_id}"
            else:
                self.status_message = "Select an owned tile to see expansion options"
            return

        if self.pending_buy is not tile:
            self.pending_buy = tile
            cost = self.expansion.cost_for(tile)
            self.status_message = f"{tile.tile_id} costs ${cost} — click again to buy"
            return

        cost = self.expansion.cost_for(tile)
        if not self.economy.can_afford(cost):
            self.status_message = f"Need ${cost} to buy {tile.tile_id}"
            return
        cheapest = min(d["cost"] for d in CROP_DATA.values())
        if self.economy.money - cost < cheapest:
            self.status_message = (
                f"Keep ${cheapest} in reserve for seeds before expanding."
            )
            return

        success, cost = self.expansion.try_buy(tile, self.economy)
        self.pending_buy = None
        if success:
            self._select_tile(tile)
            self.status_message = f"Bought {tile.tile_id} for ${cost}"
        else:
            self.status_message = f"Need ${cost} to buy {tile.tile_id}"

    def _sell_multiplier(self):
        return self.active_event.sell_multiplier if self.active_event else 1.0

    def _crop_survives(self):
        """Drought check: returns False if the crop is lost before harvest."""
        chance = self.active_event.death_chance if self.active_event else 0.0
        return not (chance > 0 and self.rng.random() < chance)

    def _handle_harvest_click(self, tile):
        self._select_tile(tile)
        if not tile.owned or tile.crop is None:
            self.status_message = "Nothing to harvest here"
            return
        crop = tile.crop
        tile.crop = None
        self._remove_crop_visuals(tile)
        if not self._crop_survives():
            self.status_message = f"{crop.name} withered before harvest!"
            return
        if not crop.is_mature:
            self.economy.earn(crop.cost)
            self.status_message = f"{crop.name} not ready — refunded ${crop.cost}"
            return
        items = crop.yield_amount
        payout = crop.value(self._sell_multiplier())
        self.economy.earn(payout)
        self.run.record_harvested(items, payout)
        self.status_message = f"Harvested {items}x {crop.name} for ${payout}"

    def _select_tile(self, tile):
        self._clear_selection()
        tile.set_selected(True)
        self.selected_tiles = [tile]
        self.multi_origin = tile

    def _clear_selection(self):
        for t in self.selected_tiles:
            t.set_selected(False)
        self.selected_tiles.clear()
        self.multi_origin = None

    def on_mouse_release_event(self, x, y, button):
        self.imgui.mouse_release_event(x, y, button)
        if button in (2, 3):
            self.mouse_pan = False
        if button == 1 and self.drag_selecting:
            self._update_drag_select(x, y)
            self._finish_drag_select()

    def on_mouse_drag_event(self, x, y, dx, dy):
        self.imgui.mouse_drag_event(x, y, dx, dy)
        if self.state == GameState.PLAYING and self.mouse_pan:
            self.camera.rotate(dx, dy, self._frametime)
        if self.drag_selecting:
            self._update_drag_select(x, y)

    def on_mouse_scroll_event(self, xoffset, yoffset):
        self.imgui.mouse_scroll_event(xoffset, yoffset)
        if self.state == GameState.PLAYING:
            self.camera.zoom(yoffset)

    def on_mouse_position_event(self, x, y, dx, dy):
        self.imgui.mouse_position_event(x, y, dx, dy)
        self.mouse_x = x
        self.mouse_y = y

    def on_close(self):
        self._save_game()

    def on_render(self, time, frametime):
        self._frametime = frametime
        dt = frametime

        if self.state == GameState.MENU:
            self._render_menu()
        elif self.state == GameState.PLAYING:
            self._render_playing(dt)
        elif self.state == GameState.DAY_END:
            self._render_playing(dt, update_world=False, show_ui=False)
            self._draw_day_end()
        elif self.state == GameState.PAUSED:
            self._render_playing(dt, update_world=False, show_ui=False)
            self._draw_pause()
        elif self.state == GameState.FINISHED:
            self._render_playing(dt, update_world=False, show_ui=False)
            self._draw_finished()
        elif self.state == GameState.LEADERBOARD:
            self._render_leaderboard()
        else:
            self._render_playing(dt, update_world=False)

    def _render_menu(self):
        w, h = self.wnd.size
        self.sky.set_time(self.time_of_day.current)
        self.ctx.clear(0.1, 0.1, 0.1, 1.0)
        self.sky.render()

        self._frametime = 1.0 / 60.0

        imgui.new_frame()
        io = imgui.get_io()
        action = draw_main_menu(io, has_save=self._has_active_save())
        if action == "new":
            self._start_new_game()
        elif action == "load":
            self._load_game()
        elif action == "leaderboard":
            self._open_leaderboard()
        elif action == "exit":
            self.wnd.close()
        imgui.render()
        self.imgui.render(imgui.get_draw_data())

    def _load_game(self):
        data = savegame.read_save(self.base_dir)
        if data is None:
            return
        self._reset_world_state()
        self.seed = data.get("seed", self.seed)
        self.rng = random.Random(self.seed)
        self.active_event = events.Event.from_dict(data.get("event"))
        self.used_events = set(data.get("used_events", []))

        self.time_of_day = TimeOfDay(data.get("time_phase", "Daytime"))
        self.time_of_day.day = int(data.get("day", 1))

        self.economy.money = float(data.get("money", self.economy.money))
        self.run = Run.from_dict(data.get("run", {}))

        owned = [(int(c[0]), int(c[1])) for c in data.get("owned", [])]
        if owned:
            reach = max(max(abs(ix), abs(iz)) for ix, iz in owned)
            radius = max(5, reach + 3)
            self.generator.circle_grid(radius, owned_radius=0)

        owned_set = set(owned)
        for ix, iz in owned_set:
            tile = self.generator.tiles_by_id.get((ix, iz))
            if tile is not None:
                tile.set_owned(True)

        for ix, iz, crop_id, elapsed in data.get("crops", []):
            tile = self.generator.tiles_by_id.get((int(ix), int(iz)))
            if tile is None or not tile.owned:
                continue
            tile.crop = Crop(crop_id, elapsed=float(elapsed))
            self._plant_visuals(tile)

        self.state = GameState.PLAYING

    def _has_active_save(self):
        return savegame.has_active_save(self.base_dir)

    def _serialize(self):
        owned = []
        crops = []
        for tile in self.generator.tiles:
            if not tile.owned:
                continue
            ix, iz = tile.grid_pos()
            owned.append([ix, iz])
            if tile.crop is not None:
                crops.append([ix, iz, tile.crop.id, tile.crop.elapsed])
        return {
            "seed": self.seed,
            "day": self.time_of_day.day,
            "time_phase": self.time_of_day.current,
            "money": self.economy.money,
            "owned": owned,
            "crops": crops,
            "run": self.run.to_dict(),
            "event": self.active_event.to_dict() if self.active_event else None,
            "used_events": sorted(self.used_events),
        }

    def _save_game(self):
        if self.state not in (GameState.PLAYING, GameState.DAY_END):
            return
        try:
            savegame.write_save(self.base_dir, self._serialize())
        except OSError:
            logging.exception("Failed to write save game")

    def _open_leaderboard(self):
        self._confirming_clear = False
        self.state = GameState.LEADERBOARD

    def _render_leaderboard(self):
        self.sky.set_time(self.time_of_day.current)
        self.ctx.clear(0.1, 0.1, 0.1, 1.0)
        self.sky.render()

        self._frametime = 1.0 / 60.0
        imgui.new_frame()
        io = imgui.get_io()

        entries = leaderboard.sorted_entries(self.base_dir)
        action = draw_leaderboard(io, entries)
        if getattr(self, "_confirming_clear", False):
            answer = draw_leaderboard_confirm(io)
            if answer == "yes":
                leaderboard.clear(self.base_dir)
                self._confirming_clear = False
            elif answer == "no":
                self._confirming_clear = False
        elif action == "back":
            self.state = GameState.MENU
        elif action == "clear":
            self._confirming_clear = True

        imgui.render()
        self.imgui.render(imgui.get_draw_data())

    def _render_playing(self, dt, update_world=True, show_ui=True):
        if update_world:
            keys = self.wnd.keys
            if keys.W in self.keys:
                self.camera.move_forward(dt)
            if keys.S in self.keys:
                self.camera.move_backward(dt)
            if keys.A in self.keys:
                self.camera.move_left(dt)
            if keys.D in self.keys:
                self.camera.move_right(dt)

            if self.time_of_day.update(dt):
                self._end_day()
                return
            self.sky.set_time(self.time_of_day.current)
            self._update_crop_growth(dt)

        w, h = self.wnd.size
        aspect = w / h
        mvp = self.camera.mvp(aspect)

        if update_world:
            nx = (2.0 * self.mouse_x / w) - 1.0
            ny = 1.0 - (2.0 * self.mouse_y / h)

            origin, direction = self.camera.ray_from_screen(nx, ny, aspect)
            hit = pick_tile_by_plane_id(origin, direction, self.generator.tiles_by_id)
            if hit is not None and not (hit.owned or hit.expand_candidate):
                hit = None

            if hit != self.hovered_tile:
                if self.hovered_tile and self.hovered_tile not in self.selected_tiles:
                    self.hovered_tile.set_hovered(False)
                if hit:
                    hit.set_hovered(True)
                self.hovered_tile = hit

            sel = self.selected_tiles[0] if self.selected_tiles else None
            self.expansion.refresh(sel, self.generator, self.mode == "plot")
            if self.pending_buy is not None and not self.expansion.is_allowed(self.pending_buy):
                self.pending_buy = None

        self.ctx.clear(0.1, 0.1, 0.1, 1.0)
        self.sky.render()

        sel = self.selected_tiles[0] if self.selected_tiles else None
        self.generator.render_all(mvp, selected_tile=sel, hovered_tile=self.hovered_tile)
        self._render_models(mvp)

        if show_ui:
            self._draw_ui(mvp, w, h)

    def _draw_ui(self, mvp, w, h):
        imgui.new_frame()

        io = imgui.get_io()
        requested = draw_mode_bar(io, self.mode)
        if requested and requested != self.mode:
            self._set_mode(requested)

        buy_cost = None
        if self.hovered_tile and not self.hovered_tile.owned and self.expansion.is_allowed(self.hovered_tile):
            buy_cost = self.expansion.cost_for(self.hovered_tile)
        draw_hud(io, self.economy, self.time_of_day, self.hovered_tile, len(self.selected_tiles),
                 mode=self.mode, status_message=self.status_message, buy_cost=buy_cost)
        draw_event_box(io, self.active_event)

        if buy_cost is not None and self.hovered_tile is not None:
            price_tag(self.hovered_tile, mvp, w, h, buy_cost,
                      affordable=self.economy.can_afford(buy_cost))

        if (self.hovered_tile is not None and self.hovered_tile.owned
                and self.hovered_tile.crop is not None):
            crop_status_tag(self.hovered_tile, mvp, w, h)

        if self.mode == "plant" and self.plant_prompt:
            prompt = self.plant_prompt
            prompt["tiles"] = [t for t in self.selected_tiles if t.owned]
            if not prompt["tiles"]:
                self.plant_prompt = None
            elif len(prompt["tiles"]) == 1:
                r = single_tile_popup(prompt["tiles"][0], mvp, w, h)
                if r and r["action"] == "plant":
                    self._plant_selected(r["crop"])
            else:
                r = multi_tile_popup(prompt["tiles"], mvp, w, h)
                if r and r["action"] == "plant":
                    self._plant_selected(r["crop"])

        self._draw_selection_rect()

        imgui.render()
        self.imgui.render(imgui.get_draw_data())

    def _draw_selection_rect(self):
        if not self.drag_selecting or not self._drag_moved:
            return
        x0, y0 = self.drag_rect_start
        x1, y1 = self.drag_rect_end
        draw = imgui.get_foreground_draw_list()
        draw.add_rect_filled(ImVec2(min(x0, x1), min(y0, y1)),
                             ImVec2(max(x0, x1), max(y0, y1)),
                             imgui.color_convert_float4_to_u32(ImVec4(0.3, 0.7, 1.0, 0.18)))
        draw.add_rect(ImVec2(min(x0, x1), min(y0, y1)),
                      ImVec2(max(x0, x1), max(y0, y1)),
                      imgui.color_convert_float4_to_u32(ImVec4(0.4, 0.8, 1.0, 0.9)),
                      0.0, 1.5)

    def _update_crop_growth(self, dt):
        grow_mult = self.active_event.grow_multiplier if self.active_event else 1.0
        for tile in self.generator.tiles:
            if tile.owned and tile.crop is not None and not tile.crop.is_mature:
                tile.crop.grow(dt, grow_mult)
                pair = self.placed.get(tile.tile_id)
                if pair is not None:
                    pair[1].set_scale(tile.crop.scale)

    def _auto_harvest_all(self):
        """Harvest every remaining crop on owned tiles into the current day.

        Mature crops sell for their value; unfinished crops are refunded their
        planting cost instead of being sold at a reduced price.
        """
        for tile in self.generator.tiles:
            if tile.owned and tile.crop is not None:
                crop = tile.crop
                tile.crop = None
                self._remove_crop_visuals(tile)
                if not self._crop_survives():
                    continue
                if crop.is_mature:
                    items = crop.yield_amount
                    payout = crop.value(self._sell_multiplier())
                    self.economy.earn(payout)
                    self.run.record_harvested(items, payout)
                else:
                    self.economy.earn(crop.cost)

    def _daily_grant(self, day):
        """Money granted at the end of the given day (starts $50, grows daily)."""
        return 50 + 25 * (day - 1)

    def _end_day(self):
        self._auto_harvest_all()
        grant = self._daily_grant(self.run.day)
        self.economy.earn(grant)
        self.run.current.money_earned += grant
        self.day_summary = self.run.end_day()
        self.day_summary["grant"] = grant
        self.day_summary["totals"] = self.run.totals()
        self.day_summary["day"] = self.run.day
        self.day_summary["is_last_day"] = self.run.is_last_day
        self._save_game()
        self.state = GameState.DAY_END

    def _advance_day(self):
        self.run.advance_day()
        if self.run.is_finished:
            try:
                leaderboard.add_entry(self.base_dir, self.economy.money,
                                      self.run.totals(), seed=self.seed)
            except OSError:
                logging.exception("Failed to record leaderboard entry")
            savegame.delete_save(self.base_dir)
            self.state = GameState.FINISHED
            return
        self.time_of_day.set("Morning")
        self.active_event = events.roll_event(self.run.day, self.rng, self.used_events)
        if self.active_event is not None:
            self.used_events.add(self.active_event.id)
        self.day_summary = None
        self.state = GameState.PLAYING
        self._save_game()

    def _draw_pause(self):
        imgui.new_frame()
        io = imgui.get_io()
        dw, dh = io.display_size
        pw, ph = 360, 320
        imgui.set_next_window_pos(ImVec2((dw - pw) * 0.5, (dh - ph) * 0.5), imgui.Cond_.always)
        imgui.set_next_window_bg_alpha(0.85)
        imgui.begin("##pause", False,
                    imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                    imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_collapse)
        imgui.set_window_size(ImVec2(pw, ph))
        text_colored("Paused", 1.0, 0.85, 0.35, 1.0)
        imgui.separator()
        imgui.spacing()
        action = None
        if imgui.button("Resume", ImVec2(-1, 44)):
            action = "resume"
        imgui.spacing()
        if imgui.button("Save & Exit to Menu", ImVec2(-1, 44)):
            action = "menu"
        imgui.spacing()
        if imgui.button("Exit Game", ImVec2(-1, 44)):
            action = "exit"
        imgui.end()
        imgui.render()
        self.imgui.render(imgui.get_draw_data())
        if action == "resume":
            self.state = GameState.PLAYING
        elif action == "menu":
            self._save_game()
            self._return_to_menu()
        elif action == "exit":
            self._save_game()
            self.wnd.close()

    def _draw_day_end(self):
        summary = self.day_summary or {}
        imgui.new_frame()
        clicked = _draw_summary_panel(
            title=f"End of Day {summary.get('day', '?')}",
            lines=[
                ("Crops planted", summary.get("planted", 0)),
                ("Crops harvested", summary.get("harvested", 0)),
                ("Daily grant", f"+${summary.get('grant', 0)}"),
                ("Money earned", f"${summary.get('money_earned', 0)}"),
            ],
            totals=summary.get("totals"),
            button_label="Continue",
        )
        imgui.render()
        self.imgui.render(imgui.get_draw_data())
        if clicked:
            self._advance_day()

    def _draw_finished(self):
        totals = self.run.totals()
        imgui.new_frame()
        clicked = _draw_summary_panel(
            title="Week Complete!",
            lines=[
                ("Final money", f"${self.economy.money:.0f}"),
                ("Total crops planted", totals["planted"]),
                ("Total crops harvested", totals["harvested"]),
                ("Total earned", f"${totals['money_earned']}"),
            ],
            totals=None,
            button_label="Main Menu",
        )
        imgui.render()
        self.imgui.render(imgui.get_draw_data())
        if clicked:
            self._return_to_menu()

    def _return_to_menu(self):
        self.day_summary = None
        self._reset_world_state()
        self.state = GameState.MENU


def _draw_summary_panel(title, lines, totals, button_label):
    io = imgui.get_io()
    dw, dh = io.display_size
    pw, ph = 420, 300
    imgui.set_next_window_pos(ImVec2((dw - pw) * 0.5, (dh - ph) * 0.5),
                              imgui.Cond_.always)
    imgui.set_next_window_bg_alpha(0.8)
    imgui.begin("##summary", False,
                imgui.WindowFlags_.no_title_bar | imgui.WindowFlags_.no_resize |
                imgui.WindowFlags_.no_move | imgui.WindowFlags_.no_collapse)
    imgui.set_window_size(ImVec2(pw, ph))

    text_colored(title, 1.0, 0.85, 0.35, 1.0)
    imgui.separator()
    imgui.spacing()
    for label, value in lines:
        imgui.text(f"{label}: {value}")
    if totals:
        imgui.separator()
        imgui.text(f"Running total harvested: {totals['harvested']}")
        imgui.text(f"Running total earned: ${totals['money_earned']}")
    imgui.spacing()
    imgui.spacing()
    clicked = imgui.button(button_label, ImVec2(-1, 44))
    imgui.end()
    return clicked


if __name__ == "__main__":
    setup_logging()
    run_window_config(App)
