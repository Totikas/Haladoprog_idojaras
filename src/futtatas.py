from adat_feldolgozas_hofok import eves_atlagok
from adat_lekeres import idojaras_lekeres
from evszakok import evszakos_osszehasonlitas, evszakos_osszesites
from ltsm_elorejelzes import elorejelzes_szamitas


if __name__ == "__main__":
    varos = input("Adj meg egy városnevet: ").strip()
    kezdo_ev = 1940
    zaro_ev = 2025

    napi_adatok = idojaras_lekeres(
        varos_nev=varos,
        kezdo_datum=f"{kezdo_ev}-01-01",
        veg_datum=f"{zaro_ev}-12-31",
    )

    if napi_adatok is None:
        print("A város nem található.")
        raise SystemExit(1)

    evszakos_tabla = evszakos_osszesites(napi_adatok)
    # Az éves számításban is a záróév előtti év az utolsó.
    evszakos_tabla = evszakos_tabla.loc[evszakos_tabla["Év"] < zaro_ev]
    osszehasonlitas = evszakos_osszehasonlitas(evszakos_tabla)

    print(f"\nÉvszakos változások – {varos}")

    if osszehasonlitas.empty:
        print("Az összehasonlításhoz legalább két év adata szükséges.")
    else:
        print(osszehasonlitas.to_string(
            index=False,
            na_rep="–",
            float_format=lambda ertek: f"{ertek:.2f}",
            formatters={"Változás": lambda ertek: f"{ertek:+.2f}"},
        ))

    adatok = eves_atlagok(
        varos=varos,
        indu_ev=kezdo_ev,
        veg_ev=zaro_ev,
    ).sort_values("Év")
    print(f"\nÉves időjárási adatok – {varos}")
    print(adatok.to_string(index=False, na_rep="–"))
    mutatok = [
        ("Hőmérséklet", "Átlaghőmérséklet (°C)", "°C"),
        ("Csapadék", "Éves csapadék (mm)", "mm"),
        ("Szél", "Éves max. szélsebesség (km/h)", "km/h"),
    ]

    for mutato_nev, oszlop, egyseg in mutatok:
        becsles = elorejelzes_szamitas(adatok[["Év", oszlop]].dropna(), oszlop=oszlop)
        ev = becsles["ev"]

        print(f"\nModellek összehasonlítása – {mutato_nev} (tesztidőszak: {becsles['teszt_idoszak']}):")
        print(
            f"  LSTM                | MAE: {becsles['lstm_mae']:.2f} {egyseg} | "
            f"RMSE: {becsles['lstm_rmse']:.2f} {egyseg} | {ev} becslés: {becsles['lstm_becsles']:.2f} {egyseg}"
        )
        print(
            f"  Lineáris regresszió | MAE: {becsles['lin_mae']:.2f} {egyseg} | "
            f"RMSE: {becsles['lin_rmse']:.2f} {egyseg} | {ev} becslés: {becsles['lin_becsles']:.2f} {egyseg}"
        )