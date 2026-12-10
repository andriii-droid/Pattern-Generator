from nicegui import ui, events
from ui.components.pattern_manager import PatternManagerPage
from ui.components.line_manager import LineManagerPage
from pattern_coordinator import PatternCoordinator
from models.models import FileConfig, DrawingConfig, CenterConfig
from point import Point
import urllib.parse
from json_config import JSONConfig


class DashboardPage():
    '''handles the dashboard'''
    def __init__(self):
        self.config = JSONConfig()
        self.pattern_page = PatternManagerPage(self.update_ui, self.config)
        self.line_page = LineManagerPage(self.pattern_page.id.active_ids)
        self.coordinator = PatternCoordinator(self.pattern_page.update_centers, self.config)

    def build(self):
        '''builds the dashboard'''
        ui.query('body').classes('bg-slate-100')

        # Main layout split into a 2-column grid (Left: Controls, Right: PDF Viewer)
        with ui.grid(columns='1fr 1fr').classes('w-full max-w-6xl mx-auto my-10 gap-6 p-4'):
    
    # LEFT COLUMN: Controls Card
            with ui.card().classes('p-6 shadow-lg rounded-xl bg-white h-fit'):
                with ui.row().classes('w-full items-center justify-between'):
                    ui.label('Pattern Generator').classes('text-2xl font-bold text-slate-800 mb-2')
                    ui.button('Reset', icon='refresh',
                        on_click=self._handle_reset
                        ).props('flat color=red size=md')
                with ui.row().classes('w-full items-center'):
                    ui.button('Generate Pattern', icon='picture_as_pdf', 
                            on_click=lambda: self.coordinator.calculate_and_render(pattern_config=self.pattern_page.get_config(),
                                                                                drawing_config=self.get_drawing_config(),
                                                                                center_config=self.get_center_config())
                            ).classes('w-full').props('color=primary size=md')
                    ui.label('Config').classes('text-lg font-semibold text-slate-700')
                    ui.button('Save', icon='save',
                        on_click=lambda: self.config.save_current_config()
                        ).props('flat color=orange size=md')
                    ui.button('Download', icon='file_download',
                        on_click=self.open_save_custom_dialog
                        ).props('flat color=orange size=md')
                    ui.button('Upload', icon='upload',
                        on_click=self.open_load_custom_dialog
                        ).props('flat color=orange size=md')
                    ui.separator().classes('my-2')
                    self.filename_input = ui.input(label='Filename', placeholder='output', suffix='.pdf/.gcode').classes('w-full mb-4')
                with ui.row().classes('w-full justify-between items-center mb-2'):
                    self.cord = ui.switch('Coordinates', value=False, on_change=lambda e: self.coordinator.draw_cords(bool(e.value)))
                    self.gcode_x = ui.number(label='GCODE X Offset', value=self.coordinator.gcode_offset_x, min=0, step=0.1, on_change=lambda e: setattr(self.coordinator, 'gcode_offset', (e.value, self.gcode_y.value))).classes('w-24')
                    self.gcode_y = ui.number(label='GCODE Y Offset', value=self.coordinator.gcode_offset_y, min=0, step=0.1, on_change=lambda e: setattr(self.coordinator, 'gcode_offset', (self.gcode_x.value, e.value))).classes('w-24')
                
                ui.separator().classes('my-2')
                with ui.row().classes('w-full justify-between items-center mb-2'):
                    ui.label('Center').classes('text-lg font-semibold text-slate-700')
                    self.num_center_points = ui.number(label='Points', value=1, min=0, step=1).classes('w-24')
                    self.snap = ui.switch('Snap', value=True)
                    self.define_center = ui.switch('Define', value=False, on_change=self._toggle_define_center)
                    self.offset_center = ui.switch('Offset', value=False)
                ui.separator().classes('my-2')

                with ui.row().classes('w-full justify-between items-center mb-2'):
                    ui.label('Patterns').classes('text-lg font-semibold text-slate-700')
                    self.points = ui.switch('Points', value=True)
                    self.lines = ui.switch('Lines', value=True)
                    self.sketch = ui.switch('Sketch', value=False)
                ui.separator().classes('my-2')
                
                with ui.row().classes('w-full items-left mb-2'):
                    self.pattern_page.build()
                ui.separator().classes('my-2')

                with ui.row().classes('w-full justify-between items-center mb-2'):
                    ui.label('Lines').classes('text-lg font-semibold text-slate-700')
                ui.separator().classes('my-2')
                with ui.row().classes('w-full items-left mb-2'):
                    self.line_page.build()

                        # RIGHT COLUMN: Preview Card
            with ui.card().classes('p-6 shadow-lg rounded-xl bg-white h-[860px] items-center'):
                
                # Header and Actions row
                with ui.row().classes('w-full justify-between items-center mb-4'):
                    ui.label('Preview').classes('text-2xl font-bold text-slate-800')
                    with ui.row().classes('gap-2'):
                        ui.button('Save PDF', icon='save',
                                on_click=lambda: self.coordinator.export_to_pdf(file_config=self.get_file_config())
                                ).props('flat color=green size=md')
                        ui.button('Save GCODE', icon='playlist_add',
                                on_click=lambda: self.coordinator.export_to_gcode(file_config=self.get_file_config())
                                ).props('flat color=blue size=md')      
                with ui.row().classes('w-full justify-between items-center mb-4'):
                        string_len = ui.label('String').classes('text-slate-800')   
                        string_len.bind_text_from(self.coordinator, 'string_length')    

                raw_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 105 148" width="100%"></svg>'
                blank_bg = f'data:image/svg+xml;utf8,{urllib.parse.quote(raw_svg)}'
                    
                # 2. Assign the click function directly to on_mouse
                self.ii = ui.interactive_image(
                    blank_bg, 
                    cross=False,
                    on_mouse=lambda e: self.coordinator.handle_center((e.image_x, e.image_y), self.num_center_points.value, bool(self.snap.value))).classes('h-full w-auto max-h-[700px] object-contain shadow-md rounded-lg bg-white')
                self.ii.on('loaded', lambda e: self.coordinator.set_canvas_dimensions(e.args))
                self.ii.bind_content_from(self.coordinator, 'canvas_content')

        self._build_custom_config_dialogs()
        self.config.add_reset_callback(self._clear_workspace)
        self.config.add_settings(self)
        self.config.load_current_config()

    def _build_custom_config_dialogs(self):
        '''Builds Save and Load dialogs defaulting to config/custom/.'''
        with ui.dialog() as self.save_custom_dialog, ui.card().classes('w-96 p-5'):
            ui.label('Save / Download Custom Config').classes('text-lg font-bold text-slate-800')
            ui.label('Folder: config/custom/').classes('text-xs text-slate-500 mb-2')
            self.custom_save_name = ui.input(
                label='Config name',
                placeholder='my_pattern',
                suffix='.json',
            ).classes('w-full')
            self.save_existing_container = ui.row().classes('w-full flex-wrap gap-1 mt-1')
            with ui.row().classes('w-full justify-end gap-2 mt-4'):
                ui.button('Cancel', on_click=self.save_custom_dialog.close).props('flat')
                ui.button('Save to Custom', icon='save', on_click=self._handle_save_custom).props('color=orange')
                ui.button('Download', icon='file_download', on_click=self._handle_download_custom).props('outline color=orange')

        with ui.dialog() as self.load_custom_dialog, ui.card().classes('w-96 p-5'):
            ui.label('Load / Upload Custom Config').classes('text-lg font-bold text-slate-800')
            ui.label('Folder: config/custom/').classes('text-xs text-slate-500 mb-2')
            self.custom_load_list = ui.column().classes('w-full gap-1 max-h-60 overflow-y-auto')
            ui.separator().classes('my-3')
            self.save_uploaded_copy = ui.checkbox('Save uploaded file to config/custom/', value=True)
            self.external_uploader = ui.upload(
                auto_upload=True,
                on_upload=self._handle_external_upload,
            ).props('accept=.json').classes('hidden')
            with ui.row().classes('w-full justify-between items-center mt-2'):
                ui.button(
                    'Upload external .json',
                    icon='upload',
                    on_click=lambda: self.external_uploader.run_method('pickFiles'),
                ).props('outline color=primary size=sm')
                ui.button('Close', on_click=self.load_custom_dialog.close).props('flat')

    def open_save_custom_dialog(self):
        if self.filename_input.value and not self.custom_save_name.value:
            self.custom_save_name.value = self.filename_input.value
        self.save_existing_container.clear()
        existing = self.config.list_custom_configs()
        if existing:
            with self.save_existing_container:
                ui.label('Existing:').classes('text-xs text-slate-500 w-full')
                for name in existing:
                    stem = name[:-5] if name.lower().endswith('.json') else name
                    ui.button(
                        name,
                        on_click=lambda s=stem: setattr(self.custom_save_name, 'value', s),
                    ).props('dense flat size=xs color=slate')
        self.save_custom_dialog.open()

    def _handle_save_custom(self):
        saved = self.config.save_custom_config(self.custom_save_name.value or '')
        if saved is not None:
            self.save_custom_dialog.close()

    def _handle_download_custom(self):
        name = (self.custom_save_name.value or '').strip()
        if not name:
            ui.notify('Please enter a config filename.', type='warning')
            return
        self.config.download_custom_config(name)
        self.save_custom_dialog.close()

    def open_load_custom_dialog(self):
        self.custom_load_list.clear()
        files = self.config.list_custom_configs()
        with self.custom_load_list:
            if not files:
                ui.label('No custom configs found in config/custom/').classes('text-sm text-slate-400 italic')
            else:
                for name in files:
                    with ui.row().classes('w-full items-center justify-between bg-slate-50 px-3 py-1 rounded'):
                        ui.label(name).classes('text-sm text-slate-700')
                        ui.button(
                            'Load',
                            icon='folder_open',
                            on_click=lambda n=name: self._handle_load_custom(n),
                        ).props('flat dense color=primary size=sm')
        self.load_custom_dialog.open()

    def _handle_load_custom(self, filename: str):
        self.config.load_custom_config(filename)
        self.load_custom_dialog.close()

    async def _handle_external_upload(self, e: events.UploadEventArguments):
        await self.config.upload_config(e, save_to_custom=bool(self.save_uploaded_copy.value))
        self.load_custom_dialog.close()

    def get_drawing_config(self):
        '''collects drawing config data'''
        return DrawingConfig(
            draw_points=bool(self.points.value),
            draw_lines=bool(self.lines.value),
            draw_sketch=bool(self.sketch.value),
            line_configs=self.line_page.get_config()
        )

    def get_file_config(self):
        '''collects file config data'''
        return FileConfig(
            filename=self.filename_input.value,
            gcode_offset_x=float(self.gcode_x.value),
            gcode_offset_y=float(self.gcode_y.value)
        )
    
    def get_center_config(self):
        '''collects setting config data'''
        return CenterConfig(
            center_points=self.coordinator.center.center_points,
            center_offset=bool(self.offset_center.value)
        )
    
    def update_ui(self):
        self.line_page.update_active_patterns()

    def _clear_workspace(self):
        self.coordinator.clear()
        self.line_page.delete_all_line_selectors()

    def _handle_reset(self):
        self.filename_input.value = ''
        self.config.load_default_config()

    def _toggle_define_center(self):
        '''enables the crosshair'''
        if self.define_center.value:
            self.ii.props('cross="black"')
            self.coordinator.define_center = True
        else:
            self.ii.props(remove='cross')
            self.coordinator.define_center = False


