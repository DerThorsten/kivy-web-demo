'''A kitchen sink of Kivy: a Box2D tumbler of Kivy logo balls, widgets, text,
a long list, painting, bouncing balls, a shader, drum pads and things to drag
around. The same code runs on the desktop (python main.py, Kivy 3.0) and in
the browser (see the README).'''
from glob import glob
from math import degrees
from os.path import basename, dirname, join
from random import random, uniform

import numpy as np
import pyb2d3 as b2d

import kivy
from kivy.animation import Animation
from kivy.app import App
from kivy.clock import Clock
from kivy.core.audio_output import SoundLoader
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import (
    Color, Ellipse, Line, Mesh, PopMatrix, PushMatrix,
    Rectangle, RenderContext, Rotate, Scale, Translate)
from kivy.properties import ListProperty, NumericProperty, StringProperty
from kivy.resources import resource_find
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.popup import Popup
from kivy.uix.stencilview import StencilView
from kivy.uix.widget import Widget
from kivy.utils import platform

HERE = dirname(__file__) or '.'
WORDS = ('amber basil cedar dune ember fjord grove haze iris jade kelp lime '
         'moss nova opal pine quartz reef sage tide umber vale wren zest'
         ).split()

PLASMA = '''
$HEADER$
uniform float time;
uniform vec2 touch;

void main(void) {
    vec2 p = tex_coord0 * 6.0;
    float d = distance(tex_coord0, touch);
    float v = sin(p.x + time) + sin(p.y * 1.3 - time * 0.7)
        + sin((p.x + p.y) * 0.7 + time * 1.3) + sin(d * 14.0 - time * 3.0);
    gl_FragColor = vec4(0.5 + 0.5 * sin(v * 1.5 + vec3(0.0, 2.1, 4.2)), 1.0);
}
'''

LOGO = 'data/logo/kivy-icon-128.png'
BOX = 10.0  # half the tumbler's size, in meters
WALL = 0.5  # half a wall's thickness
BALLS = 130
RADIUS = 0.7  # of a ball
STEP = 1 / 60  # fixed physics step


class PaintArea(StencilView):
    '''Draw with the mouse or a finger: a line per touch.'''
    hue = NumericProperty(0.55)
    pen = NumericProperty(3)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        with self.canvas:
            Color(self.hue, 0.8, 1, mode='hsv')
            touch.ud['line'] = Line(points=touch.pos, width=self.pen)
        touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is self:
            touch.ud['line'].points += touch.pos

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)


class Balls(Widget):
    '''Balls with gravity: every touch throws in some more.'''
    count = NumericProperty(0)
    gravity = NumericProperty(1200)

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.balls = []  # [x, y, vx, vy, radius, ellipse]
        Clock.schedule_interval(self.update, 0)

    def spawn(self, x, y, n=8):
        with self.canvas:
            for _ in range(n):
                radius = uniform(8, 22)
                Color(random(), 0.7, 1, mode='hsv')
                ellipse = Ellipse(size=(2 * radius, 2 * radius))
                self.balls.append([x, y, uniform(-400, 400),
                                   uniform(100, 700), radius, ellipse])
        self.count = len(self.balls)

    def clear(self):
        self.canvas.clear()
        self.balls = []
        self.count = 0

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        self.spawn(*touch.pos)
        return True

    on_touch_move = on_touch_down

    def update(self, dt):
        if not self.get_root_window():  # another screen is shown
            return
        dt = min(dt, 1 / 30)
        left, bottom, right, top = self.x, self.y, self.right, self.top
        for ball in self.balls:
            x, y, vx, vy, radius, ellipse = ball
            vy -= self.gravity * dt
            x += vx * dt
            y += vy * dt
            if x < left + radius:
                x, vx = left + radius, -vx * 0.85
            elif x > right - radius:
                x, vx = right - radius, -vx * 0.85
            if y < bottom + radius:
                y, vy, vx = bottom + radius, -vy * 0.85, vx * 0.99
            elif y > top - radius:
                y, vy = top - radius, -vy * 0.85
            ball[:4] = x, y, vx, vy
            ellipse.pos = x - radius, y - radius


class Plasma(Widget):
    '''A fragment shader over the widget; it follows the touch.'''

    def __init__(self, **kwargs):
        self.canvas = RenderContext(
            use_parent_projection=True, use_parent_modelview=True,
            use_parent_frag_modelview=True)
        self.canvas.shader.fs = PLASMA
        with self.canvas:
            self.rect = Rectangle()
        super().__init__(**kwargs)
        self.canvas['touch'] = (0.5, 0.5)
        self.bind(pos=self.layout, size=self.layout)
        Clock.schedule_interval(self.update, 0)

    def layout(self, *args):
        self.rect.pos, self.rect.size = self.pos, self.size

    def update(self, dt):
        self.canvas['time'] = Clock.get_boottime()

    def on_touch_move(self, touch):
        if self.collide_point(*touch.pos):
            self.canvas['touch'] = (
                (touch.x - self.x) / self.width,
                1 - (touch.y - self.y) / self.height)
            return True

    on_touch_down = on_touch_move


class Tumbler(StencilView):
    '''A Box2D tumbler (as pyb2d3's sample): a turning box full of Kivy logo
    balls. Drag the box or the balls (a finger each), tap the empty space for
    a blast.'''
    speed = NumericProperty(0.5)  # of the box, radians per second

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        logo = CoreImage(resource_find(LOGO), mipmap=True).texture
        self.uv = np.array(logo.tex_coords, np.float32).reshape(4, 2)
        self.corners = np.array([(-1, -1), (1, -1), (1, 1), (-1, 1)],
                                np.float32) * RADIUS
        with self.canvas:
            PushMatrix()
            self.origin, self.zoom = Translate(), Scale(1)
            PushMatrix()
            self.turn = Rotate()
            Color(0.33, 0.6, 0.95)
            for x, y, w, h in ((-BOX - WALL, -BOX - WALL, 2 * WALL, 2 * BOX + 2 * WALL),
                               (BOX - WALL, -BOX - WALL, 2 * WALL, 2 * BOX + 2 * WALL),
                               (-BOX, -BOX - WALL, 2 * BOX, 2 * WALL),
                               (-BOX, BOX - WALL, 2 * BOX, 2 * WALL)):
                Rectangle(pos=(x, y), size=(w, h))
            PopMatrix()
            Color(1, 1, 1)
            self.mesh = Mesh(mode='triangles', texture=logo)
            PopMatrix()
        quads = np.arange(BALLS, dtype=np.uint16)[:, None] * 4
        self.mesh.indices = (quads + np.array([0, 1, 2, 2, 3, 0], np.uint16)).ravel()
        self.drags, self.clock, self.scale = {}, 0, 1
        self.reset()
        self.bind(pos=self.layout, size=self.layout)
        Clock.schedule_interval(self.update, 0)

    def layout(self, *args):
        '''the box in the middle, turning it never leaves the widget'''
        self.scale = min(self.width, self.height) / (2.9 * (BOX + WALL))
        self.origin.xy = self.center
        self.zoom.xyz = self.scale, self.scale, 1

    def reset(self):
        '''a new world: the box and the balls in it'''
        for drag in self.drags.values():
            drag.end()
        self.drags.clear()
        self.world = b2d.World(gravity=(0, -10))
        # a dynamic box, pinned at its center, turned by a motor that is weak
        # enough to be held or pushed by a drag
        self.box = self.world.create_dynamic_body(position=(0, 0), angular_damping=0.5)
        for hx, hy, center in ((WALL, BOX + WALL, (-BOX, 0)), (WALL, BOX + WALL, (BOX, 0)),
                               (BOX, WALL, (0, -BOX)), (BOX, WALL, (0, BOX))):
            self.box.create_shape(b2d.shape_def(density=2.0, material=b2d.surface_material(
                friction=0.5, restitution=0.3)), b2d.box(hx, hy, center=center))
        self.motor = self.world.create_revolute_joint(
            body_a=self.world.create_static_body(), body_b=self.box,
            enable_motor=True, motor_speed=self.speed, max_motor_torque=20000.0)
        spacing = 2.1 * RADIUS
        columns = int((2 * BOX - 2 * WALL) / spacing)
        start = -BOX + WALL + RADIUS
        positions = [(start + spacing * (i % columns) + uniform(-0.05, 0.05),
                      start + spacing * (i // columns)) for i in range(BALLS)]
        self.balls, _ = self.world.create_bodies(np.array(positions), b2d.shape_def(
            density=1.0, material=b2d.surface_material(friction=0.4, restitution=0.3)),
            b2d.circle(radius=RADIUS))

    def on_speed(self, *args):
        if hasattr(self, 'motor'):
            self.motor.target_motor_speed = self.speed

    def to_world(self, touch):
        return ((touch.x - self.center_x) / self.scale,
                (touch.y - self.center_y) / self.scale)

    def on_touch_down(self, touch):
        if not self.collide_point(*touch.pos):
            return False
        point = self.to_world(touch)
        drag = b2d.MouseDrag(self.world)
        if drag.begin(point) is None:  # empty space: a blast
            self.world.explode(position=point, radius=4, impulse_per_length=5)
        else:  # a drag per finger
            self.drags[touch.uid] = drag
            touch.grab(self)
        return True

    def on_touch_move(self, touch):
        if touch.grab_current is self and touch.uid in self.drags:
            self.drags[touch.uid].update(self.to_world(touch))

    def on_touch_up(self, touch):
        if touch.grab_current is self:
            touch.ungrab(self)
            drag = self.drags.pop(touch.uid, None)
            if drag:
                drag.end()

    def update(self, dt):
        if not self.get_root_window():  # another screen is shown
            return
        self.clock = min(self.clock + dt, 2 * STEP)
        while self.clock >= STEP:
            self.clock -= STEP
            for drag in self.drags.values():
                drag.step(STEP)
            self.world.step(STEP, 4)
        self.turn.angle = degrees(self.box.angle)
        # one textured quad per ball, turned with the ball
        positions = self.balls.position.astype(np.float32)
        angles = self.balls.angle.astype(np.float32)
        c, s = np.cos(angles)[:, None], np.sin(angles)[:, None]
        x, y = self.corners[:, 0], self.corners[:, 1]
        vertices = np.empty((len(positions), 4, 4), np.float32)
        vertices[:, :, 0] = positions[:, :1] + c * x - s * y
        vertices[:, :, 1] = positions[:, 1:] + s * x + c * y
        vertices[:, :, 2:] = self.uv
        self.mesh.vertices = vertices.ravel()


class Pad(Button):
    '''A drum pad: plays its sound, flashes.'''
    filename = StringProperty()
    flash = NumericProperty(0)

    def on_press(self, touch):
        if not hasattr(self, 'sound'):
            self.sound = SoundLoader.load(self.filename)
        if self.sound:
            self.sound.stop()
            self.sound.play()
        self.flash = 1
        Animation(flash=0, duration=0.3).start(self)


class KitchenSinkApp(App):
    title = 'Kivy kitchen sink'
    platform = StringProperty(platform)
    version = StringProperty(kivy.__version__)
    fps = StringProperty('')
    rows = ListProperty()

    def on_start(self):
        self.rows = [
            {'text': f'{i:05d}   {WORDS[i % 24]} {WORDS[i * 7 % 24]} '
                     f'{WORDS[i * 13 % 24]}'} for i in range(10000)]
        self.filter_rows('')
        pads = self.root.ids.pads
        for filename in sorted(glob(join(HERE, 'sounds', '*.wav'))):
            name = basename(filename)[:-4].split('_mm_')[-1].replace('_', ' ')
            pads.add_widget(Pad(text=name, filename=filename))
        Clock.schedule_interval(self.update_fps, 0.5)
        self.pulse(self.root.ids.logo)

    def update_fps(self, dt):
        self.fps = '%d fps   %d x %d' % (
            Clock.get_fps(), Window.width, Window.height)

    def filter_rows(self, text):
        self.root.ids.rows.data = [
            row for row in self.rows if text.lower() in row['text']]

    def pulse(self, widget):
        animation = (Animation(opacity=0.6, duration=1.2, t='in_out_sine')
                     + Animation(opacity=1, duration=1.2, t='in_out_sine'))
        animation.repeat = True
        animation.start(widget)

    def show_popup(self):
        Popup(title='A popup', size_hint=(0.6, 0.4),
              content=Label(text='Click outside to close')).open()

    def spin(self, widget):
        Animation.cancel_all(widget, 'rotation')
        widget.rotation = 0
        Animation(rotation=360, duration=1, t='out_back').start(widget)


if __name__ == '__main__':
    KitchenSinkApp().run()
