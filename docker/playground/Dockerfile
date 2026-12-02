# The playground image: every simulator with its toolchain and the analysis environment, the same versions as the
# run images (docker/simblock, docker/blocksim). The agent reads, changes, builds and tries simulator source here
# (docs/project-spec.md, "Playground"); nothing run here counts as a result.
#
# Each simulator's source is where its run image keeps it, and its entrypoint is /opt/abc-harness/<simulator>/run.
# `abc-try` runs one configuration through that entrypoint and the metric script, as run_plan would.
#
# Build context: docker/. Build with `uv run abc-harness image build`.

# eclipse-temurin:21-jdk, pinned by digest; only its JDK is copied.
FROM eclipse-temurin@sha256:db5cc6341a1d7bc40cdb51e1f0d9824f3bb2cc8107d29da421dc4df7d11f05f1 AS jdk

# python:3.11-slim, pinned by digest: the base of every execution image.
FROM python@sha256:07d4824036af339fa1b6ef769cc99d9c10a141769538b52b3b597c84f7a7b535

COPY --from=jdk /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk PATH=/opt/java/openjdk/bin:$PATH

COPY blocksim/requirements.txt /opt/abc/requirements.txt
RUN pip install --no-cache-dir --no-deps -r /opt/abc/requirements.txt

ARG SIMBLOCK_COMMIT=8a1285aa37b832385b0be2ae6f804885a4a7031f
ADD --checksum=sha256:b9e858fb0f44755d23aa64cc24d1c17d2a93bb3cac3261bccaaa58984f2f2462 \
    https://github.com/dsg-titech/simblock/archive/${SIMBLOCK_COMMIT}.tar.gz /tmp/simblock.tar.gz
RUN mkdir -p /opt/simblock \
 && tar -xzf /tmp/simblock.tar.gz -C /opt/simblock --strip-components=1 \
 && rm /tmp/simblock.tar.gz \
 && echo "${SIMBLOCK_COMMIT}" > /opt/simblock/REVISION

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
COPY simblock/abc_run.py /opt/abc-harness/simblock/run
COPY blocksim/abc_run.py /opt/abc-harness/blocksim/run
COPY playground/try.py /usr/local/bin/abc-try
RUN chmod 755 /opt/abc-harness/simblock/run /opt/abc-harness/blocksim/run /usr/local/bin/abc-try

# The analysis environment, the same lines in every execution image (docker/analysis/install.md).
COPY analysis/requirements.txt /opt/analysis-src/requirements.txt
COPY analysis/abcplot.py /opt/abcplot/abcplot.py
ENV PYTHONPATH=/opt/abcplot MPLBACKEND=Agg MPLCONFIGDIR=/opt/mplconfig
RUN python -m venv /opt/analysis \
 && /opt/analysis/bin/pip install --no-cache-dir --no-deps -r /opt/analysis-src/requirements.txt \
 && mkdir -p /opt/mplconfig && /opt/analysis/bin/python -c "import matplotlib.pyplot as plt; plt.figure()" \
 && chmod -R a+rX /opt/mplconfig && chmod 1777 /opt/mplconfig

# abc-try measures a run as the metric script sees it under run_plan: raw output at /data, results at /out.
# Commands never write .pyc files next to the source, so a code change holds only what the agent wrote.
RUN mkdir -p /data /out && chmod 1777 /data /out
ENV PYTHONDONTWRITEBYTECODE=1

# What this image holds, for the record each task keeps (docs/image-versions.md). `abc-harness image build`
# checks that it holds every line of each run image's versions file.
RUN mkdir -p /opt/abc-harness && { \
      echo "## image"; echo "playground"; \
      echo "## source"; echo "SimBlock ${SIMBLOCK_COMMIT}"; echo "BlockSim ${BLOCKSIM_COMMIT}"; \
      echo "## java"; java -version 2>&1; \
      echo "## python"; python --version; pip freeze; \
      echo "## analysis"; sha256sum /opt/abcplot/abcplot.py; /opt/analysis/bin/pip freeze; \
      echo "## system"; dpkg-query -W -f='${Package} ${Version}\n'; \
    } > /opt/abc-harness/versions.txt

LABEL org.abc-harness.tool="playground"

WORKDIR /work/scratch
