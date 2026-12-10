import json
from pathlib import Path
from nicegui import ui, events
from point import Point


BASE_CONFIG_DIR = Path(__file__).resolve().parent / "config"
SYSTEM_CONFIG_DIR = BASE_CONFIG_DIR / "system"
CUSTOM_CONFIG_DIR = BASE_CONFIG_DIR / "custom"
CURRENT_CONFIG_PATH = SYSTEM_CONFIG_DIR / "current_config.json"
DEFAULT_CONFIG_PATH = SYSTEM_CONFIG_DIR / "default_config.json"


class JSONConfig():
    def __init__(self):
        '''loads starting config'''
        SYSTEM_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        CUSTOM_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        self.global_controls_list = []
        self.shapes_controls = []
        self.splines_controls = []
        self.on_reset_ui = None

    def add_settings(self, page):
        setting_controls = {
            "Coordinates": page.cord,
            "Gcode X": page.gcode_x,
            "Gcode Y": page.gcode_y,
            "Number Centerpoints": page.num_center_points,
            "Center Offset": page.offset_center,
            "Snap": page.snap,
            "Define Center": page.define_center,
            "Draw points": page.points,
            "Draw lines": page.lines,
            "Draw sketch lines": page.sketch,
        }
        for key, control in setting_controls.items():
            control.config_id = key
            self.global_controls_list.append(control)

    def add_shape(self, shape):
        # Keep Line Type before Number Shapes and Line Points so loading restores exact values
        shape_controls = {
            "Centerpoint": shape.centers,
            "Shape": shape.shape,
            "Line Type": shape.line_type,
            "Number Shapes": shape.num_shapes,
            "Line Points": shape.line_points,
            "Size": shape.size,
            "Width": shape.width,
            "Height": shape.height,
            "X": shape.pos_x,
            "Y": shape.pos_y,
            "Rotation": shape.rotation,
            "Offset": shape.offset,
        }
        controls = []
        for key, control in shape_controls.items():
            control.config_id = key
            controls.append(control)
        self.shapes_controls.append({"row": shape, "controls": controls})

    def remove_shape(self, shape):
        for entry in self.shapes_controls:
            if shape.id == entry["row"].id:
                self.shapes_controls.remove(entry)
                break

    def add_spline(self, spline):
        spline_controls = {
            "Centerpoint": spline.centers,
            "X": spline.pos_x,
            "Y": spline.pos_y,
            "Start Point Angle": spline.points_ui[0]['angle_input'],
            "Start Point Distance": spline.points_ui[0]['dist_input'],
            "Control Point Angle": spline.points_ui[1]['angle_input'],
            "Control Point Distance": spline.points_ui[1]['dist_input'],
            "End Point Angle": spline.points_ui[2]['angle_input'],
            "End Point Distance": spline.points_ui[2]['dist_input'],
            "Number Points": spline.num_points,
        }
        controls = []
        for key, control in spline_controls.items():
            control.config_id = key
            controls.append(control)
        self.splines_controls.append({"row": spline, "controls": controls})

    def remove_spline(self, spline):
        for entry in self.splines_controls:
            if spline.id == entry["row"].id:
                self.splines_controls.remove(entry)
                break

    def _build_config_dict(self) -> dict:
        '''Serializes the current UI state into a config dictionary.'''
        config = {"global_settings": {control.config_id: control.value for control in self.global_controls_list}}
        shapes_config = {}
        splines_config = {}

        for entry in self.shapes_controls:
            row = entry["row"]
            shape_config = {"id": row.id}
            for control in entry["controls"]:
                shape_config[control.config_id] = control.value
            shape_config["Hex Color"] = row.hex_color
            shapes_config[row.id] = shape_config

        for entry in self.splines_controls:
            row = entry["row"]
            spline_config = {"id": row.id}
            for control in entry["controls"]:
                spline_config[control.config_id] = control.value
            splines_config[row.id] = spline_config

        config["shape_config"] = shapes_config
        config["spline_config"] = splines_config
        config["centerpoint_config"] = {i: point.cartesian for i, point in enumerate(self.cp_getter())}
        return config

    def _normalize_custom_filename(self, filename: str) -> str:
        clean = Path(filename.strip()).name
        if not clean:
            raise ValueError("Please enter a config filename.")
        if not clean.lower().endswith(".json"):
            clean += ".json"
        return clean

    def list_custom_configs(self) -> list[str]:
        '''Returns sorted list of custom .json config filenames in config/custom/.'''
        CUSTOM_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        return sorted(p.name for p in CUSTOM_CONFIG_DIR.glob("*.json"))

    def save_current_config(self):
        '''Saves current config to config/system/current_config.json'''
        SYSTEM_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        config = self._build_config_dict()
        with open(CURRENT_CONFIG_PATH, 'w') as f:
            json.dump(config, f, indent=4)
        ui.notify('Config has been saved!', type="positive")

    def save_custom_config(self, filename: str) -> Path | None:
        '''Saves current config to config/custom/<filename>.json'''
        try:
            clean_name = self._normalize_custom_filename(filename)
        except ValueError as ex:
            ui.notify(str(ex), type="warning")
            return None

        CUSTOM_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
        target_path = CUSTOM_CONFIG_DIR / clean_name
        config = self._build_config_dict()
        with open(target_path, 'w') as f:
            json.dump(config, f, indent=4)
        ui.notify(f'Saved to config/custom/{clean_name}', type="positive")
        return target_path

    def load_current_config(self):
        '''loads current config to UI (falls back to default config if missing)'''
        if CURRENT_CONFIG_PATH.exists():
            self._load_config(CURRENT_CONFIG_PATH)
        else:
            self._load_config(DEFAULT_CONFIG_PATH)

    def load_default_config(self):
        '''load default config from config/system/default_config.json'''
        self._load_config(DEFAULT_CONFIG_PATH)
        ui.notify("Default config loaded!", type="positive")

    def load_custom_config(self, filename: str):
        '''loads a custom config from config/custom/<filename>'''
        target_path = CUSTOM_CONFIG_DIR / Path(filename).name
        if not target_path.exists():
            ui.notify(f"Custom config not found: {filename}", type="negative")
            return
        self._load_config(target_path)
        ui.notify(f"Loaded config/custom/{target_path.name}", type="positive")

    def download_custom_config(self, filename: str | None = None):
        '''Saves (if filename given) and downloads a custom config from config/custom/'''
        if filename and filename.strip():
            target_path = self.save_custom_config(filename)
            if target_path is None:
                return
            ui.download.file(str(target_path))
        else:
            self.save_current_config()
            ui.download.file(str(CURRENT_CONFIG_PATH))
            ui.notify('Current config downloaded!', type='positive')

    def download_current_config(self):
        '''downloads current config'''
        self.save_current_config()
        ui.notify('Current config downloaded!', type='positive')
        ui.download.file(str(CURRENT_CONFIG_PATH))

    async def upload_config(self, e: events.UploadEventArguments, save_to_custom: bool = True):
        '''loads an uploaded config JSON into the UI and optionally copies it into config/custom/'''
        try:
            file_content = await e.file.text()
            config_data = json.loads(file_content)
            self._load_config_data(config_data)
            if save_to_custom and getattr(e.file, 'name', None):
                clean_name = self._normalize_custom_filename(e.file.name)
                CUSTOM_CONFIG_DIR.mkdir(parents=True, exist_ok=True)
                with open(CUSTOM_CONFIG_DIR / clean_name, 'w') as f:
                    json.dump(config_data, f, indent=4)
                ui.notify(f"Config loaded and saved to config/custom/{clean_name}", type="positive")
            else:
                ui.notify("Config loaded!", type="positive")
        except json.JSONDecodeError:
            ui.notify("Error: Invalid JSON format.", type="negative")
        except Exception as ex:
            ui.notify(f"An error occurred: {ex}", type="negative")
        finally:
            e.sender.reset()

    def _load_config(self, file: str | Path):
        '''loads specified config file'''
        with open(file, 'r') as f:
            config = json.load(f)
        self._load_config_data(config)

    def _load_config_data(self, config: dict):
        '''applies a parsed config dict to all global controls, centerpoints, shapes, and splines'''
        global_settings = config.get("global_settings", {})
        shape_configs = config.get("shape_config", {})
        spline_configs = config.get("spline_config", {})
        cp_configs = config.get("centerpoint_config")

        for control in self.global_controls_list:
            if control.config_id in global_settings:
                control.value = global_settings[control.config_id]
                control.update()

        self.delete_rows_ui()
        if self.on_reset_ui:
            self.on_reset_ui()
        combined = list(shape_configs.items()) + list(spline_configs.items())
        sorted_pairs = sorted(combined, key=lambda item: int(item[0]))

        for _, val in sorted_pairs:
            if 'Shape' in val:
                self.add_shape_ui()
            else:
                self.add_spline_ui()

        if cp_configs:
            self.cp_setter([Point(*p) for p in cp_configs.values()])
        else:
            self.cp_setter([Point(0, 0)])

        for entry in self.shapes_controls:
            row = entry["row"]
            cfg = shape_configs.get(str(row.id)) or shape_configs.get(row.id)
            if not isinstance(cfg, dict):
                continue

            fallback_size = cfg.get("Size", 40.0)
            defaults = {
                "Width": fallback_size,
                "Height": fallback_size,
                "X": 0.0,
                "Y": 0.0,
                "Rotation": 0.0,
            }
            for control in entry["controls"]:
                key = control.config_id
                if key in cfg:
                    control.value = cfg[key]
                    control.update()
                elif key in defaults:
                    control.value = defaults[key]
                    control.update()

            if "Hex Color" in cfg:
                row.set_hex_color(cfg["Hex Color"])

        for entry in self.splines_controls:
            row = entry["row"]
            cfg = spline_configs.get(str(row.id)) or spline_configs.get(row.id)
            if not isinstance(cfg, dict):
                continue

            defaults = {"X": 0.0, "Y": 0.0}
            for control in entry["controls"]:
                key = control.config_id
                if key in cfg:
                    control.value = cfg[key]
                    control.update()
                elif key in defaults:
                    control.value = defaults[key]
                    control.update()

    def add_callbacks(self, delete_rows, add_shape, add_spline):
        self.delete_rows_ui = delete_rows
        self.add_shape_ui = add_shape
        self.add_spline_ui = add_spline

    def add_cp_callback(self, cp_getter, cp_setter):
        self.cp_getter = cp_getter
        self.cp_setter = cp_setter

    def add_reset_callback(self, callback):
        self.on_reset_ui = callback
