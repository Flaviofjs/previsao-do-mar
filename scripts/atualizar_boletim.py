#!/usr/bin/env python3
"""Lê a página oficial de Avisos de Mau Tempo da Marinha (servidor, sem CORS)
e grava boletim.json no mesmo repositório do GitHub Pages.
Roda no GitHub Actions de hora em hora. Sem dependência externa.

Regra: "não sei, nunca verde". Só afirma 'sem aviso' quando a página foi lida
com segurança. Validade ilegível = aviso continua valendo (vermelho)."""
import html, json, re, sys, urllib.request
from datetime import datetime, timezone

URL = "https://www.marinha.mil.br/chm/dados-do-smm-avisos-de-mau-tempo/avisos-de-mau-tempo"
AREAS = ["ALFA", "BRAVO", "CHARLIE", "DELTA", "ECHO", "FOXTROT", "GOLF", "HOTEL",
         "SUL OCEÂNICA", "NORTE OCEÂNICA", "SUDESTE OCEÂNICA", "LESTE OCEÂNICA"]
MESES = {"JAN": 1, "FEV": 2, "MAR": 3, "ABR": 4, "MAI": 5, "JUN": 6,
         "JUL": 7, "AGO": 8, "SET": 9, "OUT": 10, "NOV": 11, "DEZ": 12}
# início da parte em inglês (a página repete os avisos em inglês depois do português)
INGLES = re.compile(r"\b(?:ALPHA|BRAVO|CHARLIE|DELTA|ECHO|FOXTROT|GOLF|HOTEL|SOUTH OCEANIC|"
                    r"NORTH OCEANIC|SOUTHEAST OCEANIC|EAST OCEANIC)\s+AREA\b|\bWARNING NR\b|"
                    r"\bVALID UNTIL\b|\bISSUED AT\b")

def texto_da_pagina(raw: str) -> str:
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw)
    raw = re.sub(r"(?i)<br\s*/?>", "\n", raw)
    raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw)
    return re.sub(r"[ \t]+", " ", raw)

def validade_utc(aviso: str):
    """'VÁLIDO ATÉ DDHHMMZ' + mês/ano do 'EMITIDO ... DD/MMM/AAAA' -> ISO UTC.
    Qualquer coisa ilegível -> None (o site trata None como aviso vigente)."""
    up = aviso.upper()
    v = re.search(r"V[ÁA]LIDO\s+AT[ÉE]\s+(\d{2})(\d{2})(\d{2})Z", up)
    e = re.search(r"EMITIDO\b.*?(\d{1,2})/([A-ZÇ]{3})/(\d{4})", up)
    if not v or not e or e.group(2) not in MESES:
        return None
    dia, hh, mm = int(v.group(1)), int(v.group(2)), int(v.group(3))
    dia_em, mes, ano = int(e.group(1)), MESES[e.group(2)], int(e.group(3))
    if dia < dia_em:  # virou o mês depois da emissão
        mes += 1
        if mes == 13:
            mes, ano = 1, ano + 1
    try:
        return datetime(ano, mes, dia, hh, mm, tzinfo=timezone.utc).isoformat(timespec="seconds")
    except ValueError:
        return None

def parse(texto: str) -> dict:
    """Retorna {"status": "ok"|"nao_sei", "areas": {AREA: {"status", "avisos"}}}.
    status da área: "aviso" | "sem_aviso" | "nao_sei"."""
    if "METAREA V" not in texto.upper():
        raise ValueError("página sem cabeçalho METAREA V — não gravar")
    m_ing = INGLES.search(texto.upper())
    if m_ing:
        texto = texto[:m_ing.start()]  # só a parte em português
    up = texto.upper()
    marcas = []
    for area in AREAS:
        for m in re.finditer(r"ÁREA\s+" + re.escape(area) + r"\b", up):
            marcas.append((m.start(), m.end(), area))
    marcas.sort()
    areas = {a: {"status": "sem_aviso", "avisos": []} for a in AREAS}
    for i, (ini, fim, area) in enumerate(marcas):
        trecho = texto[fim:(marcas[i + 1][0] if i + 1 < len(marcas) else len(texto))]
        trecho = " ".join(trecho.split())
        for aviso in re.split(r"(?=AVISO NR\s)", trecho):
            aviso = aviso.strip(" .")
            if aviso.upper().startswith("AVISO NR"):
                areas[area]["avisos"].append({"texto": aviso[:600], "valido_ate_utc": validade_utc(aviso)})
        if areas[area]["avisos"]:
            areas[area]["status"] = "aviso"
        elif "AVISO" in trecho.upper():
            areas[area]["status"] = "nao_sei"  # fala de aviso mas não reconheci o formato
    # página com texto mas nenhum aviso reconhecido: só é "sem aviso" se a página disser isso
    total = sum(len(v["avisos"]) for v in areas.values())
    status = "ok"
    if total == 0 and not re.search(r"N[ÃA]O\s+H[ÁA]\s+AVISO", up):
        status = "nao_sei"
        for v in areas.values():
            v["status"] = "nao_sei"
    return {"status": status, "areas": areas}

def main() -> int:
    req = urllib.request.Request(URL, headers={"User-Agent": "previsao-do-mar/1.0 (boletim publico)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        raw = r.read().decode("utf-8", "replace")
    res = parse(texto_da_pagina(raw))
    dados = {
        "versao": 2,
        "fonte": URL,
        "conferido_em_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "status": res["status"],
        "areas": res["areas"],
    }
    with open("boletim.json", "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, indent=1)
    print("status:", res["status"], "| áreas com aviso:",
          [a for a, v in res["areas"].items() if v["avisos"]] or "nenhuma")
    return 0

if __name__ == "__main__":
    sys.exit(main())
