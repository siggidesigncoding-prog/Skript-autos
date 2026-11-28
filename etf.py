#!/usr/bin/env python3
"""ETF-Finder: bewährte ETFs vergleichen, Portfolio planen, Sparplan durchrechnen.

  python etf.py                    Rangliste der ETFs (nach Kosten, Streuung, Größe ...)
  python etf.py liste --live       dazu aktuelle Kursentwicklung (1/3/5 Jahre) laden
  python etf.py liste --kategorie welt
  python etf.py plan               ein paar Fragen -> Portfolio-Vorschlag + Sparplan
  python etf.py rechner --rate 200 --jahre 25
  python etf.py rechner --rate 200 --jahre 18 --erhoehung 100 --alle 3   (alle 3 Jahre verdoppeln)
  python etf.py anleitung          Schritt für Schritt: so fängst du an

Keine Anlageberatung. Die Fondsdaten (TER, Volumen ...) sind Richtwerte und ändern sich.
Vor dem Kauf immer auf justetf.com oder beim Anbieter prüfen (ISIN eingeben).
"""

import argparse
import sys
from dataclasses import dataclass

# --------------------------------------------------------------- Daten --- #


@dataclass
class ETF:
    kuerzel: str        # Xetra-Ticker
    name: str
    isin: str
    index: str
    kategorie: str      # welt | em | region | sicher | beimischung
    ter: float          # laufende Kosten in % p.a.
    volumen: float      # Fondsvolumen in Mrd. € (ca.)
    positionen: int     # Anzahl Aktien/Anleihen im Index (ca.)
    laender: int        # Anzahl Länder (ca.)
    aufgelegt: int
    ertrag: str         # thesaurierend | ausschüttend
    replikation: str    # physisch | synthetisch
    notiz: str = ""

    @property
    def yahoo(self):
        return f"{self.kuerzel}.DE"


ETFS = [
    # --- Welt (Basisbaustein) ---
    ETF("VWCE", "Vanguard FTSE All-World (Acc)", "IE00BK5BQT80", "FTSE All-World",
        "welt", 0.19, 25, 3900, 49, 2019, "thesaurierend", "physisch",
        "Industrie- + Schwellenländer in einem ETF – die 'Ein-ETF-Lösung'"),
    ETF("VGWL", "Vanguard FTSE All-World (Dist)", "IE00B3RBWM25", "FTSE All-World",
        "welt", 0.19, 15, 3900, 49, 2012, "ausschüttend", "physisch",
        "wie VWCE, zahlt aber Dividenden quartalsweise aus"),
    ETF("SPYI", "SPDR MSCI ACWI IMI", "IE00B3YLTY66", "MSCI ACWI IMI",
        "welt", 0.17, 5, 9000, 47, 2011, "thesaurierend", "physisch",
        "breiteste Streuung inkl. kleiner Unternehmen (Small Caps)"),
    ETF("IUSQ", "iShares MSCI ACWI", "IE00B6R52259", "MSCI ACWI",
        "welt", 0.20, 18, 2500, 47, 2011, "thesaurierend", "physisch",
        "Industrie- + Schwellenländer, große und mittlere Firmen"),
    ETF("EUNL", "iShares Core MSCI World", "IE00B4L5Y983", "MSCI World",
        "welt", 0.20, 95, 1400, 23, 2009, "thesaurierend", "physisch",
        "der Klassiker – nur Industrieländer, ideal mit EM-ETF kombinieren"),
    ETF("XDWD", "Xtrackers MSCI World 1C", "IE00BJ0KDQ92", "MSCI World",
        "welt", 0.12, 15, 1400, 23, 2019, "thesaurierend", "physisch",
        "gleicher Index wie EUNL, günstiger"),
    # --- Schwellenländer (Ergänzung zu MSCI World) ---
    ETF("IS3N", "iShares Core MSCI EM IMI", "IE00BKM4GZ66", "MSCI EM IMI",
        "em", 0.18, 22, 3200, 24, 2014, "thesaurierend", "physisch",
        "Standard-Ergänzung zum MSCI World (70/30 oder 90/10)"),
    ETF("XMME", "Xtrackers MSCI Emerging Markets 1C", "IE00BTJRMP35", "MSCI EM",
        "em", 0.18, 7, 1200, 24, 2017, "thesaurierend", "physisch",
        "Schwellenländer, nur große und mittlere Firmen"),
    # --- Einzelregionen (eher Beimischung) ---
    ETF("SXR8", "iShares Core S&P 500", "IE00B5BMR087", "S&P 500",
        "region", 0.07, 100, 500, 1, 2010, "thesaurierend", "physisch",
        "sehr günstig, aber nur USA"),
    ETF("EUNK", "iShares Core MSCI Europe", "IE00B4K48X80", "MSCI Europe",
        "region", 0.12, 10, 420, 15, 2009, "thesaurierend", "physisch",
        "nur Europa – nett zum Gewichten, kein Basis-ETF"),
    ETF("SXRV", "iShares Nasdaq 100", "IE00B53SZB19", "Nasdaq 100",
        "beimischung", 0.30, 15, 100, 1, 2010, "thesaurierend", "physisch",
        "Tech-lastig, stark schwankend – höchstens kleine Beimischung"),
    # --- Sicherheitsbaustein ---
    ETF("XEON", "Xtrackers EUR Overnight Rate Swap 1C", "LU0290358497", "€STR (Tagesgeldzins)",
        "sicher", 0.10, 18, 1, 1, 2007, "thesaurierend", "synthetisch",
        "wie ein Tagesgeldkonto im Depot – kaum Schwankung"),
    ETF("EUNH", "iShares Core Euro Government Bond", "IE00B4WXJJ64", "Euro-Staatsanleihen",
        "sicher", 0.07, 3, 350, 10, 2009, "ausschüttend", "physisch",
        "Staatsanleihen der Eurozone – schwankt bei Zinsänderungen"),
]

KATEGORIEN = {
    "welt": "🌍 Welt – Basisbaustein (hier fängt man an)",
    "em": "🌏 Schwellenländer – Ergänzung zu MSCI World",
    "region": "🗺  Einzelregionen – optionale Gewichtung",
    "beimischung": "⚡ Beimischung – nur kleiner Anteil",
    "sicher": "🛡  Sicherheitsbaustein – für den risikoarmen Teil",
}

# ------------------------------------------------------------- Bewertung --- #


def bewerte(e: ETF):
    """Punkte 0–100, transparent: Kosten, Streuung, Größe, Alter, Replikation."""
    kosten = max(0.0, 1 - e.ter / 0.50)                              # 0 % -> 1, ≥0,5 % -> 0
    if e.kategorie == "sicher":
        streuung = 1.0                                               # hier zählt was anderes
    else:
        streuung = min(1.0, (min(e.positionen, 4000) / 4000) * 0.5 + (min(e.laender, 45) / 45) * 0.5)
    groesse = min(1.0, e.volumen / 10)                               # ab 10 Mrd. volle Punkte
    alter = min(1.0, (2026 - e.aufgelegt) / 10)                      # ab 10 Jahren volle Punkte
    physisch = 1.0 if e.replikation == "physisch" else 0.7
    teile = {
        "Kosten": 0.30 * kosten,
        "Streuung": 0.35 * streuung,
        "Größe": 0.20 * groesse,
        "Alter": 0.10 * alter,
        "Replikation": 0.05 * physisch,
    }
    return round(sum(teile.values()) * 100), {k: round(v * 100) for k, v in teile.items()}


# ------------------------------------------------------------ Live-Daten --- #


def lade_kurse(symbol, timeout=10):
    """Monatsschlusskurse der letzten 5 Jahre von Yahoo Finance (oder None)."""
    try:
        import requests
    except ImportError:
        return None
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}"
    try:
        r = requests.get(url, params={"range": "5y", "interval": "1mo"},
                         headers={"User-Agent": "Mozilla/5.0"}, timeout=timeout)
        r.raise_for_status()
        return kurse_aus_json(r.json())
    except Exception:
        return None


def kurse_aus_json(daten):
    try:
        res = daten["chart"]["result"][0]
        schluss = res["indicators"]["quote"][0]["close"]
    except (KeyError, IndexError, TypeError):
        return None
    kurse = [k for k in schluss if k is not None]
    return kurse or None


def entwicklung(kurse):
    """Rendite in % über 1, 3, 5 Jahre (5J als Rendite p.a.) aus Monatskursen."""
    if not kurse:
        return {}
    out = {}
    for jahre, monate in (("1J", 12), ("3J", 36), ("5J", 60)):
        if len(kurse) > monate:
            gesamt = kurse[-1] / kurse[-1 - monate] - 1
            out[jahre] = gesamt * 100
    if "5J" in out:
        out["5J p.a."] = ((1 + out["5J"] / 100) ** (1 / 5) - 1) * 100
    out["Kurs"] = kurse[-1]
    return out


# ------------------------------------------------------------ Ausgabe --- #


def pct(x, plus=True):
    if x is None:
        return "   –  "
    s = f"{x:+.1f}" if plus else f"{x:.2f}"
    return s.replace(".", ",") + " %"


def euro(x):
    return f"{x:,.0f}".replace(",", ".") + " €"


def zeige_liste(kategorie=None, live=False):
    gruppen = [kategorie] if kategorie else list(KATEGORIEN)
    if live:
        print("Lade Kurse von Yahoo Finance ...", file=sys.stderr)
    fehlgeschlagen = 0
    for kat in gruppen:
        etfs = sorted((e for e in ETFS if e.kategorie == kat), key=lambda e: -bewerte(e)[0])
        if not etfs:
            continue
        print(f"\n{KATEGORIEN[kat]}")
        kopf = f"  {'#':>2} {'Punkte':>6}  {'Ticker':<6} {'Name':<38} {'TER':>7} {'Vol.':>8} {'Pos.':>6}"
        if live:
            kopf += f" {'1 J.':>8} {'3 J.':>8} {'5 J. p.a.':>9}"
        print(kopf)
        print("  " + "-" * (len(kopf) - 2))
        for i, e in enumerate(etfs, 1):
            punkte, _ = bewerte(e)
            zeile = (f"  {i:>2} {punkte:>6}  {e.kuerzel:<6} {e.name[:38]:<38} "
                     f"{pct(e.ter, plus=False):>7} {e.volumen:>5.0f} Mrd {e.positionen:>6}")
            if live:
                ent = entwicklung(lade_kurse(e.yahoo))
                if not ent:
                    fehlgeschlagen += 1
                zeile += f" {pct(ent.get('1J')):>8} {pct(ent.get('3J')):>8} {pct(ent.get('5J p.a.')):>9}"
            print(zeile)
            print(f"  {'':>9} ISIN {e.isin} · {e.index} · {e.ertrag} · {e.notiz}")
    print("\nPunkte = Kosten 30 · Streuung 35 · Fondsgröße 20 · Alter 10 · physische Replikation 5")
    print("TER = laufende Kosten pro Jahr · Vol. = Fondsvolumen (ca.) · Pos. = Anzahl Wertpapiere (ca.)")
    if live and fehlgeschlagen:
        print(f"⚠ Für {fehlgeschlagen} ETFs konnten keine Kurse geladen werden (Internet/Yahoo?).")
    if live:
        print("Vergangene Renditen sagen nichts über die Zukunft – wähle nie nach der 1-Jahres-Spalte.")
    print("Daten sind Richtwerte – vor dem Kauf auf justetf.com per ISIN prüfen. Keine Anlageberatung.")


# --------------------------------------------------------------- Planung --- #


def rate_im_jahr(rate, jahr, erhoehung=0.0, art="prozent", alle=1, deckel=0.0):
    """Monatsrate im Jahr `jahr` (0 = erstes Jahr) bei Steigerung alle `alle` Jahre.

    art "prozent": +erhoehung % je Schritt (100 = verdoppeln), "euro": +erhoehung € je Schritt.
    deckel > 0 begrenzt die Rate nach oben.
    """
    schritte = jahr // max(1, alle)
    if art == "euro":
        neu = rate + erhoehung * schritte
    else:
        neu = rate * (1 + erhoehung / 100) ** schritte
    return min(neu, deckel) if deckel else neu


def sparplan(rate, jahre, rendite_pa, start=0.0, ter=0.0, erhoehung=0.0, art="prozent", alle=1, deckel=0.0):
    """Endwert und Einzahlungen bei monatlicher Sparrate (Zinseszins, monatlich)."""
    r = (1 + (rendite_pa - ter) / 100) ** (1 / 12) - 1
    wert, eingezahlt = start, start
    for m in range(jahre * 12):
        rt = rate_im_jahr(rate, m // 12, erhoehung, art, alle, deckel)
        wert = wert * (1 + r) + rt
        eingezahlt += rt
    return wert, eingezahlt


SICHER_RENDITE = 2.0  # angenommene Rendite des sicheren Teils in % p.a.


def beschreibe_steigerung(erhoehung, art, alle, deckel):
    if not erhoehung:
        return ""
    schritt = "verdoppelt" if art == "prozent" and erhoehung == 100 else (
        f"+{euro(erhoehung)}" if art == "euro" else f"+{erhoehung:g} %".replace(".", ","))
    takt = "jedes Jahr" if alle == 1 else f"alle {alle} Jahre"
    return f"Rate {schritt} {takt}" + (f", höchstens {euro(deckel)}" if deckel else "")


def zeige_sparplan(rate, jahre, start=0.0, ter=0.2, aktien=100, erhoehung=0.0, art="prozent", alle=1, deckel=0.0):
    stg = (erhoehung, art, alle, deckel)
    print(f"\n📈 Sparplan: {euro(rate)} pro Monat, {jahre} Jahre"
          + (f", Startbetrag {euro(start)}" if start else "")
          + f", {aktien} % Aktien (nach {pct(ter, False)} Kosten)")
    if erhoehung:
        print(f"   {beschreibe_steigerung(*stg)}:")
        phasen, j = [], 0
        while j < jahre:
            rt = rate_im_jahr(rate, j, *stg)
            ende = j + 1
            while ende < jahre and rate_im_jahr(rate, ende, *stg) == rt:
                ende += 1
            phasen.append(f"Jahr {j + 1}–{ende}: {euro(rt)}" if ende > j + 1 else f"Jahr {j + 1}: {euro(rt)}")
            j = ende
        for i in range(0, len(phasen), 3):
            print("     " + " · ".join(phasen[i:i + 3]))
    _, eingezahlt = sparplan(rate, jahre, 0, start, 0, *stg)
    print(f"   Eingezahlt:                  {euro(eingezahlt):>12}")
    for name, aktien_r in (("schlecht", 3), ("mittel  ", 6), ("gut     ", 8)):
        r = (aktien * aktien_r + (100 - aktien) * SICHER_RENDITE) / 100
        wert, _ = sparplan(rate, jahre, r, start, ter, *stg)
        print(f"   Szenario {name} ({pct(r, False):>6} p.a.): {euro(wert):>12}"
              f"   (Gewinn {euro(wert - eingezahlt)})")
    print(f"   Annahme: Aktien 3/6/8 % p.a., sicherer Teil {SICHER_RENDITE:.0f} % p.a. "
          "Zwischendurch sind Jahre mit -40 % normal.")


PROFILE = {
    # risiko: (Aktienanteil, Beschreibung)
    "1": (30, "vorsichtig – Schwankungen machen mich nervös"),
    "2": (60, "ausgewogen – ich halte Rückgänge von ~25 % aus"),
    "3": (90, "mutig – ich halte auch -40 % aus, ohne zu verkaufen"),
    "4": (100, "voll Aktien – langer Horizont, starke Nerven"),
}


def frage(text, standard, typ=str):
    while True:
        antwort = input(f"{text} [{standard}]: ").strip() or str(standard)
        try:
            return typ(antwort.replace(",", "."))
        except ValueError:
            print("  Bitte eine Zahl eingeben.")


def portfolio_vorschlag(aktien, einfach=True):
    """Liefert Liste (Ticker, Anteil %) für den gegebenen Aktienanteil."""
    sicher = 100 - aktien
    if einfach:
        teile = [("VWCE", aktien)]
    else:
        teile = [("EUNL", round(aktien * 0.7)), ("IS3N", aktien - round(aktien * 0.7))]
    if sicher:
        teile.append(("XEON", sicher))
    return [(t, a) for t, a in teile if a > 0]


def plan(args):
    print("🧭 Portfolio-Planung – Enter übernimmt den Wert in Klammern.\n")
    notgroschen = frage("Hast du 3–6 Monatsausgaben als Notgroschen auf dem Tagesgeld? (j/n)", "j")
    if notgroschen.lower().startswith("n"):
        print("\n⚠ Zuerst den Notgroschen aufbauen (Tagesgeld), dann investieren.\n"
              "  Sonst musst du ETFs im ungünstigsten Moment verkaufen, wenn das Auto kaputtgeht.\n")
    schulden = frage("Hast du teure Schulden (Dispo, Kreditkarte, Ratenkauf)? (j/n)", "n")
    if schulden.lower().startswith("j"):
        print("\n⚠ Die zuerst tilgen – Dispo kostet 10–15 % Zinsen, mehr als ETFs bringen.\n")
    jahre = frage("Wie viele Jahre willst du das Geld liegen lassen?", 20, int)
    rate = frage("Wie viel willst du monatlich sparen (€)?", 150, float)
    start = frage("Startbetrag, den du einmalig anlegen willst (€)?", 0, float)
    erh, art, alle, deckel = 0.0, "prozent", 1, 0.0
    if frage("Willst du die Rate regelmäßig erhöhen? (j/n)", "n").lower().startswith("j"):
        art = "euro" if frage("Erhöhung in Prozent oder Euro? (p/e)", "p").lower().startswith("e") else "prozent"
        erh = frage("Um wie viel " + ("€" if art == "euro" else "% (100 = verdoppeln)") + " je Erhöhung?",
                    50 if art == "euro" else 10, float)
        alle = frage("Alle wie viele Jahre?", 1, int)
        deckel = frage("Höchstens wie viel € pro Monat? (0 = keine Grenze)", 0, float)
    print("\nWie gehst du mit Verlusten um?")
    for k, (a, txt) in PROFILE.items():
        print(f"  {k}) {txt}  → {a} % Aktien")
    risiko = frage("Auswahl", "3")
    aktien = PROFILE.get(risiko, PROFILE["3"])[0]
    if jahre < 5:
        aktien = min(aktien, 30)
        print("\n⚠ Unter 5 Jahren Horizont: Aktienanteil auf max. 30 % begrenzt.")
    elif jahre < 10:
        aktien = min(aktien, 70)
        print("\n⚠ Unter 10 Jahren Horizont: Aktienanteil auf max. 70 % begrenzt.")
    variante = frage("Lieber 1 ETF (einfach) oder 2 ETFs (World + EM, etwas günstiger)? (1/2)", "1")
    teile = portfolio_vorschlag(aktien, einfach=variante != "2")

    nach_ticker = {e.kuerzel: e for e in ETFS}
    print(f"\n✅ Vorschlag: {aktien} % Aktien / {100 - aktien} % sicher")
    for t, anteil in teile:
        e = nach_ticker[t]
        print(f"   {anteil:>3} %  {euro(rate * anteil / 100):>7}/Monat  {e.kuerzel:<5} {e.name}  ({e.isin})")
    ter = sum(nach_ticker[t].ter * a for t, a in teile) / 100
    print(f"   Gesamtkosten ca. {pct(ter, False)} pro Jahr")
    zeige_sparplan(rate, jahre, start, ter, aktien, erh, art, alle, deckel)
    print("\nNächste Schritte: python etf.py anleitung")


ANLEITUNG = """
🧭 So gehst du's an – Schritt für Schritt

1. Fundament legen
   • Notgroschen: 3–6 Monatsausgaben auf ein Tagesgeldkonto.
   • Teure Schulden (Dispo, Kreditkarte) zuerst abbezahlen.
   • Nur Geld anlegen, das du mindestens 10 Jahre nicht brauchst.

2. Depot eröffnen (Neobroker oder Direktbank)
   • Achte auf: kostenlose ETF-Sparpläne, Sitz in Deutschland/EU, Einlagensicherung.
   • Beispiele: Trade Republic, Scalable Capital, ING, comdirect, consorsbank.
   • Freistellungsauftrag einrichten: 1.000 € Kapitalerträge/Jahr bleiben steuerfrei
     (2.000 € bei Verheirateten).

3. ETF auswählen  →  python etf.py liste
   • Einfach:     1 ETF auf die ganze Welt (FTSE All-World oder MSCI ACWI).
   • Klassisch:   MSCI World 70 % + Emerging Markets 30 % (oder 90/10).
   • Wichtig:     TER < 0,3 %, Fondsvolumen > 500 Mio. €, breite Streuung.
   • Thesaurierend = Dividenden werden automatisch wieder angelegt (bequem).

4. Sparplan einrichten  →  python etf.py plan
   • Fester Betrag jeden Monat, automatisch. Kein Timing, kein Kursegucken.
   • Lieber klein anfangen (25–50 €) als gar nicht. Später erhöhen.

5. Durchhalten – der schwierigste Teil
   • Crashs (-30 bis -50 %) kommen alle paar Jahre. Nicht verkaufen!
     Bei laufendem Sparplan kaufst du dann günstig ein.
   • Einmal im Jahr reinschauen, ggf. Aktien/sicher-Anteil wieder angleichen
     (Rebalancing) – möglichst über neue Einzahlungen statt Verkäufe.

❌ Typische Fehler
   • Dem ETF mit der besten 1-Jahres-Rendite hinterherlaufen (Themen-ETFs, Krypto, Nasdaq).
   • 10 verschiedene ETFs, die alle dasselbe enthalten (World + S&P 500 + Nasdaq ≈ 3× USA).
   • In Panik verkaufen, wenn es fällt. Oder versuchen, den „richtigen Zeitpunkt“ zu treffen.
   • Teure Fonds von der Bankberatung (1,5–2 % Kosten + Ausgabeaufschlag) statt ETFs.

Keine Anlageberatung – nur allgemeine Infos. Daten vor dem Kauf auf justetf.com prüfen.
"""


# ------------------------------------------------------------------ CLI --- #


def main(argv=None):
    p = argparse.ArgumentParser(description="ETF-Finder: vergleichen, planen, Sparplan rechnen.")
    sub = p.add_subparsers(dest="befehl")
    l = sub.add_parser("liste", help="ETF-Rangliste anzeigen")
    l.add_argument("--live", action="store_true", help="Kursentwicklung von Yahoo Finance laden")
    l.add_argument("--kategorie", choices=list(KATEGORIEN))
    sub.add_parser("plan", help="Fragen beantworten -> Portfolio-Vorschlag")
    r = sub.add_parser("rechner", help="Sparplan-Rechner")
    r.add_argument("--rate", type=float, default=100, help="monatliche Sparrate in €")
    r.add_argument("--jahre", type=int, default=20)
    r.add_argument("--start", type=float, default=0, help="Startbetrag in €")
    r.add_argument("--aktien", type=int, default=100, help="Aktienanteil in %% (Rest sicher)")
    r.add_argument("--erhoehung", type=float, default=0, help="Rate je Schritt erhöhen (Prozent, 100 = verdoppeln)")
    r.add_argument("--erhoehung-euro", type=float, default=0, help="Rate je Schritt um feste € erhöhen")
    r.add_argument("--alle", type=int, default=1, help="Erhöhung alle N Jahre (Standard 1)")
    r.add_argument("--max-rate", type=float, default=0, help="Obergrenze der Monatsrate in €")
    sub.add_parser("anleitung", help="Schritt-für-Schritt-Anleitung")
    a = p.parse_args(argv)

    if a.befehl in (None, "liste"):
        zeige_liste(getattr(a, "kategorie", None), getattr(a, "live", False))
    elif a.befehl == "plan":
        try:
            plan(a)
        except (KeyboardInterrupt, EOFError):
            print("\nAbgebrochen.")
    elif a.befehl == "rechner":
        art = "euro" if a.erhoehung_euro else "prozent"
        zeige_sparplan(a.rate, a.jahre, a.start, aktien=a.aktien,
                       erhoehung=a.erhoehung_euro or a.erhoehung, art=art, alle=a.alle, deckel=a.max_rate)
    elif a.befehl == "anleitung":
        print(ANLEITUNG)


if __name__ == "__main__":
    main()
