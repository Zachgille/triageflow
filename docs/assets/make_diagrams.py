"""Diagram-as-code for the two TriageFlow architecture diagrams (Matplotlib).

Run:  python docs/assets/make_diagrams.py
      ->  writes TriageFlow_System_Overview.png and TriageFlow_Comment_Workflow.png
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT = Path(__file__).resolve().parent

INK = "#1b2f45"
MUTED = "#3f4c5e"
LINE = "#5b677a"
STOP = "#8a2a2a"
FILL = {
    "person": "#eaf3f6",
    "app": "#deeaf4",
    "data": "#dfefe4",
    "background": "#f8e9cb",
    "stop": "#f9e0de",
}


def canvas(w, h, title):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    ax.text(0.4, h - 0.5, title, fontsize=22, fontweight="bold", color=INK, ha="left", va="center")
    return fig, ax


def box(ax, x0, y0, x1, y1, title, body, kind):
    ax.add_patch(FancyBboxPatch(
        (x0, y0), x1 - x0, y1 - y0,
        boxstyle="round,pad=0,rounding_size=0.14",
        fc=FILL[kind], ec=STOP if kind == "stop" else INK, lw=2, zorder=2))
    ax.text(x0 + 0.22, y1 - 0.22, title, fontsize=15, fontweight="bold", color=INK,
            ha="left", va="top", zorder=3)
    ax.text(x0 + 0.22, y1 - 0.68, body, fontsize=12, color=MUTED, ha="left", va="top",
            linespacing=1.35, zorder=3)


def arrow(ax, start, end, label=None, side="above", label_at=0.5, color=LINE):
    """Draw an arrow; its label sits right against the line on the given side."""
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>", mutation_scale=20,
                                 lw=2.2, color=color, shrinkA=0, shrinkB=0, zorder=1))
    if label:
        lx = start[0] + (end[0] - start[0]) * label_at
        ly = start[1] + (end[1] - start[1]) * label_at
        gap = 0.12
        dx, dy, ha, va = {
            "above": (0, gap, "center", "bottom"),
            "below": (0, -gap, "center", "top"),
            "right": (gap, 0, "left", "center"),
            "left": (-gap, 0, "right", "center"),
        }[side]
        ax.text(lx + dx, ly + dy, label, fontsize=12, color=INK, ha=ha, va=va,
                linespacing=1.25, zorder=4)


def save(fig, name):
    fig.savefig(OUT / name, dpi=120, facecolor="white", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


# Four columns, 3.4 wide with 2.0 gaps, shared by both diagrams.
C1, C2, C3, C4 = (0.4, 3.8), (5.8, 9.2), (11.2, 14.6), (16.6, 20.0)


# ---------------------------------------------------------------------------
# Diagram 1: system overview, for a new developer
# ---------------------------------------------------------------------------
def system_overview():
    fig, ax = canvas(20.4, 10.0, "TriageFlow system overview")

    agent = (C1[0], 6.2, C1[1], 8.4)
    web = (C2[0], 6.2, C2[1], 8.4)
    api = (C3[0], 6.2, C3[1], 8.4)
    db = (C4[0], 3.2, C4[1], 8.4)
    clerk = (C2[0], 3.2, C2[1], 4.8)
    worker = (C3[0], 3.2, C3[1], 4.8)
    redis = (C3[0], 0.2, C3[1], 1.6)

    box(ax, *agent, "Support agent", "Uses the app in a\nweb browser", "person")
    box(ax, *web, "Web app (Next.js)", "The screens the agent\nsees and clicks", "app")
    box(ax, *api, "API (NestJS)", "Checks who the agent is\nand which company they\nwork for, then runs the\nticket, comment, and\ndashboard logic", "app")
    box(ax, *db, "PostgreSQL", "One shared database.\nEvery row is tagged\nwith its company.\n\nHolds tickets, comments,\nSLA breaches, and\ndaily stats.", "data")
    box(ax, *clerk, "Clerk", "Outside sign-in service", "person")
    box(ax, *worker, "Worker", "Separate process for\nSLA checks and daily stats", "background")
    box(ax, *redis, "Redis + BullMQ", "Holds the job schedule", "background")

    row1 = 7.3
    arrow(ax, (agent[2], row1), (web[0], row1), "opens\nthe app")
    arrow(ax, (web[2], row1), (api[0], row1), "sends requests\nwith the token")
    arrow(ax, (api[2], row1), (db[0], row1), "reads and\nwrites one\ncompany's data")
    arrow(ax, (7.5, clerk[3]), (7.5, web[1]), "signs the agent in\nand gives a token", side="right")
    arrow(ax, (worker[2], 4.0), (db[0], 4.0), "records SLA\nbreaches and\ndaily stats")
    arrow(ax, (12.0, worker[1]), (12.0, redis[3]), "schedules\nrepeating jobs", side="left")
    arrow(ax, (13.8, redis[3]), (13.8, worker[1]), "hands jobs\nback when due", side="right")

    save(fig, "TriageFlow_System_Overview.png")


# ---------------------------------------------------------------------------
# Diagram 2: posting a comment, for a maintainer reviewing security
# ---------------------------------------------------------------------------
def comment_workflow():
    fig, ax = canvas(20.4, 10.6, "TriageFlow: how a new comment is checked and saved")

    stop = (C2[0], 7.4, C3[1], 8.8)
    browser = (C1[0], 3.9, C1[1], 5.9)
    checks = (C2[0], 3.9, C2[1], 5.9)
    service = (C3[0], 3.9, C3[1], 5.9)
    db = (C4[0], 3.9, C4[1], 5.9)
    public = (C3[0] + 0.4, 0.2, C3[1] + 0.4, 2.1)
    internal = (C4[0], 0.2, C4[1], 2.1)

    box(ax, *stop, "Request stopped", "The agent gets an error, and nothing is saved", "stop")
    box(ax, *browser, "Agent's browser", "The web app sends the\nnew comment with the\nagent's sign-in token", "person")
    box(ax, *checks, "API access checks", "Is the sign-in token\n(from Clerk) valid?\nIs the agent an active\nmember of this company?", "app")
    box(ax, *service, "CommentService", "Can this agent post this\nkind of comment?\nIs the ticket in this\ncompany?", "app")
    box(ax, *db, "PostgreSQL", "One transaction saves the\ncomment and an audit log\nentry together", "data")
    box(ax, *public, "Public reply", "The first staff reply marks\nthe ticket as answered,\nwhich stops its first-\nresponse SLA clock", "data")
    box(ax, *internal, "Internal note", "Never counts as a reply.\nOnly staff with internal\naccess can read it.", "data")

    mid = 4.9
    arrow(ax, (browser[2], mid), (checks[0], mid), "sends the\ncomment")
    arrow(ax, (checks[2], mid), (service[0], mid), "passes on the\nagent's company\nand permissions")
    arrow(ax, (service[2], mid), (db[0], mid), "saves the\ncomment")

    arrow(ax, (7.5, checks[3]), (7.5, stop[1]), "rejects a bad token (401)\nor a non-member (403)",
          side="right", color=STOP)
    arrow(ax, (12.9, service[3]), (12.9, stop[1]), "rejects a missing permission (403)\nor another company's ticket (404)",
          side="right", color=STOP)

    arrow(ax, (17.4, db[1]), (14.4, public[3]), "if public", side="left", label_at=0.45)
    arrow(ax, (18.9, db[1]), (18.9, internal[3]), "if internal", side="right")

    save(fig, "TriageFlow_Comment_Workflow.png")


if __name__ == "__main__":
    system_overview()
    comment_workflow()
    print("wrote TriageFlow_System_Overview.png and TriageFlow_Comment_Workflow.png")
