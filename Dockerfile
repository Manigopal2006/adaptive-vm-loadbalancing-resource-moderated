FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    VM_SIM_CONTAINER=1 \
    VM_SIM_ARTIFACT_DIR=/var/lib/vm-sim/artifacts

WORKDIR /opt/vm-sim
COPY vm_sim ./vm_sim
COPY policies ./policies
RUN mkdir -p /var/lib/vm-sim/artifacts \
    && useradd --system --uid 10001 --home-dir /nonexistent vm-sim \
    && chown -R vm-sim:vm-sim /var/lib/vm-sim

USER vm-sim
ENTRYPOINT ["python", "-m", "vm_sim"]
