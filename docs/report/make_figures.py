"""Figures for the Stage 1 report.  python docs/report/make_figures.py"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

OUT = Path(__file__).resolve().parent / "figures"
OUT.mkdir(exist_ok=True)

CODE = "#DCEBFA"   # enforced in code
MODEL = "#FDE8D2"  # model call
DATA = "#E3F4E1"   # data / storage
EXT = "#EEEEEE"    # external service
EDGE = "#4A4A4A"


def box(ax, x, y, w, h, title, sub, color):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                fc=color, ec=EDGE, lw=1.1))
    ax.text(x + w / 2, y + h * 0.64, title, ha="center", va="center", fontsize=9.5, weight="bold")
    ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=7.6, color="#333333")


def arrow(ax, x1, y1, x2, y2, label=None, style="-|>", dashed=False):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style, mutation_scale=11, lw=1.1, color=EDGE,
                                 linestyle="--" if dashed else "-"))
    if label:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.12, label, ha="center", fontsize=7, color="#555555")


def architecture() -> None:
    fig, ax = plt.subplots(figsize=(11, 5.6))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 5.6)
    ax.axis("off")

    # main pipeline (top row, left -> right)
    y, h, w = 3.55, 0.95, 1.55
    xs = [0.15, 1.95, 3.75, 5.55, 7.35, 9.15]
    steps = [
        ("Student UI", "React · VI / EN / ZH-TW\nstage · More hints · Web", DATA),
        ("1. Retrieval", "BM25 (FTS5) + bge-m3\nRRF → reranker", CODE),
        ("2. Turn analysis", "Qwen, JSON: kind,\nneeds_web, has_code", MODEL),
        ("3. Tier + prompt", "tier 1→2→3 in code\nrules · 5 examples", CODE),
        ("4. Qwen3-8B", "thinking for solve /\ndebug turns", MODEL),
        ("5. Output check", "≤10 lines · no def/class\nlint · language · cites", CODE),
    ]
    for x, (t, s, c) in zip(xs, steps):
        box(ax, x, y, w, h, t, s, c)
    for a, b in zip(xs[:-1], xs[1:]):
        arrow(ax, a + w, y + h / 2, b, y + h / 2)

    # redo loop
    ax.add_patch(FancyArrowPatch((xs[5] + 0.45, y + h), (xs[4] + 1.1, y + h), connectionstyle="arc3,rad=0.55",
                                 arrowstyle="-|>", mutation_scale=11, lw=1.1, color="#B03A2E"))
    ax.text((xs[4] + xs[5]) / 2 + 0.75, y + h + 0.42, "blocked → rewrite as a hint (≤ 2×)", ha="center",
            fontsize=7.5, color="#B03A2E")

    # bottom row: back to the student + log
    yb = 1.75
    box(ax, 9.15, yb, w, h, "6. Finalize", "sanitize citations\nweb footer · greeting", CODE)
    box(ax, 6.9, yb, 1.9, h, "Conversation log", "append-only JSONL\nSHA-256 hash chain", DATA)
    box(ax, 0.15, yb, w, h, "Reply shown", "tier badge · sources\ncheck status", DATA)
    arrow(ax, xs[5] + w / 2, y, 9.15 + w / 2, yb + h)
    arrow(ax, 9.15, yb + h / 2, 6.9 + 1.9, yb + h / 2)
    arrow(ax, 6.9, yb + h / 2, 0.15 + w, yb + h / 2, "checked reply")

    # knowledge base + external services
    box(ax, 1.95, 0.2, 1.55, 0.95, "Knowledge base", "11 sources · 152 chunks\norganizer docs + notes", DATA)
    arrow(ax, 1.95 + w / 2, 1.15, 1.95 + w / 2, y, dashed=True)
    box(ax, 3.75, 0.2, 2.05, 0.95, "Kaggle T4×2", "vLLM Qwen3-8B · bge-m3 +\nreranker · cloudflared + ntfy", EXT)
    box(ax, 6.0, 0.2, 1.6, 0.95, "Tavily (opt-in)", "web results [W#]\nexternal, unverified", EXT)
    arrow(ax, 6.8, 1.15, 6.6, y, dashed=True)

    # legend
    for i, (c, lbl) in enumerate([(CODE, "enforced in code"), (MODEL, "model call"), (DATA, "data / UI"), (EXT, "external service")]):
        ax.add_patch(FancyBboxPatch((8.05 + (i % 2) * 1.5, 0.62 - (i // 2) * 0.36), 0.22, 0.2, boxstyle="round,pad=0.01",
                                    fc=c, ec=EDGE, lw=0.8))
        ax.text(8.33 + (i % 2) * 1.5, 0.72 - (i // 2) * 0.36, lbl, fontsize=7.5, va="center")

    fig.tight_layout()
    fig.savefig(OUT / "architecture.png", dpi=200)
    plt.close(fig)


def tiers() -> None:
    fig, ax = plt.subplots(figsize=(10, 2.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 2.6)
    ax.axis("off")
    specs = [
        ("Tier 1 · Direction", "one place to look + a question\nno technique names · 0 code lines", 0.1),
        ("Tier 2 · Specific hint", "exactly one technique + why\n≤ 3 code lines", 3.55),
        ("Tier 3 · Short example", "3–10 top-level lines, TODOs\nno def/class · never the whole solution", 7.0),
    ]
    for t, s, x in specs:
        box(ax, x, 0.9, 2.9, 1.2, t, s, CODE)
    arrow(ax, 3.02, 1.5, 3.53, 1.5)
    arrow(ax, 6.47, 1.5, 6.98, 1.5)
    ax.text(3.28, 2.3, "More hints", ha="center", fontsize=7.5)
    ax.text(6.73, 2.3, "More hints", ha="center", fontsize=7.5)
    ax.text(5.0, 0.35, "New question → back to Tier 1 (question_no + 1) · competition facts are answered fully at every tier",
            ha="center", fontsize=8, color="#333333")
    fig.tight_layout()
    fig.savefig(OUT / "tiers.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    architecture()
    tiers()
    print("figures written to", OUT)
