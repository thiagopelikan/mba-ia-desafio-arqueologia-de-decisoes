#!/usr/bin/env python3
"""Valida as ADRs contra os critérios mecânicos do desafio.

Uso: python3 -I validar_adrs.py <raiz-do-repo>
"""
import os
import re
import subprocess
import sys

RAIZ = sys.argv[1]
PASTA = os.path.join(RAIZ, "docs", "adrs")
STATUS = {"Proposed", "Accepted", "Rejected", "Deprecated", "Superseded"}
TERMOS = ["superseded by", "supersedes", "amended by", "amends", "depends on", "relates to"]
EXT = (".php", ".md", ".yml", ".yaml", ".json", ".sql", ".sh", ".conf", ".ini", ".xml", ".css", ".lock", ".example", ".dist")

erros = []
avisos = []


def git(*args):
    return subprocess.run(["git", "-C", RAIZ, *args], capture_output=True, text=True)


def hash_existe(h):
    return git("cat-file", "-e", f"{h}^{{commit}}").returncode == 0


def caminho_existe(p):
    if os.path.exists(os.path.join(RAIZ, p)):
        return True
    return git("log", "main", "--oneline", "-1", "--", p).stdout.strip() != ""


def data_commit(h):
    return git("show", "-s", "--format=%ad", "--date=short", h).stdout.strip()


padrao_nome = re.compile(r"^ADR-(\d{3})-[a-z0-9]+(?:-[a-z0-9]+)*\.md$")
arquivos = sorted(f for f in os.listdir(PASTA) if f.startswith("ADR-"))
adrs = []
for f in arquivos:
    m = padrao_nome.match(f)
    if not m:
        erros.append(f"nome fora do padrão: {f}")
        continue
    adrs.append((int(m.group(1)), f))

if not 8 <= len(adrs) <= 16:
    erros.append(f"quantidade de ADRs fora da faixa: {len(adrs)}")
numeros = [n for n, _ in adrs]
if numeros != list(range(1, len(adrs) + 1)):
    erros.append(f"numeração com buraco ou fora de ordem: {numeros}")

info = {}
for n, f in adrs:
    texto = open(os.path.join(PASTA, f), encoding="utf-8").read()
    fm = re.match(r"^---\n(.*?)\n---\n", texto, re.S)
    fm_status = re.search(r"^status:\s*(\S+)", fm.group(1), re.M).group(1) if fm else None
    fm_data = re.search(r"^date:\s*(\S+)", fm.group(1), re.M).group(1) if fm else None
    corpo_status = re.search(r"\*\*Status:\*\*\s*(\w+)", texto)
    corpo_data = re.search(r"\*\*Data:\*\*\s*(\d{4}-\d{2}-\d{2})", texto)
    status = corpo_status.group(1) if corpo_status else None
    data = corpo_data.group(1) if corpo_data else None
    if status not in STATUS:
        erros.append(f"{f}: status inválido {status}")
    if fm_status != status or fm_data != data:
        erros.append(f"{f}: front matter ({fm_status}, {fm_data}) difere do corpo ({status}, {data})")
    if not data or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data):
        erros.append(f"{f}: data ausente ou fora do formato")
    titulo = re.search(r"^# (ADR-\d{3}): (.+)$", texto, re.M)
    if not titulo or titulo.group(1) != f"ADR-{n:03d}":
        erros.append(f"{f}: título H1 não bate com o número")
    for secao in [r"## Contexto", r"## Opções consideradas", r"## Decisão", r"## Consequências", r"### Positivas", r"### Negativas", r"## Evidências"]:
        if not re.search("^" + secao, texto, re.M):
            erros.append(f"{f}: falta a seção {secao}")

    # hashes: tokens hex entre crases
    hashes = set(re.findall(r"`([0-9a-f]{7,40})`", texto))
    if not hashes:
        erros.append(f"{f}: nenhum hash citado")
    for h in sorted(hashes):
        if not hash_existe(h):
            erros.append(f"{f}: hash inexistente {h}")

    # caminhos: tokens entre crases com / ou extensão conhecida, sem espaços
    caminhos = set()
    for tok in re.findall(r"`([^`\s]+)`", texto):
        if re.fullmatch(r"[0-9a-f]{7,40}", tok):
            continue
        parece_caminho = ("/" in tok and not tok.startswith("/") and "{" not in tok and "(" not in tok and "=" not in tok and "'" not in tok) or tok.endswith(EXT)
        if parece_caminho and not tok.startswith(("http", "--")):
            caminhos.add(tok.rstrip(".,;:"))
    if not caminhos:
        erros.append(f"{f}: nenhum caminho de arquivo citado")
    for p in sorted(caminhos):
        if not caminho_existe(p):
            erros.append(f"{f}: caminho inexistente no HEAD e no histórico da main: {p}")

    # a data precisa coincidir com um commit ou um rastro citado
    datas_commits = {data_commit(h) for h in hashes}
    rastros = set(re.findall(r"`((?:contexto|docs)/[^`]+\.md)`", texto))
    rastro_tem_data = any(data in open(os.path.join(RAIZ, r), encoding="utf-8").read() for r in rastros if os.path.exists(os.path.join(RAIZ, r)))
    if data not in datas_commits and not rastro_tem_data:
        erros.append(f"{f}: data {data} não coincide com commit nem rastro citado")

    # relações (só na seção de metadados)
    meta = re.search(r"## Metadados\n(.*?)\n## ", texto, re.S).group(1)
    rels = []
    for termo, alvo, link in re.findall(r"^\s*-\s+(superseded by|supersedes|amended by|amends|depends on|relates to)\s+\[(ADR-\d{3})[^\]]*\]\(([^)]+)\)", meta, re.M):
        rels.append((termo, int(alvo[4:]), link))
        if not os.path.exists(os.path.join(PASTA, link)):
            erros.append(f"{f}: link quebrado {link}")
        elif not link.startswith(alvo):
            erros.append(f"{f}: link {link} não corresponde a {alvo}")
    info[n] = {"arquivo": f, "status": status, "data": data, "rels": rels, "titulo": titulo.group(2) if titulo else ""}

# ordem de datas
datas = [info[n]["data"] for n in sorted(info)]
if datas != sorted(datas):
    erros.append(f"datas fora de ordem: {datas}")

# bidirecionalidade e status
pares = {"supersedes": "superseded by", "superseded by": "supersedes", "amends": "amended by", "amended by": "amends"}
for n, d in info.items():
    for termo, alvo, _ in d["rels"]:
        if termo in pares:
            inverso = pares[termo]
            if not any(t == inverso and a == n for t, a, _ in info[alvo]["rels"]):
                erros.append(f"ADR-{n:03d} {termo} ADR-{alvo:03d}, mas ADR-{alvo:03d} não tem '{inverso} ADR-{n:03d}'")
        if termo == "superseded by" and d["status"] != "Superseded":
            erros.append(f"ADR-{n:03d} é superseded by e status não é Superseded")
    if d["status"] == "Superseded" and not any(t == "superseded by" for t, _, _ in d["rels"]):
        erros.append(f"ADR-{n:03d} Superseded sem 'superseded by'")

# arestas canônicas (uma por par) para conferir o Mermaid
arestas = set()
for n, d in info.items():
    for termo, alvo, _ in d["rels"]:
        if termo in ("superseded by", "amended by"):
            continue  # o par já aparece pelo lado ativo
        arestas.add((n, termo, alvo))

readme = os.path.join(PASTA, "README.md")
if os.path.exists(readme):
    rt = open(readme, encoding="utf-8").read()
    bloco = re.search(r"```mermaid\n(.*?)```", rt, re.S)
    if not bloco:
        erros.append("README sem bloco mermaid")
    else:
        setas = set()
        for a, rotulo, b in re.findall(r"ADR(\d{3})\s*-[.-]*->\|\s*([a-z ]+?)\s*\|\s*ADR(\d{3})", bloco.group(1)):
            setas.add((int(a), rotulo, int(b)))
        pares_md = {(min(a, b), max(a, b)) for a, _, b in setas}
        pares_meta = {(min(a, b), max(a, b)) for a, _, b in arestas}
        for p in pares_meta - pares_md:
            erros.append(f"relação dos metadados sem seta no Mermaid: ADR-{p[0]:03d} / ADR-{p[1]:03d}")
        for p in pares_md - pares_meta:
            erros.append(f"seta do Mermaid sem relação nos metadados: ADR-{p[0]:03d} / ADR-{p[1]:03d}")
        for a, r, b in setas:
            if (a, r, b) not in arestas:
                erros.append(f"seta do Mermaid com rótulo/direção diferente dos metadados: ADR-{a:03d} {r} ADR-{b:03d}")
        for n, d in info.items():
            if d["arquivo"] not in rt:
                erros.append(f"README não linka {d['arquivo']}")

print(f"{len(info)} ADRs analisadas")
for n in sorted(info):
    d = info[n]
    print(f"  ADR-{n:03d} {d['data']} {d['status']:<10} " + "; ".join(f"{t} ADR-{a:03d}" for t, a, _ in d["rels"]))
print("arestas canônicas:", sorted(arestas))
for a in avisos:
    print("AVISO:", a)
if erros:
    print(f"\n{len(erros)} ERRO(S):")
    for e in erros:
        print(" -", e)
    sys.exit(1)
print("\nOK: nenhum erro")
