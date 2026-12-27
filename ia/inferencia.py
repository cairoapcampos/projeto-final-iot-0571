"""Inferência por evento válido; score negativo significa possível anomalia."""


def classificar(modelo, evento):
    atributos = [[evento["temperatura_c"], evento["umidade_pct"]]]
    classe = int(modelo.predict(atributos)[0])
    score = float(modelo.decision_function(atributos)[0])
    return {
        "classe": "ANOMALIA" if classe == -1 else "NORMAL",
        "score": round(score, 6),
    }
