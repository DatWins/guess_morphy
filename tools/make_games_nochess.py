r"""Make "Guess the Move" pages for every game in a PGN, without python-chess.

Same output as make_game.py --all --hero NAME (standard library only):
    python tools/make_games_nochess.py tools/<player>_all.pgn --hero <Surname>
Pages go to content/en/games/<white>-<black>/index.md.
"""
import argparse, pathlib, re, unicodedata

def surname(name):
    s = name.split(",")[0].strip() if "," in name else (name.strip().split() or ["player"])[-1]
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "player"

def split_par(total, n):
    base, extra = divmod(total, n)
    return [base] * (n - extra) + [base + 1] * extra

def games(text):
    for blk in re.split(r"\n\s*\n(?=\[Event )|\A(?=\[Event )", text):
        if not blk.strip().startswith("["): continue
        hdr = dict(re.findall(r'\[(\w+)\s+"(.*?)"\]', blk))
        body = "\n".join(l for l in blk.splitlines() if not l.startswith("["))
        yield hdr, body

def sans(body):
    body = re.sub(r"\{[^}]*\}", " ", body)
    body = re.sub(r";[^\n]*", " ", body)
    while True:
        new = re.sub(r"\([^()]*\)", " ", body)
        if new == body: break
        body = new
    body = re.sub(r"\$\d+", " ", body)
    out = []
    for t in body.split():
        t = re.sub(r"^\d+\.+", "", t).strip()
        if not t or t in ("1-0", "0-1", "1/2-1/2", "*", "..."): continue
        t = re.sub(r"[!?]+$", "", t).replace("0-0-0", "O-O-O").replace("0-0", "O-O")
        if re.match(r"^[KQRBNOa-h]", t): out.append(t)
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pgn"); ap.add_argument("--hero", required=True)
    ap.add_argument("--start", type=int, default=6); ap.add_argument("--total", type=int, default=100)
    a = ap.parse_args()
    root = pathlib.Path("content/en/games"); made = skipped = 0
    for h, body in games(open(a.pgn, encoding="utf-8", errors="replace").read()):
        if "FEN" in h: skipped += 1; continue
        mv = sans(body)
        white, black = h.get("White", "?").strip(), h.get("Black", "?").strip()
        hero = a.hero.lower()
        is_b = black.lower().startswith(hero + ",") or black.lower() == hero
        is_w = white.lower().startswith(hero + ",") or white.lower() == hero
        side = "b" if is_b and not is_w else "w"
        plies = [p for p in range(a.start, len(mv)) if (p % 2 == 0) == (side == "w")]
        if not plies: skipped += 1; continue
        pars = split_par(a.total, len(plies))
        year = h.get("Date", "")[:4].replace("?", "").strip()
        place = (h.get("Event") or h.get("Site") or "").replace("?", "").strip()
        where = ", ".join(x for x in (place, year) if x)
        opening = h.get("Opening") or h.get("ECO", "")
        base = f"{surname(white)}-{surname(black)}"; out = root / base; n = 2
        while out.exists(): out = root / f"{base}-{n}"; n += 1
        out.mkdir(parents=True)
        q = lambda s: s.replace('"', "'")
        ending = "checkmate" if mv[-1].endswith("#") else "resignation"
        me = "White" if side == "w" else "Black"
        (out / "index.md").write_text(f'''---
title: "{q(white)} – {q(black)}"
where: "{q(where)}"
year: {year or 0}
opening: "{q(opening)}"
moves: "{' '.join(mv)}"
startply: {a.start}
side: "{side}"
pars: [{','.join(map(str, pars))}]
---
{white} – {black}, {where}. {opening}. {me} to find {len(plies)} moves; the game ends in {ending}. Par for the game is {sum(pars)}.

{{{{< guessgame >}}}}
''', encoding="utf-8"); made += 1
    print(f"made {made} pages, skipped {skipped}")
main()
