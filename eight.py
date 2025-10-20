# nbody_cannon_explosion.py
"""
N-body simulator with:
- RK4 integrator + softening
- Elastic collisions
- Floating scrollable control panel
- Insert-mode (left-drag to set initial velocity)
- Cannon: set position with middle click or Shift+LeftClick; right-drag to aim & release to fire
- Projectile explosion when projectile is within explosion radius of any body
  -> explosion applies impulse over a short decay (several frames)
- Checkbox to decide whether explosion destroys the projectile itself
"""

import tkinter as tk
from tkinter import ttk
import random, math
import time

# ---------------- Vector helpers ----------------
def vec_add(a, b): return [a[0] + b[0], a[1] + b[1]]
def vec_sub(a, b): return [a[0] - b[0], a[1] - b[1]]
def vec_mul(a, s): return [a[0] * s, a[1] * s]
def vec_len(a): return math.hypot(a[0], a[1])
def vec_norm(a):
    L = vec_len(a)
    return [a[0]/L, a[1]/L] if L != 0 else [0.0, 0.0]

# ---------------- Body ----------------
class Body:
    def __init__(self, mass, pos, vel, color="white", is_projectile=False):
        self.mass = float(mass)
        self.pos = [float(pos[0]), float(pos[1])]
        self.vel = [float(vel[0]), float(vel[1])]
        self.color = color
        self.trail = []
        self.is_projectile = is_projectile

# ---------------- Simulator ----------------
class NBodySimulator:
    def __init__(self, bodies, G=1.0, softening=0.05, restitution=1.0):
        self.bodies = bodies
        self.G = float(G)
        self.softening = float(softening)
        self.restitution = float(restitution)
        # active explosions: each is dict {pos, remaining_frames, total_frames, radius, strength}
        self.explosions = []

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
        if n == 0:
            return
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

    def handle_collisions_elastic(self, radius_func, sep_frac=0.35, max_sep=0.05):
        # detect overlapping pairs first
        n = len(self.bodies)
        pairs = []
        for i in range(n):
            for j in range(i+1, n):
                b1 = self.bodies[i]; b2 = self.bodies[j]
                r_vec = vec_sub(b2.pos, b1.pos)
                dist = vec_len(r_vec)
                r1 = radius_func(b1); r2 = radius_func(b2)
                if dist <= (r1 + r2):
                    pairs.append((i, j, dist, r_vec, r1, r2))
        # apply impulses & progressive separation
        for (i, j, dist, r_vec, r1, r2) in pairs:
            b1 = self.bodies[i]; b2 = self.bodies[j]
            if dist <= 1e-12:
                nx, ny = 1.0, 0.0
            else:
                nx, ny = r_vec[0] / dist, r_vec[1] / dist
            vrel = vec_sub(b1.vel, b2.vel)
            v_rel_n = vrel[0]*nx + vrel[1]*ny
            if v_rel_n < 0:
                m1, m2 = b1.mass, b2.mass
                e = getattr(self, 'restitution', 1.0)
                J = - (1.0 + e) * v_rel_n / (1.0/m1 + 1.0/m2)
                b1.vel[0] += (J/m1) * nx; b1.vel[1] += (J/m1) * ny
                b2.vel[0] -= (J/m2) * nx; b2.vel[1] -= (J/m2) * ny
            # progressive separation
            overlap = (r1 + r2) - dist
            if overlap > 0:
                desired_shift = overlap * sep_frac
                shift = min(desired_shift, max_sep)
                b1.pos[0] -= nx * (shift * 0.5); b1.pos[1] -= ny * (shift * 0.5)
                b2.pos[0] += nx * (shift * 0.5); b2.pos[1] += ny * (shift * 0.5)

    def apply_explosion_frame(self, explosion):
        """Apply one frame of explosion impulse (explosion is dict)"""
        pos = explosion["pos"]
        radius = explosion["radius"]
        strength = explosion["strength"]
        remaining = explosion["remaining_frames"]
        total = explosion["total_frames"]
        if remaining <= 0:
            return
        # per-frame impulse base
        base_impulse = strength / total
        for b in self.bodies:
            r = vec_sub(b.pos, pos)
            dist = vec_len(r)
            if dist < radius and dist > 1e-8:
                # attenuation by (1 - (d/r)) and also inverse square-ish effect
                att = max(0.0, 1.0 - (dist / radius))
                impulse = base_impulse * att
                nx, ny = r[0]/dist, r[1]/dist
                b.vel[0] += (nx * impulse) / b.mass
                b.vel[1] += (ny * impulse) / b.mass
        explosion["remaining_frames"] -= 1

    def total_energy(self):
        ke = 0.0; pe = 0.0
        n = len(self.bodies)
        for i in range(n):
            v = vec_len(self.bodies[i].vel)
            ke += 0.5 * self.bodies[i].mass * v * v
            for j in range(i+1, n):
                r = vec_sub(self.bodies[i].pos, self.bodies[j].pos)
                dist = math.sqrt(r[0]*r[0] + r[1]*r[1] + self.softening*self.softening)
                pe -= self.G * self.bodies[i].mass * self.bodies[j].mass / dist
        return ke + pe

# ---------------- GUI App ----------------
class App:
    def __init__(self, root):
        self.root = root
        root.title("N-body Simulator — Cannon & Explosions (drag-to-aim)")

        # canvas
        self.width, self.height = 1200, 740
        self.canvas = tk.Canvas(root, width=self.width, height=self.height, bg='black')
        self.canvas.grid(row=0, column=0, sticky='nsew')

        # floating control panel (Toplevel) with scrollbar
        self.ctrl_win = tk.Toplevel(root)
        self.ctrl_win.title("Control Panel")
        self.ctrl_win.geometry("360x700")
        self.ctrl_frame = ttk.Frame(self.ctrl_win)
        self.ctrl_frame.pack(fill='both', expand=True)

        self.ctrl_canvas = tk.Canvas(self.ctrl_frame)
        self.ctrl_scroll = ttk.Scrollbar(self.ctrl_frame, orient='vertical', command=self.ctrl_canvas.yview)
        self.ctrl_inner = ttk.Frame(self.ctrl_canvas)
        self.ctrl_canvas.create_window((0,0), window=self.ctrl_inner, anchor='nw')
        self.ctrl_canvas.configure(yscrollcommand=self.ctrl_scroll.set)
        self.ctrl_inner.bind("<Configure>", lambda e: self.ctrl_canvas.configure(scrollregion=self.ctrl_canvas.bbox("all")))
        self.ctrl_canvas.pack(side='left', fill='both', expand=True)
        self.ctrl_scroll.pack(side='right', fill='y')

        # Controls
        ctrl = self.ctrl_inner
        ttk.Label(ctrl, text="時間步長 dt:").grid(row=0, column=0, sticky='w', padx=6, pady=4)
        self.dt_var = tk.DoubleVar(value=0.01)
        ttk.Entry(ctrl, textvariable=self.dt_var, width=8).grid(row=0, column=1, padx=6, pady=4)

        ttk.Label(ctrl, text="引力 G:").grid(row=1, column=0, sticky='w', padx=6, pady=2)
        self.G_var = tk.DoubleVar(value=1.0)
        ttk.Entry(ctrl, textvariable=self.G_var, width=8).grid(row=1, column=1, padx=6, pady=2)

        ttk.Label(ctrl, text="近距離軟化 ε:").grid(row=2, column=0, sticky='w', padx=6, pady=2)
        self.soft_var = tk.DoubleVar(value=0.05)
        ttk.Entry(ctrl, textvariable=self.soft_var, width=8).grid(row=2, column=1, padx=6, pady=2)

        ttk.Label(ctrl, text="彈性係數 e:").grid(row=3, column=0, sticky='w', padx=6, pady=2)
        self.restitution_var = tk.DoubleVar(value=0.9)
        ttk.Scale(ctrl, from_=0.0, to=1.0, variable=self.restitution_var, orient='horizontal').grid(row=3, column=1, sticky='we', padx=6, pady=2)

        ttk.Label(ctrl, text="星體數量 N:").grid(row=4, column=0, sticky='w', padx=6, pady=2)
        self.N_var = tk.IntVar(value=6)
        ttk.Entry(ctrl, textvariable=self.N_var, width=8).grid(row=4, column=1, padx=6, pady=2)

        # Start / Pause / Reset
        self.start_btn = ttk.Button(ctrl, text="開始", command=self.start)
        self.start_btn.grid(row=5, column=0, sticky='we', padx=6, pady=4)
        self.pause_btn = ttk.Button(ctrl, text="暫停", command=self.pause)
        self.pause_btn.grid(row=5, column=1, sticky='we', padx=6, pady=4)
        self.reset_btn = ttk.Button(ctrl, text="重設", command=self.reset)
        self.reset_btn.grid(row=6, column=0, columnspan=2, sticky='we', padx=6, pady=2)
        self.random_btn = ttk.Button(ctrl, text="隨機初始條件", command=self.randomize)
        self.random_btn.grid(row=7, column=0, columnspan=2, sticky='we', padx=6, pady=2)

        # trails & energy
        self.trails_var = tk.IntVar(value=1)
        ttk.Checkbutton(ctrl, text="顯示軌跡", variable=self.trails_var).grid(row=8, column=0, columnspan=2, sticky='w', padx=6, pady=4)
        self.energy_label = ttk.Label(ctrl, text="能量: 0.0")
        self.energy_label.grid(row=9, column=0, columnspan=2, padx=6, pady=4)

        # mass sliders frame
        self.mass_frame = ttk.LabelFrame(ctrl, text="質量調整")
        self.mass_frame.grid(row=10, column=0, columnspan=2, sticky='we', padx=6, pady=(6,8))

        # Insert-mode (left drag)
        ttk.Label(ctrl, text="插入星體質量:").grid(row=11, column=0, sticky='w', padx=6, pady=2)
        self.insert_mass_var = tk.DoubleVar(value=1.0)
        ttk.Entry(ctrl, textvariable=self.insert_mass_var, width=8).grid(row=11, column=1, padx=6, pady=2)
        ttk.Label(ctrl, text="插入速度倍率:").grid(row=12, column=0, sticky='w', padx=6, pady=2)
        self.insert_speed_var = tk.DoubleVar(value=2.0)
        ttk.Scale(ctrl, from_=0.1, to=10.0, variable=self.insert_speed_var, orient='horizontal').grid(row=12, column=1, sticky='we', padx=6, pady=2)
        self.insert_mode_btn = ttk.Button(ctrl, text="切換插入模式（左鍵拖曳）", command=self.toggle_insert_mode)
        self.insert_mode_btn.grid(row=13, column=0, columnspan=2, sticky='we', padx=6, pady=(6,8))
        self.insert_mode = False
        self.insert_start = None
        self.insert_start_world = None
        self.insert_preview_id = None

        # Cannon controls
        ttk.Label(ctrl, text="砲彈質量:").grid(row=14, column=0, sticky='w', padx=6, pady=2)
        self.cannon_mass_var = tk.DoubleVar(value=1.0)
        ttk.Entry(ctrl, textvariable=self.cannon_mass_var, width=8).grid(row=14, column=1, padx=6, pady=2)
        ttk.Label(ctrl, text="砲彈速度倍率:").grid(row=15, column=0, sticky='w', padx=6, pady=2)
        self.cannon_speed_var = tk.DoubleVar(value=3.0)
        ttk.Scale(ctrl, from_=0.1, to=10.0, variable=self.cannon_speed_var, orient='horizontal').grid(row=15, column=1, sticky='we', padx=6, pady=2)

        # Explosion controls
        ttk.Label(ctrl, text="爆炸半徑:").grid(row=16, column=0, sticky='w', padx=6, pady=2)
        self.explosion_radius_var = tk.DoubleVar(value=0.3)
        ttk.Scale(ctrl, from_=0.02, to=1.5, variable=self.explosion_radius_var, orient='horizontal').grid(row=16, column=1, sticky='we', padx=6, pady=2)
        ttk.Label(ctrl, text="爆炸強度:").grid(row=17, column=0, sticky='w', padx=6, pady=2)
        self.explosion_strength_var = tk.DoubleVar(value=4.0)
        ttk.Scale(ctrl, from_=0.1, to=20.0, variable=self.explosion_strength_var, orient='horizontal').grid(row=17, column=1, sticky='we', padx=6, pady=2)
        self.explode_self_var = tk.IntVar(value=1)
        ttk.Checkbutton(ctrl, text="砲彈自爆 (爆炸包含砲彈自身)", variable=self.explode_self_var).grid(row=18, column=0, columnspan=2, sticky='w', padx=6, pady=4)

        # Separation tuning
        ttk.Label(ctrl, text="分離比例 (0~1):").grid(row=19, column=0, sticky='w', padx=6, pady=2)
        self.sep_frac_var = tk.DoubleVar(value=0.35)
        ttk.Scale(ctrl, from_=0.0, to=1.0, variable=self.sep_frac_var, orient='horizontal').grid(row=19, column=1, sticky='we', padx=6, pady=2)
        ttk.Label(ctrl, text="單步最大分離(world):").grid(row=20, column=0, sticky='w', padx=6, pady=2)
        self.max_sep_var = tk.DoubleVar(value=0.05)
        ttk.Scale(ctrl, from_=0.0, to=0.5, variable=self.max_sep_var, orient='horizontal').grid(row=20, column=1, sticky='we', padx=6, pady=2)

        # Info/help
        ttk.Label(ctrl, text="操作提示：").grid(row=21, column=0, sticky='w', padx=6, pady=(8,2))
        ttk.Label(ctrl, text="中鍵點擊或 Shift+左鍵 點畫布 設砲台位置").grid(row=22, column=0, columnspan=2, sticky='w', padx=6, pady=2)
        ttk.Label(ctrl, text="右鍵拖曳 瞄準 → 放手 發射").grid(row=23, column=0, columnspan=2, sticky='w', padx=6, pady=2)

        # Internal state
        self.bodies = []
        self.mass_sliders = []
        self.sim = None
        self.running = False
        self.after_id = None
        self.scale = 220.0
        self.offset = [self.width/2.0, self.height/2.0]
        self.cannon_pos = [0.0, -1.6]   # default
        self.aiming = False
        self.aim_target_world = None
        self.aim_preview_id = None

        # Bind events
        # Insert-mode left-drag
        self.canvas.bind("<ButtonPress-1>", self.on_left_down)
        self.canvas.bind("<B1-Motion>", self.on_left_drag)
        self.canvas.bind("<ButtonRelease-1>", self.on_left_release)
        # Right-drag aim + fire
        self.canvas.bind("<ButtonPress-3>", self.on_right_down)
        self.canvas.bind("<B3-Motion>", self.on_right_drag)
        self.canvas.bind("<ButtonRelease-3>", self.on_right_release)
        # set cannon position: middle click OR Shift+LeftClick
        self.canvas.bind("<Button-2>", self.set_cannon_pos)           # middle click
        self.canvas.bind("<Shift-Button-1>", self.set_cannon_pos)    # Shift + left click
        self.root.bind("<Escape>", lambda e: self.cancel_insert_mode())

        # init
        self.create_bodies(self.N_var.get())
        self.create_mass_sliders()
        self.draw()

    # ---------- Body creation ----------
    def create_bodies(self, N):
        colors = ['cyan','magenta','yellow','orange','lime','white','red','blue','pink','gold']
        self.bodies = []
        for i in range(N):
            m = random.uniform(0.5, 3.5)
            pos = [random.uniform(-1.0, 1.0), random.uniform(-0.7, 0.9)]
            vel = [random.uniform(-0.5, 0.5), random.uniform(-0.5, 0.5)]
            c = colors[i % len(colors)]
            self.bodies.append(Body(m, pos, vel, c))
        self.sim = NBodySimulator(self.bodies, G=self.G_var.get(), softening=self.soft_var.get(), restitution=self.restitution_var.get())
        self.scale = 220.0
        self.offset = [self.width/2.0, self.height/2.0]

    def create_mass_sliders(self):
        for w in self.mass_frame.winfo_children():
            w.destroy()
        self.mass_sliders.clear()
        for i, b in enumerate(self.bodies):
            frm = ttk.Frame(self.mass_frame)
            frm.grid(row=i, column=0, sticky='we', pady=1)
            ttk.Label(frm, text=f"m{i+1}").pack(side='left')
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

    # ---------- Simulation control ----------
    def start(self):
        if not self.running:
            # sync params to sim
            if self.sim is None:
                self.sim = NBodySimulator(self.bodies, G=self.G_var.get(), softening=self.soft_var.get(), restitution=self.restitution_var.get())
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
        for b in self.bodies: b.trail.clear()
        self.draw()

    def randomize(self):
        self.reset()

    def step(self):
        dt = float(self.dt_var.get())
        # sync sim params
        self.sim.G = float(self.G_var.get())
        self.sim.softening = float(self.soft_var.get())
        self.sim.restitution = float(self.restitution_var.get())

        # integrate
        self.sim.rk4_step(dt)

        # handle collisions (elastic with progressive separation)
        if True:
            self.sim.handle_collisions_elastic(self.radius_world, sep_frac=self.sep_frac_var.get(), max_sep=self.max_sep_var.get())

        # detect projectile collisions -> create explosions if needed
        # projectile detection: any body with is_projectile True colliding (within explosion radius) with any non-self body
        proj_indices = [i for i, b in enumerate(self.bodies) if getattr(b, "is_projectile", False)]
        to_remove_indices = set()
        for pi in proj_indices:
            if pi >= len(self.bodies):
                continue
            proj = self.bodies[pi]
            # check against other bodies
            exploded = False
            for j, other in enumerate(self.bodies):
                if j == pi: continue
                d = vec_len(vec_sub(proj.pos, other.pos))
                if d <= self.explosion_radius_var.get():
                    # trigger explosion at proj.pos
                    total_frames = max(1, int(0.3 / dt))  # decay over ~0.3 sec
                    explosion = {
                        "pos": proj.pos[:],
                        "remaining_frames": total_frames,
                        "total_frames": total_frames,
                        "radius": float(self.explosion_radius_var.get()),
                        "strength": float(self.explosion_strength_var.get())
                    }
                    self.sim.explosions.append(explosion)
                    exploded = True
                    break
            if exploded:
                if self.explode_self_var.get():
                    to_remove_indices.add(pi)
                # else projectile remains (but explosion happens); do not explode multiple times
        # remove projectiles marked for removal (do in reverse index order)
        if to_remove_indices:
            for idx in sorted(to_remove_indices, reverse=True):
                try:
                    del self.bodies[idx]
                except Exception:
                    pass
            self.sim.bodies = self.bodies
            self.create_mass_sliders()

        # apply one frame of each active explosion (decay)
        if getattr(self.sim, "explosions", None):
            new_exps = []
            for ex in self.sim.explosions:
                if ex["remaining_frames"] > 0:
                    self.sim.apply_explosion_frame(ex)
                    new_exps.append(ex)
            self.sim.explosions = new_exps

        # trails
        if self.trails_var.get():
            for b in self.bodies:
                b.trail.append((b.pos[0], b.pos[1]))
                if len(b.trail) > 800:
                    b.trail.pop(0)
        else:
            for b in self.bodies:
                b.trail.clear()

        # redraw
        self.draw()
        if self.sim:
            energy = self.sim.total_energy()
            self.energy_label.config(text=f"能量: {energy:.6f}")
        if self.running:
            self.after_id = self.root.after(12, self.step)

    # ---------- conversions ----------
    def world_to_screen(self, p):
        return (self.offset[0] + p[0] * self.scale, self.offset[1] - p[1] * self.scale)

    def screen_to_world(self, x, y):
        return [(x - self.offset[0]) / self.scale, (self.offset[1] - y) / self.scale]

    def radius_world(self, body):
        # drawing radius in world units
        r_pixels = max(3.0, math.log(body.mass + 1.0) * 6.0)
        return r_pixels / self.scale

    # ---------- Insert mode: left-drag ----------
    def toggle_insert_mode(self):
        self.insert_mode = not self.insert_mode
        self.insert_mode_btn.config(text="插入模式：開" if self.insert_mode else "切換插入模式（左鍵拖曳）")
        if not self.insert_mode:
            self.insert_start = None
            self.insert_start_world = None
            if self.insert_preview_id:
                self.canvas.delete(self.insert_preview_id)
                self.insert_preview_id = None
            self.draw()

    def cancel_insert_mode(self):
        if self.insert_mode:
            self.toggle_insert_mode()

    def on_left_down(self, event):
        if self.insert_mode:
            self.insert_start = (event.x, event.y)
            self.insert_start_world = self.screen_to_world(event.x, event.y)
            # create preview line
            if self.insert_preview_id:
                self.canvas.delete(self.insert_preview_id)
                self.insert_preview_id = None

    def on_left_drag(self, event):
        if self.insert_mode and self.insert_start:
            if self.insert_preview_id:
                self.canvas.delete(self.insert_preview_id)
            self.insert_preview_id = self.canvas.create_line(self.insert_start[0], self.insert_start[1], event.x, event.y, fill='cyan', dash=(4,2), width=2)
            # show velocity label
            self.canvas.delete("insert_vel")
            start_w = self.insert_start_world
            end_w = self.screen_to_world(event.x, event.y)
            dv = vec_len(vec_sub(end_w, start_w)) * float(self.insert_speed_var.get())
            self.canvas.create_text(event.x+12, event.y+12, text=f"v={dv:.2f}", fill='cyan', tag="insert_vel")

    def on_left_release(self, event):
        if self.insert_mode and self.insert_start:
            start_w = self.insert_start_world
            end_w = self.screen_to_world(event.x, event.y)
            dv = vec_sub(end_w, start_w)
            vel = vec_mul(dv, float(self.insert_speed_var.get()))
            mass = float(self.insert_mass_var.get())
            color = "#%06x" % random.randint(0, 0xFFFFFF)
            self.bodies.append(Body(mass, [start_w[0], start_w[1]], vel, color, is_projectile=False))
            self.sim.bodies = self.bodies
            self.create_mass_sliders()
            # cleanup
            if self.insert_preview_id:
                self.canvas.delete(self.insert_preview_id)
                self.insert_preview_id = None
            self.canvas.delete("insert_vel")
            self.insert_start = None
            self.insert_start_world = None
            self.draw()

    # ---------- Cannon: right-drag aim & release to fire ----------
    def on_right_down(self, event):
        # start aiming from click point
        self.aiming = True
        self.aim_target_world = self.screen_to_world(event.x, event.y)
        # draw will show preview
        self.draw()

    def on_right_drag(self, event):
        if not self.aiming:
            return
        self.aim_target_world = self.screen_to_world(event.x, event.y)
        self.draw()

    def on_right_release(self, event):
        if not self.aiming:
            return
        self.aim_target_world = self.screen_to_world(event.x, event.y)
        # fire projectile immediately
        self.fire_cannon_from_aim()
        # optionally clear aim preview
        self.aiming = False
        self.aim_target_world = None
        self.draw()

    def fire_cannon_from_aim(self):
        if self.aim_target_world is None:
            aim = [self.cannon_pos[0], self.cannon_pos[1] + 0.6]
        else:
            aim = self.aim_target_world
        speed_factor = float(self.cannon_speed_var.get())
        vel = vec_mul(vec_sub(aim, self.cannon_pos), speed_factor)
        max_mass_existing = max((b.mass for b in self.bodies), default=1.0)
        mass = float(self.cannon_mass_var.get())
        mass_limited = min(mass, max_mass_existing * 2.0)
        # create projectile body
        proj = Body(mass_limited, self.cannon_pos[:], vel, color="orange", is_projectile=True)
        self.bodies.append(proj)
        self.sim.bodies = self.bodies
        self.create_mass_sliders()

    # ---------- Set cannon position (middle click or Shift+Left) ----------
    def set_cannon_pos(self, event):
        world = self.screen_to_world(event.x, event.y)
        self.cannon_pos = [world[0], world[1]]
        self.draw()

    # ---------- Explode center (helper) ----------
    def explode_center(self):
        pos = [0.0, 0.0]
        r = float(self.explosion_radius_var.get())
        s = float(self.explosion_strength_var.get())
        total_frames = max(1, int(0.3 / max(1e-6, float(self.dt_var.get()))))
        self.sim.explosions.append({"pos": pos, "remaining_frames": total_frames, "total_frames": total_frames, "radius": r, "strength": s})

    # ---------- Drawing ----------
    def draw(self):
        self.canvas.delete('all')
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
            self.canvas.create_oval(sx-r_pixels, sy-r_pixels, sx+r_pixels, sy+r_pixels, fill=b.color, outline="")
        # axes
        self.canvas.create_line(0, self.offset[1], self.width, self.offset[1], fill="#222")
        self.canvas.create_line(self.offset[0], 0, self.offset[0], self.height, fill="#222")
        # cannon
        cx, cy = self.world_to_screen(self.cannon_pos)
        self.canvas.create_rectangle(cx-20, cy-12, cx+20, cy+12, fill="red", outline="")
        self.canvas.create_text(cx, cy+18, text="Cannon", fill="white", font=("Arial", 9), anchor="n")
        # aim preview (if aiming)
        if self.aiming and self.aim_target_world is not None:
            ex, ey = self.world_to_screen(self.aim_target_world)
            self.canvas.create_line(cx, cy, ex, ey, fill="white", width=6)
            self.canvas.create_line(cx, cy, ex, ey, fill="yellow", width=2, arrow="last")
            dv = vec_len(vec_sub(self.aim_target_world, self.cannon_pos)) * float(self.cannon_speed_var.get())
            self.canvas.create_text((cx+ex)/2 + 12, (cy+ey)/2, text=f"{dv:.2f}", fill="white", anchor="w")
        else:
            # default indicator
            self.canvas.create_line(cx, cy, cx, cy-50, fill="white", width=6)
            self.canvas.create_line(cx, cy, cx, cy-50, fill="yellow", width=2, arrow="last")
        # insert preview handled during drag (the preview line item exists)
        # draw active explosions (visual only)
        for ex in getattr(self.sim, 'explosions', []):
            if ex["remaining_frames"] > 0:
                pos = ex["pos"]
                frac = ex["remaining_frames"] / max(1, ex["total_frames"])
                rpix = ex["radius"] * self.scale * (1.0 - 0.3 * (1-frac))
                sx, sy = self.world_to_screen(pos)
                # color fades
                g = int(max(0, min(200, int(200 * frac))))
                bcol = int(max(0, min(120, int(120 * frac))))
                color = f"#{255:02x}{g:02x}{bcol:02x}"
                self.canvas.create_oval(sx-rpix, sy-rpix, sx+rpix, sy+rpix, outline=color, width=2)
        # status
        self.canvas.create_text(10, self.height-18, anchor='nw', text=f"天體數: {len(self.bodies)}", fill='white')
        if self.insert_mode:
            self.canvas.create_text(10, 10, anchor='nw', text="插入模式：左鍵拖曳放開放置（Esc 取消）", fill='cyan')

    # ---------- Helpers ----------
    def bind_keys(self):
        self.root.bind("<Escape>", lambda e: self.cancel_insert_mode())

# ---------------- Run ----------------
if __name__ == "__main__":
    root = tk.Tk()
    root.geometry("1400x780")
    app = App(root)
    app.bind_keys()
    root.mainloop()
