# Image versions

What the maintainer's last verified build of each execution image contains, for
researchers to compare with their own build when something differs. Planned in
[M5.4](development-plan.md#m54-cloud-runner-planned): `abc-harness image versions`
will regenerate this file from the images' `/opt/abc-harness/versions.txt`, and
it is committed whenever an image changes.

A task's manifest records the versions of the images that task actually used;
that record, not this file, is the source for a given result. The simulator
and plot images pin every dependency, so their entries change only with their
Dockerfiles. The PDF parser pins only its MinerU release, so its entries can
differ between builds.

Not generated yet.
