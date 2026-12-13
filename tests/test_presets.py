"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes Preset zeigt, was seine Beschriftung sagt (feste Instanzen, Bänder)."""

import pytest

import hga_constants as C
import hga_evaluation as ev
import hga_presets as P


def test_every_preset_has_help_and_all_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) == set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]


def test_preset_values_are_inside_the_regler_bounds():
    for name, preset in C.PRESETS.items():
        assert preset["family"] in C.FAMILY_INFO and preset["mode"] in C.MODES and preset["regime"] in C.REGIMES, name
        assert C.K_MIN <= preset["k"] <= C.K_MAX and C.H_MIN <= preset["h"] <= C.H_MAX and 0 <= preset["seed"] <= C.SEED_MAX, name


def test_default_preset_equals_the_default_settings():
    first = next(iter(C.PRESETS.values()))
    assert ev.Settings(first["family"], first["mode"], first["regime"], first["k"], first["h"], first["seed"]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def _a(name):
    p = C.PRESETS[name]
    return ev.analyse(ev.Settings(p["family"], p["mode"], p["regime"], p["k"], p["h"], p["seed"]))


def test_preset_drei_wege_plateau_hat_keine_wirkung():
    a = _a("Drei Wege: eine Härtung ändert nichts (k = 2, h = 1)")
    assert (a.Lnone, a.opt_value) == (6, 6)                       # Handbeispiel: verz k=2 gibt 6, jede Einzelhärtung lässt 6
    assert ev.verdict_instance(a)[0] == "warning" and "Plateau" in ev.verdict_instance(a)[1]


def test_preset_drei_wege_ganzer_weg_gewinnt():
    a = _a("Drei Wege: ein ganzer Weg gehärtet (k = 2, h = 2)")
    assert (a.Lnone, a.opt_value, a.p) == (6, 4, 2)


def test_preset_entfernen_trennt():
    a = _a("Drei Wege: Entfernen trennt (k = 3, h = 2)")
    assert a.Lnone == float("inf") and a.k_eff == 3 and a.lam == 3
    assert a.opt_value == 4 and set(a.opt_H) in ({0, 1}, {2, 3})   # h = 2 endlich nur für einen ganzen Weg (Handbeispiel: 3 von 15 Paaren, 12 bleiben ∞)
    assert ev.verdict_instance(a)[0] == "success"


def test_preset_ohne_haertung_hat_keinen_gewinn():
    a = _a("Ohne Härtung (h = 0)")
    assert a.opt_value == a.Lnone and a.rowgen is None


def test_preset_grid5_h3_liegt_unter_p():
    a = _a("Gitter 5×5, h = 3 liegt unter der Zahl der Wegkanten")
    assert a.settings.h < a.p, "die Beschriftung sagt: h liegt unter der Zahl der Wegkanten"


def test_preset_entfernen_wird_auf_lambda_minus_eins_begrenzt_oder_nicht():
    a = _a("Gitter 4×4, Entfernen statt Verzögern")
    assert a.k_eff <= a.lam - 1


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_jedes_preset_rechnet_und_das_optimum_ist_nie_schlechter_als_eine_regel(name):
    a = _a(name)
    for nm, (_, L) in a.rules.items():
        assert a.opt_value <= L + 1e-9, (name, nm)
    assert a.opt_value <= a.Lnone
