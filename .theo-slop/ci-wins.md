# CI execution time

One opportunity in `.github/workflows/ci.yml`. Cache the Poetry virtual environment using setup-python's Poetry cache keyed on poetry.lock. Ensure Poetry is on PATH before cache discovery, select the configured 3.14 interpreter explicitly and retain the install step on hits for project installation.

In Codex Cloud on Python 3.12.14, Poetry 2.5.3 with an empty POETRY_CACHE_DIR took 5.676446798 s for `poetry install --no-interaction`. Two repeats with the same directory and virtual environment took 1.599808550 s and 1.571747974 s. The cold time minus mean warm time is **4.090668536 s** per hit before cache transfer costs. These wall times include Poetry startup and project installation. They exclude Poetry provisioning, queue time and cache restore/save. One cold trial gives a local estimate only. Verify net savings on hosted Python 3.14 before adoption.

The single test job has PR cancellation by ref and a 15 minute timeout. No duplicate build, forced serialization, Nix, Cargo or explicit source build. Poetry installation via pipx is separate from the measured step. Both action references use release tags matching actions.lock. Workflow and lock remain unchanged.

WORKFLOW_ACTIONS_LOCK_NEEDED: no
