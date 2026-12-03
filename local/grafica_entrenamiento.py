"""Gráfica del ajuste fino de la Fase 5. Uso (desde Atenea/): python -m local.grafica_entrenamiento"""
import csv
import json
import math

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from atenea.config import RAIZ

R = RAIZ / "resultados" / "local" / "fase5"
AZUL, NARANJA = "#2a78d6", "#eb6834"
FONDO, TINTA, TINTA2, REJILLA = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e1"
VENTANA = 20


def leer(nombre):
    with open(R / f"{nombre}.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def n(v, d=3):
    return f"{v:.{d}f}".replace(".", ",")


def main():
    tr, va = leer("perdida_train"), leer("perdida_val")
    info = json.loads((R / "entrenamiento.json").read_text(encoding="utf-8"))
    xt = [int(f["paso"]) for f in tr]
    yt = [float(f["perdida_train"]) for f in tr]
    media = [sum(yt[max(0, i - VENTANA + 1): i + 1]) / len(yt[max(0, i - VENTANA + 1): i + 1]) for i in range(len(yt))]
    xv = [int(f["paso"]) for f in va]
    yv = [float(f["perdida_val"]) for f in va]
    mejor = info["adaptador_guardado"]
    por_epoca = math.ceil(info["ejemplos"]["train"] / info["config"]["lote"])

    plt.rcParams.update({"font.family": ["Segoe UI", "DejaVu Sans"], "text.color": TINTA, "axes.labelcolor": TINTA2,
                         "xtick.color": TINTA2, "ytick.color": TINTA2, "axes.edgecolor": REJILLA})
    fig, (a, b) = plt.subplots(2, 1, figsize=(10, 8), dpi=150, gridspec_kw=dict(height_ratios=[2, 1], hspace=0.42))
    fig.patch.set_facecolor(FONDO)
    for ax in (a, b):
        ax.set_facecolor(FONDO)
        ax.grid(axis="y", color=REJILLA, linewidth=0.8)
        ax.spines[["top", "right", "left"]].set_visible(False)
        ax.tick_params(length=0)
        ax.set_xlim(-4, xt[-1] + 4)
        for e in range(1, info["config"]["epocas"]):
            ax.axvline(e * por_epoca, color=TINTA2, linewidth=0.8, linestyle=(0, (2, 3)))
        ax.yaxis.set_major_formatter(lambda v, _: n(v, 2 if ax is b else 1))

    a.plot(xt, yt, color=AZUL, linewidth=0.8, alpha=0.28, label="Entrenamiento, cada paso")
    a.plot(xt, media, color=AZUL, linewidth=2, label=f"Entrenamiento, media de {VENTANA} pasos")
    a.plot(xv, yv, color=NARANJA, linewidth=2, marker="o", markersize=7, markeredgecolor=FONDO, markeredgewidth=1.5, label="Validación")
    a.set_ylim(bottom=0)
    a.set_ylabel("Pérdida (entropía cruzada)")
    a.set_title("Toda la corrida", loc="left", fontsize=11, color=TINTA2)
    a.annotate(f"validación inicial: {n(yv[0])}", (xv[0], yv[0]), xytext=(70, 28), textcoords="offset points", fontsize=9, color=TINTA2,
               arrowprops=dict(arrowstyle="-", color=TINTA2, linewidth=0.8, shrinkB=6))
    for e in range(info["config"]["epocas"]):
        a.text((e + 0.5) * por_epoca, a.get_ylim()[1] * 0.97, f"época {e + 1}", ha="center", va="top", fontsize=9, color=TINTA2)
    a.legend(loc="upper right", bbox_to_anchor=(1, 0.9), frameon=False, fontsize=9)

    b.plot(xv[1:], yv[1:], color=NARANJA, linewidth=2, marker="o", markersize=7, markeredgecolor=FONDO, markeredgewidth=1.5)
    b.set_ylim(min(yv[1:]) - 0.17, max(yv[1:]) + 0.09)
    b.set_title("Detalle de la validación, desde la primera evaluación (escala ampliada)", loc="left", fontsize=11, color=TINTA2)
    b.set_xlabel("Paso de entrenamiento")
    b.set_ylabel("Pérdida de validación")
    for x, y in zip(xv[1:], yv[1:]):
        b.annotate(n(y), (x, y), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=8.5, color=TINTA2)
    b.plot([mejor["paso"]], [mejor["perdida_val"]], marker="o", markersize=14, markerfacecolor="none", markeredgecolor=TINTA, linestyle="none")
    b.annotate(f"adaptador guardado (paso {mejor['paso']})", (mejor["paso"], mejor["perdida_val"]), xytext=(0, -20),
               textcoords="offset points", ha="center", fontsize=9, color=TINTA)

    fig.suptitle("Qwen3-4B-Instruct-2507 · ajuste fino LoRA en BF16", x=0.125, ha="left", fontsize=14, fontweight="bold", y=0.975)
    fig.text(0.125, 0.928, f"r=8, alpha=16, lr 2e-4, {info['config']['epocas']} épocas, {info['pasos_hechos']} pasos en {n(info['segundos'] / 60, 1)} min · "
                           f"{info['ejemplos']['train']} ejemplos de entrenamiento y {info['ejemplos']['val']} de validación", fontsize=9.5, color=TINTA2)
    ruta = R / "entrenamiento.png"
    fig.savefig(ruta, facecolor=FONDO, bbox_inches="tight")
    print(ruta)


if __name__ == "__main__":
    main()
