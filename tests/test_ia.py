from ia.inferencia import classificar


def test_treinamento_separado_e_inferencia(modelo):
    estimador, meta = modelo
    assert meta["amostras_treinamento"] == 500
    assert meta["origem"] == "sintetica"
    assert classificar(estimador, {"temperatura_c": 25, "umidade_pct": 65})["classe"] == "NORMAL"
    extrema = classificar(estimador, {"temperatura_c": 42, "umidade_pct": 30})
    assert extrema["classe"] == "ANOMALIA"
    assert extrema["score"] < 0
