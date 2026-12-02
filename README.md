# Időjárási adatok elemzése és előrejelzése

Python projektfeladat (*7. Időjárási adatok elemzése* téma), amely tetszőleges városra lekéri az 1940–2024 közötti történeti időjárási adatokat, bemutatja az éves és évszakos trendeket, valamint gépi tanulással (LSTM vs. lineáris regresszió) becslést ad a következő évre.

**Készítők:** Tóth László Gergő (`YH33PJ`) és Elek Dániel (`XZN3PZ`)

## Fő funkciók
- **Éves trendek:** éves átlaghőmérséklet (°C), összes csapadék (mm) és maximális szélsebesség (km/h) interaktív grafikonon és táblázatban.
- **Évszakos változások:** meteorológiai évszakokra (Tél, Tavasz, Nyár, Ősz) bontott összehasonlítás a vizsgált időszak első és második fele között.
- **Előrejelzés (ML):** 5 éves csúszóablakra épülő Keras LSTM modell összehasonlítva egy lineáris regressziós viszonyítási alappal (80/20 időrendi train/test bontás, MAE és RMSE kiértékelés mindhárom mutatóra).

## Projekt felépítése
- `src/adat_lekeres.py` – város geokódolása (`geopy`) és napi adatok lekérése az Open-Meteo archív API-ról (SQLite cache és retry kezeléssel)
- `src/adat_feldolgozas_hofok.py` – napi adatok aggregálása éves bontásra
- `src/evszakok.py` – meteorológiai évszakos összesítés és két félidőszak összehasonlítása
- `src/ltsm_elorejelzes.py` – LSTM modell, train/test bontás, MAE/RMSE számítás és lineáris regresszió összehasonlítás
- `src/felulet.py` – interaktív Streamlit + Plotly webes felület
- `src/futtatas.py` – konzolos (CLI) futtató
- `Projekt_dokumentacio.docx` – részletes dokumentáció és képernyőképek az eredményekről
- `AI_USAGE.md` – az MI-eszközök használatának dokumentációja

## Telepítés és futtatás
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**Webes felület indítása:**
```powershell
streamlit run src/felulet.py
```

**Konzolos futtatás:**
```powershell
python src/futtatas.py
```

## Adatforrások
- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [Open-Meteo Python kliens (`openmeteo-requests`)](https://github.com/open-meteo/python-requests)
- OpenStreetMap Nominatim (`geopy`)
