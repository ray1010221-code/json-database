# n_body_full_fixed_explosions.py
"""
完整 N 體模擬器（Tkinter）
- RK4 積分
- 近距離軟化
- 動態質量滑桿
- 開始 / 暫停 / 重設 / 隨機化
- 軌跡顯示 on/off
- 砲台（瞄準 + 發射，砲彈質量上限 = 2 * 最大天體質量）
- 在畫布放置天體（可指定質量與初速 vx,vy）
- 彈性碰撞（可調 restitution e）
- 漸進式分離（避免低速穿透瞬移）
- 碰撞觸發爆炸動畫 + 爆炸衝擊波（爆炸半徑 & 強度 & 分離參數 可調）
- 能量顯示
"""

import tkinter as tk
from tkinter import ttk
import random
import math

# ---------- Vector utilities ----------
def vec_add(a, b): return [a[0] + b[0], a[1] + b[1]]
def vec_sub(a, b): return [a[0] - b[0], a[1] - b[1]]
def vec_mul(a, s): return [a[0] * s, a[1] * s]
def vec_len(a): return math.hypot(a[0], a[1])
def vec_norm(a):
    L = vec_len(a)
    return [a[0]/L, a[1]/L] if L != 0 else [0.0, 0.0]

# ---------- Body ----------
class Body:
    def __init__(self, mass, pos, vel, color="white"):
        self.mass = mass
        self.pos = pos[:]   # [x,y] in world units
        self.vel = vel[:]   # [vx,vy]
        self.color = color
        self.trail = []

# ---------- Simulator ----------
class NBodySimulator:
    def __init__(self, bodies, G=1.0, softening=0.05, restitution=1.0):
        self.bodies = bodies
        self.G = G
        self.softening = softening
        self.restitution = restitution
        # explosions: list of dicts {pos:[x,y], life:int, max_life:int, radius_world:float}
        self.explosions = []

    def accelerations(self, positions):
        n = len(positions)
        accs = [[0.0, 0.0] for _ in range(n)]
        for i in range(n):
            for j in range(n):
                if i == j: continue
                r = vec_sub(positions[j], positions[i])
                dist2 = r[0]*r[0] + r[1]*r[1] + self.softening*self.softening
                inv_dist3 = 1.0 / (dist2 * math.sqrt(dist2))
                factor = self.G * self.bodies[j].mass * inv_dist3
                accs[i][0] += r[0] * factor
                accs[i][1] += r[1] * factor
        return accs

    def rk4_step(self, dt):
        n = len(self.bodies)
        if n == 0: return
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
            dx = [ (k1x[i][0] + 2*k2x[i][0] + 2*k3x[i][0] + k4x[i][0]) / 6.0,
                   (k1x[i][1] + 2*k2x[i][1] + 2*k3x[i][1] + k4x[i][1]) / 6.0 ]
            dv = [ (k1v[i][0] + 2*k2v[i][0] + 2*k3v[i][0] + k4v[i][0]) / 6.0,
                   (k1v[i][1] + 2*k2v[i][1] + 2*k3v[i][1] + k4v[i][1]) / 6.0 ]
            self.bodies[i].pos[0] += dx[0]
            self.bodies[i].pos[1] += dx[1]
            self.bodies[i].vel[0] += dv[0]
            self.bodies[i].vel[1] += dv[1]

    def handle_collisions_with_explosions(self, radius_func, explosion_strength, explosion_radius,
                                          separation_fraction=0.35, max_sep=0.05):
        """
        偵測並處理碰撞：彈性衝量 + 漸進式位置分離 + 爆炸觸發與衝擊波
        - radius_func(body) -> collision radius (world units)
        - explosion_strength: 爆炸推力強度（會傳給 apply_explosion_force）
        - explosion_radius: 爆炸影響半徑（world units）
        - separation_fraction: 每次步進修正重疊的比例（0..1），越小越漸進
        - max_sep: 單次位置修正的最大值（world units），防止瞬移
        """
        n = len(self.bodies)
        if n < 2:
            return

        # 先蒐集碰撞對，避免在迭代時修改列表
        collision_pairs = []
        for i in range(n):
            for j in range(i+1, n):
                b1 = self.bodies[i]
                b2 = self.bodies[j]
                r = vec_sub(b1.pos, b2.pos)
                dist = vec_len(r)
                r1 = radius_func(b1)
                r2 = radius_func(b2)
                if dist <= (r1 + r2):
                    collision_pairs.append((i, j, dist, r, r1, r2))

        # 處理每個碰撞對
        for (i, j, dist, r_vec, r1, r2) in collision_pairs:
            b1 = self.bodies[i]
            b2 = self.bodies[j]

            # normal direction (b1 -> b2). 若 dist==0，隨機小向量避免 NaN
            if dist <= 1e-12:
                nx, ny = 1.0, 0.0
            else:
                nx, ny = r_vec[0] / dist, r_vec[1] / dist

            # 相對法向速度（b1 相對 b2）
            vrel = vec_sub(b1.vel, b2.vel)
            v_rel_n = vrel[0]*nx + vrel[1]*ny

            # 若相對速度指向內 (v_rel_n < 0) 才施加衝量
            if v_rel_n < 0:
                m1, m2 = b1.mass, b2.mass
                e = getattr(self, 'restitution', 1.0)
                # 彈性衝量大小（標準 1D formula）
                J = - (1.0 + e) * v_rel_n / (1.0/m1 + 1.0/m2)
                # apply impulse to velocities
                b1.vel[0] += (J / m1) * nx
                b1.vel[1] += (J / m1) * ny
                b2.vel[0] -= (J / m2) * nx
                b2.vel[1] -= (J / m2) * ny

            # 漸進式位置修正：只修正 overlap 的一小部分，並限定最大值
            overlap = (r1 + r2) - dist
            if overlap > 0:
                desired_shift = overlap * separation_fraction
                shift = min(desired_shift, max_sep)
                b1.pos[0] -= nx * (shift * 0.5)
                b1.pos[1] -= ny * (shift * 0.5)
                b2.pos[0] += nx * (shift * 0.5)
                b2.pos[1] += ny * (shift * 0.5)

            # 觸發爆炸（在中點）並立即作用爆炸衝擊波
            mid = [(b1.pos[0] + b2.pos[0]) / 2.0, (b1.pos[1] + b2.pos[1]) / 2.0]
            self.explosions.append({"pos": mid, "life": 30, "max_life": 30, "radius_world": explosion_radius})
            # apply shock once immediately
            self.apply_explosion_force(mid, explosion_strength, explosion_radius)

    def apply_explosion_force(self, pos, strength=3.0, radius=0.2):
        # apply radial impulse: force magnitude ~ strength * (1 - dist/radius)
        for b in self.bodies:
            r = vec_sub(b.pos, pos)
            dist = vec_len(r)
            if dist < radius and dist > 1e-8:
                nx, ny = r[0]/dist, r[1]/dist
                factor = (1.0 - dist / radius)
                if factor < 0: continue
                # apply impulse scaled by mass (so acceleration ~ impulse/mass)
                impulse = strength * factor
                b.vel[0] += (nx * impulse) / b.mass
                b.vel[1] += (ny * impulse) / b.mass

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
        root.title("N-body Simulator — Fixed Collisions & Explosions")

        # geometry
        self.width = 1000
        self.height = 700

        # canvas
        self.canvas = tk.Canvas(root, width=self.width, height=self.height, bg='black')
        self.canvas.grid(row=0, column=0, rowspan=40, sticky='nsew')

        # controls frame
        ctrl = ttk.Frame(root, padding=(6,6))
        ctrl.grid(row=0, column=1, sticky='nw')

        # --- simulation controls ---
        ttk.Label(ctrl, text="時間步長 dt:").grid(row=0, column=0, sticky='w')
        self.dt_var = tk.DoubleVar(value=0.01)
        ttk.Entry(ctrl, textvariable=self.dt_var, width=8).grid(row=0, column=1)

        ttk.Label(ctrl, text="G:").grid(row=1, column=0, sticky='w')
        self.G_var = tk.DoubleVar(value=1.0)
        ttk.Entry(ctrl, textvariable=self.G_var, width=8).grid(row=1, column=1)

        ttk.Label(ctrl, text="軟化 ε:").grid(row=2, column=0, sticky='w')
        self.soft_var = tk.DoubleVar(value=0.05)
        ttk.Entry(ctrl, textvariable=self.soft_var, width=8).grid(row=2, column=1)

        ttk.Label(ctrl, text="星體數 N:").grid(row=3, column=0, sticky='w')
        self.N_var = tk.IntVar(value=6)
        ttk.Entry(ctrl, textvariable=self.N_var, width=8).grid(row=3, column=1)

        # start/pause/reset/randomize
        self.start_btn = ttk.Button(ctrl, text="開始", command=self.start)
        self.start_btn.grid(row=4, column=0, sticky='we')
        self.pause_btn = ttk.Button(ctrl, text="暫停", command=self.pause)
        self.pause_btn.grid(row=4, column=1, sticky='we')
        self.reset_btn = ttk.Button(ctrl, text="重設", command=self.reset)
        self.reset_btn.grid(row=5, column=0, columnspan=2, sticky='we')
        self.random_btn = ttk.Button(ctrl, text="隨機初始條件", command=self.randomize)
        self.random_btn.grid(row=6, column=0, columnspan=2, sticky='we')

        # trails checkbox
        self.trails_var = tk.IntVar(value=1)
        ttk.Checkbutton(ctrl, text="顯示軌跡", variable=self.trails_var).grid(row=7, column=0, columnspan=2)

        # restitution slider
        ttk.Label(ctrl, text="彈性係數 e:").grid(row=8, column=0, sticky='w')
        self.restitution_var = tk.DoubleVar(value=1.0)
        ttk.Scale(ctrl, from_=0.0, to=1.0, variable=self.restitution_var, orient='horizontal').grid(row=8, column=1, sticky='we')

        # collision toggle
        self.collision_var = tk.IntVar(value=1)
        ttk.Checkbutton(ctrl, text="碰撞(on/off)", variable=self.collision_var).grid(row=9, column=0, columnspan=2)

        # mass sliders frame
        self.mass_frame = ttk.LabelFrame(ctrl, text="質量調整")
        self.mass_frame.grid(row=10, column=0, columnspan=2, sticky='we', pady=(6,6))

        # insert body controls
        ttk.Label(ctrl, text="放置新天體質量").grid(row=11, column=0, sticky='w')
        self.place_mass_var = tk.DoubleVar(value=1.0)
        ttk.Entry(ctrl, textvariable=self.place_mass_var, width=8).grid(row=11, column=1, sticky='we')
        ttk.Label(ctrl, text="vx").grid(row=12, column=0, sticky='w')
        self.place_vx_var = tk.DoubleVar(value=0.0)
        ttk.Entry(ctrl, textvariable=self.place_vx_var, width=8).grid(row=12, column=1, sticky='we')
        ttk.Label(ctrl, text="vy").grid(row=13, column=0, sticky='w')
        self.place_vy_var = tk.DoubleVar(value=0.0)
        ttk.Entry(ctrl, textvariable=self.place_vy_var, width=8).grid(row=13, column=1, sticky='we')
        self.place_mode_btn = ttk.Button(ctrl, text="加入天體（點畫布放置）", command=self.toggle_place_mode)
        self.place_mode_btn.grid(row=14, column=0, columnspan=2, sticky='we', pady=(4,4))
        self.place_mode = False
        self.place_indicator = None

        # cannon controls
        ttk.Label(ctrl, text="砲彈質量").grid(row=15, column=0, sticky='w')
        self.cannon_mass_var = tk.DoubleVar(value=1.0)
        ttk.Scale(ctrl, from_=0.1, to=20.0, variable=self.cannon_mass_var, orient='horizontal').grid(row=15, column=1, sticky='we')
        ttk.Label(ctrl, text="砲彈速度倍率").grid(row=16, column=0, sticky='w')
        self.cannon_speed_var = tk.DoubleVar(value=2.0)
        ttk.Scale(ctrl, from_=0.1, to=10.0, variable=self.cannon_speed_var, orient='horizontal').grid(row=16, column=1, sticky='we')
        self.fire_btn = ttk.Button(ctrl, text="發射砲彈", command=self.fire_cannon)
        self.fire_btn.grid(row=17, column=0, columnspan=2, sticky='we', pady=(4,8))

        # explosion controls
        ttk.Label(ctrl, text="爆炸半徑").grid(row=18, column=0, sticky='w')
        self.explosion_radius_var = tk.DoubleVar(value=0.2)
        ttk.Scale(ctrl, from_=0.02, to=1.0, variable=self.explosion_radius_var, orient='horizontal').grid(row=18, column=1, sticky='we')
        ttk.Label(ctrl, text="爆炸強度").grid(row=19, column=0, sticky='w')
        self.explosion_strength_var = tk.DoubleVar(value=3.0)
        ttk.Scale(ctrl, from_=0.0, to=20.0, variable=self.explosion_strength_var, orient='horizontal').grid(row=19, column=1, sticky='we')

        # separation tuning (new UI)
        ttk.Label(ctrl, text="分離比例 (0~1):").grid(row=20, column=0, sticky='w')
        self.sep_frac_var = tk.DoubleVar(value=0.35)
        ttk.Scale(ctrl, from_=0.0, to=1.0, variable=self.sep_frac_var, orient='horizontal').grid(row=20, column=1, sticky='we')
        ttk.Label(ctrl, text="單步最大分離 (world):").grid(row=21, column=0, sticky='w')
        self.max_sep_var = tk.DoubleVar(value=0.05)
        ttk.Scale(ctrl, from_=0.0, to=0.5, variable=self.max_sep_var, orient='horizontal').grid(row=21, column=1, sticky='we')

        # energy label
        self.energy_label = ttk.Label(ctrl, text="能量: 0.0")
        self.energy_label.grid(row=22, column=0, columnspan=2, pady=(6,0))

        # internal
        self.bodies = []
        self.mass_sliders = []
        self.sim = None
        self.running = False
        self.after_id = None
        self.scale = 220.0
        self.offset = [self.width/2.0, self.height/2.0]
        # cannon position (world coords)
        self.cannon_pos = [0.0, -1.6]
        self.drag_target = None  # world coords for aiming

        # bindings
        self.canvas.bind("<Button-1>", self.on_canvas_click)
        self.canvas.bind("<ButtonPress-3>", self.on_right_down)
        self.canvas.bind("<B3-Motion>", self.on_right_drag)
        self.canvas.bind("<ButtonRelease-3>", self.on_right_release)
        self.root.bind("<Escape>", lambda e: self.cancel_place_mode())

        # init
        self.create_bodies(self.N_var.get())
        self.create_mass_sliders()
        self.draw()

    # ---------- creation ----------
    def create_bodies(self, N):
        colors = ['cyan','magenta','yellow','orange','lime','white','red','blue','pink','gold']
        self.bodies = []
        for i in range(N):
            m = random.uniform(0.5, 4.0)
            pos = [random.uniform(-1.0, 1.0), random.uniform(-0.6, 0.8)]
            vel = [random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5)]
            c = colors[i % len(colors)]
            self.bodies.append(Body(m, pos, vel, c))
        self.sim = NBodySimulator(self.bodies, G=self.G_var.get(), softening=self.soft_var.get(), restitution=self.restitution_var.get())
        # ensure scale/offset consistent
        self.scale = 220.0
        self.offset = [self.width/2.0, self.height/2.0]

    def create_mass_sliders(self):
        # clear and re-create sliders
        for w in self.mass_frame.winfo_children():
            w.destroy()
        self.mass_sliders.clear()
        for i, b in enumerate(self.bodies):
            frm = ttk.Frame(self.mass_frame)
            frm.grid(row=i, column=0, sticky='we', pady=1)
            lbl = ttk.Label(frm, text=f"m{i+1}")
            lbl.pack(side='left')
            var = tk.DoubleVar(value=b.mass)
            s = ttk.Scale(frm, from_=0.1, to=50.0, variable=var, orient='horizontal',
                          command=lambda val, idx=i: self.update_mass(idx, val))
            s.pack(side='right', fill='x', expand=True)
            self.mass_sliders.append(var)

    def update_mass(self, idx, val):
        try:
            self.bodies[idx].mass = float(val)
        except Exception:
            pass

    # ---------- simulation control ----------
    def start(self):
        if not self.running:
            # sync parameters
            self.sim.G = float(self.G_var.get())
            self.sim.softening = float(self.soft_var.get())
            self.sim.restitution = float(self.restitution_var.get())
            self.running = True
            self.step()

    def pause(self):
        self.running = False
        if self.after_id:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def reset(self):
        self.pause()
        self.create_bodies(self.N_var.get())
        self.create_mass_sliders()
        for b in self.bodies:
            b.trail.clear()
        self.draw()

    def randomize(self):
        self.reset()

    def step(self):
        dt = float(self.dt_var.get())
        # update sim params
        self.sim.G = float(self.G_var.get())
        self.sim.softening = float(self.soft_var.get())
        self.sim.restitution = float(self.restitution_var.get())
        # advance integrator
        self.sim.rk4_step(dt)
        # collisions + explosions (if enabled)
        if self.collision_var.get():
            rad = float(self.explosion_radius_var.get())
            strength = float(self.explosion_strength_var.get())
            sep_frac = float(self.sep_frac_var.get())
            max_sep = float(self.max_sep_var.get())
            self.sim.handle_collisions_with_explosions(self.radius_world, strength, rad, separation_fraction=sep_frac, max_sep=max_sep)
        # trails
        if self.trails_var.get():
            for b in self.bodies:
                b.trail.append((b.pos[0], b.pos[1]))
                if len(b.trail) > 800:
                    b.trail.pop(0)
        else:
            for b in self.bodies:
                b.trail.clear()
        # update and schedule next
        self.draw()
        energy = self.sim.total_energy()
        self.energy_label.config(text=f"能量: {energy:.6f}")
        if self.running:
            self.after_id = self.root.after(12, self.step)

    # ---------- world/screen conversions ----------
    def world_to_screen(self, p):
        # world y up -> screen y down
        return (self.offset[0] + p[0]*self.scale, self.offset[1] - p[1]*self.scale)
    def screen_to_world(self, x, y):
        return [(x - self.offset[0]) / self.scale, (self.offset[1] - y) / self.scale]

    def radius_world(self, body):
        # visual radius based on mass, and used as collision radius (world units)
        r_pixels = max(3.0, math.log(body.mass + 1.0) * 6.0)
        return r_pixels / self.scale

    # ---------- cannon ----------
    def fire_cannon(self):
        aim = self.drag_target if self.drag_target is not None else [self.cannon_pos[0], self.cannon_pos[1] + 0.6]
        speed_factor = float(self.cannon_speed_var.get())
        vel = vec_mul(vec_sub(aim, self.cannon_pos), speed_factor)
        max_mass_existing = max((b.mass for b in self.bodies), default=1.0)
        mass = min(float(self.cannon_mass_var.get()), max_mass_existing * 2.0)
        self.bodies.append(Body(mass, self.cannon_pos[:], vel, color="orange"))
        # update simulator and sliders
        self.sim.bodies = self.bodies
        self.create_mass_sliders()
        self.drag_target = None
        self.draw()

    # ---------- place mode ----------
    def toggle_place_mode(self):
        self.place_mode = not self.place_mode
        if self.place_mode:
            self.place_mode_btn.config(text="放置中：點畫布放置（Esc 取消）")
            if self.place_indicator is None:
                self.place_indicator = self.canvas.create_text(10, 10, anchor='nw', text="放置模式：點擊畫布放置新天體", fill='cyan')
        else:
            self.place_mode_btn.config(text="加入天體（點畫布放置）")
            if self.place_indicator:
                self.canvas.delete(self.place_indicator)
                self.place_indicator = None

    def cancel_place_mode(self):
        if getattr(self, 'place_mode', False):
            self.toggle_place_mode()

    def on_canvas_click(self, event):
        w = self.screen_to_world(event.x, event.y)
        if getattr(self, 'place_mode', False):
            try:
                m = float(self.place_mass_var.get())
                vx = float(self.place_vx_var.get())
                vy = float(self.place_vy_var.get())
            except Exception:
                m, vx, vy = 1.0, 0.0, 0.0
            color = "#%06x" % random.randint(0, 0xFFFFFF)
            self.bodies.append(Body(m, [w[0], w[1]], [vx, vy], color))
            self.sim.bodies = self.bodies
            self.create_mass_sliders()
            self.toggle_place_mode()
            self.draw()
            return
        # otherwise set cannon aim target
        self.drag_target = [w[0], w[1]]
        self.draw()

    def on_right_down(self, event):
        self.drag_target = self.screen_to_world(event.x, event.y)
        self.draw()
    def on_right_drag(self, event):
        self.drag_target = self.screen_to_world(event.x, event.y)
        self.draw()
    def on_right_release(self, event):
        pass

    # ---------- drawing ----------
    def draw(self):
        self.canvas.delete("all")
        # trails
        for b in self.bodies:
            if len(b.trail) > 1 and self.trails_var.get():
                pts = []
                for (x, y) in b.trail:
                    sx, sy = self.world_to_screen((x, y))
                    pts.extend([sx, sy])
                if len(pts) >= 4:
                    self.canvas.create_line(pts, fill=b.color, smooth=True)
        # bodies
        for b in self.bodies:
            sx, sy = self.world_to_screen(b.pos)
            r_pixels = max(3.0, math.log(b.mass + 1.0) * 6.0)
            self.canvas.create_oval(sx - r_pixels, sy - r_pixels, sx + r_pixels, sy + r_pixels, fill=b.color, outline="")
        # axes
        self.canvas.create_line(0, self.offset[1], self.width, self.offset[1], fill="#222")
        self.canvas.create_line(self.offset[0], 0, self.offset[0], self.height, fill="#222")
        # cannon
        cx, cy = self.world_to_screen(self.cannon_pos)
        self.canvas.create_rectangle(cx-18, cy-12, cx+18, cy+12, fill="red", outline="")
        self.canvas.create_text(cx, cy+18, text="Cannon", fill="white", font=("Arial", 9), anchor="n")
        # aim line
        if self.drag_target:
            ex, ey = self.world_to_screen(self.drag_target)
            self.canvas.create_line(cx, cy, ex, ey, fill="white", width=6)
            self.canvas.create_line(cx, cy, ex, ey, fill="yellow", width=2, arrow="last")
            dv = vec_len(vec_sub(self.drag_target, self.cannon_pos)) * float(self.cannon_speed_var.get())
            self.canvas.create_text((cx+ex)/2 + 10, (cy+ey)/2, text=f"{dv:.2f}", fill="white", anchor="w")
        else:
            self.canvas.create_line(cx, cy, cx, cy-50, fill="white", width=6)
            self.canvas.create_line(cx, cy, cx, cy-50, fill="yellow", width=2, arrow="last")
        # explosions visualization
        new_list = []
        for ex in getattr(self.sim, 'explosions', []):
            life = ex.get("life", 0)
            if life <= 0:
                continue
            pos = ex["pos"]
            max_life = ex.get("max_life", 30)
            frac = life / max_life
            r_world = ex.get("radius_world", 0.2)
            r_pixels = r_world * self.scale * (1.0 - frac + 0.2)
            sx, sy = self.world_to_screen(pos)
            # fade color by life
            g = int(max(0, min(200, int(200 * frac))))
            bcol = int(max(0, min(100, int(100 * frac))))
            color = f"#{255:02x}{g:02x}{bcol:02x}"
            self.canvas.create_oval(sx-r_pixels, sy-r_pixels, sx+r_pixels, sy+r_pixels, outline=color, width=2)
            ex["life"] = life - 1
            if ex["life"] > 0:
                new_list.append(ex)
        self.sim.explosions = new_list
        # status
        self.canvas.create_text(10, self.height-18, anchor='nw', text=f"天體數: {len(self.bodies)}", fill='white')
        # place indicator
        if getattr(self, 'place_mode', False):
            self.canvas.create_text(10, 10, anchor='nw', text="放置模式：點畫布放置新天體（Esc 取消）", fill='cyan')

    # ---------- helpers ----------
    def bind_keys(self):
        self.root.bind("<Escape>", lambda e: self.cancel_place_mode())

# ---------- Run ----------
if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    app.bind_keys()
    root.mainloop()
