from point import Point

class CenterPoint():
    def __init__(self, coordinator, center_callback):
        self._canvas_content = ''''''
        self.coordinator = coordinator
        self._center_points = [Point(0,0)]
        self._canvas_width_in_mm = 105
        self._canvas_height_in_mm = 148
        self._scale_factor = 1
        self.coordinator.json_config.add_cp_callback(self.cp_config, self.cp_config_setter)
        self.center_callback = center_callback


    def calculate_center_points(self, num_points, canvas_point: Point):
        self._center_points = [Point(0,0)]
        self._center_points.extend(self.calc_shape(canvas_point, num_points))
        self._canvas_content = self.draw_points(self._center_points)
        self.center_callback(([x for x in range(0, len(self.center_points))]))

    def calc_shape(self, startpoint: Point, num_points):
        points = []
        dist = startpoint.polar[1]
        angle_start = startpoint.polar[0]
        if num_points:
            for angle in range(0, 360, int(360 / num_points)):
                points.append(Point.from_polar(distance=dist, angle_degrees=angle + angle_start))
        return points
        
    def draw_points(self, points: list[Point]):
        content = ""
        for count, p in enumerate(points):
            x = p.x + self.coordinator.canvas_dimensions[0]/2
            y = p.y + self.coordinator.canvas_dimensions[1]/2
            content += f'''<circle cx="{x}" cy="{y}" r="1" fill="black" />
            <text x={x+2} y="{y+2}" font-size="10" stroke="red" stroke-width="1">
                {count}
            </text>'''
        return content
    
    def set_canvas_dim(self, dim):
        self._scale_factor = dim[0] / self._canvas_width_in_mm
        self._canvas_content = self.draw_points(self._center_points)
    
    @property
    def center_points(self):
        return [point / self._scale_factor for point in self._center_points]
    
    def cp_config(self):
        return self._center_points
    
    def cp_config_setter(self, points: list[Point]):
        self._center_points = points
        if hasattr(self.coordinator, '_canvas_dim'):
            self._canvas_content = self.draw_points(self._center_points)
        self.center_callback(([x for x in range(0, len(self.center_points))]))

