"""Мини-рендерер BPMN 2.0 на matplotlib: дорожки, задачи, события, исключающие шлюзы."""
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle

plt.rcParams["font.family"] = "Liberation Sans"
LH, TW, TH, GD, ER = 1.75, 1.7, 1.0, 0.38, 0.18


class Diagram:
    def __init__(self, title, lanes, width):
        self.title, self.lanes, self.width = title, lanes, width
        self.nodes, self.edges = {}, []
        self.kx = 1.14
        self.width = width * self.kx

    def ly(self, lane):
        return -(lane + 0.5) * LH

    def node(self, nid, kind, lane, x, label, lab_dx=0.0, lab_dy=None, shade=False):
        self.nodes[nid] = dict(kind=kind, x=x * self.kx, y=self.ly(lane), label=label, dx=lab_dx, dy=lab_dy, shade=shade)

    def edge(self, src, sp, dst, dp, via=None, label=None, lpos=None):
        k = self.kx
        via = [(vx * k, vy) for vx, vy in via] if via else via
        lpos = (lpos[0] * k, lpos[1]) if lpos else lpos
        self.edges.append((src, sp, dst, dp, via, label, lpos))

    def _port(self, nid, side):
        n = self.nodes[nid]
        if n["kind"] == "task":
            hw, hh = TW / 2, TH / 2
        elif n["kind"] == "xor":
            hw = hh = GD
        else:
            hw = hh = ER
        dx, dy = {"l": (-hw, 0), "r": (hw, 0), "t": (0, hh), "b": (0, -hh)}[side]
        return n["x"] + dx, n["y"] + dy

    def render(self, path, width_in=10.0, fs=8.0):
        n_l = len(self.lanes)
        x0, x1, y0, y1 = -1.25, self.width, -n_l * LH, 0
        scale = width_in / (x1 - x0)
        fig, ax = plt.subplots(figsize=((x1 - x0) * scale, (y1 - y0) * scale))
        ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off")
        fig.subplots_adjust(0.005, 0.005, 0.995, 0.995)
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, lw=1.2))
        ax.add_patch(Rectangle((x0, y0), 0.42, y1 - y0, fc="white", ec="black", lw=1.2))
        ax.text(x0 + 0.21, (y0 + y1) / 2, self.title, rotation=90, ha="center", va="center",
                fontsize=fs + 1.5, fontweight="bold")
        for i, name in enumerate(self.lanes):
            top = -i * LH
            ax.add_patch(Rectangle((x0 + 0.42, top - LH), 0.55, LH, fc="#f0f0f0", ec="black", lw=1.2))
            ax.text(x0 + 0.695, top - LH / 2, "\n".join(textwrap.wrap(name, 12)), rotation=90,
                    ha="center", va="center", fontsize=fs)
            if i:
                ax.plot([x0 + 0.42, x1], [top, top], color="black", lw=1.3)
        for nid, n in self.nodes.items():
            x, y = n["x"], n["y"]
            if n["kind"] == "task":
                ax.add_patch(FancyBboxPatch((x - TW / 2, y - TH / 2), TW, TH,
                             boxstyle="round,pad=0,rounding_size=0.12", fc="#d9e8fb" if n["shade"] else "white",
                             ec="black", lw=1.3, zorder=3))
                ax.text(x, y, "\n".join(textwrap.wrap(n["label"], 15)), ha="center", va="center",
                        fontsize=fs - 0.8, zorder=4, linespacing=1.05)
            elif n["kind"] == "xor":
                ax.add_patch(Polygon([(x - GD, y), (x, y + GD), (x + GD, y), (x, y - GD)], fc="white",
                                     ec="black", lw=1.3, zorder=3))
                k = GD * 0.42
                ax.plot([x - k, x + k], [y - k, y + k], color="black", lw=1.3, zorder=4)
                ax.plot([x - k, x + k], [y + k, y - k], color="black", lw=1.3, zorder=4)
                dy = n["dy"] if n["dy"] is not None else -GD - 0.05
                ax.text(x + n["dx"], y + dy, "\n".join(textwrap.wrap(n["label"], 15)), ha="center",
                        va="top" if dy < 0 else "bottom", fontsize=fs - 0.8, zorder=4)
            else:
                ax.add_patch(Circle((x, y), ER, fc="white", ec="black", lw=1.3 if n["kind"] == "start" else 3.2, zorder=3))
                ax.text(x + n["dx"], y - ER - 0.06, "\n".join(textwrap.wrap(n["label"], 15)), ha="center",
                        va="top", fontsize=fs - 0.8, zorder=4)
        for src, sp, dst, dp, via, label, lpos in self.edges:
            a, b = self._port(src, sp), self._port(dst, dp)
            if via is None:
                if sp in "lr" and dp in "tb":
                    via = [(b[0], a[1])]
                elif sp in "tb" and dp in "lr":
                    via = [(a[0], b[1])]
                else:
                    via = []
            pts = [a] + list(via) + [b]
            for p, q in zip(pts[:-2], pts[1:-1]):
                ax.plot([p[0], q[0]], [p[1], q[1]], color="black", lw=1.3, zorder=2, solid_capstyle="butt")
            ax.annotate("", xy=pts[-1], xytext=pts[-2], zorder=2,
                        arrowprops=dict(arrowstyle="-|>", lw=1.3, color="black", shrinkA=0, shrinkB=0,
                                        mutation_scale=11))
            if label:
                lx, ly = lpos if lpos else ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 0.1)
                ax.text(lx, ly, label, fontsize=fs - 1.0, style="italic", ha="center", va="bottom", zorder=4)
        fig.savefig(path, dpi=200)
        plt.close(fig)
