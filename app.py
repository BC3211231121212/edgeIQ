
import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import poisson

st.set_page_config(
    page_title="EdgeIQ Analytics",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ EDGEIQ")
st.caption("Football Intelligence & Statistical Analytics")

st.sidebar.title("Navigation")
page = st.sidebar.radio(
    "Navigation",
    ["Dashboard", "Team Rankings", "Match Analysis", "Upcoming Fixtures"]
)

st.sidebar.divider()
st.sidebar.write("Upload historical match data")

uploaded = st.sidebar.file_uploader(
    "Choose a football CSV file",
    type=["csv"]
)

if uploaded is None:
    st.info("Upload a historical football CSV to begin.")
    st.stop()

df = pd.read_csv(uploaded)

required = ["HomeTeam", "AwayTeam", "FTHG", "FTAG", "FTR"]

if not all(col in df.columns for col in required):
    st.error("This CSV does not contain the required match columns.")
    st.write("Available columns:", df.columns.tolist())
    st.stop()

df = df.dropna(subset=required).copy()

for col in ["FTHG", "FTAG"]:
    df[col] = pd.to_numeric(df[col], errors="coerce")

df = df.dropna(subset=["FTHG", "FTAG"])

home_avg = df["FTHG"].mean()
away_avg = df["FTAG"].mean()

home_stats = df.groupby("HomeTeam").agg(
    Home_Scored=("FTHG", "mean"),
    Home_Conceded=("FTAG", "mean")
)

away_stats = df.groupby("AwayTeam").agg(
    Away_Scored=("FTAG", "mean"),
    Away_Conceded=("FTHG", "mean")
)

teams = sorted(
    set(home_stats.index).intersection(away_stats.index)
)

team_stats = home_stats.join(away_stats).loc[teams]

def calculate_prediction(home, away):

    h = team_stats.loc[home]
    a = team_stats.loc[away]

    home_attack = h["Home_Scored"] / home_avg
    away_defence = a["Away_Conceded"] / home_avg

    away_attack = a["Away_Scored"] / away_avg
    home_defence = h["Home_Conceded"] / away_avg

    expected_home = home_avg * home_attack * away_defence
    expected_away = away_avg * away_attack * home_defence

    probabilities = [0, 0, 0]
    total = 0

    for hg in range(11):
        for ag in range(11):

            p = (
                poisson.pmf(hg, expected_home) *
                poisson.pmf(ag, expected_away)
            )

            total += p

            if hg > ag:
                probabilities[0] += p
            elif hg == ag:
                probabilities[1] += p
            else:
                probabilities[2] += p

    probabilities = np.array(probabilities) / total

    return expected_home, expected_away, probabilities


if page == "Dashboard":

    st.header("Overview")

    c1, c2, c3 = st.columns(3)

    c1.metric("Matches analysed", len(df))
    c2.metric("Teams analysed", len(teams))
    c3.metric("Average home goals", round(home_avg, 2))

    st.subheader("League scoring statistics")

    chart_data = pd.DataFrame({
        "Location": ["Home", "Away"],
        "Average goals": [home_avg, away_avg]
    })

    st.bar_chart(
        chart_data.set_index("Location")
    )

    st.subheader("Latest available matches")
    st.dataframe(
        df.tail(10),
        use_container_width=True
    )


elif page == "Team Rankings":

    st.header("Team Performance Rankings")

    ranking = team_stats.copy()

    ranking["Attack"] = (
        ranking["Home_Scored"] +
        ranking["Away_Scored"]
    ) / 2

    ranking["Defence"] = (
        ranking["Home_Conceded"] +
        ranking["Away_Conceded"]
    ) / 2

    ranking["Performance Score"] = (
        ranking["Attack"] * 0.5 +
        (3 - ranking["Defence"]) * 0.5
    )

    ranking = ranking.sort_values(
        "Performance Score",
        ascending=False
    )

    st.dataframe(
        ranking.round(2),
        use_container_width=True
    )

    st.subheader("Attacking performance")

    st.bar_chart(ranking["Attack"])


elif page == "Match Analysis":

    st.header("Match Probability Analysis")

    col1, col2 = st.columns(2)

    with col1:
        home = st.selectbox("Home team", teams)

    with col2:
        away_options = [t for t in teams if t != home]
        away = st.selectbox("Away team", away_options)

    if st.button("Analyse Match", type="primary"):

        eh, ea, probs = calculate_prediction(home, away)

        c1, c2 = st.columns(2)

        c1.metric(home + " expected goals", round(eh, 2))
        c2.metric(away + " expected goals", round(ea, 2))

        st.subheader("Estimated outcome probabilities")

        probability_data = pd.DataFrame({
            "Outcome": [
                home + " win",
                "Draw",
                away + " win"
            ],
            "Probability (%)": probs * 100
        })

        st.bar_chart(
            probability_data.set_index("Outcome")
        )

        st.dataframe(
            probability_data.round(2),
            use_container_width=True
        )

elif page == "Upcoming Fixtures":
 st.header("Upcoming Premier League Fixtures")

import pandas as pd

if st.button("Refresh Fixtures"):
    try:
        fixture_url = "https://www.football-data.co.uk/fixtures.csv"

        fixtures = pd.read_csv(fixture_url)

        st.success("Fixtures loaded successfully!")

       predictions = []

for _, fixture in fixtures.iterrows():

    home = fixture["home_team"]
    away = fixture["away_team"]

    if home in teams and away in teams:

        eh, ea, probs = calculate_prediction(home, away)

        predictions.append({
            "Date": fixture["date"],
            "Home Team": home,
            "Away Team": away,
            "Home Win (%)": round(probs[0] * 100, 1),
            "Draw (%)": round(probs[1] * 100, 1),
            "Away Win (%)": round(probs[2] * 100, 1)
        })

prediction_df = pd.DataFrame(predictions)

if not prediction_df.empty:
    st.dataframe(
        prediction_df,
        use_container_width=True
    )
else:
    st.warning("No matching fixtures found.")

        

    except Exception as e:
        st.error(f"Could not load fixtures: {e}")

    st.header("Upcoming Fixtures")

    st.write("Select two teams to analyse a potential fixture.")

    home_team = st.selectbox(
        "Home Team",
        teams,
        key="upcoming_home"
    )

    away_options = [t for t in teams if t != home_team]

    away_team = st.selectbox(
        "Away Team",
        away_options,
        key="upcoming_away"
    )

    if st.button("Analyse Fixture"):

        eh, ea, probs = calculate_prediction(home_team, away_team)

        c1, c2 = st.columns(2)

        c1.metric(home_team + " expected goals", round(eh, 2))
        c2.metric(away_team + " expected goals", round(ea, 2))

        st.subheader("Estimated outcome probabilities")

        probability_data = pd.DataFrame({
            "Outcome": [
                home_team + " win",
                "Draw",
                away_team + " win"
            ],
            "Probability (%)": probs * 100
        })

        st.bar_chart(
            probability_data.set_index("Outcome")
        )

        st.dataframe(
            probability_data.round(2),
            use_container_width=True
        )





st.divider()
st.caption(
    "EDGEIQ | Experimental historical sports analytics. "
    "Probabilities are model estimates, not guaranteed forecasts."
)
(
"EDGEIQ | Experimental historical sports analytics. "
"Probabilities are model estimates, not guaranteed forecasts."
)
(
"EDGEIQ | Experimental historical sports analytics. "
"Probabilities are model estimates, not guaranteed forecasts."
)
