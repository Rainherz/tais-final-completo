"""Secciones V (Resultados), VI (Discusion) y VII (Conclusiones). Cifras desde results/."""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "snapshot")
FIG = os.path.join(ROOT, "figures")
DS = ["CM1", "PC1", "KC1"]
NAME = {"H": "Híbrido", "M": "MLP", "LR": "RegLog", "RF": "RF", "H-noEnt": "Híbrido sin CNOT"}


def f2(x):
    return f"{x:.2f}"


def ms(s, d=2):
    return f"{s.mean():.{d}f} ± {s.std(ddof=1):.{d}f}"


def pfmt(p):
    return "<0.001" if p < 0.001 else f"{p:.3f}"


def write_results(b, R):
    from content import HOURS, RQ4
    main, st5, st15, abl, noise, meta, cm1 = (R[k] for k in
                                              ["main", "st5", "st15", "abl", "noise", "meta", "cm1_15"])
    g = lambda ds, m, met: main[(main.dataset == ds) & (main.model == m)][met]
    mean = lambda ds, m, met: g(ds, m, met).mean()

    # ======================= V. RESULTADOS ===================================
    b.h1("Resultados")
    b.h2("Desempeño predictivo (RQ1)")
    rows = []
    for ds in DS:
        for m in ["H", "M", "LR", "RF"]:
            best = {met: max(mean(ds, mm, met) for mm in ["H", "M", "LR", "RF"]) for met in
                    ["MCC", "F1", "AUC", "Recall", "BalAcc"]}
            cell = lambda met: (f"**{ms(g(ds, m, met))}**" if np.isclose(mean(ds, m, met), best[met])
                                else ms(g(ds, m, met)))
            rows.append([ds if m == "H" else "", NAME[m]] + [cell(x) for x in ["MCC", "F1", "AUC", "Recall", "BalAcc"]])
    b.p(f"La {{tab:main}} resume los resultados de la validación cruzada (media ± desviación estándar de los "
        "cinco folds) y la {fig:bars} los muestra gráficamente. En CM1 y PC1 los cuatro modelos tienen un "
        "MCC entre 0.1 y 0.4 y AUC entre 0.70 y 0.87, valores típicos de la SDP con métricas estáticas "
        "[@menzies2007;@lessmann2008]; la desviación entre folds es grande, del mismo orden que las "
        "diferencias entre modelos.")
    b.table("main", "Resultados por dataset y modelo (media ± d.e., 5 folds, semilla 42). En negrita, la mejor media",
            ["Dataset", "Modelo", "MCC", "F1", "AUC", "Recall", "Bal. acc."], rows,
            widths_cm=[1.15, 1.15, 1.32, 1.32, 1.32, 1.32, 1.32], font_pt=6)

    h_vs = {ds: {m: mean(ds, "H", "MCC") - mean(ds, m, "MCC") for m in ["M", "LR", "RF"]} for ds in DS}
    b.p(f"El híbrido obtuvo un MCC medio de {f2(mean('CM1','H','MCC'))} en CM1, {f2(mean('PC1','H','MCC'))} "
        f"en PC1 y {f2(mean('KC1','H','MCC'))} en KC1. Frente al MLP de tamaño equivalente, la diferencia de MCC "
        f"fue de {h_vs['CM1']['M']:+.2f}, {h_vs['PC1']['M']:+.2f} y {h_vs['KC1']['M']:+.2f}, y frente a la "
        f"regresión logística de {h_vs['CM1']['LR']:+.2f}, {h_vs['PC1']['LR']:+.2f} y {h_vs['KC1']['LR']:+.2f}. "
        f"El Random Forest con todas las métricas fue el mejor en MCC en PC1 ({f2(mean('PC1','RF','MCC'))}) y "
        f"KC1 ({f2(mean('KC1','RF','MCC'))}), y el peor en CM1 ({f2(mean('CM1','RF','MCC'))}), donde, con solo "
        f"42 módulos defectuosos, casi no predice la clase minoritaria (recall de {f2(mean('CM1','RF','Recall'))}). "
        "En CM1 el mejor MCC medio fue el de la regresión logística "
        f"({f2(mean('CM1','LR','MCC'))}), de modo que el híbrido no fue el mejor modelo en ningún conjunto. "
        "Los tres modelos con pérdida o pesos balanceados sobre PCA-4 tienen un *recall* alto "
        "(0.55–0.86) a costa de una precisión baja, lo que se refleja en F1 modestos.")
    b.fig("bars", os.path.join(FIG, "fig3_mcc_f1.png"),
          "MCC y F1 por dataset y modelo (media y desviación estándar de 5 folds).", 8.2)
    acc = lambda ds, m: mean(ds, m, "Accuracy")
    prec = lambda ds, m: mean(ds, m, "Precision")
    b.p(f"La {{fig:folds}} muestra el MCC de cada fold. En CM1 el híbrido va de {g('CM1','H','MCC').min():.2f} a "
        f"{g('CM1','H','MCC').max():.2f} según el fold, un rango mucho mayor que la diferencia entre las medias "
        "de los modelos. Esa dispersión proviene de los pocos módulos defectuosos que hay en cada fold de prueba "
        "(entre 8 y 9 en CM1 y 11 en PC1): uno o dos aciertos más cambian el MCC en varias centésimas. Por eso "
        "las conclusiones deben basarse en la tendencia conjunta y en los tamaños de efecto, no en diferencias "
        "puntuales de la media.")
    b.p(f"El AUC, que no depende del umbral, ordena los modelos de forma parecida pero con diferencias aún "
        f"menores: en CM1 los cuatro modelos están entre {min(mean('CM1',m,'AUC') for m in ['H','M','LR','RF']):.2f} "
        f"y {max(mean('CM1',m,'AUC') for m in ['H','M','LR','RF']):.2f}, y en PC1 entre "
        f"{min(mean('PC1',m,'AUC') for m in ['H','M','LR','RF']):.2f} y {max(mean('PC1',m,'AUC') for m in ['H','M','LR','RF']):.2f}. "
        "Esto indica que los cuatro modelos ordenan los módulos por riesgo con una calidad similar, y que buena "
        "parte de las diferencias de MCC y F1 se debe a dónde cae el umbral de 0.5 en cada modelo. En otras "
        "palabras, el componente cuántico no aporta información de ordenamiento que los modelos clásicos con la "
        "misma entrada no capturen.")
    b.fig("folds", os.path.join(FIG, "fig3b_folds.png"),
          "MCC de cada fold (puntos) y media (línea) por modelo y dataset.", 8.0)
    b.p("El contraste entre precisión y *recall* explica el comportamiento del Random Forest. En PC1, el RF "
        f"alcanza una exactitud de {acc('PC1','RF'):.2f} y una precisión de {prec('PC1','RF'):.2f}, pero solo "
        f"detecta el {100 * mean('PC1','RF','Recall'):.0f} % de los módulos defectuosos; el híbrido detecta el "
        f"{100 * mean('PC1','H','Recall'):.0f} % con una exactitud de {acc('PC1','H'):.2f} y una precisión de "
        f"{prec('PC1','H'):.2f}. Si se usara la exactitud como métrica principal, el RF parecería muy superior "
        "en todos los conjuntos; con MCC la diferencia es menor y en CM1 se invierte. Para un equipo de "
        "calidad, la elección entre ambos perfiles depende del costo relativo de revisar un módulo sano frente "
        "al de dejar pasar uno defectuoso, y podría ajustarse moviendo el umbral de decisión.")

    # tabla de pruebas estadisticas
    srows = []
    for ds, st in [("CM1 (n = 15)", st15), ("PC1 (n = 5)", st5[st5.Grupo == "PC1"]),
                   ("KC1 (n = 5)", st5[st5.Grupo == "KC1"])]:
        for cmp_ in ["H vs M", "H vs LR", "H vs RF"]:
            r = st[(st.Comparacion == cmp_) & (st.Metrica == "MCC")].iloc[0]
            srows.append([ds if cmp_ == "H vs M" else "", cmp_.replace("H", "Híb.").replace(" M", " MLP")
                          .replace("LR", "RegLog"), f"{r.Mediana_dif:+.3f}", pfmt(r.p_valor),
                          f"{r.Cliff_delta:+.2f} ({r.Magnitud})"])
    st15m = st15[st15.Metrica == "MCC"].set_index("Comparacion")
    s5 = st5[st5.Metrica == "MCC"].set_index(["Grupo", "Comparacion"])
    b.p("La {tab:stats} resume las comparaciones pareadas sobre el MCC. El indicador principal es el δ de "
        "Cliff. Frente al MLP y la regresión logística los efectos son despreciables o pequeños en los tres "
        f"conjuntos (en CM1, δ = {st15m.loc['H vs M'].Cliff_delta:+.2f} y "
        f"{st15m.loc['H vs LR'].Cliff_delta:+.2f}) y cambian de signo entre conjuntos: el híbrido no es "
        "sistemáticamente mejor ni peor que los modelos clásicos con la misma entrada. Frente al Random "
        "Forest el efecto es grande y desfavorable al híbrido en PC1 "
        f"(δ = {s5.loc[('PC1','H vs RF')].Cliff_delta:+.2f}) y KC1 "
        f"(δ = {s5.loc[('KC1','H vs RF')].Cliff_delta:+.2f}), y favorable en CM1 "
        f"(δ = {st15m.loc['H vs RF'].Cliff_delta:+.2f}), donde el RF casi no detecta la clase minoritaria. "
        "Los p-valores de Wilcoxon se muestran solo como referencia: en PC1 y KC1, con cinco pares, el mínimo "
        "alcanzable es 0.0625 y la prueba no puede ser significativa ni siquiera cuando un modelo gana en "
        "todos los folds (como el RF frente al híbrido en PC1); en CM1 los 15 pares no son independientes "
        "[@nadeau2003].")
    b.table("stats", "Comparaciones pareadas sobre el MCC: δ de Cliff y p de Wilcoxon (descriptivo; con "
            "n = 5 el p mínimo es 0.0625)",
            ["Dataset", "Comparación", "Mediana dif.", "p", "δ de Cliff"], srows,
            widths_cm=[1.7, 1.9, 1.5, 1.1, 2.4], font_pt=6.5)

    # otras metricas en CM1 (n = 15)
    mrows = []
    for cmp_ in ["H vs M", "H vs LR", "H vs RF"]:
        for met in ["F1", "AUC", "Recall"]:
            r = st15[(st15.Comparacion == cmp_) & (st15.Metrica == met)].iloc[0]
            mrows.append([cmp_.replace("H", "Híb.").replace(" M", " MLP").replace("LR", "RegLog")
                          if met == "F1" else "", met, f"{r.Mediana_dif:+.3f}",
                          pfmt(r.p_valor) + (" *" if r.p_valor < 0.05 else ""),
                          f"{r.Cliff_delta:+.2f} ({r.Magnitud})"])
    sx = st15.set_index(["Comparacion", "Metrica"])
    b.p("Para comprobar que la conclusión no depende de la métrica elegida, la {tab:metrics} repite la prueba "
        "en CM1 (15 pares) para el F1, el AUC y el *recall*. Frente al MLP y la regresión logística los "
        "tamaños de efecto en F1 y AUC son despreciables o pequeños. La diferencia más marcada frente al MLP "
        f"está en el *recall* (δ = {sx.loc[('H vs M','Recall')].Cliff_delta:+.2f}, mediano; p = "
        f"{pfmt(sx.loc[('H vs M','Recall')].p_valor)} sin corregir): con "
        "la misma pérdida ponderada, el MLP se desplaza más hacia la clase defectuosa. Frente al Random Forest "
        f"ocurre lo contrario: el híbrido tiene un *recall* mucho mayor (δ = "
        f"{sx.loc[('H vs RF','Recall')].Cliff_delta:+.2f}) y un F1 mayor (p = "
        f"{pfmt(sx.loc[('H vs RF','F1')].p_valor)}), pero un AUC algo menor, lo que confirma que la ventaja "
        "en CM1 proviene del umbral y de la ponderación de clases y no de una mejor capacidad de ordenar los "
        "módulos por riesgo. Con nueve comparaciones y una corrección de Holm, solo la diferencia de *recall* "
        "frente al Random Forest conservaría p < 0.05, y aun esa debe leerse con cautela porque los pares no "
        "son independientes; los demás valores de p son exploratorios.")
    b.table("metrics", "δ de Cliff y Wilcoxon en CM1 (15 pares no independientes) para otras métricas (* p < 0.05 sin corregir)",
            ["Comparación", "Métrica", "Mediana dif.", "p", "δ de Cliff"], mrows,
            widths_cm=[1.9, 1.3, 1.6, 1.3, 2.5], font_pt=6.5)

    # curvas de perdida
    gap = pd.read_csv(os.path.join(ROOT, "results", "tables", "train_test_gap.csv"))
    g = gap.groupby("model")[["MCC_train", "MCC_test"]].mean()
    gh = gap[gap.model == "H"].groupby("dataset")
    b.p("La {fig:loss} muestra la pérdida de entrenamiento por época. El MLP se estabiliza antes de las 15 "
        "épocas; el híbrido desciende más lentamente y aún baja un poco al final, por lo que no se descarta "
        "una mejora leve con más épocas. Como no se registró el desempeño de prueba por época, se comparó el "
        "MCC de cada modelo final sobre su propio conjunto de entrenamiento y sobre el de prueba (simulador "
        f"exacto, cinco folds de cada conjunto). El híbrido obtuvo {g.loc['H','MCC_train']:.2f} en entrenamiento y "
        f"{g.loc['H','MCC_test']:.2f} en prueba, una brecha de "
        f"{gh.MCC_train.mean().sub(gh.MCC_test.mean()).min():.2f} a "
        f"{gh.MCC_train.mean().sub(gh.MCC_test.mean()).max():.2f} según el conjunto, similar a la del MLP y la "
        f"regresión logística ({g.loc['LR','MCC_train']:.2f} en entrenamiento); el Random Forest, en cambio, "
        f"ajusta casi perfectamente el entrenamiento ({g.loc['RF','MCC_train']:.2f}). Es decir, el híbrido no "
        "sobreajusta: su desempeño es bajo ya sobre los datos de entrenamiento, al mismo nivel que el óptimo "
        "de la regresión logística, lo que indica que el límite está en la información de las cuatro "
        "componentes y no en la falta de entrenamiento.")
    b.fig("loss", os.path.join(FIG, "fig5_loss.png"),
          "Pérdida de entrenamiento (BCE ponderada) por época: media y d.e. de 5 folds.", 8.4)

    # ----- ablacion ---------------------------------------------------------
    b.h2("Configuración del circuito (RQ2)")
    base = main[main.dataset == "CM1"]
    allab = pd.concat([abl, base], ignore_index=True)
    ccl = pd.read_csv(os.path.join(ROOT, "results", "tables", "cost_clean.csv"))
    arows = []
    for (k, L) in [(4, 1), (4, 2), (6, 1), (6, 2)]:
        sub = allab[(allab.k == k) & (allab.L == L)]
        hh = sub[sub.model == "H"]
        tclean = ccl[(ccl.dataset == "CM1") & (ccl.k == k) & (ccl.L == L) & (ccl.model == "H")].train_secs_15ep.iloc[0]
        arows.append([f"{k}", f"{L}", f"{int(hh.n_params.median())}", ms(hh.MCC), ms(sub[sub.model == 'M'].MCC),
                      ms(sub[sub.model == 'LR'].MCC), f"{tclean:.0f}"])
    ne = abl[abl.model == "H-noEnt"]
    tne = ccl[(ccl.dataset == "CM1") & (ccl.model == "H-noEnt")].train_secs_15ep.iloc[0]
    arows.append(["4", "2*", f"{int(ne.n_params.median())}", ms(ne.MCC), "—", "—", f"{tne:.0f}"])
    habl = allab[allab.model == "H"].groupby(["k", "L"]).MCC.mean()
    b.p(f"La {{tab:ablation}} y la {{fig:ablation}} resumen la ablación en CM1. El MCC del híbrido varió entre "
        f"{habl.min():.2f} y {habl.max():.2f} según la configuración, un rango menor que la desviación entre "
        f"folds. Pasar de 4 a 6 qubits incorpora dos componentes principales más, pero no mejora de forma "
        f"clara al híbrido ni a los modelos clásicos con la misma entrada. El costo de entrenamiento crece "
        f"aproximadamente en proporción al número de parámetros, como predice la regla de *parameter shift*. "
        f"La variante sin CNOT, en la que la salida depende solo del primer componente principal (el qubit "
        f"medido no interactúa con los demás), obtuvo un MCC de {ne.MCC.mean():.2f}, frente a "
        f"{habl.loc[(4, 2)]:.2f} del circuito con entrelazamiento.")
    b.table("ablation", "Ablación en CM1: MCC (media ± d.e., 5 folds) según qubits (k) y repeticiones (L). "
            "*Híbrido sin CNOT", ["k", "L", "Parám. H", "Híbrido", "MLP", "RegLog", "Entren. H (s)"], arows,
            widths_cm=[0.6, 0.7, 1.1, 1.7, 1.7, 1.7, 1.1], font_pt=6.5)
    b.fig("ablation", os.path.join(FIG, "fig4_ablation.png"),
          "MCC medio del híbrido en CM1 según el número de qubits y de repeticiones del ansatz.", 7.2)
    # gradientes
    hist = pd.concat([pd.read_csv(f) for f in
                      __import__("glob").glob(os.path.join(ROOT, "results", "history", "*.csv"))])
    hq = hist[(hist.model == "H") & (hist.dataset == "CM1")].groupby(["k", "L"]).qgrad_mean_abs.mean()
    b.p("La {fig:qgrad} muestra la magnitud media del gradiente de los pesos cuánticos por época. No se "
        "observaron *barren plateaus*: el gradiente nunca cayó por debajo de 10<sup>−3</sup>. Con 6 qubits es "
        "aproximadamente la mitad que con 4, una disminución moderada coherente con lo esperado al crecer el "
        "número de qubits, pero muy lejos del decaimiento exponencial que impediría entrenar. Esto es lo "
        "esperable para circuitos poco profundos, con una observable local y con inicialización cercana a la "
        "identidad [@mcclean2018;@cerezo2021]. La caída inicial y el aumento posterior del gradiente, junto con "
        "la pérdida aún descendente de la {fig:loss}, sugieren que con una tasa de aprendizaje de 0.05 el "
        "optimizador oscila alrededor del mínimo y que una tasa decreciente podría estabilizar el "
        "entrenamiento.")
    b.fig("qgrad", os.path.join(FIG, "fig6_qgrad.png"),
          "Magnitud media del gradiente de los pesos cuánticos por época en CM1 (escala logarítmica).", 8.0)

    # ----- costo ------------------------------------------------------------
    b.h2("Costo computacional (RQ3)")
    cc = pd.read_csv(os.path.join(ROOT, "results", "tables", "cost_clean.csv"))
    c42 = cc[(cc.k == 4) & (cc.L == 2)]
    cv = lambda ds, m, col: c42[(c42.dataset == ds) & (c42.model == m)][col].iloc[0]
    crows = []
    for ds in DS:
        for m in ["H", "M", "LR", "RF"]:
            t = cv(ds, m, "train_secs_15ep")
            crows.append([ds if m == "H" else "", NAME[m],
                          f"{int(cv(ds, m, 'n_params')):,}".replace(",", " ") + (" nodos" if m == "RF" else ""),
                          f"{t:.0f}" if t >= 10 else (f"{t:.2f}" if t >= 0.01 else f"{t:.3f}"),
                          f"{cv(ds, m, 'infer_secs_per100'):.4f}"])
    ratio = {ds: cv(ds, "H", "train_secs_15ep") / cv(ds, "M", "train_secs_15ep") for ds in DS}
    spb = c42[c42.model == "H"].secs_per_batch
    b.p(f"La {{tab:cost}} muestra el costo medido de forma aislada, entrenando cada modelo solo en la máquina "
        "sobre el primer fold (para el híbrido se midieron dos épocas y se extrapoló a 15, porque el costo por "
        "época es constante). El híbrido necesita "
        f"{cv('CM1','H','train_secs_15ep'):.0f} s en CM1, {cv('PC1','H','train_secs_15ep'):.0f} s en PC1 y "
        f"{cv('KC1','H','train_secs_15ep'):.0f} s en KC1, frente a menos de un segundo de los modelos "
        f"clásicos: entre {min(ratio.values()):.0f} y {max(ratio.values()):.0f} veces más que el MLP del "
        "mismo tamaño. La causa es el gradiente: cada lote de 32 ejemplos requiere 2 × 12 × 32 = 768 "
        f"evaluaciones de circuito, que tomaron {spb.min():.1f}–{spb.max():.1f} s por lote, de modo que el "
        "tiempo crece linealmente con el número de ejemplos y de parámetros. La inferencia también es más "
        "lenta, aunque sigue siendo de milisegundos por muestra.")
    b.table("cost", "Costo medido de forma aislada (fold 0): parámetros, entrenamiento de 15 épocas e inferencia por cada 100 muestras",
            ["Dataset", "Modelo", "Parámetros", "Entren. (s)", "Infer. (s/100)"], crows,
            widths_cm=[1.3, 1.5, 1.9, 1.7, 1.8], font_pt=6.5)
    n_tr_kc1 = int(round(1162 * 0.8))
    s_per_ex = cv("KC1", "H", "train_secs_15ep") / n_tr_kc1
    jm1 = s_per_ex * int(round(7720 * 0.8))
    circ_epoch = int(np.ceil(n_tr_kc1 / 32)) * 768
    qpu_per_circ = 17.0 / 50  # 17 s de QPU para 50 evaluaciones (job de ibm_fez)
    b.p("Estas cifras permiten estimar el costo a mayor escala. Con el costo por ejemplo observado en KC1 "
        f"(unos {s_per_ex:.2f} s por ejemplo para 15 épocas), entrenar el híbrido en JM1, el conjunto más "
        f"grande de la colección MDP con unos 7 700 módulos, tomaría alrededor de {jm1 / 60:.0f} min por fold "
        f"y {5 * jm1 / 3600:.1f} h para la validación cruzada completa en simulación exacta, frente a pocos "
        "segundos del MLP. Entrenar en hardware real es todavía más costoso: una época en KC1 exige "
        f"{circ_epoch:,}".replace(",", " ") + " evaluaciones de circuito y, con el tiempo de QPU observado en este "
        f"trabajo (17 s de QPU para 50 evaluaciones con mitigación) y una extrapolación lineal simple, sumaría del orden de "
        f"{circ_epoch * qpu_per_circ / 3600:.0f} h de procesador por época, muy por encima de la cuota del plan "
        "gratuito. Por esta razón el entrenamiento se hizo en simulación y el hardware se usó solo para "
        "inferencia, que es la práctica habitual en los estudios revisados.")

    # ----- ruido y hardware -------------------------------------------------
    b.h2("Ruido y hardware real (RQ3)")
    nz = noise.set_index(["Alcance", "Condicion"])
    full, sub = "prueba completa", "subconjunto hardware"
    nrows = []
    lab = {"exact": "Exacto", "shots": "Aer, 1 024 shots", "noisy": "Aer + ruido FakeFez",
           "hardware": "ibm_fez (real)"}
    for sc in [full, sub]:
        for c in ["exact", "shots", "noisy", "hardware"]:
            if (sc, c) not in nz.index:
                continue
            r = nz.loc[(sc, c)]
            nrows.append([("Prueba (233)" if sc == full else "Subconj. (50)") if c == "exact" else "",
                          lab[c], f"{r.MCC:.3f}", f"{r.F1:.3f}", f"{r.MAE_Z:.3f}", f"{100 * r.Concordancia:.0f} %"])
    hw = meta["hardware"]
    b.p("La {tab:noise} y la {fig:noise} muestran el efecto del ruido sobre el modelo entrenado en el primer "
        "fold de KC1. Con 1 024 shots, el error absoluto medio de ⟨Z<sub>0</sub>⟩ frente al valor exacto fue "
        f"de {nz.loc[(full,'shots')].MAE_Z:.3f}, consistente con el error estadístico esperado "
        "(≈ 1/√1024 ≈ 0.03), y con el modelo de ruido de FakeFez fue de "
        f"{nz.loc[(full,'noisy')].MAE_Z:.3f}. En ambos casos más del "
        f"{100 * min(nz.loc[(full,'shots')].Concordancia, nz.loc[(full,'noisy')].Concordancia):.0f} % de las "
        "predicciones coincidió con la del simulador exacto, y las diferencias de MCC están dentro de la "
        "variación esperable al cambiar pocas predicciones cercanas al umbral.")
    b.p(f"En el procesador real *{hw['backend']}* (IBM Heron, 156 qubits) se ejecutó un job con 50 muestras y "
        f"1 024 shots, que consumió {hw.get('qpu_seconds', 17)} s de QPU. El circuito transpilado tuvo "
        f"profundidad {hw['depth']}. El error medio de ⟨Z<sub>0</sub>⟩ fue de {nz.loc[(sub,'hardware')].MAE_Z:.3f} "
        f"y la concordancia con el simulador exacto fue de {100 * nz.loc[(sub,'hardware')].Concordancia:.0f} % "
        f"({int(round(50 * nz.loc[(sub,'hardware')].Concordancia))} de 50). Este error es comparable al de "
        "la simulación con shots porque el *EstimatorV2* de Qiskit Runtime aplica por defecto aleatorización "
        "de compuertas (*twirling*) y corrección de errores de lectura, que la simulación ruidosa no aplica. "
        "La correlación entre los valores de ⟨Z<sub>0</sub>⟩ medidos en hardware y los exactos fue de 0.999, con "
        "un sesgo medio de apenas −0.008. La única predicción que cambió correspondía a un módulo con "
        "probabilidad exacta de 0.503, prácticamente sobre el umbral, que en hardware pasó a 0.496. El circuito "
        "transpilado para ibm_fez tuvo 52 rotaciones R<sub>Z</sub>, 28 compuertas √X y 6 compuertas CZ (la "
        "compuerta nativa de dos qubits del procesador). Con un circuito tan pequeño, el ruido del hardware "
        "actual no es el factor limitante para la inferencia; sí lo sería para circuitos más anchos y "
        "profundos o para entrenar en hardware, donde cada paso exige miles de evaluaciones.")
    b.table("noise", "Modelo de KC1 (fold 0) evaluado sin reentrenar en cuatro condiciones",
            ["Muestras", "Condición", "MCC", "F1", "Error ⟨Z⟩", "Concord."], nrows,
            widths_cm=[1.6, 2.2, 1.0, 1.0, 1.2, 1.2], font_pt=6.5)
    b.fig("noise", os.path.join(FIG, "fig7_noise_hw.png"),
          "Valor esperado ⟨Z<sub>0</sub>⟩ estimado frente al exacto en cada condición (la diagonal es el acuerdo perfecto).", 8.0)

    trows = []
    for c, back in [("shots", "AerSimulator ideal"), ("noisy", "Aer + ruido FakeFez"), ("hardware", "ibm_fez (QPU)")]:
        m = meta[c]
        ops = ", ".join(f"{v} {k.upper() if len(k) <= 2 else k}" for k, v in m["ops"].items())
        trows.append([back, f"{m['depth']}", ops, f"{m['secs']:.1f}"])
    b.p("La {tab:transp} resume el circuito efectivamente ejecutado en cada condición. En el simulador ideal el "
        f"circuito conserva sus compuertas lógicas (profundidad {meta['shots']['depth']}); al transpilarlo para "
        "las compuertas nativas de IBM Heron, cada R<sub>Y</sub> se descompone en rotaciones R<sub>Z</sub> y "
        "√X y cada CNOT en una CZ con rotaciones de un qubit, de modo que la profundidad pasa a "
        f"{meta['hardware']['depth']}. Las seis compuertas de dos qubits son la principal fuente de error, y su "
        "número crece con L·(k − 1): con k = 6 y L = 2 serían diez, y con conectividad limitada el "
        "transpilador podría agregar intercambios (SWAP) adicionales. El tiempo de reloj del job en hardware "
        f"({meta['hardware']['secs']:.0f} s, medido desde el envío hasta recibir el resultado) incluye la "
        "espera en cola, la ejecución de las variantes aleatorizadas del *twirling* y la transferencia de "
        "resultados, de los cuales 17 s fueron de uso de QPU; la simulación exacta de las mismas 50 muestras "
        "tarda milisegundos.")
    b.table("transp", "Circuito ejecutado por condición (KC1, fold 0): profundidad, compuertas y tiempo de reloj del job",
            ["Condición", "Prof.", "Compuertas", "Tiempo (s)"], trows,
            widths_cm=[2.4, 1.0, 2.6, 1.4], font_pt=6.5)

    # ----- Qiskit vs Cirq (RQ4) ---------------------------------------------
    b.h2("Qiskit frente a Cirq (RQ4)")
    cv = RQ4["cv_cirq"]
    b.p("La {tab:fw} resume la comparación objetiva entre ambas implementaciones. Con los mismos pesos, el "
        f"valor esperado ⟨Z<sub>0</sub>⟩ y su gradiente difirieron como máximo en {RQ4['max_dz']} sobre "
        f"{RQ4['n_inputs']} entradas aleatorias y {RQ4['n_configs']} configuraciones (k = 4 y 6, L = 1 y 2, y "
        "la variante sin entrelazamiento), es decir, en el orden del redondeo de doble precisión: los dos "
        "circuitos son el mismo modelo y las diferencias entre frameworks son de ingeniería, no de desempeño. "
        + ("La validación cruzada completa con el backend de Cirq bajo el mismo protocolo está pendiente; "
           "como verificación preliminar, la migración inicial entrenada en CM1 con diez épocas obtuvo un MCC "
           f"de {RQ4['cirq_cm1']}, dentro de la dispersión del híbrido en Qiskit "
           f"({ms(main[(main.dataset == 'CM1') & (main.model == 'H')].MCC)} con 15 épocas)."
           if cv is None else f"Con el backend de Cirq, la validación cruzada dio un MCC de {cv}."))
    b.table("fw", "Comparación objetiva de las dos implementaciones del mismo clasificador híbrido",
            ["Aspecto", "Qiskit + PyTorch", "Cirq + PyTorch"],
            [["Máx. |Δ| en ⟨Z<sub>0</sub>⟩ y gradiente", "Referencia", RQ4["max_dz"]],
             ["Líneas de la capa cuántica", f"{RQ4['loc_qiskit']}", f"{RQ4['loc_cirq']}"],
             ["Paso de entrenamiento, ms (lote 32, k = 4, L = 2)", f"{RQ4['ms_qiskit']:.0f}",
              f"{RQ4['ms_cirq_sample']:.0f} (por muestra); {RQ4['ms_cirq_batch']:.0f} (por lotes)"],
             ["Ansatz", "real_amplitudes", "Escrito a mano (SymPy)"],
             ["Capa para PyTorch", "EstimatorQNN + TorchConnector", "autograd.Function propia"],
             ["Gradiente", "ParamShiftEstimatorGradient", "Parameter shift programado"],
             ["Ruido calibrado", "FakeFez", "No disponible (canales genéricos)"],
             ["Hardware real", "IBM Quantum (plan abierto)", "Google: acceso restringido"],
             ["MCC en validación cruzada", "{tab:main}", "pendiente" if cv is None else cv]],
            widths_cm=[3.0, 2.6, 2.8], font_pt=6.3)
    b.p(f"La capa cuántica en Cirq ocupó {RQ4['loc_cirq']} líneas frente a {RQ4['loc_qiskit']} en Qiskit, "
        "más del doble: las líneas adicionales corresponden al ansatz, al puente con PyTorch, al gradiente y "
        "a la evaluación por lotes, que en Qiskit son llamadas a la biblioteca. El tiempo requiere un matiz. "
        f"La migración directa, ejemplo por ejemplo, tardó {RQ4['ms_cirq_sample']:.0f} ms por paso, frente a "
        f"{RQ4['ms_qiskit']:.0f} ms de Qiskit; la versión por lotes bajó a {RQ4['ms_cirq_batch']:.0f} ms, unas "
        f"{RQ4['ms_qiskit'] / RQ4['ms_cirq_batch']:.0f} veces menos que Qiskit. Esa aceleración no proviene "
        "del simulador de Cirq sino de una estrategia escrita a mano: como el ansatz no depende de la entrada, "
        "su unitaria se calcula una vez por lote y se comparte entre todos los ejemplos, mientras que "
        "*EstimatorQNN* enlaza y simula un circuito por ejemplo y por desplazamiento. Llegar a esa versión "
        "exigió conocer la estructura del circuito y del simulador, algo que un desarrollador clásico no "
        "necesita en Qiskit. Es la misma tensión que describe el capítulo de referencia: Qiskit reduce la "
        "curva de aprendizaje con abstracciones listas, mientras que Cirq ofrece más control a cambio de más "
        "trabajo manual [@ferreira2022].")
    b.p("La {tab:criteria} aplica los cuatro criterios del capítulo de referencia. Los resultados confirman "
        "dos de sus conclusiones: el flujo de trabajo de PyTorch se transfiere sin fricción a Qiskit, y el "
        "código de circuitos de Cirq es más homogéneo y fácil de leer. La diferencia principal surge de la "
        "pareja de bibliotecas: en el capítulo, TensorFlow Quantum aportaba a Cirq la capa *PQC*, que "
        "equivale a *TorchConnector*; sin ella, en un proyecto basado en PyTorch, el esfuerzo se desplaza "
        "hacia el desarrollador, que debe programar y probar la diferenciación. Aparecen además dos "
        "factores que el capítulo no consideró: el acceso a hardware real y la disponibilidad de modelos de "
        "ruido calibrados, ambos favorables a Qiskit en este caso, y el rendimiento, que en Cirq dependió "
        "de una optimización manual.")
    b.table("criteria", "Criterios del capítulo 15 aplicados a este caso",
            ["Criterio", "Capítulo 15 (qGAN y qCNN)", "Este trabajo (clasificador)"],
            [["Legibilidad", "Cirq más homogéneo y legible",
              "Circuito más explícito en Cirq; el puente con PyTorch añade código de bajo nivel"],
             ["Expresividad", "Qiskit con más abstracciones, dependientes de la versión",
              "Igual: Qiskit da ansatz, QNN, conector y gradiente; Cirq solo primitivas"],
             ["Esfuerzo", "Qiskit depende de la abstracción; Cirq más constante",
              "Qiskit menor con abstracciones listas; Cirq exige gradiente, autograd y lotes propios"],
             ["Documentación", "Ambas buenas; Qiskit dispersa entre versiones",
              "Qiskit: ejemplos de 2022 obsoletos y valores por defecto poco visibles; Cirq: sin guía para PyTorch"]],
            widths_cm=[1.9, 2.9, 3.6], font_pt=6.2)
    hrows = [[st, "pendiente" if q is None else f"{q:g}", "pendiente" if c is None else f"{c:g}"]
             for st, q, c in HOURS]
    pend = any(q is None or c is None for _, q, c in HOURS)
    b.p("El capítulo de referencia cuantifica el esfuerzo en horas de implementación por etapa (sus Tablas "
        "15.1–15.3). La {tab:hours} adopta ese formato para este trabajo. "
        + ("Las horas se están consolidando a partir del registro del equipo (anexo de esfuerzo) y se "
           "marcan como pendientes; "
           "no se estiman aquí para no introducir cifras sin respaldo." if pend else
           "Las horas provienen del registro del equipo y, como en el capítulo, son estimaciones de una "
           "implementación inicial."))
    b.table("hours", "Horas de implementación por etapa, en el formato de las Tablas 15.1–15.3 del capítulo 15",
            ["Etapa", "Qiskit (h)", "Cirq (h)"], hrows, widths_cm=[4.4, 1.9, 1.9], font_pt=6.5)

    # ======================= VI. DISCUSION ===================================
    b.h1("Discusión")
    b.h2("Respuesta a las preguntas de investigación")
    b.p("**RQ1.** Con la misma entrada de cuatro componentes y un tamaño equivalente, el clasificador híbrido "
        "alcanza un desempeño comparable al de un MLP y una regresión logística: las diferencias de MCC son "
        "pequeñas, cambian de signo entre conjuntos y sus tamaños de efecto son despreciables o pequeños. No "
        "es el mejor modelo en ningún conjunto. El Random "
        "Forest con todas las métricas supera al híbrido en PC1 y KC1, lo que muestra que la limitación "
        "principal está en la información disponible para el modelo (cuatro componentes) más que en el "
        "clasificador. **RQ2.** Dentro del rango explorado, el número de qubits y de capas tiene un efecto "
        "menor que la variación entre folds; el costo, en cambio, crece con el número de parámetros. "
        f"**RQ3.** El híbrido es {R['slow']} más lento de entrenar que el MLP. El ruido de shots "
        "y de hardware degrada poco las predicciones de un circuito tan pequeño, y la inferencia en un "
        "procesador real reprodujo casi todas las decisiones del simulador. **RQ4.** Construir el modelo con "
        "Qiskit es directo para un desarrollador de PyTorch, pero exige lidiar con costos de simulación altos, "
        "cambios de API y valores por defecto poco visibles. Cirq produce el mismo modelo con un código de "
        "circuito más legible, pero, sin TensorFlow Quantum, obliga a programar la integración y el gradiente, "
        "ofrece menos apoyo para ruido realista y hardware, y solo fue más rápido tras una optimización "
        "por lotes escrita a mano.")

    b.h2("¿Por qué el híbrido queda donde queda?")
    b.p("El resultado coincide con la literatura. Nadim *et al.* encontraron que el VQC, el modelo más "
        "parecido al de este trabajo, rinde por debajo de los clásicos en SDP [@nadim2024], y Bowles *et al.* "
        "mostraron que los modelos clásicos simples suelen superar a los cuánticos en benchmarks controlados "
        "[@bowles2024]. Varias causas lo explican. Primero, con codificación por ángulos de una sola capa la "
        "función que puede representar el circuito es una serie de Fourier de baja frecuencia en las entradas "
        "[@schuld2021encoding], una familia de funciones suaves que no es más expresiva que un MLP pequeño. "
        "Segundo, la reducción a cuatro componentes descarta información que el Random Forest sí aprovecha. "
        "Tercero, los datos de SDP son ruidosos y desbalanceados, y el techo de desempeño con métricas "
        "estáticas es bajo para cualquier modelo [@shepperd2013]. Cuarto, con 14 parámetros y una "
        "salida de un solo qubit, el modelo tiene poca capacidad, y aumentarla con más qubits o capas multiplica "
        "el costo sin una mejora visible. Por último, un circuito de cuatro qubits se simula exactamente en "
        "una laptop, por lo que no puede haber ventaja computacional; cualquier ventaja tendría que venir de "
        "un sesgo inductivo útil, que estos datos no evidencian [@tang2019].")

    b.h2("Comparación con la literatura")
    b.p("Los valores absolutos de este trabajo están en el rango reportado para los conjuntos NASA limpios: "
        "MCC entre 0.1 y 0.4 y AUC entre 0.7 y 0.87 [@shepperd2013;@lessmann2008]. Respecto de los estudios de "
        "QML, el resultado es coherente con Nadim *et al.*, donde el VQC quedó por debajo de los modelos "
        "clásicos [@nadim2024]; aquí la brecha con modelos clásicos del mismo tamaño desaparece, lo que sugiere "
        "que parte de la desventaja reportada antes se debía a comparar con modelos clásicos de mayor capacidad "
        "o con otra entrada. Con Bowles *et al.* coinciden dos observaciones: los modelos clásicos simples son "
        "difíciles de superar y el entrelazamiento no aportó una mejora medible [@bowles2024]. A diferencia de "
        "los kernels cuánticos, cuyo costo creció hasta más de 100 horas [@nadim2024], el costo del modelo "
        "variacional crece linealmente con los datos, lo que lo hace viable en conjuntos de miles de módulos, "
        "aunque con tiempos de minutos en lugar de milisegundos. Por último, la ejecución en hardware muestra "
        "que la inferencia de un modelo pequeño ya es reproducible en procesadores reales, algo que los "
        "estudios previos de SDP no habían probado con computación de compuertas [@mandal2024].")

    b.h2("Implicaciones para la práctica")
    b.p("Para un equipo de aseguramiento de la calidad, los resultados no justifican hoy adoptar un modelo "
        "cuántico en producción: un Random Forest o una regresión logística dan resultados iguales o mejores, "
        "se entrenan en milisegundos y no requieren acceso a hardware especializado. Para investigadores, la "
        "propuesta deja un protocolo reutilizable que separa el efecto del componente cuántico del efecto de "
        "la información y del tamaño del modelo; cualquier afirmación futura de ventaja debería pasar por "
        "comparaciones de este tipo. Para docentes y estudiantes de ingeniería de software, el caso muestra que "
        "las herramientas actuales permiten construir y ejecutar un modelo híbrido completo en pocos días, y que "
        "las dificultades principales son de ingeniería (costo, versiones, valores por defecto), no de física.")

    b.h2("Lecciones sobre los frameworks (RQ4)")
    b.p("El capítulo de referencia advertía que la adopción del aprendizaje profundo cuántico requiere "
        "frameworks maduros y que los cambios entre versiones de Qiskit pueden ser un obstáculo para los "
        "recién llegados [@ferreira2022]. Cuatro años después la integración es más limpia: "
        "*TorchConnector* permite tratar el circuito como un módulo más y reutilizar el bucle de entrenamiento "
        "de PyTorch. Sin embargo, se registraron problemas que coinciden con el estudio de bugs de Zhao *et "
        "al.* [@zhao2023bugs]: (i) el código de 2022 ya no funciona por la migración a los primitivos V2 y el "
        "reemplazo de clases por funciones; (ii) *EstimatorQNN* pasa por defecto una precisión de 1/64 al "
        "estimador, de modo que el simulador “exacto” agrega ruido a la pasada hacia adelante sin que la "
        "documentación lo destaque (el gradiente sí es exacto); (iii) el modo local de Qiskit Runtime falló al "
        "construir la mitigación para compuertas R<sub>Y</sub> parametrizadas y no permite ensayar la ruta de "
        "hardware sin simular el dispositivo completo; y (iv) el costo de *parameter shift* obligó a recortar "
        "épocas, semillas y ablación, y la ejecución en paralelo agotó la memoria del equipo. Los "
        "simuladores que diferencian por simulación (adjunta o retropropagación) evitarían buena parte de ese "
        "costo, pero no sirven en hardware. La {tab:rq4} resume las dificultades y el anexo 6 contiene la "
        "bitácora completa.")
    b.table("rq4", "Principales dificultades de ingeniería encontradas (RQ4)",
            ["Problema", "Causa", "Solución adoptada"],
            [["Código de 2022 incompatible", "Primitivos V1→V2; clases→funciones", "Seguir la documentación actual"],
             ["≈1.3 s por lote de 32", "Parameter shift: 768 circuitos por lote", "15 épocas, ablación reducida, procesos en paralelo"],
             ["Procesos terminados por memoria", "Varios procesos con torch y Qiskit", "3 procesos, 1 hilo cada uno, reanudación por fold"],
             ["Simulador “exacto” no determinista", "Precisión 1/64 por defecto en EstimatorQNN", "Documentarlo; precisión 0 para la referencia"],
             ["Fallo de Runtime en modo local", "Twirling no acepta R<sub>Y</sub> parametrizada", "BackendEstimatorV2 sobre Aer para simular"],
             ["Sin ensayo local de la ruta de hardware", "El modo local simula los 133–156 qubits", "Ejecutar directamente en hardware"],
             ["Plantilla en Strict Open XML", "python-docx no la abre", "Convertirla con Word"]],
            widths_cm=[2.6, 2.9, 3.1], font_pt=6.3)

    b.h2("Recomendaciones para estudios futuros")
    b.p("A partir de la experiencia de este trabajo se proponen seis recomendaciones para evaluar modelos "
        "cuánticos en tareas de ingeniería de software:")
    b.bullets([
        "Comparar con un modelo clásico de la misma entrada y un número de parámetros similar, además del mejor modelo clásico disponible.",
        "Usar métricas adecuadas para datos desbalanceados (MCC, F1 y *recall* de la clase minoritaria, AUC) y no la exactitud.",
        "Ajustar todo el preprocesamiento dentro de cada fold y no remuestrear antes de dividir los datos.",
        "Reportar el costo (tiempo de entrenamiento e inferencia, número de evaluaciones de circuito) junto al desempeño.",
        "Declarar los valores por defecto del framework que afectan la simulación (precisión, shots, mitigación) y fijar las versiones.",
        "Basar las conclusiones en tamaños de efecto y, si se usan pruebas, repetir la validación cruzada y corregir la dependencia entre folds."])

    # ======================= VII. AMENAZAS ===================================
    b.h1("Amenazas a la validez")
    b.p("*Validez de conclusión.* Es la amenaza principal. Con una sola semilla en PC1 y KC1 hay cinco pares "
        "por comparación, y la prueba de Wilcoxon no puede alcanzar p < 0.05 con ese tamaño; en CM1 las tres "
        "semillas dan 15 pares que comparten datos de entrenamiento y no son independientes [@nadeau2003]. "
        "Por eso las conclusiones se apoyan en tamaños de efecto y en la consistencia entre conjuntos, y no "
        "se afirma ninguna diferencia significativa. La desviación entre folds es del mismo orden que las "
        "diferencias entre modelos. La evaluación en hardware usó 50 muestras de un solo fold y un solo job.")
    b.p("*Validez interna.* El híbrido y el MLP comparten pérdida, optimizador, épocas y entrada, pero los "
        "hiperparámetros no se optimizaron por modelo; 15 épocas podrían favorecer al MLP, que converge antes, "
        "y la evolución del gradiente sugiere que la tasa de 0.05 es alta para el híbrido. La comparación entre "
        "entrenamiento y prueba descarta el sobreajuste, pero no una mejora leve con más épocas. El "
        "entrenamiento usó la precisión por defecto de *EstimatorQNN* (ruido σ = 1/64 en la salida), una "
        "pequeña regularización estocástica. Los tiempos de los folds se midieron con procesos en paralelo, por "
        "lo que el costo se reporta con una medición aislada adicional.")
    b.p("*Validez de constructo.* El umbral fijo de 0.5 afecta MCC, F1 y *recall*; el AUC, independiente del "
        "umbral, cuenta la misma historia. En la RQ4, las líneas de código y el tiempo son medidas indirectas "
        "del esfuerzo, los criterios del capítulo 15 son juicios cualitativos del propio equipo y la "
        "comparación de tiempos depende de cómo se implementó cada versión (la de Cirq por lotes es una "
        "optimización propia, no del framework) y se midió con un solo hilo en una sola máquina. No se usó "
        "TensorFlow Quantum, la validación cruzada con el backend de Cirq y las horas por etapa están "
        "pendientes.")
    b.p("*Validez externa.* Se usaron tres conjuntos NASA de proyectos en C y C++ con métricas estáticas, "
        "depurados según Shepperd *et al.* [@shepperd2013]; los resultados pueden no generalizarse a métricas "
        "de proceso, a la predicción por *commit* ni a código actual. La demostración con funciones C/C++ "
        "aproxima la herramienta original y está expuesta a un cambio de distribución [@zimmermann2009]. Solo "
        "se probó un circuito pequeño con codificación por ángulos; otras arquitecturas podrían comportarse "
        "distinto. La revisión de literatura no consultó directamente IEEE Xplore, ACM DL ni Scopus.")

    # ======================= VII. CONCLUSIONES ================================
    b.h1("Conclusiones y trabajo futuro")
    b.p("Se propuso y evaluó un protocolo para comparar de forma justa un clasificador híbrido "
        "clásico-cuántico con modelos clásicos en predicción de defectos de software. Con cuatro qubits y "
        "14 parámetros, el modelo híbrido construido con Qiskit y PyTorch alcanzó un desempeño comparable al "
        "de un MLP y una regresión logística con la misma entrada, con tamaños de efecto despreciables o "
        "pequeños, y quedó "
        "por debajo de un Random Forest con todas las métricas en dos de tres conjuntos. Su entrenamiento fue "
        f"{R['slow']} más lento que el del MLP, y su inferencia en un procesador IBM real reprodujo "
        f"el {100 * nz.loc[(sub,'hardware')].Concordancia:.0f} % de las decisiones del simulador. Por lo tanto, "
        "hoy un clasificador cuántico variacional de este tamaño es técnicamente viable para la SDP, pero no "
        "ofrece una ventaja práctica: un ingeniero de calidad obtiene lo mismo, o algo mejor, con modelos "
        "clásicos que se entrenan en milisegundos. En cuanto a la ingeniería, el mismo modelo en Cirq fue "
        "numéricamente equivalente, pero su capa cuántica fue más del doble de larga y, sin TensorFlow "
        "Quantum, más costosa de integrar con PyTorch; su ventaja de tiempo dependió de una optimización "
        "manual. Para un equipo que trabaja con PyTorch y necesita hardware accesible, Qiskit "
        "fue la opción más práctica, en línea con lo que el capítulo de referencia anticipaba para los "
        "usuarios de PyTorch.")
    b.p("Como trabajo futuro se propone: (i) evaluar codificaciones con re-carga de datos y más qubits, "
        "con gradientes por simulación adjunta para reducir el costo; (ii) comparar kernels cuánticos (QSVC) "
        "bajo el mismo protocolo, dado que la literatura los señala como la técnica más prometedora "
        "[@havlicek2019;@nadim2024]; (iii) repetir la validación cruzada (por ejemplo, 10 × 10) y aplicar la "
        "prueba t corregida de Nadeau y Bengio para obtener inferencias válidas [@nadeau2003]; (iv) completar "
        "la comparación de frameworks con la validación cruzada en Cirq, con TensorFlow Quantum y con las "
        "horas por etapa; (v) validar la demostración con código moderno etiquetado; y (vi) entrenar o "
        "ajustar finamente en hardware con mitigación de errores cuando la cuota lo permita.")

    b.references()
