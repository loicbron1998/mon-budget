"""Met à jour cours/cours.json : cours de clôture des titres de cours/liste.json (5 ans, hebdomadaire au-delà d'un an)."""
import json, time, urllib.request, urllib.parse, datetime, os
UA = {"User-Agent": "Mozilla/5.0 (compatible; mon-budget-cours/1.0)"}
SUF = {"SIX": ".SW", "LSE": ".L", "XETRA": ".DE", "PAR": ".PA", "AMS": ".AS", "MIL": ".MI", "NASDAQ": "", "NYSE": "", "US": ""}
here = os.path.dirname(os.path.abspath(__file__))

def get(url):
    for host in ("query1", "query2"):
        try:
            req = urllib.request.Request(url.replace("query1", host), headers=UA)
            with urllib.request.urlopen(req, timeout=25) as r:
                return json.load(r)
        except Exception as e:
            err = e
            time.sleep(1.5)
    raise err

def chart(sym):
    j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(sym)}?range=5y&interval=1d&events=div,split")
    res = j["chart"]["result"][0]
    cur = res["meta"].get("currency") or ""
    ts = res.get("timestamp") or []
    q = res["indicators"]
    closes = (q.get("adjclose") or [{}])[0].get("adjclose") or q["quote"][0]["close"]
    out = {}
    for t, c in zip(ts, closes):
        if c is None: continue
        out[datetime.datetime.utcfromtimestamp(t).strftime("%Y-%m-%d")] = c
    if cur == "GBp":  # pence -> livres
        out = {d: v / 100 for d, v in out.items()}; cur = "GBP"
    return cur, out

def search_isin(q, ex):
    j = get(f"https://query1.finance.yahoo.com/v1/finance/search?q={urllib.parse.quote(q)}&quotesCount=12&newsCount=0")
    syms = [x["symbol"] for x in j.get("quotes", []) if x.get("symbol")]
    suf = SUF.get(ex, "")
    return [s for s in syms if suf and s.endswith(suf)] + [s for s in syms if not (suf and s.endswith(suf))]

def thin(p):
    cut = (datetime.date.today() - datetime.timedelta(days=400)).isoformat()
    keep, seen = {}, set()
    for d in sorted(p):
        if d >= cut: keep[d] = p[d]; continue
        wk = datetime.date.fromisoformat(d).isocalendar()[:2]
        if wk in seen: continue
        seen.add(wk); keep[d] = p[d]
    return {d: float(f"{v:.6g}") for d, v in keep.items()}

liste = json.load(open(os.path.join(here, "liste.json"), encoding="utf-8"))["titres"]
dest = os.path.join(here, "cours.json")
old = json.load(open(dest, encoding="utf-8")) if os.path.exists(dest) else {"items": {}}
items, errs = {}, []
for name, isin, sym, ex in liste:
    key = f"{sym}|{ex}"
    ysym = sym + SUF.get(ex, "")
    try:
        cur, p = None, {}
        try:
            cur, p = chart(ysym)
        except Exception:
            pass
        if len(p) < 50:  # symbole introuvable ou peu échangé : on cherche une autre cotation par ISIN
            for alt in (search_isin(isin or name, ex) or []):
                try:
                    c2, p2 = chart(alt)
                except Exception:
                    continue
                if len(p2) >= 50:
                    ysym, cur, p = alt, c2, p2; break
        if len(p) < 5: raise ValueError("introuvable")
        items[key] = {"name": name, "isin": isin, "sym": sym, "ex": ex, "ys": ysym, "cur": cur, "p": thin(p)}
    except Exception as e:
        errs.append(f"{key}: {e}")
        if key in old.get("items", {}): items[key] = old["items"][key]
    time.sleep(0.6)
json.dump({"updated": datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"), "source": "Yahoo Finance (clôtures ajustées)", "items": items, "errors": errs},
          open(dest, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
print(len(items), "titres ;", len(errs), "erreurs"); print("\n".join(errs))
