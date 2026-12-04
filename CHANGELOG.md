# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- `--keybound-only` option, on by default, which limits tips to commands with a default key binding. Use `--no-keybound-only` or the `VIMTIP_KEYBOUND_ONLY` environment variable to include `:`-commands

### Changed
- Development workflow now uses uv
- Minimum supported Python version is now 3.12
- Test suite now runs under pytest instead of unittest

## [1.0.0] - 2026-11-05

### Added
- Initial release of vimtips

[Unreleased]: https://github.com/A1fus/vimtips/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/A1fus/vimtips/releases/tag/v1.0.0
