# Roadmap

Planned work that isn't started or isn't finished.

## Desktop app

Every screen in [desktop-app-plan.md](desktop-app-plan.md) exists, with a guide in
[docs/app/](app/) and screenshots in the README. Still to do:

- Packaging (milestone 6 in the plan): a build per OS, signing and installers. Waits on the
  plan's open questions (Fourier in the app, an Apple Developer ID, Windows).
- The visualizations past the first four: project constellation, sound map, transfer
  timeline, then WebGL.

## Landing page

A first version is in [site/](../site/README.md), not deployed. Still to do:

- Real screenshots (the app guides in `docs/app/images/` have some) and a demo video.
- App download links, once there's a build.
- Pick and connect a contact form service and a donation service.
- Pick hosting and a domain, then deploy.

## Publishing

- Publish the CLI to PyPI so `pipx install sample-shepherd` and `uv tool install
  sample-shepherd` work ([releasing.md](releasing.md)). Maybe Homebrew later.
- Open-source the repository.

## Ideas

- A TUI or small web page for reviewing plans.
- More devices: SDS samplers, which Elektroid supports.
- Record the measured transfer speed per device.
