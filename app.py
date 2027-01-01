import streamlit as st
import streamlit.components.v1 as components
import requests
import time

st.set_page_config(layout="wide")
st.title("Redistricting Visualizer V4 (Decoupled)")

# Sidebar
st.sidebar.header("Configuration")
mode = st.sidebar.selectbox("Mode", ["gerrymander", "fair"])
party = st.sidebar.selectbox("Favoured Party", ["A", "B"])
target_pct = st.sidebar.slider("Target Win %", 0, 100, 65)
iterations = st.sidebar.number_input("Number of Iterations", 1, 5000, 100)
seed = st.sidebar.number_input("Random Seed", 1, 10000, 42)
algorithm = st.sidebar.selectbox("Algorithm", [
    "All", "bisection", "flood_fill", "recombination", "genetic", "integer_programming", "mcmc_flip", "weighted_kmeans"
])
legal = st.sidebar.checkbox("Check legal constraints")
animate = st.sidebar.checkbox("Enable animation")
comparison = st.sidebar.checkbox("Run comparison")
submitted = st.sidebar.button("Generate Map")

BACKEND_URL = "http://localhost:8000"

# Tabs
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "Map", "Fairness Dashboard", "Legal Check", "Comparison", "Animation", "Output Files", "History"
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
        "legal": legal,
        "animate": animate,
        "comparison": comparison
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
    with tab1:
        st.header("Map")
        if data.get('map_image_path'):
            # Serve as iframe
            map_url = f"{BACKEND_URL}/media/{data['map_image_path']}"
            components.iframe(map_url, height=650)
        st.write(f"**Mode:** {data['mode']}")
        st.write(f"**Party:** {data['party']}")
        st.write(f"**Best Wins:** {data['best_wins']}")
        st.write(f"**Compactness:** {data['compactness']:.3f}")
        st.write(f"**Score:** {data['score']:.3f}")

    with tab2:
        st.header("Partisan Fairness Metrics")
        metrics = data.get("fairness_metrics", {})
        eg = metrics.get("efficiency_gap", 0.0)
        mmd = metrics.get("mean_median_diff", 0.0)

        col1, col2 = st.columns(2)
        eg_party = "Favors A" if eg > 0 else "Favors B"
        col1.metric(label="Efficiency Gap", value=f"{abs(eg):.2%}", delta=f"{eg_party}")
        mmd_party = "Favors A" if mmd > 0 else "Favors B"
        col2.metric(label="Mean-Median Difference", value=f"{abs(mmd):.2%}", delta=f"{mmd_party}")

with tab7:
    st.header("Simulation History")
    if st.button("Refresh History"):
        resp = requests.get(f"{BACKEND_URL}/api/simulations/history/")
        if resp.status_code == 200:
            st.table(resp.json())
        else:
            st.error("Failed to fetch history")
