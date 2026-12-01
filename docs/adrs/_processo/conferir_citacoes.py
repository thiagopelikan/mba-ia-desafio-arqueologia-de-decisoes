#!/usr/bin/env python3
"""Confere se cada trecho entre aspas nas ADRs/HLD existe literalmente em alguma fonte.

Fontes: contexto/, docs/ARQUITETURA.md, docs/postmortems/, mensagens de commit e
código do HEAD e do histórico (via git grep em todas as revisões seria caro; usa
HEAD + git log -p dos arquivos citados não é necessário: as citações vêm dos rastros).
"""
import os
import re
import subprocess
import sys
import unicodedata

RAIZ = sys.argv[1]
alvos = sys.argv[2:]


def norm(t):
    t = unicodedata.normalize("NFC", t)
    t = t.replace("`", "").replace("**", "")
    t = re.sub(r"\s+", " ", t)
    return t.strip().lower()


corpus = []
for base in ["contexto", "docs/ARQUITETURA.md", "docs/postmortems"]:
    p = os.path.join(RAIZ, base)
    arquivos = [p] if os.path.isfile(p) else [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs]
    for a in arquivos:
        corpus.append(open(a, encoding="utf-8").read())
corpus.append(subprocess.run(["git", "-C", RAIZ, "log", "--format=%s%n%b"], capture_output=True, text=True).stdout)
# código no HEAD e conteúdo do README da Camila (dafd64b) e arquivos removidos citados
corpus.append(subprocess.run(["git", "-C", RAIZ, "show", "dafd64b:README.md"], capture_output=True, text=True).stdout)
for raiz_cod in ["app", "config", "routes", "database", "docker", "docker-compose.yml", ".env.example"]:
    p = os.path.join(RAIZ, raiz_cod)
    arquivos = [p] if os.path.isfile(p) else [os.path.join(d, f) for d, _, fs in os.walk(p) for f in fs if f.endswith((".php", ".yml", ".sh", ".conf", ".sql", ".ini"))]
    for a in arquivos:
        corpus.append(open(a, encoding="utf-8", errors="ignore").read())
for rev, arq in [("f60eb60", "app/Console/Commands/UnificarSchemas.php")]:
    corpus.append(subprocess.run(["git", "-C", RAIZ, "show", f"{rev}:{arq}"], capture_output=True, text=True).stdout)
texto_fontes = norm("\n".join(corpus))

faltando = 0
for alvo in alvos:
    t = open(alvo, encoding="utf-8").read()
    for m in re.finditer(r'"([^"\n]{12,})"', t):
        trecho = m.group(1)
        if trecho.startswith(("http", "{")):
            continue
        partes = [p for p in re.split(r"\s*\[\.\.\.\]\s*|\s*\[[^\]]*\]\s*", trecho) if len(p.strip()) >= 8]
        ok = all(norm(p) in texto_fontes for p in partes) if partes else True
        if not ok:
            faltando += 1
            linha = t[: m.start()].count("\n") + 1
            print(f"{os.path.basename(alvo)}:{linha}: \"{trecho}\"")
print(f"\n{faltando} trecho(s) sem correspondência literal")
