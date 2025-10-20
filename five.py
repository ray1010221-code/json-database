import tkinter as tk
from tkinter import ttk
import random
import math

# ---------- Physics utilities ----------
def vec_add(a, b):
    return [a[0] + b[0], a[1] + b[1]]

def vec_sub(a, b):
    return [a[0] - b[0], a[1] - b[1]]

def vec_mul(a, s):
    return [a[0] * s, a[1] * s]

def vec_len(a):
    return math.sqrt(a[0]*a[0] + a[1]*a[1])

# ---------- Body class ----------
class Body:
    def __init__(self, mass, pos, vel, color="white"):
        self.mass = mass
        self.pos = pos[:]
        self.vel = vel[:]
        self.color = color
        self.trail = []

# ---------- Simulator ----------
class NBodySimulator:
    def __init__(self, bodies, G=1.0, softening=0.1):
        self.bodies = bodies
        self.G = G
        self.softening = softening

    def accelerations(self, positions):
        n = len(positions)
        accs = [[0.0, 0.0] for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                r = vec_sub(positions[j], positions[i])
                dist2 = r[0]*r[0] + r[1]*r[1] + self.softening*self.softening
                inv_dist3 = 1.0 / (dist2 * math.sqrt(dist2))
                factor = self.G * self.bodies[j].mass * inv_dist3
                accs[i][0] += r[0] * factor
                accs[i][1] += r[1] * factor
        return accs

    def rk4_step(self, dt):
        n = len(self.bodies)
        pos0 = [b.pos[:] for b in self.bodies]
        vel0 = [b.vel[:] for b in self.bodies]

        acc1 = self.accelerations(pos0)
        k1v = [[a[0]*dt, a[1]*dt] for a in acc1]
        k1x = [[v[0]*dt, v[1]*dt] for v in vel0]

        pos_k2 = [vec_add(pos0[i], vec_mul(k1x[i], 0.5)) for i in range(n)]
        vel_k2 = [vec_add(vel0[i], vec_mul(k1v[i], 0.5)) for i in range(n)]
        acc2 = self.accelerations(pos_k2)
        k2v = [[a[0]*dt, a[1]*dt] for a in acc2]
        k2x = [[v[0]*dt, v[1]*dt] for v in vel_k2]

        pos_k3 = [vec_add(pos0[i], vec_mul(k2x[i], 0.5)) for i in range(n)]
        vel_k3 = [vec_add(vel0[i], vec_mul(k2v[i], 0.5)) for i in range(n)]
        acc3 = self.accelerations(pos_k3)
        k3v = [[a[0]*dt, a[1]*dt] for a in acc3]
        k3x = [[v[0]*dt, v[1]*dt] for v in vel_k3]

        pos_k4 = [vec_add(pos0[i], k3x[i]) for i in range(n)]
        vel_k4 = [vec_add(vel0[i], k3v[i]) for i in range(n)]
        acc4 = self.accelerations(pos_k4)
        k4v = [[a[0]*dt, a[1]*dt] for a in acc4]
        k4x = [[v[0]*dt, v[1]*dt] for v in vel_k4]

        for i in range(n):
            dx = [(k1x[i][0] + 2*k2x[i][0] + 2*k3x[i][0] + k4x[i][0]) / 6.0,
                  (k1x[i][1] + 2*k2x[i][1] + 2*k3x[i][1] + k4x[i][1]) / 6.0]
            dv = [(k1v[i][0] + 2*k2v[i][0] + 2*k3v[i][0] + k4v[i][0]) / 6.0,
                  (k1v[i][1] + 2*k2v[i][1] + 2*k3v[i][1] + k4v[i][1]) / 6.0]

            self.bodies[i].pos[0] += dx[0]
            self.bodies[i].pos[1] += dx[1]
            self.bodies[i].vel[0] += dv[0]
            self.bodies[i].vel[1] += dv[1]

    def total_energy(self):
        ke = 0.0
        pe = 0.0
        n = len(self.bodies)
        for i in range(n):
            v = vec_len(self.bodies[i].vel)
            ke += 0.5 * self.bodies[i].mass * v * v
            for j in range(i+1, n):
                r = vec_sub(self.bodies[i].pos, self.bodies[j].pos)
                dist = math.sqrt(r[0]*r[0] + r[1]*r[1] + self.softening*self.softening)
                pe -= self.G * self.bodies[i].mass * self.bodies[j].mass / dist
        return ke + pe

# ---------- GUI ----------
class App:
    def __init__(self, root):
        self.root = root
        root.title("N 體模擬器 + 砲台")

        self.width = 800
        self.height = 800
        self.canvas = tk.Canvas(root, width=self.width, height=self.height, bg='black')
        self.canvas.grid(row=0, column=0, rowspan=30)

        ctrl = ttk.Frame(root)
        ctrl.grid(row=0, column=1, sticky='nw')

        # 控制項
        ttk.Label(ctrl, text="時間步長 dt:").grid(row=0, column=0, sticky='w')
        self.dt_var = tk.DoubleVar(value=0.01)
        ttk.Entry(ctrl, textvariable=self.dt_var, width=8).grid(row=0, column=1)

        ttk.Label(ctrl, text="引力常數 G:").grid(row=1, column=0, sticky='w')
        self.G_var = tk.DoubleVar(value=1.0)
        ttk.Entry(ctrl, textvariable=self.G_var, width=8).grid(row=1, column=1)

        ttk.Label(ctrl, text="星體數量 N:").grid(row=2, column=0, sticky='w')
        self.N_var = tk.IntVar(value=3)
        ttk.Entry(ctrl, textvariable=self.N_var, width=8).grid(row=2, column=1)

        self.start_btn = ttk.Button(ctrl, text="開始", command=self.start)
        self.start_btn.grid(row=3, column=0, sticky='we')
        self.pause_btn = ttk.Button(ctrl, text="暫停", command=self.pause)
        self.pause_btn.grid(row=3, column=1, sticky='we')
        self.reset_btn = ttk.Button(ctrl, text="重設", command=self.reset)
        self.reset_btn.grid(row=4, column=0, columnspan=2, sticky='we')
        self.random_btn = ttk.Button(ctrl, text="隨機初始條件", command=self.randomize)
        self.random_btn.grid(row=5, column=0, columnspan=2, sticky='we')

        self.trails_var = tk.IntVar(value=1)
        ttk.Checkbutton(ctrl, text="顯示軌跡", variable=self.trails_var).grid(row=6, column=0, columnspan=2)

        ttk.Label(ctrl, text="近距離軟化:").grid(row=7, column=0, sticky='w')
        self.soft_var = tk.DoubleVar(value=0.05)
        ttk.Entry(ctrl, textvariable=self.soft_var, width=8).grid(row=7, column=1)

        self.energy_label = ttk.Label(ctrl, text="能量: 0.0")
        self.energy_label.grid(row=8, column=0, columnspan=2)

        self.mass_frame = ttk.LabelFrame(ctrl, text="質量調整")
        self.mass_frame.grid(row=9, column=0, columnspan=2, sticky='we')

        self.running = False
        self.after_id = None
        self.mass_sliders = []

        self.create_bodies(self.N_var.get())
        self.create_mass_sliders()

        # 砲台
        self.cannon_mass_var = tk.DoubleVar(value=1.0)
        ttk.Label(ctrl, text="砲彈質量").grid(row=10, column=0, sticky='w')
        ttk.Scale(ctrl, from_=0.1, to=100.0, variable=self.cannon_mass_var, orient='horizontal').grid(row=10, column=1, sticky='we')
        self.cannon_pos = [0, -0.9]  # 相對座標
        self.drag_start = None

        self.canvas.bind("<ButtonPress-1>", self.start_drag)
        self.canvas.bind("<B1-Motion>", self.dragging)
        self.canvas.bind("<ButtonRelease-1>", self.release_drag)

        self.draw()

    # ---------- GUI and simulation methods ----------
    def create_bodies(self, N):
        colors = ['cyan', 'magenta', 'yellow', 'orange', 'lime', 'white', 'red', 'blue']
        self.bodies = []
        for i in range(N):
            m = random.uniform(0.5, 3.0)
            pos = [random.uniform(-1.0, 1.0), random.uniform(-1.0, 1.0)]
            vel = [random.uniform(-1.0, 1.0), random.uniform(-1.0, 1.0)]
            c = colors[i % len(colors)]
            self.bodies.append(Body(m, pos, vel, color=c))
        self.sim = NBodySimulator(self.bodies, G=self.G_var.get(), softening=self.soft_var.get())
        self.scale = 200
        self.offset = [self.width/2, self.height/2]

    def create_mass_sliders(self):
        for widget in self.mass_frame.winfo_children():
            widget.destroy()
        self.mass_sliders.clear()
        for i, b in enumerate(self.bodies):
            var = tk.DoubleVar(value=b.mass)
            slider = ttk.Scale(self.mass_frame, from_=0.1, to=10.0, variable=var, orient='horizontal',
                               command=lambda val, idx=i: self.update_mass(idx, val))
            ttk.Label(self.mass_frame, text=f"m{i+1}").grid(row=i, column=0, sticky='w')
            slider.grid(row=i, column=1, sticky='we')
            self.mass_sliders.append(var)

    def update_mass(self, idx, val):
        self.bodies[idx].mass = float(val)

    def start(self):
        if not self.running:
            self.sim.G = self.G_var.get()
            self.sim.softening = self.soft_var.get()
            self.running = True
            self.step()

    def pause(self):
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def step(self):
        dt = float(self.dt_var.get())
        self.sim.rk4_step(dt)

        if self.trails_var.get():
            for b in self.bodies:
                b.trail.append((b.pos[0], b.pos[1]))
                if len(b.trail) > 500:
                    b.trail.pop(0)
        else:
            for b in self.bodies:
                b.trail.clear()

        self.draw()
        energy = self.sim.total_energy()
        self.energy_label.config(text=f"能量: {energy:.6f}")

        if self.running:
            self.after_id = self.root.after(10, self.step)

    def reset(self):
        self.pause()
        self.create_bodies(self.N_var.get())
        self.create_mass_sliders()
        for b in self.bodies:
            b.trail.clear()
        self.draw()

    def randomize(self):
        self.reset()

    def world_to_screen(self, p):
        return (self.offset[0] + p[0]*self.scale, self.offset[1] + p[1]*self.scale)

    def screen_to_world(self, x, y):
        return [(x - self.offset[0])/self.scale, (y - self.offset[1])/self.scale]

    # ---------- Cannon drag methods ----------
    def start_drag(self, event):
        self.drag_start = self.screen_to_world(event.x, event.y)

    def dragging(self, event):
        self.drag_line = (self.cannon_pos[:], self.screen_to_world(event.x, event.y))
        self.draw()

    def release_drag(self, event):
        if self.drag_line:
            start, end = self.drag_line
            vel = vec_sub(end, start)
            mass = self.cannon_mass_var.get()
            self.bodies.append(Body(mass, self.cannon_pos[:], vel, color='red'))
            self.sim.bodies = self.bodies
            self.drag_line = None
            self.draw()

    def draw(self):
        self.canvas.delete('all')
        # 天體軌跡
        for b in self.bodies:
            if len(b.trail) > 1:
                points = []
                for (x, y) in b.trail:
                    sx, sy = self.world_to_screen((x, y))
                    points.extend([sx, sy])
                self.canvas.create_line(points, fill=b.color)
        # 天體本體
        for b in self.bodies:
            x, y = self.world_to_screen(b.pos)
            r = max(3, math.log(b.mass+1)*6)
            self.canvas.create_oval(x-r, y-r, x+r, y+r, fill=b.color)
        # 坐標軸
        self.canvas.create_line(0, self.offset[1], self.width, self.offset[1], fill='#111111')
        self.canvas.create_line(self.offset[0], 0, self.offset[0], self.height, fill='#111111')
        # 砲台線
        if hasattr(self, 'drag_line') and self.drag_line:
            sx, sy = self.world_to_screen(self.drag_line[0])
            ex, ey = self.world_to_screen(self.drag_line[1])
            self.canvas.create_line(sx, sy, ex, ey, fill='red', width=2)

# ---------- Run ----------
if __name__ == '__main__':
    root = tk.Tk()
    app = App(root)
    root.mainloop()
