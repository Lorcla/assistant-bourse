import json
import os
import urllib.parse
import streamlit as st
import yfinance as yf

st.set_page_config(page_title="Assistant Bourse", page_icon="📈")
if "connecte" not in st.session_state:
    st.session_state.connecte = False

if not st.session_state.connecte:
    st.title("🔒 Accès Privé")
    mdp = st.text_input("Entrez votre mot de passe :", type="password")
    if st.button("Déverrouiller", type="primary", use_container_width=True):
        if mdp == st.secrets.get("MOT_DE_PASSE", "1234"):
            st.session_state.connecte = True
            st.rerun()
        else:
            st.error("Mot de passe incorrect")
    st.stop()
FICHIER = "mon_portefeuille.json"
STOP_LOSS = -5.0
GAIN_CIBLE = 15.0

MARCHES = {
    "BEL 20": {
        "ABI.BR": "AB InBev",
        "ACKB.BR": "Ackermans",
        "AED.BR": "Aedifica",
        "AGS.BR": "Ageas",
        "ARGX.BR": "Argenx",
        "COFB.BR": "Cofinimmo",
        "COLR.BR": "Colruyt",
        "DIE.BR": "D'Ieteren",
        "ELI.BR": "Elia",
        "GBLB.BR": "GBL",
        "KBC.BR": "KBC",
        "LOTB.BR": "Lotus",
        "MELE.BR": "Melexis",
        "PROX.BR": "Proximus",
        "SOF.BR": "Sofina",
        "SOLB.BR": "Solvay",
        "SYENS.BR": "Syensqo",
        "UCB.BR": "UCB",
        "UMI.BR": "Umicore",
        "WDP.BR": "WDP",
    },
    "France CAC 40": {
        "MC.PA": "LVMH",
        "OR.PA": "L'Oreal",
        "RMS.PA": "Hermes",
        "TTE.PA": "TotalEnergies",
        "SAN.PA": "Sanofi",
        "AIR.PA": "Airbus",
        "SU.PA": "Schneider",
        "AI.PA": "Air Liquide",
        "BNP.PA": "BNP Paribas",
        "DG.PA": "Vinci",
    },
    "USA Tech": {
        "AAPL": "Apple",
        "MSFT": "Microsoft",
        "NVDA": "Nvidia",
        "AMZN": "Amazon",
        "GOOGL": "Alphabet",
        "META": "Meta",
        "TSLA": "Tesla",
        "JPM": "JPMorgan",
        "V": "Visa",
    },
}

NEG = [
    "tariff",
    "ban",
    "sanction",
    "restriction",
    "probe",
    "lawsuit",
    "fine",
    "antitrust",
    "geopolitical",
    "war",
    "drop",
    "plunge",
    "fall",
    "slump",
    "cut",
    "downgrade",
    "warning",
    "risk",
    "crisis",
    "miss",
    "fear",
    "china",
]
POS = [
    "surge",
    "jump",
    "soar",
    "rally",
    "beat",
    "record",
    "growth",
    "profit",
    "upgrade",
    "buy",
    "deal",
    "partnership",
    "approval",
    "boost",
    "strong",
    "gain",
    "outperform",
]

def lien_warrant(nom_action):
    requete = urllib.parse.quote(
        f"warrant call {nom_action} bnp paribas belgique"
    )
    return "https://google.com" + "/search?q=" + requete

def lien_euronext(code_isin):
    requete = urllib.parse.quote(f"{code_isin} euronext warrant")
    return "https://google.com" + "/search?q=" + requete

def actu(obj):
    try:
        news = obj.news
        if not news:
            return "⚪ Actu : Aucune", "neutre", ""
        score, titre_cle = 0, ""
        for a in news[:8]:
            t = a.get("content", a).get("title", "")
            if not t:
                continue
            if not titre_cle:
                titre_cle = t
            tm = t.lower()
            score -= sum(1 for m in NEG if m in tm)
            score += sum(1 for m in POS if m in tm)
        if score <= -2:
            return f"⛈️ Alerte Actu ({score})", "negatif", titre_cle
        if score >= 2:
            return f"☀️ Actu Porteuse (+{score})", "positif", titre_cle
        return f"⛅ Actu Neutre ({score})", "neutre", titre_cle
    except Exception:
        return "⚪ Actu indisponible", "neutre", ""

def charger():
    if os.path.exists(FICHIER):
        try:
            with open(FICHIER, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def sauver(data):
    with open(FICHIER, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

if "resultats_chasse" not in st.session_state:
    st.session_state.resultats_chasse = None

st.title("📈 Assistant Bourse")
tab1, tab2 = st.tabs(["🎯 Chasseur d'Actions", "📊 Mon Portefeuille"])

with tab1:
    if st.session_state.resultats_chasse is None:
        choix = st.selectbox("Marché :", list(MARCHES.keys()))
        if st.button(
            "🔍 Lancer la chasse", type="primary", use_container_width=True
        ):
            achats = []
            hausses = []
            chutes = []
            bar = st.progress(0)
            items = list(MARCHES[choix].items())
            for i, (tk_sym, nom) in enumerate(items):
                bar.progress((i + 1) / len(items))
                try:
                    obj = yf.Ticker(tk_sym)
                    df = obj.history(period="6mo", interval="1d")
                    if len(df) < 51:
                        continue
                    df["M20"] = df["Close"].rolling(20).mean()
                    df["M50"] = df["Close"].rolling(50).mean()
                    p, m20, m50 = (
                        df.iloc[-1]["Close"],
                        df.iloc[-1]["M20"],
                        df.iloc[-1]["M50"],
                    )
                    m20h, m50h = df.iloc[-2]["M20"], df.iloc[-2]["M50"]
                    if m20h <= m50h and m20 > m50:
                        achats.append((tk_sym, nom, p, *actu(obj)))
                    elif m20 > m50:
                        hausses.append((
                            tk_sym,
                            nom,
                            p,
                            ((m20 - m50) / m50) * 100,
                            *actu(obj),
                        ))
                    else:
                        v5 = (
                            (p - df.iloc[-5]["Close"]) / df.iloc[-5]["Close"]
                        ) * 100
                        if v5 <= -5.0:
                            st_a, tp_a, ti_a = actu(obj)
                            if tp_a == "negatif":
                                chutes.append((tk_sym, nom, p, v5, ti_a))
                except Exception:
                    continue
            bar.empty()
            st.session_state.resultats_chasse = {
                "marche": choix,
                "achats": achats,
                "hausses": hausses,
                "chutes": chutes,
            }
            st.rerun()
    else:
        res = st.session_state.resultats_chasse
        if st.button(
            "⬅️ Retour au choix du marché",
            key="retour_haut",
            use_container_width=True,
        ):
            st.session_state.resultats_chasse = None
            st.rerun()

        st.caption(f"Résultats pour : **{res['marche']}**")

        st.subheader("🎯 Prêtes à acheter")
        if not res["achats"]:
            st.write("Aucun croisement aujourd'hui.")
        for tk_sym, nom, p, st_a, tp_a, ti_a in res["achats"]:
            with st.container(border=True):
                st.markdown(f"**★ {nom} ({tk_sym})** — Prix : `{p:.2f}`")
                if tp_a == "negatif":
                    st.error(f"{st_a} : {ti_a}")
                elif tp_a == "positif":
                    st.success(f"{st_a} : {ti_a}")
                else:
                    st.info(st_a)
                st.link_button(
                    f"Chercher Warrants {nom}",
                    lien_warrant(nom),
                    use_container_width=True,
                )
                st.code(nom, language=None)
                st.link_button(
                    "Ouvrir SaxoInvestor",
                    "https://saxoinvestor.be",
                    use_container_width=True,
                )

        st.subheader("📈 En tendance haussière")
        for tk_sym, nom, p, ec, st_a, tp_a, ti_a in res["hausses"]:
            with st.expander(f"{nom} ({tk_sym}) | {p:.2f} (+{ec:.1f}%)"):
                st.write(st_a)
                if ti_a:
                    st.caption(ti_a)
                st.link_button(
                    f"Chercher Warrants {nom}",
                    lien_warrant(nom),
                    use_container_width=True,
                )
                st.code(nom, language=None)
                st.link_button(
                    "Ouvrir SaxoInvestor",
                    "https://saxoinvestor.be",
                    use_container_width=True,
                )

        if res["chutes"]:
            st.subheader("⛈️ Chutes récentes liées à l'actualité")
            for tk_sym, nom, p, v5, ti_a in res["chutes"]:
                st.warning(f"**{nom} ({tk_sym})** : {v5:.1f}% (5j) — {ti_a}")

        if st.button(
            "⬅️ Retour au choix du marché",
            key="retour_bas",
            use_container_width=True,
        ):
            st.session_state.resultats_chasse = None
            st.rerun()

with tab2:
    st.caption("Stratégie : 1 ligne (250-300 €) | Stop-Loss : -5% | Cible : +15%")
    ptf = charger()
    with st.expander("➕ Ajouter une position", expanded=len(ptf) == 0):
        with st.form("ajout", clear_on_submit=True):
            t_in = st.text_input("Symbole action (ex: NVDA)").strip().upper()
            p_in = st.number_input(
                "Prix action à l'achat", min_value=0.01, format="%.2f"
            )
            i_in = (
                st.text_input("Code ISIN Warrant (ex: DE000FA16KQ5)")
                .strip()
                .upper()
            )
            if (
                st.form_submit_button("Enregistrer", use_container_width=True)
                and t_in
                and p_in > 0
            ):
                ptf.append({
                    "ticker": t_in,
                    "prix_achat": p_in,
                    "isin": i_in if i_in else "Non renseigné",
                })
                sauver(ptf)
                st.rerun()

    if not ptf:
        st.info("Aucune position enregistrée.")
    else:
        if st.button("🔄 Actualiser", use_container_width=True):
            st.rerun()
        for idx, pos in enumerate(ptf):
            tk_sym, pa, isin = (
                pos["ticker"],
                pos["prix_achat"],
                pos.get("isin", "Non renseigné"),
            )
            try:
                df = yf.Ticker(tk_sym).history(period="6mo", interval="1d")
                df["M20"] = df["Close"].rolling(20).mean()
                df["M50"] = df["Close"].rolling(50).mean()
                p = df.iloc[-1]["Close"]
                m20 = df.iloc[-1]["M20"]
                m50 = df.iloc[-1]["M50"]
                m20h = df.iloc[-2]["M20"]
                m50h = df.iloc[-2]["M50"]
                perf = ((p - pa) / pa) * 100
                p_stop = pa * (1 + STOP_LOSS / 100)
                alertes = []
                if m20h >= m50h and m20 < m50:
                    alertes.append("Croisement baissier")
                elif m20 < m50:
                    alertes.append("Tendance baissière")
                if perf <= STOP_LOSS:
                    alertes.append(f"STOP-LOSS -5% ({perf:.1f}%)")
                if perf >= GAIN_CIBLE:
                    alertes.append(f"OBJECTIF +15% (+{perf:.1f}%)")

                with st.container(border=True):
                    c1, c2 = st.columns(2)
                    c1.metric(f"Action {tk_sym}", f"{p:.2f}", f"{perf:+.2f}%")
                    c2.metric("Stop-Loss (-5%)", f"{p_stop:.2f}")
                    st.write(f"**ISIN Warrant :** `{isin}`")
                    if alertes:
                        st.error(f"🚨 **VENDRE :** {' + '.join(alertes)}")
                    else:
                        st.success("✅ **CONSERVER**")
                    if isin != "Non renseigné":
                        st.link_button("Voir cours Warrant (Euronext)", lien_euronext(isin), use_container_width=True)
                        st.code(isin, language=None)
                        st.link_button("Vendre sur SaxoInvestor", "https://saxoinvestor.be", use_container_width=True)
                    if st.button(f"🗑️ Supprimer {tk_sym}", key=f"d_{idx}", use_container_width=True):
                        ptf.pop(idx)
                        sauver(ptf)
                        st.rerun()
            except Exception as e:
                st.error(f"Erreur : {e}")
