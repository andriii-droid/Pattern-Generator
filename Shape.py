import math
from point import Point
from models.models import ShapeConfig
import numpy as np


class Shape():
    '''generates polygons (regular N-gons, isosceles triangles, and rectangles)'''
    def __init__(self, config: ShapeConfig):
        self.config = config
        self._points: list[Point] = []
        self._polygons: list[list[Point]] = []
        self._uses_custom_polygons = False

    @property
    def vertex_count(self) -> int:
        if self.config.shape_type == 'rectangle':
            return 4
        return int(self.config.shape_type)

    @property
    def _effective_center(self) -> Point:
        # User coordinates use math axes (+X right, +Y up), while internal SVG/canvas uses +Y down
        return self.config.center + Point(self.config.pos_x, -self.config.pos_y)

    def _rotate_math_point(self, x: float, y: float, angle_degrees: float) -> Point:
        '''Rotates a math-space point (+Y up) CCW by angle_degrees and returns an SVG-space Point (+Y down).'''
        angle_rad = math.radians(angle_degrees)
        cos_a = math.cos(angle_rad)
        sin_a = math.sin(angle_rad)
        rx = x * cos_a - y * sin_a
        ry = x * sin_a + y * cos_a
        return Point(rx, -ry)

    def _base_custom_vertices(self) -> list[tuple[float, float]]:
        '''Returns bounding-box-centered vertices in math coordinates (+Y up) for Triangle or Rectangle.'''
        half_w = float(self.config.width) / 2.0
        half_h = float(self.config.height) / 2.0
        if self.config.shape_type == 3:
            # Isosceles triangle pointing straight up at rotation=0
            return [
                (0.0, half_h),
                (-half_w, -half_h),
                (half_w, -half_h),
            ]
        # Axis-aligned rectangle at rotation=0
        return [
            (-half_w, half_h),
            (-half_w, -half_h),
            (half_w, -half_h),
            (half_w, half_h),
        ]

    def generate(self):
        '''Generates shape vertices with optional rotation, repetitions, and intermediate edge points.'''
        self._points = []
        self._polygons = []
        self._uses_custom_polygons = self.config.shape_type in (3, 'rectangle')

        if self._uses_custom_polygons:
            base_vertices = self._base_custom_vertices()
            symmetry_deg = 180.0 if self.config.shape_type == 'rectangle' else 360.0
            angle_step = symmetry_deg / self.config.num_shapes
            for copy_idx in range(self.config.num_shapes):
                angle = self.config.rotation + copy_idx * angle_step
                poly = [self._rotate_math_point(x, y, angle) for x, y in base_vertices]
                if self.config.line_points > 0:
                    poly = self._generate_points_on_shape(poly, self.config.line_points)
                self._polygons.append(poly)
            self._points = [p for poly in self._polygons for p in poly]
        else:
            for angle in np.linspace(0, 360, (self.config.num_shapes * self.vertex_count), endpoint=False):
                # Subtract rotation because SVG polar angles increase clockwise while user rotation is CCW
                self._points.append(Point.from_polar(angle - self.config.rotation, self.config.size))
            if self.config.line_points > 0:
                self._points = self._generate_points_on_shape(self._points, self.config.line_points)
    
    def _generate_points_on_shape(self, points, num_points):
        """
        Generates a list of Point objects evenly spaced between each two points in the given points list
        """
        new_points = []
        for p1, p2 in zip(points, points[1:]+[points[0]]):
            new_points.append(p1)
            for i in range(num_points+1)[1:]:
                t = i / (num_points + 1)
                x1, y1 = p1.cartesian
                x2, y2 = p2.cartesian
                x = x1 + t * (x2 - x1)
                y = y1 + t * (y2 - y1)
                new_points.append(Point(x,y))
        return new_points
    
    def _new_point(self, start_point, length, angle_degrees):
        '''calculates a new Point with a given startpoint lenght and and angle in degrees'''
        x1, y1 = start_point.cartesian
        
        angle_radians = math.radians(angle_degrees)
        
        dx = length * math.cos(angle_radians)
        dy = length * math.sin(angle_radians)
        
        x2 = x1 + dx
        y2 = y1 + dy
        
        return Point(x2, y2)
    
    @property
    def points(self):
        offset = self._effective_center
        if self._uses_custom_polygons:
            return [p + offset for p in self._points]
        rearranged_list = []
        for i in range(self.config.num_shapes):
            rearranged_list.extend(self._points[i::self.config.num_shapes])     
        return [p + offset for p in rearranged_list]
    
    @property
    def sketch_points(self):
        offset = self._effective_center
        if self._uses_custom_polygons:
            if not self._polygons:
                return []
            first_poly = self._polygons[0]
            if self.config.line_points > 0:
                step = (self.config.line_points + 2) % len(first_poly)
                points = [first_poly[0], first_poly[step]]
            else:
                points = first_poly
            return [p + offset for p in points]

        if self.config.line_points > 0:
            step = (self.config.line_points + 2) % len(self._points)
            points = [self._points[0], self._points[step]]
        else:
            points = [p for count, p in enumerate(self._points) if count % self.config.num_shapes == 0]  

        return [p + offset for p in points]
      
    @property
    def points_along_circle(self):
        offset = self._effective_center
        return [p + offset for p in self._points]