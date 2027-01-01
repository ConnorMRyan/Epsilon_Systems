# Redistricting simulator

[![Tests](https://github.com/ConnorMRyan/Epsilon_Systems/actions/workflows/tests.yml/badge.svg)](https://github.com/ConnorMRyan/Epsilon_Systems/actions/workflows/tests.yml)

Draws voting district maps over a fixed set of simulated voters, and searches for the election result you ask for. The same voters can produce very different winners depending only on where the lines go.

It includes seven ways to draw a map: bisection, flood fill, recombination (ReCom), a genetic algorithm, integer programming, MCMC and weighted k-means. Each map is then refined by simulated annealing, and scored on seats won and compactness.

See it at [connorryan.dev/redistricting](https://connorryan.dev/redistricting/).

## Run it

You need Python 3.13, [uv](https://docs.astral.sh/uv/) and [Redis](https://redis.io/).

```
uv sync
uv run python manage.py migrate
```

Set `DJANGO_SECRET_KEY` to any long random text. Then start each of these in its own terminal:

```
redis-server
uv run celery -A epsilon_systems worker --pool solo
uv run python manage.py runserver
uv run streamlit run app.py
```

Streamlit shows the address to open. Drawing the finished map can take about half a minute.

## Test it

```
uv run python manage.py test
```
