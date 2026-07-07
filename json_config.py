import json
from nicegui import ui, events
from point import Point


class JSONConfig():
    def __init__(self):
        '''loads starting config'''
        self.global_controls_list = []
        self.shapes_controls = []
        self.splines_controls = []

    def add_settings(self, page):
        setting_controls = {"Coordinates":page.cord,
                    "Gcode X":page.gcode_x,
                    "Gcode Y":page.gcode_y,
                    "Number Centerpoints":page.num_center_points,
                    "Center Offset":page.offset_center,
                    "Snap":page.snap,
                    "Define Center":page.define_center,
                    "Draw points":page.points,
                    "Draw lines":page.lines,
                    "Draw sketch lines":page.sketch}
        for id, control in setting_controls.items():
            control.config_id = id
            self.global_controls_list.append(control)
    
    def add_shape(self, shape):
        shape_controls_list = []
        shape_controls = {"id": shape.id,
                        "Centerpoint": shape.centers,
                        "Shape": shape.shape,
                        "Line Type": shape.line_type,
                        "Number Shapes": shape.num_shapes,
                        "Size": shape.size,
                        "Hex Color": shape.hex_color,
                        "Offset": shape.offset}
        for id, control in shape_controls.items():
            try:
                control.config_id = id
                shape_controls_list.append(control)
            except:
                shape_controls_list.append({id:control})
        self.shapes_controls.append(shape_controls_list)

    def remove_shape(self, shape):
        for shape_control in self.shapes_controls:
            if shape.id == shape_control[0]["id"]:
                self.shapes_controls.remove(shape_control)
                break
    
    def add_spline(self, spline):
        spline_controls_list = []
        spline_controls = {"id": spline.id,
                        "Centerpoint": spline.centers,
                        "Start Point Angle": spline.points_ui[0]['angle_input'],
                        "Start Point Distance": spline.points_ui[0]['dist_input'],
                        "Control Point Angle": spline.points_ui[1]['angle_input'],
                        "Control Point Distance": spline.points_ui[1]['dist_input'],
                        "End Point Angle": spline.points_ui[2]['angle_input'],
                        "End Point Distance": spline.points_ui[2]['dist_input'],                     
                        "Number Points": spline.num_points}
        for id, control in spline_controls.items():
            try:
                control.config_id = id
                spline_controls_list.append(control)
            except:
                spline_controls_list.append({id:control})
        self.splines_controls.append(spline_controls_list)

    def remove_spline(self, spline):
        for spline_control in self.splines_controls:
            if spline.id == spline_control[0]["id"]:
                self.splines_controls.remove(spline_control)
                break
                

    def save_current_config(self):
        '''Saves current config as json to file'''
        ui.notify('Config has been saved!', type="positive")

        config = {"global_settings":{control.config_id:control.value for control in self.global_controls_list}}
        shapes_config = {}
        splines_config = {}
        for shape in self.shapes_controls:
            shape_config = {}
            for control in shape:
                if not isinstance(control, dict):
                     shape_config.update({control.config_id:control.value})
                else:
                    shape_config.update(control)
            shapes_config.update({shape_config["id"]:shape_config})

        for spline in self.splines_controls:
            spline_config = {}
            for control in spline:
                if not isinstance(control, dict):
                     spline_config.update({control.config_id:control.value})
                else:
                    spline_config.update(control)
            splines_config.update({spline_config["id"]:spline_config})


        config.update({"shape_config":shapes_config})
        config.update({"spline_config":splines_config})

        cp_config = {"centerpoint_config":{i:point.cartesian for i, point in enumerate(self.cp_getter())}}
        config.update(cp_config)

        with open('config/current_config.json', 'w') as f:
            json.dump(config, f, indent=4)

    def load_current_config(self):
        '''loads current config to UI'''
        self._load_config("config/current_config.json")


    def load_default_config(self):
        '''load default config'''
        self._load_config("config/default_config.json")
        ui.notify("Default config loaded!", type="positive")

    def download_current_config(self):
        '''downloads current config'''
        ui.notify('Current config downloaded!', type='positive')
        ui.download.file('config/current_config.json')

    async def upload_config(self, e: events.UploadEventArguments):
        '''loads a config to the ui'''
        try:
            file_content = await e.file.text()

            config_data = json.loads(file_content)
            global_settings = config_data["global_settings"]

            for control in self.global_controls_list:
                control.value = global_settings[control.config_id]
                control.update()

        except json.JSONDecodeError:
            ui.notify("Error: Invalid JSON format.", type="negative")
        except Exception as ex:
            ui.notify(f"An error occurred: {ex}", type="negative")
        finally:
            e.sender.reset()
            ui.notify("Config loaded!", type="positive")

    def _load_config(self, file):
        '''loads specified config'''
        global_settings = {}
        with open(file, 'r') as f:
            config = json.load(f)
            global_settings = config["global_settings"]
            shape_configs = config["shape_config"]
            spline_configs = config["spline_config"]
            cp_configs = config["centerpoint_config"]

        
        for control in self.global_controls_list:
            control.value = global_settings[control.config_id]
            control.update()

        self.delete_rows_ui()
        sorted_pairs = sorted((shape_configs | spline_configs).items(), key=lambda item: item[0])
        pat_list = dict(sorted_pairs)       

        for val in pat_list.values():
            if list(val.keys())[2] == 'Shape':
                self.add_shape_ui()
            else:
                self.add_spline_ui()

        self.cp_setter([Point(*p) for p in cp_configs.values()])

        for shape_control in self.shapes_controls:
            id = shape_control[0]["id"]
            config = shape_configs.get(str(id), "Key not found")
            for control in shape_control:
                try:
                    control.value = config[control.config_id]
                    control.update()
                except:
                    pass

        for spline_control in self.splines_controls:
            id = spline_control[0]["id"]
            config = spline_configs.get(str(id), "Key not found")
            for control in spline_control:
                try:
                    control.value = config[control.config_id]
                    control.update()
                except:
                    pass
        # print(list(cp_configs.values()))           



    def add_callbacks(self, delete_rows, add_shape, add_spline):
        self.delete_rows_ui = delete_rows
        self.add_shape_ui = add_shape
        self.add_spline_ui = add_spline

    def add_cp_callback(self, cp_getter, cp_setter):
        self.cp_getter = cp_getter
        self.cp_setter = cp_setter



        
            

