# Run image for SimBlock: the pinned SimBlock source, JDK 21, Python 3.11 for the harness entrypoint
# (/opt/abc-harness/run, from abc_run.py), which writes a run's parameters and seed into the source, compiles it
# with plain javac, runs it, and collects the outputs, and the analysis environment (docker/analysis) for metric,
# validation and figure scripts. The upstream Gradle wrapper (6.7.1) is not used because it does not run on
# current JDKs. The playground image (docker/playground) holds the same versions.
#
# Build context: docker/. Build with `uv run abc-harness image build`.

# eclipse-temurin:21-jdk, pinned by digest; only its JDK is copied.
FROM eclipse-temurin@sha256:db5cc6341a1d7bc40cdb51e1f0d9824f3bb2cc8107d29da421dc4df7d11f05f1 AS jdk

# python:3.11-slim, pinned by digest: the base of every execution image.
FROM python@sha256:07d4824036af339fa1b6ef769cc99d9c10a141769538b52b3b597c84f7a7b535

COPY --from=jdk /opt/java/openjdk /opt/java/openjdk
ENV JAVA_HOME=/opt/java/openjdk PATH=/opt/java/openjdk/bin:$PATH

ARG SIMBLOCK_COMMIT=8a1285aa37b832385b0be2ae6f804885a4a7031f

ADD --checksum=sha256:b9e858fb0f44755d23aa64cc24d1c17d2a93bb3cac3261bccaaa58984f2f2462 \
    https://github.com/dsg-titech/simblock/archive/${SIMBLOCK_COMMIT}.tar.gz /tmp/simblock.tar.gz

RUN mkdir -p /opt/simblock \
 && tar -xzf /tmp/simblock.tar.gz -C /opt/simblock --strip-components=1 \
 && rm /tmp/simblock.tar.gz \
 && echo "${SIMBLOCK_COMMIT}" > /opt/simblock/REVISION

COPY simblock/abc_run.py /opt/abc-harness/run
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
      echo "## image"; echo "simblock"; \
      echo "## source"; echo "SimBlock ${SIMBLOCK_COMMIT}"; \
      echo "## java"; java -version 2>&1; \
      echo "## python"; python --version; pip freeze; \
      echo "## analysis"; sha256sum /opt/abcplot/abcplot.py; /opt/analysis/bin/pip freeze; \
      echo "## system"; dpkg-query -W -f='${Package} ${Version}\n'; \
    } > /opt/abc-harness/versions.txt

LABEL org.abc-harness.simulator="simblock" \
      org.abc-harness.simblock-commit="${SIMBLOCK_COMMIT}"

WORKDIR /work
