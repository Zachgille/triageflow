"""Draws the README banner (docs/assets/TriageFlow_Banner.png) with Matplotlib.

The mark is a small ticket queue: three tickets come in on the left, and each one
is routed to its own lane on the right, the way TriageFlow keeps every company's
tickets apart.
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent / "TriageFlow_Banner.png"

INK = "#1b2f45"
SLATE = "#4f6d8f"
MUTED = "#4a5868"
LANES = ["#7fa6c9", "#8cc2a0", "#e2c07f"]
BG = "#f6f8fb"

W, H = 16, 4
fig, ax = plt.subplots(figsize=(W, H))
fig.patch.set_facecolor(BG)
ax.set_xlim(0, W)
ax.set_ylim(0, H)
ax.axis("off")

# Mark: three incoming tickets, each routed to its own lane.
for i, color in enumerate(LANES):
    y = 2.75 - i * 0.75
    ax.add_patch(FancyBboxPatch((0.9, y - 0.22), 1.1, 0.44,
                                boxstyle="round,pad=0,rounding_size=0.1",
                                fc="white", ec=INK, lw=2.2))
    ax.add_patch(FancyBboxPatch((0.9, y - 0.22), 0.16, 0.44,
                                boxstyle="round,pad=0,rounding_size=0.06",
                                fc=color, ec="none"))
    ax.plot([1.2, 1.75], [y, y], color="#b7c2cf", lw=3, solid_capstyle="round")
    ax.add_patch(FancyArrowPatch((2.05, y), (2.75, y), arrowstyle="-|>",
                                 mutation_scale=16, lw=2.4, color=color))
    ax.add_patch(FancyBboxPatch((2.85, y - 0.24), 0.18, 0.48,
                                boxstyle="round,pad=0,rounding_size=0.06",
                                fc=color, ec="none"))

# Wordmark and tagline.
first = ax.text(3.75, 2.32, "Triage", fontsize=58, fontweight="bold", color=INK,
                ha="left", va="center")
# Put "Flow" right after "Triage" so it reads as one word.
fig.canvas.draw()
right_edge = ax.transData.inverted().transform(
    first.get_window_extent().get_points())[1][0]
ax.text(right_edge, 2.32, "Flow", fontsize=58, fontweight="bold", color=SLATE,
        ha="left", va="center")
ax.text(3.8, 1.15, "Multi-company help desk with per-company data isolation",
        fontsize=21, color=MUTED, ha="left", va="center")

fig.savefig(OUT, dpi=100, facecolor=BG)
print("wrote", OUT)
