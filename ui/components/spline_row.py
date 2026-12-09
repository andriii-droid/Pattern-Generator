from nicegui import ui
from models.models import SplineConfig
from point import Point

class SplineRow:
    def __init__(self, on_delete_callback, id, cp_options):
        """
        Represents a single spline configuration row in the UI.
        :param on_delete_callback: A function to call when the delete button is clicked.
        """
        self.id = id
        self.on_delete = on_delete_callback
        
        # We will store the NiceGUI number element instances here to easily read them later
        self.points_ui = []

        with ui.column().classes('items-left w-full bg-slate-50 p-3 rounded-lg shadow-sm') as self.row:
            with ui.expansion(value=True).classes('font-semibold text-s text-slate-500 mt-1 w-full') as self.expand:
                with self.expand.add_slot('header'):
                    with ui.row().classes('w-full items-center justify-between'):
                        with ui.row():
                            ui.label(f"Spline {self.id}").classes('text-lg font-medium')
                            self.label = ui.label().classes('font-semibold text-s text-slate-500 mt-1 self-end justify-start')
                        ui.button(icon='delete', on_click=lambda: self.on_delete(self)).props('flat color=red class=mt-auto').on('click.stop')
                with ui.row().classes('items-center w-full'):
                    with ui.row().classes('items-center w-full'):
                        ui.label('Center').classes('font-semibold text-xs text-slate-500 mt-1 self-start')
                        self.centers = ui.radio(cp_options, value=0).classes('grow').props('inline')
                        self.label.bind_text_from(
                            target_object=self.centers, 
                            target_name='value', 
                            backward=lambda v: f"Centerpoint {v}")
                    with ui.row().classes('items-center w-full gap-2'):
                        self.pos_x = ui.number(label='X (mm)', value=0, step=1).classes('w-24')
                        self.pos_y = ui.number(label='Y (mm)', value=0, step=1).classes('w-24')
                    with ui.row().classes(' w-full'):
                        with ui.column().classes('items-left bg-slate-50 p-3 rounded-lg shadow-sm'):
                            point_labels = ["Start Point", "Control Point", "End Point"]
                            
                            for i in range(3):
                                ui.label(point_labels[i]).classes('font-semibold text-xs text-slate-500 mt-1')
                                with ui.row().classes('gap-2'):
                                    # Generate unique default angles based on your original logic
                                    default_angle = (i - 1) * 45
                                    
                                    angle_input = ui.number(label='Angle', value=default_angle, step=1).classes('w-24')
                                    dist_input = ui.number(label='Distance', value=40, min=1, step=1).classes('w-24')
                                    
                                    # Store references to the active UI elements as a dictionary pair
                                    self.points_ui.append({
                                        'angle_input': angle_input,
                                        'dist_input': dist_input
                                    })
                        with ui.column().classes():
                            self.num_points = ui.number(label="Points", value=2, min=2, step=1).classes('grow self-start')                        

                        
    def get_config(self):
        """Helper method to extract current UI state into spline config object"""
        return SplineConfig(
            num_points=int(self.num_points.value),
            start_point=Point.from_polar(angle_degrees=self.points_ui[0]['angle_input'].value,
                                         distance=self.points_ui[0]['dist_input'].value),
            control_point=Point.from_polar(angle_degrees=self.points_ui[1]['angle_input'].value,
                                         distance=self.points_ui[1]['dist_input'].value),
            end_point=Point.from_polar(angle_degrees=self.points_ui[2]['angle_input'].value,
                                         distance=self.points_ui[2]['dist_input'].value),
            center=Point(0,0),
            id=self.id,
            center_points=self.centers.value,
            pos_x=float(self.pos_x.value or 0.0),
            pos_y=float(self.pos_y.value or 0.0),
            )
        