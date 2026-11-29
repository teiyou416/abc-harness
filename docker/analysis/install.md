# The analysis environment

Every execution image (the run image of each simulator and the playground image) installs the same analysis
environment with the same lines, so a metric, validation or figure script tried in the playground runs the way
`run_plan` runs it:

```dockerfile
COPY analysis/requirements.txt /opt/analysis-src/requirements.txt
COPY analysis/abcplot.py /opt/abcplot/abcplot.py
ENV PYTHONPATH=/opt/abcplot MPLBACKEND=Agg MPLCONFIGDIR=/opt/mplconfig
RUN python -m venv /opt/analysis \
 && /opt/analysis/bin/pip install --no-cache-dir --no-deps -r /opt/analysis-src/requirements.txt \
 && mkdir -p /opt/mplconfig && /opt/analysis/bin/python -c "import matplotlib.pyplot as plt; plt.figure()" \
 && chmod -R a+rX /opt/mplconfig && chmod 1777 /opt/mplconfig
```

The font cache is built at image build time in `/opt/mplconfig`, which every user may write (with the sticky bit), so
scripts that run as `nobody` use it instead of rebuilding it with a warning.

On a full build (`--only all`), `abc-harness image build` checks that the playground image holds every version
recorded in each run image (`versions.txt`), and fails when any entry from a run image is missing.
