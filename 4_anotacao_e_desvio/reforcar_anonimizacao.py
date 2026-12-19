"""Reforça a anonimização da Video Folding Demonstrations.
O dataset cobre o rosto com uma elipse de cor perfeitamente uniforme; às vezes ela fica deslocada.
Aqui: acha regiões grandes de cor constante (gradiente zero, PNG sem perda), amplia ~50 px e pinta de cinza.
Uso: python reforcar_anonimizacao.py <pasta_png_entrada> <pasta_saida>"""
import sys, os, cv2, numpy as np
src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
K = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (101, 101))
sem_mancha = 0
for f in sorted(os.listdir(src)):
    im = cv2.imread(os.path.join(src, f))
    g = np.zeros(im.shape[:2], bool)
    for c in range(3):
        ch = im[:, :, c].astype(np.int16)
        gx = np.abs(np.diff(ch, axis=1, prepend=ch[:, :1])); gy = np.abs(np.diff(ch, axis=0, prepend=ch[:1, :]))
        g |= (gx > 0) | (gy > 0)
    plano = (~g) & (im.max(axis=2) < 245)                       # cor constante, exceto branco estourado
    plano = cv2.morphologyEx(plano.astype(np.uint8), cv2.MORPH_OPEN, np.ones((7, 7), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(plano)
    m = np.zeros_like(plano)
    for i in range(1, n):
        if st[i, cv2.CC_STAT_AREA] > 3000: m[lab == i] = 1
    if m.sum() == 0: sem_mancha += 1
    m = cv2.dilate(m, K)
    im[m > 0] = (128, 128, 128)
    cv2.imwrite(os.path.join(dst, f), im)
print(f"{src}: {len(os.listdir(src))} quadros, {sem_mancha} sem mancha detectada")
