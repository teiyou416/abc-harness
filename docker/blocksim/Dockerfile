# Run image for BlockSim (maher243/BlockSim): the pinned source, its Python packages, the harness entrypoint, and
# the analysis environment (docker/analysis) for metric, validation and figure scripts.
#
# BlockSim writes its results to an Excel file through pandas.ExcelWriter.save(), which pandas 2 removed, so the
# system Python keeps pandas 1.5.3, and with it Python 3.11 for every execution image. xlsx_to_csv.py turns that
# Excel file into one CSV per sheet. The playground image (docker/playground) holds the same versions.
#
# The source drops Models/Ethereum/Distribution/Data_sets.xlsx (11 MB): only the Ethereum model reads it, and the
# harness runs the Bitcoin model, so every task's copy of the original source stays small.
#
# Build context: docker/. Build with `uv run abc-harness image build --simulator blocksim`.

# python:3.11-slim, pinned by digest: the base of every execution image.
FROM python@sha256:07d4824036af339fa1b6ef769cc99d9c10a141769538b52b3b597c84f7a7b535

COPY blocksim/requirements.txt /opt/abc/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /opt/abc/requirements.txt

ARG BLOCKSIM_COMMIT=603361dab49101cdd820dbfd86e19536d841cbae

ADD --checksum=sha256:4ba3fc113f048078493b662b6f9bdda46ada6bed451d663bbceba84045ab2d65 \
    https://github.com/maher243/BlockSim/archive/${BLOCKSIM_COMMIT}.tar.gz /tmp/blocksim.tar.gz

RUN mkdir -p /opt/blocksim/src \
 && tar -xzf /tmp/blocksim.tar.gz -C /opt/blocksim/src --strip-components=1 \
 && rm /tmp/blocksim.tar.gz \
 && find /opt/blocksim/src -name '*.pyc' -delete \
 && rm /opt/blocksim/src/Models/Ethereum/Distribution/Data_sets.xlsx \
 && echo "${BLOCKSIM_COMMIT}" > /opt/blocksim/REVISION

COPY blocksim/xlsx_to_csv.py /opt/abc/xlsx_to_csv.py
# The harness entrypoint: writes a run's parameters and seed into the source, runs BlockSim, and collects
# the outputs (abc_run.py).
COPY blocksim/abc_run.py /opt/abc-harness/run
RUN chmod 755 /opt/abc-harness/run

# The analysis environment, the same lines in every execution image (docker/analysis/install.md).
COPY analysis/requirements.txt /opt/analysis-src/requirements.txt
COPY analysis/abcplot.py /opt/abcplot/abcplot.py
ENV PYTHONPATH=/opt/abcplot MPLBACKEND=Agg MPLCONFIGDIR=/opt/mplconfig
RUN python -m venv /opt/analysis \
 && /opt/analysis/bin/pip install --no-cache-dir --no-deps -r /opt/analysis-src/requirements.txt \
 && mkdir -p /opt/mplconfig && /opt/analysis/bin/python -c "import matplotlib.pyplot as plt; plt.figure()" \
 && chmod -R a+rX /opt/mplconfig && chmod 1777 /opt/mplconfig

# What this image holds, for the record each task keeps (docs/image-versions.md).
RUN mkdir -p /opt/abc-harness && { \
      echo "## image"; echo "blocksim"; \
      echo "## source"; echo "BlockSim ${BLOCKSIM_COMMIT}"; \
      echo "## python"; python --version; pip freeze; \
      echo "## analysis"; sha256sum /opt/abcplot/abcplot.py; /opt/analysis/bin/pip freeze; \
      echo "## system"; dpkg-query -W -f='${Package} ${Version}\n'; \
    } > /opt/abc-harness/versions.txt

LABEL org.abc-harness.simulator="blocksim" \
      org.abc-harness.blocksim-commit="${BLOCKSIM_COMMIT}"

WORKDIR /work
