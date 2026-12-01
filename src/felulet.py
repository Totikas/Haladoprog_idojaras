import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from geopy.exc import GeocoderServiceError

from adat_feldolgozas_hofok import eves_atlagok
from adat_lekeres import idojaras_lekeres
from evszakok import evszakos_osszehasonlitas, evszakos_osszesites


KEZDO_EV = 1940
ZARO_EV = 2025
HOMERSEKLET = "Átlaghőmérséklet (°C)"
EVSZAKOK = ["Tél", "Tavasz", "Nyár", "Ősz"]


@st.cache_data(ttl=3600, show_spinner=False)
def adatok_betoltese(varos):
    napi_adatok = idojaras_lekeres(
        varos_nev=varos,
        kezdo_datum=f"{KEZDO_EV}-01-01",
        veg_datum=f"{ZARO_EV}-12-31",
    )

    if napi_adatok is None:
        return None

    eves = eves_atlagok(
        varos=varos, indu_ev=KEZDO_EV, veg_ev=ZARO_EV
    ).sort_values("Év")

    evszakos = evszakos_osszesites(napi_adatok)
    evszakos = evszakos.loc[evszakos["Év"] < ZARO_EV]

    return eves, evszakos_osszehasonlitas(evszakos)


@st.cache_data(show_spinner=False)
def elorejelzes(idosor, oszlop=HOMERSEKLET):
    from ltsm_elorejelzes import elorejelzes_szamitas

    return elorejelzes_szamitas(idosor, oszlop=oszlop)


st.set_page_config(page_title="Időjárási adatok", page_icon="🌦️", layout="wide")

st.markdown(
    """
    <style>
    .stApp {
        background-image: linear-gradient(
            135deg, rgba(14, 165, 233, 0.13), transparent 55%
        );
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🌦️ Időjárási adatok")

with st.form("varos_kereses"):
    beirt_varos = st.text_input("Város neve")
    inditas = st.form_submit_button("Adatok megjelenítése", type="primary")

if inditas:
    varos = beirt_varos.strip()

    if not varos:
        st.warning("Adj meg egy városnevet.")
        st.stop()

    st.session_state["varos"] = varos
    st.session_state["becsles_inditva"] = False

varos = st.session_state.get("varos")
if not varos:
    st.stop()

try:
    with st.spinner("Időjárási adatok betöltése…"):
        eredmeny = adatok_betoltese(varos)
except GeocoderServiceError:
    st.error("A városkereső szolgáltatás most nem válaszol. Próbáld újra.")
    st.stop()

if eredmeny is None:
    st.error(f"A megadott város nem található: {varos}")
    st.stop()

eves, osszehasonlitas = eredmeny
st.header(varos)
st.caption(f"Éves adatok · {eves['Év'].min()}–{eves['Év'].max()}")

eves_ful, evszakos_ful, becsles_ful = st.tabs(
    ["Éves adatok", "Évszakos változások", "Előrejelzés"]
)

with eves_ful:
    mutatok = {
        "Hőmérséklet": (HOMERSEKLET, "#F97316"),
        "Csapadék": ("Éves csapadék (mm)", "#0EA5E9"),
        "Szél": ("Éves max. szélsebesség (km/h)", "#10B981"),
    }
    valasztott = st.radio("Mutató", list(mutatok), horizontal=True)
    oszlop, szin = mutatok[valasztott]

    abra = px.line(
        eves, x="Év", y=oszlop, color_discrete_sequence=[szin]
    )
    abra.update_traces(line_width=3, hovertemplate="%{x}: %{y:.2f}<extra></extra>")
    st.plotly_chart(abra, width="stretch")

    with st.expander("Éves táblázat megnyitása"):
        st.dataframe(eves, hide_index=True, width="stretch")

with evszakos_ful:
    if osszehasonlitas.empty:
        st.info("Az összehasonlításhoz legalább két év adata szükséges.")
    else:
        idoszakok = osszehasonlitas.columns.difference(
            ["Évszak", "Mutató", "Változás"], sort=False
        ).tolist()
        mutato = st.selectbox("Összehasonlítandó mutató", osszehasonlitas["Mutató"].unique())
        kivalasztott = osszehasonlitas.loc[osszehasonlitas["Mutató"] == mutato]

        diagram_adatok = kivalasztott.melt(
            id_vars="Évszak",
            value_vars=idoszakok,
            var_name="Időszak",
            value_name=mutato,
        )
        abra = px.bar(
            diagram_adatok,
            x="Évszak",
            y=mutato,
            color="Időszak",
            barmode="group",
            category_orders={"Évszak": EVSZAKOK, "Időszak": idoszakok},
            color_discrete_sequence=["#0EA5E9", "#F97316"],
        )
        st.plotly_chart(abra, width="stretch")

        st.dataframe(
            kivalasztott[["Évszak", *idoszakok, "Változás"]],
            hide_index=True,
            width="stretch",
        )
        st.caption("A változás a későbbi és a korábbi időszak átlaga közötti különbség.")

with becsles_ful:
    st.write("A modell az utolsó öt év adatai alapján becsüli a következő évet.")

    becsles_mutatok = {
        "Hőmérséklet": (HOMERSEKLET, "°C"),
        "Csapadék": ("Éves csapadék (mm)", "mm"),
        "Szél": ("Éves max. szélsebesség (km/h)", "km/h"),
    }
    valasztott_mutato = st.radio(
        "Mutató", list(becsles_mutatok), horizontal=True, key="becsles_mutato"
    )

    if st.button("Előrejelzés kiszámítása", type="primary"):
        st.session_state["becsles_inditva"] = True

    if st.session_state.get("becsles_inditva"):
        oszlop_nev, egyseg = becsles_mutatok[valasztott_mutato]
        idosor = eves[["Év", oszlop_nev]].dropna()

        try:
            with st.spinner("A modell betanítása és a becslés kiszámítása…"):
                becsles = elorejelzes(idosor, oszlop=oszlop_nev)
        except ValueError as hiba:
            st.warning(str(hiba))
        else:
            ev = becsles["ev"]
            becsult_ertek = becsles["lstm_becsles"]
            utolso = idosor.iloc[-1]
            st.metric(
                f"{ev} · Becsült érték ({valasztott_mutato.lower()})",
                f"{becsult_ertek:.2f} {egyseg}",
            )

            abra = go.Figure()
            abra.add_scatter(
                x=idosor["Év"],
                y=idosor[oszlop_nev],
                mode="lines",
                name="Archív éves adat",
                line=dict(color="#0EA5E9", width=3),
            )
            abra.add_scatter(
                x=[int(utolso["Év"]), ev],
                y=[float(utolso[oszlop_nev]), becsult_ertek],
                mode="lines+markers",
                name="Modellbecslés",
                line=dict(color="#F97316", dash="dash", width=3),
            )
            abra.update_layout(xaxis_title="Év", yaxis_title=oszlop_nev)
            st.plotly_chart(abra, width="stretch")

            st.subheader("Modellek összehasonlítása (teszthalmaz)")
            st.caption(f"Tesztidőszak (utolsó 20%): {becsles['teszt_idoszak']}")
            st.table([
                {
                    "Modell": "LSTM (neurális háló)",
                    "MAE": f"{becsles['lstm_mae']:.2f} {egyseg}",
                    "RMSE": f"{becsles['lstm_rmse']:.2f} {egyseg}",
                    f"{ev} becslés": f"{becsles['lstm_becsles']:.2f} {egyseg}",
                },
                {
                    "Modell": "Lineáris regresszió (baseline)",
                    "MAE": f"{becsles['lin_mae']:.2f} {egyseg}",
                    "RMSE": f"{becsles['lin_rmse']:.2f} {egyseg}",
                    f"{ev} becslés": f"{becsles['lin_becsles']:.2f} {egyseg}",
                },
            ])