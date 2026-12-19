#!/usr/bin/env python3
"""Lê a página oficial de Avisos de Mau Tempo da Marinha (servidor, sem CORS)
e grava boletim.json no mesmo repositório do GitHub Pages.
Roda no GitHub Actions de hora em hora. Sem dependência externa."""
import html, json, re, sys, urllib.request
from datetime import datetime, timezone

URL = "https://www.marinha.mil.br/chm/dados-do-smm-avisos-de-mau-tempo/avisos-de-mau-tempo"
AREAS = ["ALFA", "BRAVO", "CHARLIE", "DELTA", "ECHO", "FOXTROT", "GOLF", "HOTEL",
         "SUL OCEÂNICA", "NORTE OCEÂNICA", "SUDESTE OCEÂNICA", "LESTE OCEÂNICA"]

def texto_da_pagina(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>", "\n", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw)
    return re.sub(r"[ \t]+", " ", raw)

def parse(texto: str) -> dict:
    """Retorna {AREA: [texto de cada aviso]}. Área sem aviso = lista vazia.
    Só afirma 'sem aviso' se a página trouxer o cabeçalho METAREA V."""
    if "METAREA V" not in texto.upper():
        raise ValueError("página sem cabeçalho METAREA V — não gravar")
    up = texto.upper()
    marcas = []
    for area in AREAS:
        for m in re.finditer(r"ÁREA\s+" + re.escape(area) + r"\b", up):
            marcas.append((m.start(), m.end(), area))
    marcas.sort()
    resultado = {a: [] for a in AREAS}
    for i, (ini, fim, area) in enumerate(marcas):
        trecho = texto[fim:(marcas[i + 1][0] if i + 1 < len(marcas) else len(texto))]
        trecho = " ".join(trecho.split())
        # corta rodapé/lixo depois do último VÁLIDO ATÉ
        for aviso in re.split(r"(?=AVISO NR\s)", trecho):
            aviso = aviso.strip(" .")
            if aviso.upper().startswith("AVISO NR"):
                resultado[area].append(aviso[:600])
    return resultado

def main() -> int:
    req = urllib.request.Request(URL, headers={"User-Agent": "previsao-do-mar/1.0 (boletim publico)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode("utf-8", "replace")
    avisos = parse(texto_da_pagina(raw))
    dados = {
        "fonte": URL,
        "conferido_em_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "avisos_por_area": avisos,
    }
    with open("boletim.json", "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
    print("áreas com aviso:", [a for a, v in avisos.items() if v] or "nenhuma")
    return 0

if __name__ == "__main__":
    sys.exit(main())
