import streamlit as st
import requests
import time

st.set_page_config(layout="wide")
st.title("Redistricting Simulator")

# Sidebar
st.sidebar.header("Configuration")
mode = st.sidebar.selectbox("Mode", ["gerrymander", "fair"])
if mode == "gerrymander":
    party = st.sidebar.selectbox("Favored party", ["A", "B"])
    target_pct = st.sidebar.slider("Districts that party should win (%)", 0, 100, 65)
else:
    party, target_pct = "A", 50
    st.sidebar.caption("Aims for seats in proportion to each party's votes.")
iterations = st.sidebar.number_input("Number of Iterations", 1, 5000, 100)
seed = st.sidebar.number_input("Random Seed", 0, 10000, 42)
algorithm = st.sidebar.selectbox("Algorithm", [
    "All", "bisection", "flood_fill", "recombination", "genetic", "integer_programming", "mcmc_flip", "weighted_kmeans"
])
submitted = st.sidebar.button("Generate Map")

BACKEND_URL = "http://localhost:8000"

# Tabs
map_tab, fairness_tab, rules_tab, algorithms_tab, history_tab = st.tabs([
    "Map", "Fairness", "District rules", "Algorithms", "History"
])

# Global state for simulation results
if 'sim_result' not in st.session_state:
    st.session_state.sim_result = None

if submitted:
    payload = {
        "mode": mode,
        "party": party,
        "algorithm": algorithm,
        "target_pct": float(target_pct),
        "iterations": iterations,
        "seed": seed,
    }
    
    with st.spinner("Initiating simulation..."):
        resp = requests.post(f"{BACKEND_URL}/api/simulations/", json=payload)
        if resp.status_code != 202:
            st.error(f"Failed to start simulation: {resp.text}")
            st.stop()
        task_id = resp.json()['task_id']
    
    # Poll status
    with st.spinner("Generating redistricting maps..."):
        while True:
            resp = requests.get(f"{BACKEND_URL}/api/simulations/{task_id}/")
            data = resp.json()
            if data['status'] == 'Completed':
                st.session_state.sim_result = data
                break
            elif data['status'] == 'Failed':
                st.error(f"Simulation failed. {data['error']}")
                st.stop()
            time.sleep(2)
    st.success("Generation Complete!")

# Rendering
data = st.session_state.sim_result
if data:
    with map_tab:
        st.header("Map")
        st.write(
            f"Party A wins **{data['best_wins']:g}** of 18 districts and Party B wins **{18 - data['best_wins']:g}**. "
            f"The target was {data['target_wins']} for Party A."
        )
        if data.get('map_image_path'):
            st.iframe(f"{BACKEND_URL}/media/{data['map_image_path']}", height=650)
        st.write(f"**Algorithm:** {data['best_algorithm']}")
        st.write(f"**Compactness (a circle scores 1):** {data['compactness']:.3f}")
        st.write(f"**Score (lower is better):** {data['score']:.3f}")

    with fairness_tab:
        st.header("Partisan fairness")
        for column, label, key in zip(
            st.columns(2), ["Efficiency gap", "Mean-median difference"], ["efficiency_gap", "median_mean_diff"]
        ):
            value = data["fairness_metrics"][key]
            lean = "Favors neither party" if abs(value) < 0.00005 else f"Favors {'A' if value > 0 else 'B'}"
            column.metric(label, f"{abs(value):.2%}")
            column.caption(lean)

    with rules_tab:
        st.header("District rules")
        checks = data["checks"]
        st.write("✅" if checks["connected"] else "❌", "Every district is one connected piece.")
        st.write(
            "✅" if checks["equal_population"] else "❌",
            f"Every district is within 5% of equal population. The furthest is off by {checks['population_deviation']:.1%}.",
        )
        st.caption("These are two basic rules, not a legal review.")

    with algorithms_tab:
        st.header("Algorithms")
        st.write("The best map from each algorithm. Choose All and at least 7 iterations to compare every one.")
        st.dataframe([
            {
                "Algorithm": row["algorithm"],
                "Maps": row["maps"],
                "Hit the target": row["hit_target"],
                "Party A wins": row["best_wins"],
                "Compactness": round(row["compactness"], 3),
                "Furthest from equal population": f"{row['population_deviation']:.1%}",
            }
            for row in data["by_algorithm"]
        ], hide_index=True)

with history_tab:
    st.header("Simulation History")
    if st.button("Refresh History"):
        resp = requests.get(f"{BACKEND_URL}/api/simulations/history/")
        if resp.status_code == 200:
            shown = ["created_at", "status", "mode", "party", "algorithm", "target_wins", "best_wins", "compactness", "error"]
            st.dataframe([{key: row[key] for key in shown} for row in resp.json()], hide_index=True)
        else:
            st.error("Failed to fetch history")
