import json
import os
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import streamlit as st
import yfinance as yf

st.set_page_config(
    page_title="Mon Radar Bourse & Warrants", page_icon="logo.png", layout="centered"
)
st.markdown(
    '<link rel="apple-touch-icon" href="https://raw.githubusercontent' + '.com/Lorcla/assistant-bourse/principal/logo.png"><link rel="icon" href="https://raw.githubusercontent' + '.com/Lorcla/assistant-bourse/principal/logo.png">',
    unsafe_allow_html=True,
)

def verifier_mdp():
    if st.session_state.get("auth_ok"):
        return True
    if "APP_PASSWORD" not in st.secrets:
        st.error("⚠️ Mot de passe non configuré dans les Secrets Streamlit.")
        return False
    st.title("🔒 Accès privé")
    saisi = st.text_input("Mot de passe", type="password")
    if st.button("Déverrouiller", type="primary", use_container_width=True):
        if saisi == st.secrets["APP_PASSWORD"]:
            st.session_state["auth_ok"] = True
            st.rerun()
        else:
            st.error("Mot de passe incorrect.")
    return False


if not verifier_mdp():
    st.stop()
    
FICHIER_PORTEFEUILLE = "portefeuille_warrants.json"

LISTES_ACTIONS = {
    "BEL 20 (Belgique)": {
        "ABI.BR": "AB InBev",
        "ACKB.BR": "Ackermans & van Haaren",
        "AED.BR": "Aedifica",
        "AGS.BR": "Ageas",
        "ARGX.BR": "argenx",
        "AZE.BR": "Azelis",
        "COFB.BR": "Cofinimmo",
        "ELIA.BR": "Elia Group",
        "GBLB.BR": "GBL",
        "KBC.BR": "KBC Groupe",
        "LOTB.BR": "Lotus Bakeries",
        "MELE.BR": "Melexis",
        "MONT.BR": "Montea",
        "SOLB.BR": "Solvay",
        "SYENS.BR": "Syensqo",
        "UCB.BR": "UCB",
        "UMI.BR": "Umicore",
        "WDP.BR": "WDP",
    },
    "Euro Stoxx / CAC 40 (Sélection)": {
        "MC.PA": "LVMH",
        "OR.PA": "L'Oreal",
        "TTE.PA": "TotalEnergies",
        "SAN.PA": "Sanofi",
        "AIR.PA": "Airbus",
        "SU.PA": "Schneider Electric",
        "AI.PA": "Air Liquide",
        "BNP.PA": "BNP Paribas",
        "ASML.AS": "ASML",
        "SAP.DE": "SAP",
        "SIE.DE": "Siemens",
        "ALV.DE": "Allianz",
    },
    "USA (Tech & Leaders)": {
        "NVDA": "NVIDIA",
        "AAPL": "Apple",
        "MSFT": "Microsoft",
        "AMZN": "Amazon",
        "GOOGL": "Alphabet",
        "META": "Meta Platforms",
        "TSLA": "Tesla",
        "AMD": "AMD",
        "NFLX": "Netflix",
        "JPM": "JPMorgan Chase",
        "V": "Visa",
        "KO": "Coca-Cola",
    },
}


def charger():
    if os.path.exists(FICHIER_PORTEFEUILLE):
        try:
            with open(FICHIER_PORTEFEUILLE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def sauver(donnees):
    with open(FICHIER_PORTEFEUILLE, "w", encoding="utf-8") as f:
        json.dump(donnees, f, ensure_ascii=False, indent=2)


def lien_warrant(nom_action):
    q = urllib.parse.quote(f"warrant call {nom_action} euronext")
    return "https://www.google" + f".com/search?q={q}"

def lien_saxo():
    return "https://www.saxoinvestor" + ".be/login/fr-be"
def lien_msn(nom_action):
    q = urllib.parse.quote(f"{nom_action} cours action msn finance")
    return "https://www.google" + f".com/search?q={q}&btnI=I"

def info_hors_bourse(tk_obj, prix_cloture):
    try:
        inf = tk_obj.info
        etat = inf.get("marketState", "")
        if etat == "PRE" and inf.get("preMarketPrice"):
            p_hb = float(inf["preMarketPrice"])
            v_hb = (p_hb - prix_cloture) / prix_cloture * 100
            return f"🌅 Pre-Market : `{p_hb:.2f}` (`{v_hb:+.2f}%`)"
        elif etat in ("POST", "POSTPOST", "CLOSED") and inf.get("postMarketPrice"):
            p_hb = float(inf["postMarketPrice"])
            v_hb = (p_hb - prix_cloture) / prix_cloture * 100
            return f"🌙 Hors-Bourse : `{p_hb:.2f}` (`{v_hb:+.2f}%`)"
    except Exception:
        pass
    return ""


def analyser_actu(nom):
    try:
        q = urllib.parse.quote(f"{nom} bourse action")
        url = (
            "https://news.google" + f".com/rss/search?q={q}&hl=fr&gl=BE&ceid=BE:fr"
        )
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=4) as r:


            xml_data = r.read()
        root = ET.fromstring(xml_data)
        items = root.findall(".//item")[:4]
        if not items:
            return "☁️ Actu calme", "neutre", ""

        negatifs = [
            "chute",
            "baisse",
            "plonge",
            "crise",
            "procès",
            "amende",
            "taxe",
            "guerre",
            "conflit",
            "sanction",
            "avertissement",
            "déçoit",
            "perte",
            "recul",
            "enquête",
            "rappel",
            "faillite",
            "démission",
            "droits de douane",
        ]
        positifs = [
            "hausse",
            "bondit",
            "record",
            "contrat",
            "bénéfice",
            "dividende",
            "rachat",
            "approbation",
            "succès",
            "croissance",
            "relève",
            "partenariat",
        ]

        score = 0
        titre_marquant = items[0].find("title").text
        for item in items:
            t = item.find("title").text.lower()
            for mot in negatifs:
                if mot in t:
                    score -= 1
                    titre_marquant = item.find("title").text
            for mot in positifs:
                if mot in t:
                    score += 1
                    if score > 0:
                        titre_marquant = item.find("title").text

        if score < 0:
            return "⛈️ Risque actu / politique", "negatif", titre_marquant
        elif score > 0:
            return "☀️ Actu porteuse", "positif", titre_marquant
        return "☁️ Actu neutre", "neutre", titre_marquant
    except Exception:
        return "☁️ Actu indisponible", "neutre", ""

st.markdown('<div id="haut"></div>', unsafe_allow_html=True)
st.title("📈 Mon Radar Bourse & Warrants")

tab1, tab2 = st.tabs(["🔍 Scanner le marché", "💼 Mes Warrants"])

# ==================== ONGLET 1 : SCANNER ====================
with tab1:
    choix = st.selectbox("Choisissez un marché :", list(LISTES_ACTIONS.keys()))
    if st.button(
        "🚀 Lancer l'analyse complète",
        type="primary",
        use_container_width=True,
    ):
        actions = LISTES_ACTIONS[choix]
        achats, hausses, chutes = [], [], []
        barre = st.progress(0)

        for i, (tk, nom) in enumerate(actions.items()):
            barre.progress((i + 1) / len(actions))
            try:
                t_obj = yf.Ticker(tk)
                hist = t_obj.history(period="4mo")
                if len(hist) < 55:
                    continue
                close = hist["Close"]
                prix = float(close.iloc[-1])
                var_5j = float((prix - close.iloc[-6]) / close.iloc[-6] * 100)
                mm20 = close.rolling(20).mean()
                mm50 = close.rolling(50).mean()

                mm20_a, mm50_a = float(mm20.iloc[-1]), float(mm50.iloc[-1])
                st_actu, tp_actu, ti_actu = analyser_actu(nom)
                txt_hb = info_hors_bourse(t_obj, prix)

                croisement_recent = (
                    mm20.iloc[-2] <= mm50.iloc[-2] and mm20_a > mm50_a
                ) or (mm20.iloc[-4] <= mm50.iloc[-4] and mm20_a > mm50_a)

                if croisement_recent and tp_actu != "negatif":
                    force_achat = ((mm20_a - mm50_a) / mm50_a * 100) + var_5j
                    achats.append(
                        (tk, nom, prix, st_actu, tp_actu, ti_actu, force_achat, txt_hb)
                    )
                elif croisement_recent and tp_actu == "negatif":
                    chutes.append(
                        (tk, nom, prix, var_5j, "🚫 Achat bloqué (Actu négative)", ti_actu)
                    )

                elif mm20_a > mm50_a:
                    ecart = (mm20_a - mm50_a) / mm50_a * 100
                    hausses.append(
                        (tk, nom, prix, ecart, st_actu, tp_actu, ti_actu, txt_hb)
                    )

                if var_5j <= -3.0 or tp_actu == "negatif":
                    chutes.append((tk, nom, prix, var_5j, st_actu, ti_actu))
            except Exception:
                continue

        barre.empty()

        ordre_actu = {"positif": 3, "neutre": 2, "negatif": 1}
        achats.sort(
            key=lambda x: (ordre_actu.get(x[4], 0), x[6]), reverse=True
        )
        hausses.sort(
            key=lambda x: (ordre_actu.get(x[5], 0), x[3]), reverse=True
        )
        chutes.sort(key=lambda x: x[3])

        st.subheader("🎯 Prêtes à acheter (Meilleurs choix en premier)")
        if not achats:
            st.info("Aucun croisement haussier sur les 3 derniers jours.")
        for idx_a, (tk_sym, nom, p, st_a, tp_a, ti_a, f_a, txt_hb) in enumerate(
            achats, 1
        ):
            with st.container(border=True):
                badge = (
                    "🏆 Meilleur choix — "
                    if idx_a == 1 and tp_a != "negatif"
                    else ""
                )
                st.markdown(
                    f"**#{idx_a} — {badge}{nom} ({tk_sym})** — Clôture : `{p:.2f}` (Élan : `+{f_a:.1f}%`)"
                )
                if txt_hb:
                    st.markdown(txt_hb)
                if "." not in tk_sym:
                    st.markdown(f"[📊 Vérifier le cours de nuit sur MSN]({lien_msn(nom)})")
    
                if tp_a == "negatif":
                    st.error(f"{st_a} : {ti_a}")
                elif tp_a == "positif":
                    st.success(f"{st_a} : {ti_a}")
                else:
                    st.info(st_a)
                strike_sugg = round(p * 1.05, 1)
                st.caption(
                    f"💡 Idée Warrant Call : Strike autour de `{strike_sugg}` | Échéance 3 à 6 mois"
                )
                b1, b2 = st.columns(2)
                b1.link_button(
                    "🔎 Trouver le Warrant",
                    lien_warrant(nom),
                    use_container_width=True,
                )
                b2.link_button(
                    "🏦 Ouvrir Saxo",
                    lien_saxo(),
                    use_container_width=True,
                )


        if not hausses:
            st.info("Aucune action en tendance haussière actuellement.")
        for idx_h, (tk_sym, nom, p, ec, st_a, tp_a, ti_a, txt_hb) in enumerate(
            hausses, 1
        ):
            with st.expander(
                f"#{idx_h} — {nom} ({tk_sym}) | {p:.2f} (+{ec:.1f}%) — {st_a}"
            ):
                if ti_a:
                    st.caption(ti_a)
                    if txt_hb:
                    st.markdown(txt_hb)
                if "." not in tk_sym:
                    st.markdown(f"[📊 Vérifier le cours de nuit sur MSN]({lien_msn(nom)})")

                st.link_button(
                    f"Chercher Warrants {nom}",
                    lien_warrant(nom),
                    use_container_width=True,
                )

        st.subheader("⛈️ Chutes & Alertes Actualité")
        if not chutes:
            st.success("Aucune chute marquée ni alerte actu négative.")
        for idx_c, (tk_sym, nom, p, v5, st_a, ti_a) in enumerate(chutes, 1):
            st.warning(
                f"**#{idx_c} — {nom} ({tk_sym})** : `{v5:+.1f}%` (5j) | {st_a} — {ti_a}"
            )

        st.markdown(
            '<a href="#haut" target="_self" style="display:block; text-align:center; padding:10px; background-color:#f0f2f6; color:#31333F; border-radius:8px; text-decoration:none; font-weight:bold; margin-top:15px;">⬆️ Retour en haut</a>',
            unsafe_allow_html=True,
        )

# ==================== ONGLET 2 : PORTEFEUILLE ====================
with tab2:
    ptf = charger()
    with st.expander("➕ Ajouter un Warrant", expanded=(len(ptf) == 0)):
        with st.form("ajout"):
            nom_w = st.text_input(
                "Nom (ex: Warrant Call LVMH)", placeholder="Warrant Call..."
            )
            tk_sj = st.text_input(
                "Code action (ex: MC.PA, NVDA, ABI.BR)", placeholder="MC.PA"
            )
            isin = st.text_input(
                "Code ISIN du Warrant", placeholder="DE000..."
            )
            c1, c2 = st.columns(2)
            strike = c1.number_input("Strike", min_value=0.0, step=1.0)
            qte = c2.number_input("Quantité", min_value=1, step=1, value=100)
            c3, c4 = st.columns(2)
            pa = c3.number_input("Prix d'achat (€)", min_value=0.0, step=0.05)
            pc = c4.number_input(
                "Cours actuel (€)", min_value=0.0, step=0.05
            )
            if st.form_submit_button(
                "Enregistrer", type="primary", use_container_width=True
            ):
                if nom_w and tk_sj:
                    ptf.append({
                        "nom": nom_w,
                        "ticker": tk_sj.upper().strip(),
                        "isin": isin.upper().strip(),
                        "strike": strike,
                        "qte": qte,
                        "pa": pa,
                        "pc": pc,
                    })
                    sauver(ptf)
                    st.rerun()

    if not ptf:
        st.info("Votre portefeuille est vide.")
    else:
        for idx, w in enumerate(ptf):
            with st.container(border=True):
                st.markdown(f"### {w['nom']}")
                if w.get("isin"):
                    st.caption(f"ISIN : `{w['isin']}`")
                try:
                    hist = yf.Ticker(w["ticker"]).history(period="4mo")
                    close = hist["Close"]
                    px = float(close.iloc[-1])
                    m20 = float(close.rolling(20).mean().iloc[-1])
                    m50 = float(close.rolling(50).mean().iloc[-1])
                    dist = (px - w["strike"]) / w["strike"] * 100

                    st.write(
                        f"**Action ({w['ticker']}) :** `{px:.2f}` (Strike `{w['strike']}` | Écart `{dist:+.1f}%`)"
                    )

                    nouveau_pc = st.number_input(
                        "Mettre à jour cours Warrant (€)",
                        value=float(w["pc"]),
                        step=0.05,
                        key=f"c_{idx}",
                    )
                    if nouveau_pc != w["pc"]:
                        ptf[idx]["pc"] = nouveau_pc
                        sauver(ptf)
                        st.rerun()

                    gain = (nouveau_pc - w["pa"]) * w["qte"]
                    pct = (
                        ((nouveau_pc - w["pa"]) / w["pa"] * 100)
                        if w["pa"] > 0
                        else 0
                    )
                    st.write(f"**Gain/Perte :** `{gain:+.2f} €` (`{pct:+.1f}%`)")

                    if px < m50:
                        st.error(
                            "🔴 ALERTE VENTE : L'action passe sous sa MM50 !"
                        )
                    elif m20 < m50:
                        st.warning(
                            "🟠 VIGILANCE : La tendance court terme faiblit."
                        )
                    elif pct >= 30:
                        st.success(
                            "🟢 PRISE DE PROFIT : +30% atteints, sécurisez vos gains !"
                        )
                    else:
                        st.success("🟢 CONSERVER : Tendance haussière intacte.")

                    if w.get("isin"):
                        q_isin = urllib.parse.quote(w["isin"])
                        st.link_button(
                            "Voir cours en direct",
                            f"https://google.com{q_isin}",
                            use_container_width=True,
                        )
                    if st.button("🗑️ Supprimer", key=f"del_{idx}"):
                        ptf.pop(idx)
                        sauver(ptf)
                        st.rerun()
                except Exception:
                    st.error(f"Impossible de lire le code {w['ticker']}.")
