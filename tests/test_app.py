"""End-to-end Smoke-Test via Streamlits offiziellem AppTest-Framework: laedt app.py mit den
Standardeinstellungen, klickt jeden Preset-Button und faehrt jeden Slider an seine Grenzen und prueft, dass
kein Python-Fehler auftritt - insbesondere `streamlit.errors.StreamlitDuplicateElementId` (mehrere
st.plotly_chart-Aufrufe ohne eindeutiges key= koennen zufaellig identischen Inhalt rendern und kollidieren)
und `StreamlitAPIException` bei Slidern mit berechneten Grenzen (min == max)."""

import os

from streamlit.testing.v1 import AppTest

APP_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app.py")
TIMEOUT = int(os.environ.get("APPTEST_TIMEOUT", "300"))  # unter Last (parallele Läufe) reichen 180 s nicht immer; Umgebungsvariable zum Anpassen
AUTOPLAY_MARKER = "\u25b6"  # Auto-Play-Buttons (Animation mit sleep) im Smoke-Test auslassen


def _fresh_app() -> AppTest:
    at = AppTest.from_file(APP_PATH)
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    return at


def test_app_loads_without_exception():
    _fresh_app()


def test_every_button_click_does_not_raise():
    labels = [b.label for b in _fresh_app().button]
    assert labels, "keine Buttons gefunden"
    for index, label in enumerate(labels):
        if AUTOPLAY_MARKER in label:
            continue
        at = _fresh_app()
        at.button[index].click().run(timeout=TIMEOUT)
        assert not at.exception, (label, [str(e) for e in at.exception])


def test_every_slider_at_its_min_and_max_does_not_raise():
    labels = [s.label for s in _fresh_app().slider]
    assert labels, "keine Slider gefunden"
    for index, label in enumerate(labels):
        for edge in ("min", "max"):
            at = _fresh_app()
            slider = at.slider[index]
            value = slider.min if edge == "min" else slider.max
            if isinstance(slider.value, int):
                value = int(value)
            slider.set_value(value).run(timeout=TIMEOUT)
            assert not at.exception, (label, edge, [str(e) for e in at.exception])


def _texts(at):
    return " ".join([m.value for m in at.markdown] + [s.value for s in at.subheader] + [c.value for c in at.caption] + [i.value for i in at.info]
                    + [w.value for w in at.warning] + [e.value for e in at.error] + [s.value for s in at.success])


def test_alle_experimente_und_abschnitte_stehen_in_der_app():
    at = _fresh_app()
    text = _texts(at)
    for marker in ("Experiment 1", "Experiment 2", "Experiment 3", "Experiment 4", "Experiment 5", "Experiment 6", "Wo die Annahmen enden", "Netzfamilien dieser Demo", "So funktioniert"):
        assert marker in text or any(marker in ex.label for ex in at.expander), marker
    assert any("Mathematische Formulierung" in ex.label for ex in at.expander)
    assert len(at.get("plotly_chart")) >= 7


def test_jede_auswahl_der_seitenleiste_laeuft_ohne_fehler():
    for key, options in (("family_sel", None), ("mode_sel", None), ("regime_sel", None)):
        at = _fresh_app()
        widget = at.sidebar.selectbox(key=key) if key == "family_sel" else at.sidebar.radio(key=key)
        for option in widget.options:
            widget.set_value(option)
            at.run(timeout=TIMEOUT)
            assert not at.exception, (key, option, [str(e) for e in at.exception])
            widget = at.sidebar.selectbox(key=key) if key == "family_sel" else at.sidebar.radio(key=key)


def test_jede_auswahl_im_hauptbereich_laeuft_ohne_fehler():
    at = _fresh_app()
    for sel in list(at.selectbox) + list(at.radio) + list(at.select_slider):
        if sel.key in ("family_sel", "mode_sel", "regime_sel"):
            continue
        for option in sel.options:
            sel.set_value(option)
            at.run(timeout=TIMEOUT)
            assert not at.exception, (sel.key, option, [str(e) for e in at.exception])


def test_permalink_uebernimmt_werte_und_begrenzt_sie():
    at = AppTest.from_file(APP_PATH)
    at.query_params["k"] = "99"
    at.query_params["h"] = "-5"
    at.query_params["fam"] = "gibt-es-nicht"
    at.query_params["seed"] = "abc"
    at.run(timeout=TIMEOUT)
    assert not at.exception
    assert at.session_state["k_slider"] == 3 and at.session_state["h_slider"] == 0
    assert at.session_state["family_sel"] == "grid4S" and at.session_state["seed_input"] == 35


def test_das_standard_preset_zeigt_den_fall_der_beschriftung():
    at = _fresh_app()
    assert "Gitter 4×4" in _texts(at)
    assert at.metric[0].label.startswith("L0")


def test_der_schalter_neue_instanz_setzt_einen_zufalls_seed_in_den_grenzen():
    at = _fresh_app()
    [b for b in at.sidebar.button if "Neue Instanz" in b.label][0].click().run(timeout=TIMEOUT)
    assert not at.exception
    assert 0 <= at.session_state["seed_input"] <= 999999


def test_entfernung_begrenzt_k_und_meldet_es():
    at = _fresh_app()
    at.sidebar.radio(key="mode_sel").set_value("entf")
    at.sidebar.slider(key="k_slider").set_value(3)
    at.run(timeout=TIMEOUT)
    assert not at.exception
    from hga_evaluation import Settings, analyse

    a = analyse(Settings("grid4S", "entf", "mild", 3, 2, 35))
    if a.k_eff != 3:
        assert any("begrenzt" in i.value for i in at.info)
