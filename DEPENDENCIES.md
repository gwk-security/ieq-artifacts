# Dependencies
- Report build: TeX Live (XeLaTeX, biber, latexmk); fonts Inter and Inter Display (system), Lora and JetBrains Mono (bundled in `report/source/fontes/`, OFL).
- Analysis code: Python 3.12; pinned in `requirements.txt` / `requirements.lock.txt` (these pin the figure environment of the repository; analysis scripts also use pandas/cuDF, scikit-learn-style GPU fitting through the separate `private engine repository` code at recorded revision, and PostgreSQL access to a restricted registry, none of which are deposited).
