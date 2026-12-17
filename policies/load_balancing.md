# VM balancing policy

- Only move a workload when its destination has enough free CPU and memory headroom.
- A source is considered thirsty when its CPU use is at least 80 percent or its memory use is at least 85 percent.
- A destination must have at least 20 percentage points more CPU headroom than the source and remain below 70 percent CPU after placement.
- Never move a workload if the destination would exceed 80 percent memory use.
- Keep at least one VM available for each workload class; this simulator reports a recommendation and does not control real VMs.
