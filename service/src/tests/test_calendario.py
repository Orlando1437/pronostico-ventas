from datetime import date

from app.utils.calendario import es_feriado, eventos_comerciales, eventos_del_dia, feriados, pascua


def test_semana_santa_2025():
    assert pascua(2025) == date(2025, 4, 20)
    assert feriados(2025)[date(2025, 4, 17)] == "Jueves Santo"
    assert feriados(2025)[date(2025, 4, 18)] == "Viernes Santo"


def test_feriados_fijos():
    assert es_feriado(date(2026, 7, 28)) and es_feriado(date(2026, 12, 25))
    assert not es_feriado(date(2026, 7, 27))


def test_black_friday_2026():
    inicio, fin = eventos_comerciales(2026)["black_friday"]
    assert (inicio, fin) == (date(2026, 11, 26), date(2026, 11, 30))  # el viernes es el 27
    assert "black_friday" in eventos_del_dia(date(2026, 11, 27))


def test_dia_de_la_madre_y_del_padre():
    assert eventos_comerciales(2026)["dia_de_la_madre"][1] == date(2026, 5, 10)
    assert eventos_comerciales(2026)["dia_del_padre"][1] == date(2026, 6, 21)
