import numpy as np
from tensorflow import keras

modell = keras.Sequential([
    keras.Input(shape=(5, 1)),  # 5 év, évenként 1 hőmérséklet
    keras.layers.LSTM(4),
    keras.layers.Dense(1),      # A következő év becsült átlaga
])

modell.compile(optimizer="adam", loss="mse")


def elorejelzes_szamitas(idosor, oszlop: str = "Átlaghőmérséklet (°C)") -> dict:
    # 1. Fix random seed -> minden futtatásnál ugyanazt adja (reprodukálható)
    keras.utils.set_random_seed(42)

    evek = idosor["Év"].to_numpy()
    atlagok = idosor[oszlop].to_numpy(dtype=np.float32)

    if len(atlagok) < 10 or not np.all(np.diff(evek[-5:]) == 1):
        raise ValueError("A becsléshez legalább 10 év adata és az utolsó 5 egymást követő év szükséges.")

    # 2. Csúszóablak: 5 egymást követő évből jósoljuk a 6. évet
    cel_indexek = [
        i for i in range(5, len(evek)) if evek[i] - evek[i - 5] == 5
    ]
    if len(cel_indexek) < 5:
        raise ValueError("Nincs elég egymást követő év a tanításhoz és teszteléshez.")

    x = np.array([atlagok[i - 5:i] for i in cel_indexek])
    y = atlagok[cel_indexek]
    cel_evek = evek[cel_indexek]

    # 3. Időrendi train / test bontás (80% tanítás, 20% teszt)
    vagas = int(len(x) * 0.8)
    x_train, x_test = x[:vagas], x[vagas:]
    y_train, y_test = y[:vagas], y[vagas:]
    evek_train, evek_test = cel_evek[:vagas], cel_evek[vagas:]

    # 4. Központosítás CSAK a tanítóadat átlagával (nincs adatszivárgás)
    kozep = float(y_train.mean())

    # 5. LSTM tanítása a tanítóhalmazon
    friss_modell = keras.models.clone_model(modell)
    friss_modell.compile(optimizer="adam", loss="mse")
    friss_modell.fit(
        (x_train - kozep).reshape(-1, 5, 1),
        y_train - kozep,
        epochs=60,
        verbose=0,
    )

    # 6. LSTM kiértékelése a teszthalmazon (MAE és RMSE °C-ban)
    lstm_teszt = (
        friss_modell.predict((x_test - kozep).reshape(-1, 5, 1), verbose=0).flatten()
        + kozep
    )
    lstm_mae = float(np.mean(np.abs(y_test - lstm_teszt)))
    lstm_rmse = float(np.sqrt(np.mean((y_test - lstm_teszt) ** 2)))

    # 7. Összehasonlító modell: sima lineáris regresszió (egyenes illesztése)
    meredekseg, tengelymetszet = np.polyfit(evek_train, y_train, 1)
    lin_teszt = meredekseg * evek_test + tengelymetszet
    lin_mae = float(np.mean(np.abs(y_test - lin_teszt)))
    lin_rmse = float(np.sqrt(np.mean((y_test - lin_teszt) ** 2)))

    # 8. Következő év (pl. 2025) megjóslása mindkét modellel
    kovetkezo_ev = int(evek[-1]) + 1
    utolso_ot_ev = (atlagok[-5:] - kozep).reshape(1, 5, 1)
    lstm_becsles = float(friss_modell.predict(utolso_ot_ev, verbose=0).item() + kozep)
    lin_becsles = float(meredekseg * kovetkezo_ev + tengelymetszet)

    return {
        "ev": kovetkezo_ev,
        "lstm_becsles": lstm_becsles,
        "lin_becsles": lin_becsles,
        "lstm_mae": lstm_mae,
        "lstm_rmse": lstm_rmse,
        "lin_mae": lin_mae,
        "lin_rmse": lin_rmse,
        "teszt_idoszak": f"{int(evek_test[0])}–{int(evek_test[-1])}",
    }
