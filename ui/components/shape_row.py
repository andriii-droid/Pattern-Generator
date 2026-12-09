from nicegui import ui
from models.models import ShapeConfig
from point import Point

class ShapeRow:
    def __init__(self, on_delete_callback, id, cp_options):
        """
        Represents a single pattern row UI element.
        :param on_delete_callback: A function to call when the delete button is clicked.
        """
        self.id = id
        self.on_delete = on_delete_callback
        
        shape_options = {2: 'Line', 3: 'Triangle', 4: 'Square', 'rectangle': 'Rectangle', 5: 'Pentagon'}

        def handle_type_change(e):
            if e.value == 'line':
                self.line_points.value = 0
                self.num_shapes.value = 20
            elif e.value == 'dotted':
                self.line_points.value = 5
                self.num_shapes.value = 1

        # Use standard 'self.' attributes so other classes can easily read their values
        with ui.column().classes('items-left w-full bg-slate-50 p-3 rounded-lg shadow-sm') as self.row:
            with ui.expansion(value=True).classes('font-semibold text-s text-slate-500 mt-1 w-full') as self.expand:
                with self.expand.add_slot('header'):
                    with ui.row().classes('w-full items-center justify-between'):
                        with ui.row():
                            ui.label(f"Shape {self.id}").classes('text-lg font-medium')
                            self.label = ui.label().classes('font-semibold text-s text-slate-500 mt-1 self-end justify-start')
                        ui.button(icon='delete', on_click=lambda: self.on_delete(self)).props('flat color=red class=mt-auto').on('click.stop')

                with ui.row().classes('items-center w-full'):
                    ui.label('Center').classes('font-semibold text-xs text-slate-500 mt-1 self-start')
                    self.centers = ui.radio(cp_options, value=0).classes('grow').props('inline')
                    self.label.bind_text_from(
                        target_object=self.centers, 
                        target_name='value', 
                        backward=lambda v: f"Centerpoint {v}")
                with ui.row().classes('items-center w-full gap-2'):
                    self.shape = ui.select(label='Shape', options=shape_options, value=3).classes('w-28')
                    self.line_type = ui.select(label="Linetype", options=['line', 'dotted'], value='line').classes('w-26').on_value_change(handle_type_change)
                    self.num_shapes = ui.number(label='Number', value=20, min=1, step=1).classes('w-20') \
                        .bind_visibility_from(self.line_type, 'value', backward=lambda v: v == 'line') 
                    self.line_points = ui.number(label="Points", value=0, min=0, step=1).classes('w-20') \
                        .bind_visibility_from(self.line_type, 'value', backward=lambda v: v == 'dotted')
                    self.size = ui.number(label='Size', value=40, min=1).classes('w-20') \
                        .bind_visibility_from(self.shape, 'value', backward=lambda v: v not in (3, 'rectangle'))
                    self.width = ui.number(label='Width', value=40, min=1, step=1).classes('w-20') \
                        .bind_visibility_from(self.shape, 'value', backward=lambda v: v in (3, 'rectangle'))
                    self.height = ui.number(label='Height', value=40, min=1, step=1).classes('w-20') \
                        .bind_visibility_from(self.shape, 'value', backward=lambda v: v in (3, 'rectangle'))
                    
                    # Simple color hex state stored on the class instance
                    self.hex_color = '#000000'
                    with ui.button(icon='colorize') as self.color_button:
                        ui.color_picker(on_pick=lambda e: self.set_hex_color(e.color))
                    
                    self.offset = ui.slider(min=0, max=1, step=0.01, value=1).classes('w-28')
                    ui.label().bind_text_from(self.offset, 'value').classes('w-6')

                with ui.row().classes('items-center w-full gap-2'):
                    self.pos_x = ui.number(label='X (mm)', value=0, step=1).classes('w-24')
                    self.pos_y = ui.number(label='Y (mm)', value=0, step=1).classes('w-24')
                    self.rotation = ui.number(label='Rot (°)', value=0, step=5).classes('w-24')

    def set_hex_color(self, color: str):
        self.hex_color = color
        self.color_button.style(f'background-color: {color} !important;')

    def get_config(self):
        """Helper method to export the current UI state as shape config object"""
        shape_type = self.shape.value if self.shape.value == 'rectangle' else int(self.shape.value)
        return ShapeConfig(
            shape_type=shape_type,
            num_shapes=int(self.num_shapes.value or 1),
            size=float(self.size.value or 40.0),
            hex_color=self.hex_color,
            offset=float(self.offset.value or 1.0),
            line_points=int(self.line_points.value or 0),
            center=Point(0,0),
            id=self.id,
            center_points=self.centers.value,
            pos_x=float(self.pos_x.value or 0.0),
            pos_y=float(self.pos_y.value or 0.0),
            rotation=float(self.rotation.value or 0.0),
            width=float(self.width.value or 40.0),
            height=float(self.height.value or 40.0),
        )