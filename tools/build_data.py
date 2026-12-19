#!/usr/bin/env python3
"""Genera los datos de la app a partir de la Biblia OFICIAL (USFM), sin escribir texto bíblico a mano.

  python3 tools/build_data.py --ref ./spaRV1909_usfm           # 100 versículos curados -> data/verses.json
  python3 tools/build_data.py --ref ./spaRV1909_usfm --full    # además la Biblia entera -> data/biblia.json

Fuente (dominio público): eBible.org, "Reina-Valera 1909" (spaRV1909), descarga en formato USFM.
La lista curada vive en data/curated-refs.json: solo referencias; el texto sale de la fuente.
"""
import argparse, json, pathlib, re, sys, unicodedata
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from validate import load_ref, ref_text, BOOKS

ROOT = pathlib.Path(__file__).resolve().parent.parent
ORDER = [("GEN","Génesis"),("EXO","Éxodo"),("LEV","Levítico"),("NUM","Números"),("DEU","Deuteronomio"),("JOS","Josué"),("JDG","Jueces"),("RUT","Rut"),("1SA","1 Samuel"),("2SA","2 Samuel"),("1KI","1 Reyes"),("2KI","2 Reyes"),("1CH","1 Crónicas"),("2CH","2 Crónicas"),("EZR","Esdras"),("NEH","Nehemías"),("EST","Ester"),("JOB","Job"),("PSA","Salmos"),("PRO","Proverbios"),("ECC","Eclesiastés"),("SNG","Cantares"),("ISA","Isaías"),("JER","Jeremías"),("LAM","Lamentaciones"),("EZK","Ezequiel"),("DAN","Daniel"),("HOS","Oseas"),("JOL","Joel"),("AMO","Amós"),("OBA","Abdías"),("JON","Jonás"),("MIC","Miqueas"),("NAM","Nahúm"),("HAB","Habacuc"),("ZEP","Sofonías"),("HAG","Hageo"),("ZEC","Zacarías"),("MAL","Malaquías"),("MAT","Mateo"),("MRK","Marcos"),("LUK","Lucas"),("JHN","Juan"),("ACT","Hechos"),("ROM","Romanos"),("1CO","1 Corintios"),("2CO","2 Corintios"),("GAL","Gálatas"),("EPH","Efesios"),("PHP","Filipenses"),("COL","Colosenses"),("1TH","1 Tesalonicenses"),("2TH","2 Tesalonicenses"),("1TI","1 Timoteo"),("2TI","2 Timoteo"),("TIT","Tito"),("PHM","Filemón"),("HEB","Hebreos"),("JAS","Santiago"),("1PE","1 Pedro"),("2PE","2 Pedro"),("1JN","1 Juan"),("2JN","2 Juan"),("3JN","3 Juan"),("JUD","Judas"),("REV","Apocalipsis")]

def slug(s):
    s = unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True, help="carpeta con la Biblia en USFM")
    ap.add_argument("--full", action="store_true", help="genera también data/biblia.json (Biblia entera)")
    a = ap.parse_args()

    ref = load_ref(a.ref)
    print(f"Fuente cargada: {len(ref)} versículos")
    cfg = json.loads((ROOT / "data" / "curated-refs.json").read_text(encoding="utf-8"))
    verses, errors = [], []
    for r in cfg["refs"]:
        text, err = ref_text(ref, r, BOOKS)
        if err: errors.append(f"{r}: {err}")
        else: verses.append({"id": slug(r), "ref": r, "text": text})
    if errors:
        print("No escribí nada. Corrige estas referencias:\n  " + "\n  ".join(errors)); sys.exit(1)
    out = {"version": cfg["version"], "verified": True, "source": "eBible.org spaRV1909 (dominio público)", "verses": verses}
    (ROOT / "data" / "verses.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"OK data/verses.json: {len(verses)} versículos, verified=true")

    if a.full:
        books, total = [], 0
        for code, name in ORDER:
            chaps = {}
            for (b, c, v), t in ref.items():
                if b == code: chaps.setdefault(c, {})[v] = t
            if not chaps:
                print(f"  aviso: falta {name} ({code})"); continue
            arr = []
            for c in range(1, max(chaps) + 1):
                d = chaps.get(c, {})
                n = max(d) if d else 0
                arr.append([d.get(v, "") for v in range(1, n + 1)])
                total += len(d)
            books.append({"id": code, "n": name, "c": arr})
        p = ROOT / "data" / "biblia.json"
        p.write_text(json.dumps({"version": cfg["version"], "books": books}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"OK data/biblia.json: {len(books)} libros, {total} versículos, {p.stat().st_size/1e6:.1f} MB")
        if len(books) != 66 or total < 30000:
            print("  AVISO: se esperaban 66 libros y ~31.100 versículos; revisa que descargaste el USFM completo.")

if __name__ == "__main__":
    main()
