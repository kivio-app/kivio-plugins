# Working in Kivio Plugins

Read CONTRIBUTING.md and NOTICE.md before editing. Follow the native manifest schema in docs/schemas and use scripts/create.py for new contributions. The catalog owns listing metadata. Keep versions consistent and bump changed entries. Scope updates to requested plugins. Respect third-party licenses and preserve upstream files.

Run `python3 -m unittest discover -s tests -v` and `python3 scripts/build.py`. Never run unknown plugin commands, send data to an external service, request secrets, publish a package or open a pull request without the user's authorization. Identify untested runtime behavior in your summary. Build outputs stay in dist/ and are never committed.
