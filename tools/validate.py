#!/usr/bin/env python3
"""Valida (y opcionalmente corrige) data/verses.json contra un texto de referencia en USFM.

Fuente recomendada (dominio público): eBible.org -> Reina-Valera 1909 (spaRV1909), formato USFM.
Descarga el .zip, descomprímelo y apunta --ref a esa carpeta.

  python3 tools/validate.py --ref ./spaRV1909_usfm            # solo reporta
  python3 tools/validate.py --ref ./spaRV1909_usfm --fix      # reemplaza el texto por el de la referencia

Sin --ref solo revisa estructura (campos, ids únicos, referencias bien formadas).
Si todo coincide tras --fix, marca "verified": true en el JSON.
"""
import argparse, json, pathlib, re, sys, unicodedata

BOOKS = {
 "genesis":"GEN","exodo":"EXO","levitico":"LEV","numeros":"NUM","deuteronomio":"DEU","josue":"JOS","jueces":"JDG","rut":"RUT",
 "1 samuel":"1SA","2 samuel":"2SA","1 reyes":"1KI","2 reyes":"2KI","1 cronicas":"1CH","2 cronicas":"2CH","esdras":"EZR",
 "nehemias":"NEH","ester":"EST","job":"JOB","salmos":"PSA","proverbios":"PRO","eclesiastes":"ECC","cantares":"SNG",
 "isaias":"ISA","jeremias":"JER","lamentaciones":"LAM","ezequiel":"EZK","daniel":"DAN","oseas":"HOS","joel":"JOL","amos":"AMO",
 "abdias":"OBA","jonas":"JON","miqueas":"MIC","nahum":"NAM","habacuc":"HAB","sofonias":"ZEP","hageo":"HAG","zacarias":"ZEC",
 "malaquias":"MAL","mateo":"MAT","marcos":"MRK","lucas":"LUK","juan":"JHN","hechos":"ACT","romanos":"ROM",
 "1 corintios":"1CO","2 corintios":"2CO","galatas":"GAL","efesios":"EPH","filipenses":"PHP","colosenses":"COL",
 "1 tesalonicenses":"1TH","2 tesalonicenses":"2TH","1 timoteo":"1TI","2 timoteo":"2TI","tito":"TIT","filemon":"PHM",
 "hebreos":"HEB","santiago":"JAS","1 pedro":"1PE","2 pedro":"2PE","1 juan":"1JN","2 juan":"2JN","3 juan":"3JN",
 "judas":"JUD","apocalipsis":"REV",
}

def strip_acc(s):
    return unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower().strip()

def ws(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()

def loose(s):
    s = strip_acc(s)  # compara sin acentos, mayúsculas ni puntuación (solo para clasificar diferencias)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()

def clean_usfm(txt):
    txt = re.sub(r"\\f\s.*?\\f\*", "", txt, flags=re.S)       # notas al pie
    txt = re.sub(r"\\x\s.*?\\x\*", "", txt, flags=re.S)       # referencias cruzadas
    txt = re.sub(r"\\fig\s.*?\\fig\*", "", txt, flags=re.S)
    txt = re.sub(r"\\w\s+([^|\\]*)(?:\|[^\\]*)?\\w\*", r"\1", txt)
    return txt

def load_ref(folder):
    ref = {}
    files = [p for p in pathlib.Path(folder).rglob("*") if p.is_file() and p.suffix.lower() in (".usfm", ".sfm", ".txt")]
    if not files:
        sys.exit(f"No encontré archivos USFM en {folder}")
    for p in files:
        raw = clean_usfm(p.read_text(encoding="utf-8-sig", errors="replace"))
        m = re.search(r"\\id\s+(\w{3})", raw)
        if not m:
            continue
        book, chap, verses_in_file = m.group(1), None, {}
        cur = None
        for line in raw.splitlines():
            line = line.strip()
            mc = re.match(r"\\c\s+(\d+)", line)
            if mc:
                chap, cur = int(mc.group(1)), None
                continue
            mv = re.match(r"\\v\s+(\d+)(?:-(\d+))?\s*(.*)", line)
            if mv and chap:
                cur = (chap, int(mv.group(1)))
                verses_in_file[cur] = mv.group(3)
                continue
            if cur and line and not re.match(r"\\(id|ide|h|toc\d|mt\d?|mte\d?|s\d?|sp|r|d|ms\d?|mr|b|c|cl|cp|ca|cd|ip|is\d?|imt\d?|ie|rem|sts)\b", line):
                verses_in_file[cur] += " " + line
        for (c, v), t in verses_in_file.items():
            t = re.sub(r"\\\+?[a-z0-9]+\*?", "", t)  # marcadores restantes (\q1, \add, \nd...)
            ref[(book, c, v)] = ws(t)
    return ref

def ref_text(ref, label, book_map):
    m = re.match(r"^(.+?)\s+(\d+):(\d+)(?:-(\d+))?$", label)
    if not m:
        return None, "referencia mal formada"
    name, c, v1, v2 = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4) or m.group(3))
    code = book_map.get(strip_acc(name))
    if not code:
        return None, f"libro desconocido: {name}"
    parts = []
    for v in range(v1, v2 + 1):
        t = ref.get((code, c, v))
        if t is None:
            return None, f"no existe {code} {c}:{v} en la referencia"
        parts.append(t)
    return ws(" ".join(parts)), None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=str(pathlib.Path(__file__).resolve().parent.parent / "data" / "verses.json"))
    ap.add_argument("--ref", help="carpeta con la Biblia de referencia en USFM")
    ap.add_argument("--fix", action="store_true", help="reemplaza el texto por el de la referencia")
    a = ap.parse_args()

    path = pathlib.Path(a.data)
    data = json.loads(path.read_text(encoding="utf-8"))
    problems, seen = 0, set()

    for v in data["verses"]:
        for k in ("id", "ref", "text"):
            if not isinstance(v.get(k), str) or not v[k].strip():
                print(f"[ESTRUCTURA] {v.get('id','?')}: falta '{k}'"); problems += 1
        if v["id"] in seen:
            print(f"[ESTRUCTURA] id duplicado: {v['id']}"); problems += 1
        seen.add(v["id"])
        if v["text"] != ws(v["text"]):
            print(f"[ESTRUCTURA] {v['ref']}: espacios raros"); problems += 1

    if not a.ref:
        print(f"Estructura: {'OK' if not problems else str(problems) + ' problema(s)'} · {len(data['verses'])} versículos")
        print("Sin --ref: NO se verificó el texto bíblico.")
        sys.exit(1 if problems else 0)

    ref = load_ref(a.ref)
    print(f"Referencia cargada: {len(ref)} versículos")
    exact = minor = bad = 0
    for v in data["verses"]:
        official, err = ref_text(ref, v["ref"], BOOKS)
        if err:
            print(f"[ERROR] {v['ref']}: {err}"); bad += 1; continue
        if ws(v["text"]) == official:
            exact += 1; continue
        kind = "solo puntuación/mayúsculas/acentos" if loose(v["text"]) == loose(official) else "TEXTO DISTINTO"
        if kind == "TEXTO DISTINTO": bad += 1
        else: minor += 1
        print(f"[{kind}] {v['ref']}\n   tuyo : {v['text']}\n   ref  : {official}")
        if a.fix:
            v["text"] = official

    print(f"\nIguales: {exact} · diferencias menores: {minor} · distintos/errores: {bad}")
    if a.fix:
        unresolved = [v["ref"] for v in data["verses"] if ref_text(ref, v["ref"], BOOKS)[0] != v["text"]]
        data["verified"] = not unresolved
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Corregido." if not unresolved else f"Sin resolver (revisa a mano): {unresolved}")
    sys.exit(0 if (bad == 0 and minor == 0) or a.fix else 1)

if __name__ == "__main__":
    main()
