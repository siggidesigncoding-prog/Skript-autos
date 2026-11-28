import etf


def test_bewertung_im_bereich():
    for e in etf.ETFS:
        punkte, teile = etf.bewerte(e)
        assert 0 <= punkte <= 100
        assert set(teile) == {"Kosten", "Streuung", "Größe", "Alter", "Replikation"}


def test_welt_etf_schlaegt_nasdaq():
    t = {e.kuerzel: e for e in etf.ETFS}
    assert etf.bewerte(t["VWCE"])[0] > etf.bewerte(t["SXRV"])[0]


def test_sparplan_ohne_rendite():
    wert, eingezahlt = etf.sparplan(100, 10, 0)
    assert round(wert) == eingezahlt == 12000


def test_sparplan_mit_rendite_waechst():
    wert, eingezahlt = etf.sparplan(100, 20, 6)
    assert 44000 < wert < 47000 and eingezahlt == 24000


def test_entwicklung_aus_yahoo_json():
    kurse = [100 + i for i in range(61)]
    daten = {"chart": {"result": [{"indicators": {"quote": [{"close": kurse[:30] + [None] + kurse[30:]}]}}]}}
    ent = etf.entwicklung(etf.kurse_aus_json(daten))
    assert round(ent["1J"], 2) == round((160 / 148 - 1) * 100, 2)
    assert round(ent["5J"]) == 60
    assert etf.kurse_aus_json({"chart": {"result": None}}) is None


def test_portfolio_summe_100():
    for aktien in (30, 60, 90, 100):
        for einfach in (True, False):
            assert sum(a for _, a in etf.portfolio_vorschlag(aktien, einfach)) == 100


def test_rate_verdoppeln_alle_3_jahre():
    assert [etf.rate_im_jahr(200, j, 100, "prozent", 3) for j in (0, 2, 3, 6, 9)] == [200, 200, 400, 800, 1600]
    assert etf.rate_im_jahr(200, 9, 100, "prozent", 3, deckel=1000) == 1000
    assert etf.rate_im_jahr(200, 4, 50, "euro", 2) == 300


def test_sparplan_mit_steigerung_eingezahlt():
    _, eingezahlt = etf.sparplan(200, 6, 6, erhoehung=100, art="prozent", alle=3)
    assert eingezahlt == 200 * 36 + 400 * 36
